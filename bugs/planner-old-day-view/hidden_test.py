from datetime import date

import pytest

from planner.agenda import day_agenda
from planner.diary import Conflict, Diary
from planner.events import make_event
from planner.freetime import busy_minutes

FIRST = date(2026, 10, 1)
SECOND = date(2026, 10, 2)


def test_one_of_two_events_is_deleted():
    diary = Diary()
    early = diary.add(make_event("Early", FIRST, "9", "10"))
    late = diary.add(make_event("Late", FIRST, "15", "17"))
    assert busy_minutes(diary, FIRST) == 180
    diary.remove(early)
    assert diary.on_day(FIRST) == [late]
    assert busy_minutes(diary, FIRST) == 120


def test_agenda_after_a_move():
    diary = Diary()
    event = diary.add(make_event("Talk", FIRST, "9", "10"))
    assert "Talk" in day_agenda(diary, FIRST)
    assert "nothing planned" in day_agenda(diary, SECOND)
    diary.move(event, SECOND)
    assert "nothing planned" in day_agenda(diary, FIRST)
    assert "Talk" in day_agenda(diary, SECOND)


def test_move_there_and_back():
    diary = Diary()
    event = diary.add(make_event("Talk", FIRST, "9", "10"))
    diary.on_day(FIRST)
    moved = diary.move(event, SECOND)
    diary.on_day(SECOND)
    again = diary.move(moved, FIRST)
    assert diary.on_day(FIRST) == [again]
    assert diary.on_day(SECOND) == []


def test_failed_move_changes_nothing():
    diary = Diary()
    event = diary.add(make_event("A", FIRST, "9", "10"))
    other = diary.add(make_event("B", SECOND, "9", "10"))
    with pytest.raises(Conflict):
        diary.move(event, SECOND)
    assert diary.on_day(FIRST) == [event]
    assert diary.on_day(SECOND) == [other]
