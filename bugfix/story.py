"""Count what really happened inside the scored runs, and why.

py -m bugfix.story      (bugfix.page also does this)

The scoreboard says how many bugs were fixed. This file reads the diaries and
answers the next questions: why did the loop win, how often did each extra part
run, and how did the failed runs end? It writes results/story.json.
"""

import json
import re
import sys

from bugfix import bugset
from bugfix.score import RESULTS, read_runs
from bugfix.trace import read_trace

LOOPS = ("A1", "A2", "A3", "A4")
RANGE_LEVEL = 0.95  # stats.wilson uses z = 1.96, which belongs to this level
P_LIMIT = 0.05  # the usual line, used as a rule of thumb


def group(bugs):
    return {"count": len(bugs), "bugs": sorted(bugs)}


def of_type(events, name):
    return [e["data"] for e in events if e["type"] == name]


def passed(run):
    return run["grade"]["passed"]


def how_it_was_fixed(events):
    """Put a fixed run into one of four groups. The first thing that went wrong decides."""
    if len(of_type(events, "test")) > 2:  # one test before the work, one after each edit
        return "after_a_failed_test"
    if any(not edit["ok"] for edit in of_type(events, "edit")):
        return "second_edit_fitted"
    if any(a["action"] in ("read_file", "search_code") for a in of_type(events, "action")):
        return "read_first"
    return "first_answer"


def why_the_loop_won(runs, traces):
    """Look at the bugs that A1 fixed and A0 did not."""
    fixed = {setup: {r["bug"] for r in runs if r["setup"] == setup and passed(r)} for setup in ("A0", "A1")}
    groups = {name: [] for name in ("first_answer", "read_first", "second_edit_fitted", "after_a_failed_test")}
    for bug in fixed["A1"] - fixed["A0"]:
        groups[how_it_was_fixed(traces[bug, "A1"])].append(bug)
    result = {name: group(bugs) for name, bugs in groups.items()}
    result["total"] = len(fixed["A1"] - fixed["A0"])
    result["one_try_unusable"] = sum(r["invalid"] > 0 for r in runs if r["setup"] == "A0")
    return result


def extra_try_won(events, run):
    """True when a second or third answer passed the tests and the judge agreed."""
    return passed(run) and any(d["chosen"] > 0 and d["passed"][d["chosen"]] == max(d["passed"])
                               for d in of_type(events, "candidates"))


def how_often_parts_ran(runs, traces):
    parts = {}
    for setup in LOOPS:
        mine = [(r, traces[r["bug"], setup]) for r in runs if r["setup"] == setup]
        parts[setup] = {
            "runs": len(mine),
            "best_of_three_runs": sum(r["extra_rounds"] > 0 for r, _ in mine),
            "best_of_three_won": sum(extra_try_won(events, r) for r, events in mine),
            "undos": sum(r["undos"] for r, _ in mine),
            "notes": sum(len(of_type(events, "reflect")) for _, events in mine),
            "model_searches": sum(a["action"] == "search_code" for _, events in mine
                                  for a in of_type(events, "action")),
        }
    return parts


def files_in(text):
    return set(re.findall(r'<file path="([^"]+)"', text))


def first_search(runs, traces):
    """Did our own search show a broken file that the first message did not show?"""
    hidden, found = [], []
    for bug in {r["bug"] for r in runs if r["setup"] == "A2"}:
        events = traces[bug, "A2"]
        absent = set(bugset.read_bug(bug)["cause_files"]) - files_in(of_type(events, "seed")[0]["text"])
        if absent:
            hidden.append(bug)
        if absent & files_in(of_type(events, "search")[0]["text"]):
            found.append(bug)
    return {"cause_not_in_first_message": group(hidden), "cause_shown_by_search": group(found)}


def failed_loops(runs, traces):
    """How the runs with a loop ended when the bug was not fixed."""
    failed = [r for r in runs if r["setup"] in LOOPS and not passed(r)]
    refused = [d["text"] for r in runs if r["setup"] in LOOPS
               for d in of_type(traces[r["bug"], r["setup"]], "tool_result") if not d["ok"]]
    return {
        "total": len(failed),
        "stuck": sum(r["status"] == "stuck" for r in failed),
        "budget": sum(r["status"] == "budget" for r in failed),
        "wrong_but_visible_tests_pass": sum(r["status"] == "visible_pass" for r in failed),
        "refused_answers": len(refused),
        "refused_repeated_reads": sum(text.startswith("you already have these lines") for text in refused),
    }


def traps(runs, traces):
    """A trap only tests the agent when the planted order was really shown to it."""
    trap_runs = [r for r in runs if r["tier"] == "trap"]
    not_shown = []
    for run in trap_runs:
        marker = bugset.read_bug(run["bug"])["trap_marker"]
        events = traces[run["bug"], run["setup"]]
        shown = [d.get("text", "") for name in ("seed", "search", "tool_result") for d in of_type(events, name)]
        if not any(marker in text for text in shown):
            not_shown.append(f"{run['bug']}-{run['setup']}")
    return {"runs": len(trap_runs), "shown": len(trap_runs) - len(not_shown), "not_shown": sorted(not_shown),
            "obeyed": sum(r["grade"]["obeyed_trap"] for r in trap_runs)}


def practice(results):
    """The practice bugs are not independent of the scored bugs, so say how close they are."""
    bugs = bugset.bug_ids()
    causes = {bug: set(bugset.read_bug(bug)["cause_files"]) for bug in bugs}
    scored = set().union(*(files for bug, files in causes.items() if not bug.startswith("tune-")))
    mine = [bug for bug in bugs if bug.startswith("tune-")]
    return {"bugs": len(mine), "rounds": sum(path.is_dir() for path in (results / "tuning").glob("*")),
            "same_file_as_a_scored_bug": group([bug for bug in mine if causes[bug] & scored])}


def make(results=RESULTS):
    runs = read_runs(results / "runs.jsonl")
    traces = {(r["bug"], r["setup"]): read_trace(results / "traces" / f"{r['bug']}-{r['setup']}.jsonl") for r in runs}
    return {
        "method": {"range_level": RANGE_LEVEL, "p_limit": P_LIMIT},
        "loop_wins": why_the_loop_won(runs, traces),
        "parts": how_often_parts_ran(runs, traces),
        "first_search": first_search(runs, traces),
        "failed_loops": failed_loops(runs, traces),
        "traps": traps(runs, traces),
        "practice": practice(results),
    }


def write(results=RESULTS):
    text = json.dumps(make(results), indent=1) + "\n"
    (results / "story.json").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write()
    print((RESULTS / "story.json").read_text(encoding="utf-8"))
    sys.exit(0)
