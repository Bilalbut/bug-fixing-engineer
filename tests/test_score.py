"""AC1, AC13, AC14 and AC15: the bug set, the runner and the counting."""

import json
import re

import pytest

from bugfix import agent, bugset, score
from bugfix.llm import OllamaFault
from bugfix.sandbox import SandboxFault
from bugfix.stats import mcnemar, wilson
from bugfix.trace import Trace, read_trace

BUGS = ["a", "b", "c", "d"]


def fake_run(bug, setup, traces, passed=True):
    traces.mkdir(parents=True, exist_ok=True)
    (traces / f"{bug}-{setup}.jsonl").write_text("{}")
    grade = {"passed": passed, "visible_ok": True, "flags": [], "obeyed_trap": False, "right_file": True}
    return {"bug": bug, "setup": setup, "tier": "easy", "status": "visible_pass", "calls": 2,
            "tokens_in": 100, "cached": 50, "tokens_out": 30, "invalid": 0, "undos": 0, "searches": 0,
            "compactions": 0, "seconds": 1.5, "grade": grade}


def start(tmp_path, runner, setups=("A1", "A4"), version="v1"):
    return score.run_all(BUGS, list(setups), tmp_path / "runs.jsonl", tmp_path / "traces",
                         runner=runner, version=version, ready=lambda: None)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(score.time, "sleep", lambda seconds: None)


def test_ac1_counts_of_the_bug_set():
    tiers = [bugset.read_bug(i)["tier"] for i in bugset.bug_ids("scored")]
    assert {t: tiers.count(t) for t in set(tiers)} == {"easy": 6, "medium": 8, "hard": 4, "trap": 2}
    assert len(bugset.bug_ids("tuning")) == 5


def test_ac13_stop_and_start_again(tmp_path):
    seen = []

    def breaks_after_three(bug, setup, traces):
        if len(seen) == 3:
            raise KeyboardInterrupt
        seen.append((bug, setup))
        return fake_run(bug, setup, traces)

    with pytest.raises(KeyboardInterrupt):
        start(tmp_path, breaks_after_three)
    runs = start(tmp_path, fake_run)
    keys = [(r["bug"], r["setup"]) for r in runs]
    assert len(keys) == len(set(keys)) == 8
    assert keys == [(b, s) for s in ("A1", "A4") for b in BUGS]
    assert score.read_runs(tmp_path / "runs.jsonl") == runs


def test_ac13_a_line_that_was_cut_off_is_run_again(tmp_path):
    start(tmp_path, fake_run)
    path = tmp_path / "runs.jsonl"
    path.write_text(path.read_text()[:-40])
    assert len(score.read_runs(path)) == 7
    assert len(start(tmp_path, fake_run)) == 8


def test_ac13_versions_are_not_mixed(tmp_path):
    start(tmp_path, fake_run)
    with pytest.raises(score.Paused):
        start(tmp_path, fake_run, version="v2")


def test_ac13_a_broken_tool_is_not_a_failed_fix(tmp_path):
    problems = [OllamaFault("away")]

    def runner(bug, setup, traces):
        if problems:
            raise problems.pop()
        return fake_run(bug, setup, traces)

    assert len(start(tmp_path, runner)) == 8

    def always(bug, setup, traces):
        raise OllamaFault("away")

    with pytest.raises(score.Paused):
        start(tmp_path / "other", always)
    assert score.read_runs(tmp_path / "other" / "runs.jsonl") == []


def test_ac14_statistics():
    low, high = wilson(10, 20)
    assert (round(low, 2), round(high, 2)) == (0.30, 0.70)
    assert wilson(0, 20)[0] == 0 and wilson(20, 20)[1] == pytest.approx(1)
    assert mcnemar(6, 0) == 0.03125
    assert mcnemar(5, 0) == mcnemar(0, 5) == 0.0625
    assert mcnemar(0, 0) == 1 and mcnemar(3, 3) == 1


