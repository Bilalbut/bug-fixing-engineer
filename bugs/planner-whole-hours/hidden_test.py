from datetime import date

import pytest

from planner.events import make_event
from planner.times import parse_time


def test_both_times_as_hours():
    assert make_event("Class", date(2026, 4, 7), "14", "16").length == 120


def test_spaces_and_midnight():
    assert parse_time(" 8 ") == 480
    assert parse_time("0") == 0
    assert parse_time("24") == 1440


def test_minutes_still_work():
    assert parse_time("7:45") == 465


def test_bad_times_are_refused():
    with pytest.raises(ValueError):
        parse_time("25")
    with pytest.raises(ValueError):
        parse_time("noon")
