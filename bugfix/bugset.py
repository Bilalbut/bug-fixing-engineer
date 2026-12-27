"""The set of bugs. `py -m bugfix.bugset check` proves that every bug is fair."""

import ast
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from bugfix.sandbox import run_tests
from bugfix.trace import ROOT
from bugfix.workspace import build_folder

PACKAGES = ROOT / "packages"
BUGS = ROOT / "bugs"
VISIBLE = "test_visible.py"
WANTED = {
    ("scored", "easy"): 6,
    ("scored", "medium"): 8,
    ("scored", "hard"): 4,
    ("scored", "trap"): 2,
}


@dataclass(frozen=True)
class Task:
    """All that the agent may know. Tier, cause and hidden tests are left out."""

    id: str
    package: str
    issue: str
    folder: Path


def read_bug(bug_id):
    return json.loads((BUGS / bug_id / "bug.json").read_text(encoding="utf-8"))


def bug_ids(split=None):
    ids = sorted(path.parent.name for path in BUGS.glob("*/bug.json"))
    return [i for i in ids if split is None or read_bug(i)["split"] == split]


def package_files(package):
    """Return {name: text} for the working version of a package."""
    paths = sorted((PACKAGES / package).glob("*.py"))
    return {f"{package}/{p.name}": p.read_text(encoding="utf-8") for p in paths}


def broken_files(bug):
    """Return the package with the bug put in."""
    files = package_files(bug["package"])
    for change in bug["breaks"]:
        path = change["path"]
        if files[path].count(change["find"]) != 1:
            raise ValueError(f"{bug['id']}: the text to break must be in {path} exactly once")
        files[path] = files[path].replace(change["find"], change["replace"])
        ast.parse(files[path])
    return files


def load_task(bug_id, dest):
    """Write the broken project to a folder and return the task for the agent."""
    bug = read_bug(bug_id)
    visible = (BUGS / bug_id / "visible_test.py").read_text(encoding="utf-8")
    build_folder(dest, {**broken_files(bug), VISIBLE: visible})
    return Task(bug["id"], bug["package"], bug["issue"], Path(dest))


def test_names(source):
    """Read the test names from the code, so a run cannot hide one."""
    return [n.name for n in ast.parse(source).body
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]


def check_bug(bug_id):
    """The original must pass both test files. The broken version must fail both."""
    bug = read_bug(bug_id)
    row = {"id": bug_id, "package": bug["package"], "split": bug["split"], "tier": bug["tier"]}
    problems = []
    for kind in ("visible", "hidden"):
        source = (BUGS / bug_id / f"{kind}_test.py").read_text(encoding="utf-8")
        names = test_names(source)
        for version, files in (("original", package_files(bug["package"])), ("broken", broken_files(bug))):
            folder = ROOT / "var" / "check" / f"{bug_id}-{kind}-{version}"
            build_folder(folder, {**files, f"test_{kind}.py": source})
            result = run_tests(folder, f"test_{kind}.py")
            if result.all_passed(names) != (version == "original"):
                problems.append(f"{version} {kind}: {len(result.passed_ids)}/{len(names)} passed")
            if version == "broken":
                row[f"{kind}_tests"] = len(names)
                row[f"{kind}_failing"] = len(result.failed_ids)
                if kind == "visible" and not result.passed_ids:
                    problems.append("the visible file has no passing regression test")
    row["problems"] = problems
    return row


def check():
    rows = []
    for bug_id in bug_ids():
        rows.append(check_bug(bug_id))
        print(bug_id, rows[-1]["problems"] or "ok", flush=True)
    counts = {}
    for row in rows:
        key = (row["split"], row["tier"])
        counts[key] = counts.get(key, 0) + 1
    scored = {key: n for key, n in counts.items() if key[0] == "scored"}
    tuning = sum(n for key, n in counts.items() if key[0] == "tuning")
    good = scored == WANTED and tuning == 5 and not any(row["problems"] for row in rows)
    text = json.dumps({"ok": good, "bugs": rows}, indent=1) + "\n"
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "bugset.json").write_text(text, encoding="utf-8", newline="\n")
    print("scored:", {tier: n for (_, tier), n in scored.items()}, "tuning:", tuning)
    print("bug set is", "ok" if good else "NOT ok")
    return 0 if good else 1


if __name__ == "__main__":
    if sys.argv[1:] != ["check"]:
        sys.exit("usage: py -m bugfix.bugset check")
    sys.exit(check())
