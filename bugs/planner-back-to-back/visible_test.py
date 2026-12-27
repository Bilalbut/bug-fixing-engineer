from datetime import date

import pytest

from planner.diary import Conflict, Diary
from planner.events import make_event

DAY = date(2026, 4, 6)


def test_meeting_right_after_another():
    diary = Diary()
    diary.add(make_event("Review", DAY, "9:00", "10:00"))
    diary.add(make_event("Planning", DAY, "10:00", "11:00"))
    assert len(diary.on_day(DAY)) == 2


def test_real_clash():
    diary = Diary()
    diary.add(make_event("Review", DAY, "9:00", "10:00"))
    with pytest.raises(Conflict):
        diary.add(make_event("Planning", DAY, "9:30", "10:30"))
