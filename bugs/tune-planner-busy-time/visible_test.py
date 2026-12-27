from datetime import date

from planner.agenda import day_agenda
from planner.diary import Diary
from planner.events import make_event

DAY = date(2026, 4, 6)


def agenda(start, end):
    diary = Diary()
    diary.add(make_event("Review", DAY, start, end))
    return day_agenda(diary, DAY)


def test_hour_and_a_half():
    assert agenda("9:00", "10:30").endswith("busy for 1h 30m")


def test_whole_hours():
    assert agenda("9:00", "11:00").endswith("busy for 2h")
