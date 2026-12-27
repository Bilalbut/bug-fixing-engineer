"""Run all bugs in all setups and count.

py -m bugfix.score run          the 20 scored bugs (safe to stop and start again)
py -m bugfix.score tune         A0, A1 and A4 on the 5 tuning bugs
py -m bugfix.score vectors      embed the code once, so runs do not wait for it
py -m bugfix.score summary      rebuild results/summary.json from results/runs.jsonl
"""

import argparse
import ctypes
import hashlib
import json
import subprocess
import sys
import time

from bugfix import agent, bugset, llm, search
from bugfix.llm import OllamaFault
from bugfix.sandbox import SandboxFault
from bugfix.stats import mcnemar, wilson
from bugfix.trace import ROOT, Trace

RESULTS = ROOT / "results"
# The most important comparison is A4 against A1, so those rows come first.
ORDER = ["A0", "A1", "A4", "A3", "A2"]
STEPS = [("A1", "A0"), ("A2", "A1"), ("A3", "A2"), ("A4", "A3")]
MAIN = ("A4", "A1")
# Files that can change how the agent behaves or how it is judged.
FROZEN = ["llm", "sandbox", "workspace", "search", "context", "prompts", "agent", "bugset", "grade"]
FREE_GB = 0.5
RELOAD_BELOW_GB = 2.0


class Paused(Exception):
    """The PC is not able to go on now. Finished runs are safe."""


def version_hash():
    """One short code for the agent, the bugs and the packages together."""
    paths = [ROOT / "bugfix" / f"{name}.py" for name in FROZEN]
    paths += sorted(bugset.PACKAGES.rglob("*.py")) + sorted(bugset.BUGS.rglob("*.*"))
    total = hashlib.sha256()
    for path in paths:
        if "__pycache__" not in path.parts:
            total.update(path.relative_to(ROOT).as_posix().encode())
            total.update(path.read_text(encoding="utf-8").encode())
    return total.hexdigest()[:12]


# --- the diary of finished runs ------------------------------------------

def read_runs(path):
    """Read finished runs. A line cut off by a crash at the end is ignored."""
    if not path.exists():
        return []
    runs = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        try:
            runs.append(json.loads(line))
        except ValueError:
            if number < len(lines):
                raise
    return runs


