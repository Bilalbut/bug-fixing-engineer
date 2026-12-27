"""AC2 and AC3: the box is locked, and bad code cannot hang the PC."""

import subprocess

import pytest

from bugfix.sandbox import SandboxFault, run_command, run_tests


def write_test(folder, code):
    (folder / "test_visible.py").write_text(code, encoding="utf-8")
    return folder


def left_over_containers():
    done = subprocess.run(["docker", "ps", "-aq", "--filter", "name=bugfix-"], capture_output=True, text=True)
    return done.stdout.split()


def test_ac2_the_box_is_locked(tmp_path):
    write_test(tmp_path, '''
import os, socket
import pytest

def test_no_network():
    with pytest.raises(OSError):
        socket.create_connection(("1.1.1.1", 53), timeout=2)

def test_only_the_loopback_network_exists():
    assert [name for _, name in socket.if_nameindex()] == ["lo"] or "eth0" not in str(socket.if_nameindex())

def test_cannot_write_to_the_project():
    with pytest.raises(OSError):
        open("/work/new.txt", "w")

def test_cannot_write_to_the_system():
    with pytest.raises(OSError):
        open("/home/agent/new.txt", "w")

def test_not_root():
    assert os.getuid() != 0
    with pytest.raises(OSError):
        os.setuid(0)

def test_no_windows_files():
    for path in ("/mnt/c", "/c/Users", "C:/Users", "/host_mnt", "/run/desktop", "/var/run/docker.sock"):
        assert not os.path.exists(path)
''')
    result = run_tests(tmp_path, "test_visible.py")
    assert len(result.passed_ids) == 6, result.output
    assert list(tmp_path.glob("new.txt")) == []


@pytest.mark.parametrize("name, code", [
    ("endless loop", "def test_x():\n    while True:\n        pass\n"),
    ("many processes", "import os\ndef test_x():\n    while True:\n        os.fork()\n"),
    ("memory", "def test_x():\n    data = []\n    while True:\n        data.append(bytearray(10_000_000))\n"),
    ("endless output", "import os\ndef test_x():\n    while True:\n        os.write(1, b'x' * 100000)\n"),
])
def test_ac3_bad_code_is_stopped(tmp_path, name, code):
    result = run_tests(write_test(tmp_path, code), "test_visible.py", timeout=4)
    assert result.exit_code != 0
    assert result.passed_ids == ()
    assert len(result.output) < 20_000
    assert left_over_containers() == []


def test_ac3_a_hanging_container_is_killed(tmp_path):
    code, _, timed_out = run_command(tmp_path, "sleep 60", timeout=3)
    assert timed_out and code == 124
    assert left_over_containers() == []


def test_a_missing_test_file_is_a_fault_and_not_a_failed_test(tmp_path):
    with pytest.raises(SandboxFault):
        run_tests(tmp_path, "test_visible.py")


def test_results_are_read_from_the_report(tmp_path):
    write_test(tmp_path, "def test_good():\n    pass\n\ndef test_bad():\n    assert 1 == 2\n")
    result = run_tests(tmp_path, "test_visible.py")
    assert result.passed_ids == ("test_good",)
    assert result.failed_ids == ("test_bad",)
    assert "assert 1 == 2" in result.output
