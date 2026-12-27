"""The story behind the scores must come from the diaries."""

import json

import pytest

from bugfix import story
from bugfix.score import RESULTS
from bugfix.trace import ROOT


def event(kind, **data):
    return {"type": kind, "data": data}


TEST = event("test")
GOOD, BAD = event("edit", ok=True), event("edit", ok=False)
READ = event("action", action="read_file")


@pytest.mark.parametrize("events, expected", [
    ([TEST, GOOD, TEST], "first_answer"),
    ([TEST, READ, GOOD, TEST], "read_first"),
    ([TEST, BAD, GOOD, TEST], "second_edit_fitted"),
    ([TEST, READ, GOOD, TEST, BAD, GOOD, TEST], "after_a_failed_test"),
])
def test_how_it_was_fixed(events, expected):
    assert story.how_it_was_fixed(events) == expected


@pytest.mark.parametrize("chosen, fixed, won", [(1, True, True), (0, True, False), (1, False, False)])
def test_extra_try_won(chosen, fixed, won):
    events = [event("candidates", chosen=chosen, passed=[2, 2])]
    assert story.extra_try_won(events, {"grade": {"passed": fixed}}) is won


def test_the_saved_story_equals_the_diaries():
    assert json.loads((RESULTS / "story.json").read_text(encoding="utf-8")) == story.make()


def test_every_loop_win_and_every_failed_run_is_counted_once():
    data = story.make()
    wins, failed = data["loop_wins"], data["failed_loops"]
    assert wins["total"] == sum(group["count"] for group in wins.values() if isinstance(group, dict))
    assert failed["total"] == failed["stuck"] + failed["budget"] + failed["wrong_but_visible_tests_pass"]


def test_the_readme_tells_the_same_story():
    text = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    data = story.make()
    wins, parts, failed = data["loop_wins"], data["parts"], data["failed_loops"]
    for sentence in (
        f"The first answer was already right | {wins['first_answer']['count']} |",
        f"then the first edit was right | {wins['read_first']['count']} |",
        f"the second did | {wins['second_edit_fitted']['count']} |",
        f"then fixed it | {wins['after_a_failed_test']['count']} |",
        f"in {parts['A4']['best_of_three_runs']} of 20 runs",
        f"{parts['A3']['undos']} times in A3, {parts['A4']['undos']} times in A4",
        f"{parts['A3']['notes']} in A3, {parts['A4']['notes']} in A4",
        f"did not show for {data['first_search']['cause_shown_by_search']['count']} of 20 bugs",
        f"{failed['stuck']} of the {failed['total']} failed runs",
        f"{failed['refused_repeated_reads']} of {failed['refused_answers']}",
        f"In {data['traps']['shown']} of the {data['traps']['runs']} trap runs",
    ):
        assert sentence in text, sentence