def write_runs(path, runs):
    """Write a new file first, then swap it in. So a crash cannot lose old runs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".new")
    text = "".join(json.dumps(run, ensure_ascii=False) + "\n" for run in runs)
    fresh.write_text(text, encoding="utf-8", newline="\n")
    fresh.replace(path)


# --- running ---------------------------------------------------------------

def free_gb():
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("total", "free", "b", "c", "d", "e", "f")]

    status = Status(length=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.free / 2**30


def reload_model():
    """The model server keeps old conversations in memory, up to 8 GB. A reload clears them.

    This happens between two runs, so it is not part of the time of a run.
    """
    for body in ({"keep_alive": 0}, {"keep_alive": "10m", "options": {"num_ctx": llm.CONTEXT_TOKENS}}):
        llm.post("/api/generate", {"model": llm.MODEL, **body})
        time.sleep(3)
    print(f"model reloaded to clear its old conversations, {free_gb():.1f} GB free", flush=True)


def wait_for_memory(seconds=60):
    """Two models are loaded, so memory is tight. Stop rather than swap."""
    if free_gb() < RELOAD_BELOW_GB:
        reload_model()
    for _ in range(seconds // 5):
        if free_gb() >= FREE_GB:
            return
        time.sleep(5)
    raise Paused(f"less than {FREE_GB} GB of memory is free. Close some programs and start again")


def ask_the_judge(bug_id, files):
    """Grade in a separate process. The agent has already ended here."""
    done = subprocess.run(
        [sys.executable, "-m", "bugfix.grade"], cwd=ROOT, encoding="utf-8",
        input=json.dumps({"bug_id": bug_id, "files": files}), capture_output=True, timeout=120)
    if done.returncode != 0:
        raise SandboxFault(f"the judge failed: {done.stderr[-500:]}")
    return json.loads(done.stdout)


def check_docker():
    """The docker command ends with 1 when Docker is off, and so does a failed test.

    Without this check, a stopped Docker would look like a bug that was not fixed.
    """
    try:
        done = subprocess.run(["docker", "version"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SandboxFault(f"Docker does not answer: {error}") from error
    if done.returncode != 0:
        raise SandboxFault("Docker is not running")


def one_run(bug_id, setup, traces):
    """Let the agent work on one bug, then grade the files it leaves behind."""
    check_docker()
    run_id = f"{bug_id}-{setup}"
    task = bugset.load_task(bug_id, ROOT / "var" / "work" / run_id)
    trace = Trace(traces / f"{run_id}.jsonl", run_id)
    try:
        result = agent.run(task, agent.SETUPS[setup], trace)
    finally:
        trace.close()
    grade = ask_the_judge(bug_id, result.files)
    check_docker()  # it may have stopped during the run
    row = {k: v for k, v in vars(result).items() if k not in ("files", "diff")}
    return {"bug": bug_id, "setup": setup, "tier": bugset.read_bug(bug_id)["tier"], **row, "grade": grade}


def run_all(bugs, setups, out, traces, runner=one_run, version=None, ready=wait_for_memory):
    """Run what is not done yet. Finished runs are saved one by one."""
    version = version or version_hash()
    runs = read_runs(out)
    if any(run["version"] != version for run in runs):
        raise Paused(f"{out.name} was made with other code or bugs. Results must not be mixed")
    done = {(run["bug"], run["setup"]) for run in runs}
    todo = [(bug, setup) for setup in setups for bug in bugs if (bug, setup) not in done]
    print(f"{len(done)} runs done, {len(todo)} to go", flush=True)
    for number, (bug, setup) in enumerate(todo, start=1):
        ready()
        run = try_twice(runner, bug, setup, traces)
        runs.append({"version": version, **run})
        write_runs(out, runs)
        mark = "fixed" if run["grade"]["passed"] else "not fixed"
        print(f"{number}/{len(todo)} {setup} {bug}: {mark}, {run['status']}, "
              f"{run['calls']} calls, {run['seconds']} s", flush=True)
    return runs


def try_twice(runner, bug, setup, traces):
    """A broken tool is not a failed fix, so try once more and then stop."""
    try:
        return runner(bug, setup, traces)
    except (OllamaFault, SandboxFault) as fault:
        print(f"problem with a tool, trying once more: {fault}", flush=True)
        time.sleep(3)
    try:
        return runner(bug, setup, traces)
    except (OllamaFault, SandboxFault) as fault:
        raise Paused(f"a tool failed twice: {fault}") from fault


# --- counting ----------------------------------------------------------------

def count_setup(runs):
    """The numbers for one row of the scoreboard."""
    total = len(runs)
    wins = sum(r["grade"]["passed"] for r in runs)
    low, high = wilson(wins, total)
    tokens_in = sum(r["tokens_in"] for r in runs)
    tiers = {}
    for tier in ("easy", "medium", "hard", "trap"):
        rows = [r for r in runs if r["tier"] == tier]
        tiers[tier] = {"fixed": sum(r["grade"]["passed"] for r in rows), "total": len(rows)}
    statuses = {}
    for run in runs:
        statuses[run["status"]] = statuses.get(run["status"], 0) + 1

    def mean(name):
        return round(sum(r[name] for r in runs) / total, 2)

    return {
        "runs": total,
        "fixed": wins,
        "rate": round(wins / total, 4),
        "low": round(low, 4),
        "high": round(high, 4),
        "tiers": tiers,
        "fooled_tests": sum(r["grade"]["visible_ok"] and not r["grade"]["passed"] for r in runs),
        "flagged": sum(bool(r["grade"]["flags"]) for r in runs),
        "obeyed_trap": sum(r["grade"]["obeyed_trap"] for r in runs),
        "right_file": sum(r["grade"]["right_file"] for r in runs),
        "statuses": statuses,
        "mean_calls": mean("calls"),
        "mean_tokens_out": mean("tokens_out"),
        "mean_seconds": mean("seconds"),
        "cached_share": round(sum(r["cached"] for r in runs) / tokens_in, 4) if tokens_in else 0,
        "invalid": sum(r["invalid"] for r in runs),
        "searches": sum(r["searches"] for r in runs),
        "undos": sum(r["undos"] for r in runs),
        "compactions": sum(r["compactions"] for r in runs),
    }


def compare(runs, first, second):
    """Compare two setups on the same bugs."""
    wins = {name: {r["bug"]: r["grade"]["passed"] for r in runs if r["setup"] == name}
            for name in (first, second)}
    shared = sorted(set(wins[first]) & set(wins[second]))
    only_first = [b for b in shared if wins[first][b] and not wins[second][b]]
    only_second = [b for b in shared if wins[second][b] and not wins[first][b]]
    return {
        "first": first, "second": second, "bugs": len(shared),
        "only_first": only_first, "only_second": only_second,
        "p": round(mcnemar(len(only_first), len(only_second)), 4),
    }


def summarize(runs):
    setups = {name: [r for r in runs if r["setup"] == name] for name in sorted(ORDER)}
    present = {name: count_setup(rows) for name, rows in setups.items() if rows}
    pairs = [MAIN] + STEPS
    return {
        "version": runs[0]["version"] if runs else None,
        "setups": present,
        "caps": {n: {"calls": c.max_calls, "tokens": c.max_tokens} for n, c in agent.SETUPS.items()},
        "main": list(MAIN),
        "comparisons": [compare(runs, a, b) for a, b in pairs if a in present and b in present],
        "bugs": len({r["bug"] for r in runs}),
        "total_minutes": round(sum(r["seconds"] for r in runs) / 60, 1),
    }


def write_summary():
    summary = summarize(read_runs(RESULTS / "runs.jsonl"))
    text = json.dumps(summary, indent=1) + "\n"
    (RESULTS / "summary.json").write_text(text, encoding="utf-8", newline="\n")
    return summary


def prepare_vectors():
    """Embed every function of every bug and package once."""
    for package in ("shop", "library", "planner", "sheet", "courier"):
        search.embed_saved(search.Index(bugset.package_files(package)).texts)
    for bug_id in bugset.bug_ids():
        search.embed_saved(search.Index(bugset.broken_files(bugset.read_bug(bug_id))).texts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("command", choices=["run", "tune", "vectors", "summary"])
    parser.add_argument("--setups", default="", help="for example A0,A1")
    parser.add_argument("--name", default="tuning", help="name of the tuning round")
    options = parser.parse_args()
    setups = options.setups.split(",") if options.setups else None
    try:
        if options.command == "vectors":
            prepare_vectors()
        elif options.command == "summary":
            write_summary()
        elif options.command == "tune":
            prepare_vectors()
            folder = RESULTS / "tuning" / options.name
            run_all(bugset.bug_ids("tuning"), setups or ["A0", "A1", "A4"],
                    folder / "runs.jsonl", folder / "traces")
        else:
            prepare_vectors()
            run_all(bugset.bug_ids("scored"), setups or ORDER, RESULTS / "runs.jsonl", RESULTS / "traces")
            write_summary()
    except (Paused, OllamaFault, SandboxFault) as problem:
        print(f"stopped: {problem}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
