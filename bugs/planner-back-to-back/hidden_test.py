from datetime import date

import pytest

from planner.diary import Conflict, Diary
from planner.events import make_event

DAY = date(2026, 6, 10)


def test_meeting_right_before_another():
    diary = Diary()
    diary.add(make_event("B", DAY, "15:00", "16:00", room="blue"))
    diary.add(make_event("A", DAY, "14:15", "15:00", room="blue"))
    assert [e.title for e in diary.on_day(DAY)] == ["A", "B"]


def test_one_minute_too_long():
    diary = Diary()
    diary.add(make_event("B", DAY, "15:00", "16:00"))
    with pytest.raises(Conflict):
        diary.add(make_event("A", DAY, "14:15", "15:01"))


def test_same_time_and_inside():
    diary = Diary()
    diary.add(make_event("B", DAY, "13:00", "16:00"))
    with pytest.raises(Conflict):
        diary.add(make_event("A", DAY, "13:00", "16:00"))
    with pytest.raises(Conflict):
        diary.add(make_event("A", DAY, "14:00", "14:30"))


def test_move_next_to_another():
    diary = Diary()
    diary.add(make_event("B", DAY, "13:00", "14:00"))
    event = diary.add(make_event("A", date(2026, 6, 11), "14:00", "15:00"))
    assert diary.move(event, DAY).day == DAY