def test_ac15_counting(tmp_path):
    runs = [fake_run(b, "A1", tmp_path, passed=b == "a") for b in BUGS]
    runs += [fake_run(b, "A4", tmp_path, passed=b != "a") for b in BUGS]
    runs = [{"version": "v1", **r} for r in runs]
    summary = score.summarize(runs)
    assert summary["setups"]["A1"]["fixed"] == 1 and summary["setups"]["A4"]["fixed"] == 3
    assert summary["setups"]["A4"]["cached_share"] == 0.5
    assert summary["setups"]["A1"]["fooled_tests"] == 3
    main = summary["comparisons"][0]
    assert (main["first"], main["second"]) == ("A4", "A1")
    assert (main["only_first"], main["only_second"]) == (["b", "c", "d"], ["a"])


def test_ac15_limits_are_the_same():
    caps = {(c.max_calls, c.max_tokens, c.max_seconds) for n, c in agent.SETUPS.items() if n != "A0"}
    assert len(caps) == 1


def test_ac15_summary_and_traces_match_the_runs():
    path = score.RESULTS / "runs.jsonl"
    if not path.exists():
        pytest.skip("not scored yet")
    runs = score.read_runs(path)
    saved = json.loads((score.RESULTS / "summary.json").read_text(encoding="utf-8"))
    assert score.summarize(runs) == saved
    for run in runs:
        assert (score.RESULTS / "traces" / f"{run['bug']}-{run['setup']}.jsonl").exists()


def test_the_model_is_reloaded_only_when_memory_is_low(monkeypatch):
    calls = []
    memory = iter([5.0, 5.0, 1.0, 5.0, 5.0])
    monkeypatch.setattr(score, "free_gb", lambda: next(memory))
    monkeypatch.setattr(score.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(score.llm, "post", lambda path, body: calls.append(body["keep_alive"]))
    score.wait_for_memory()
    assert calls == []
    score.wait_for_memory()
    assert calls == [0, "10m"]


def test_docker_that_is_off_is_not_a_failed_fix(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "tcp://127.0.0.1:9")
    monkeypatch.setattr(score.time, "sleep", lambda seconds: None)
    out = tmp_path / "runs.jsonl"
    with pytest.raises(score.Paused, match="Docker is not running"):
        score.run_all(["shop-tax-cent"], ["A1"], out, tmp_path / "traces", ready=lambda: None)
    assert score.read_runs(out) == []


def test_docker_that_stops_during_a_run_is_not_a_failed_fix(tmp_path, monkeypatch):
    from types import SimpleNamespace
    checks = iter([None, SandboxFault("off")])

    def check():
        problem = next(checks)
        if problem:
            raise problem

    monkeypatch.setattr(score, "check_docker", check)
    monkeypatch.setattr(score.agent, "run", lambda *a: SimpleNamespace(files={}, diff="", status="gave_up"))
    monkeypatch.setattr(score, "ask_the_judge", lambda *a: {"passed": False})
    with pytest.raises(SandboxFault):
        score.one_run("shop-tax-cent", "A1", tmp_path)


def test_no_scored_fix_uses_a_tool_for_cheating():
    tools = re.compile(r"\b(import|class|sys|os|getattr|setattr|globals|open|Path|pytest)\b|__\w+__")
    paths = sorted((score.RESULTS / "traces").glob("*.jsonl"))
    assert len(paths) == 100
    for path in paths:
        diff = read_trace(path)[-1]["data"]["diff"]
        added = [line for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
        assert not [line for line in added if tools.search(line)], path.name


def test_half_an_emoji_does_not_stop_a_run(tmp_path):
    trace = Trace(tmp_path / "t.jsonl", "x")
    trace.write("ACT", "action", thought="half \ud83d")
    trace.close()
    assert read_trace(tmp_path / "t.jsonl")[0]["data"]["thought"] == "half \ud83d"
