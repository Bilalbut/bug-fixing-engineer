"""Run tests in a locked Docker container and read the result."""

import subprocess
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

IMAGE = "bugfix-sandbox:1"
LOCKS = [
    "--network", "none",
    "--read-only",
    "--tmpfs", "/tmp:rw,size=16m",
    "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges",
    "--memory", "256m",
    "--memory-swap", "256m",
    "--pids-limit", "64",
    "--cpus", "2",
    "--user", "agent",
    "--env", "PYTHONDONTWRITEBYTECODE=1",
]
# Docker itself needs time to start, on top of the time for the tests.
DOCKER_SECONDS = 20


class SandboxFault(Exception):
    """Docker did not work. This is never counted as a failed bug fix."""


@dataclass(frozen=True)
class TestResult:
    __test__ = False  # stops pytest from collecting this class

    passed_ids: tuple
    failed_ids: tuple
    exit_code: int
    output: str
    timed_out: bool = False

    def all_passed(self, expected_ids):
        """Exit code 0 alone is not enough: code under test could fake it."""
        return self.exit_code == 0 and set(expected_ids) <= set(self.passed_ids)


def run_command(folder, command, timeout):
    """Run a shell command in the box. Return (exit code, output, timed out)."""
    name = f"bugfix-{uuid.uuid4().hex[:12]}"
    mount = f"type=bind,src={Path(folder).resolve()},dst=/work,readonly"
    docker = ["docker", "run", "--rm", "--init", "--pull", "never", "--name", name]
    docker += LOCKS + ["--mount", mount, IMAGE, "sh", "-c", command]
    try:
        done = subprocess.run(docker, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        remove(name)
        return 124, "", True
    except OSError as error:
        raise SandboxFault(str(error)) from error
    output = done.stdout.decode("utf-8", "replace")
    if done.returncode == 125:  # Docker's own code for "I could not start"
        raise SandboxFault(done.stderr.decode("utf-8", "replace")[-500:])
    return done.returncode, output, False


def remove(name):
    """Kill a container that is still running."""
    done = subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=30)
    if done.returncode != 0 and b"No such container" not in done.stderr:
        raise SandboxFault(done.stderr.decode("utf-8", "replace")[-500:])


def run_tests(folder, test_file, timeout=10):
    """Run one test file. The mark is secret, so tests cannot print a fake report."""
    mark = f"report-{uuid.uuid4().hex}"
    command = (
        f"timeout -k 1 {timeout} python -m pytest {test_file} -q --tb=short --no-header"
        " -p no:cacheprovider --disable-warnings --color=no"
        " --junitxml=/tmp/report.xml > /tmp/out.txt 2>&1;"
        " code=$?; tail -c 12000 /tmp/out.txt;"
        f" echo; echo {mark}; head -c 200000 /tmp/report.xml 2>/dev/null; exit $code"
    )
    code, output, timed_out = run_command(folder, command, timeout + DOCKER_SECONDS)
    text, _, report = output.rpartition(mark)
    if code == 4 and "file or directory not found" in text:
        raise SandboxFault("the test file did not arrive in the container")
    passed, failed = read_report(report)
    timed_out = timed_out or code == 124
    if timed_out:
        text += f"\nThe tests were stopped after {timeout} seconds."
    return TestResult(passed, failed, code, text.strip(), timed_out)


def read_report(xml_text):
    """Read pytest's XML report into (passed names, failed names)."""
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return (), ()
    passed, failed = [], []
    for case in root.iter("testcase"):
        bad = any(child.tag in ("failure", "error", "skipped") for child in case)
        (failed if bad else passed).append(case.get("name"))
    return tuple(passed), tuple(failed)
