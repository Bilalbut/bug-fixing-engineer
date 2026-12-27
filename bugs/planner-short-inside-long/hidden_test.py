from datetime import date

from planner.agenda import day_agenda
from planner.diary import Diary
from planner.events import make_event
from planner.freetime import busy_minutes, free_ranges

DAY = date(2026, 9, 2)


def fill(*times):
    diary = Diary()
    for number, (start, end) in enumerate(times):
        diary.add(make_event(f"E{number}", DAY, start, end, room=f"r{number}"))
    return diary


def test_two_short_events_inside_a_long_one():
    diary = fill(("13:00", "16:30"), ("13:30", "14:00"), ("15:00", "15:15"))
    assert free_ranges(diary, DAY) == [(540, 780), (990, 1020)]
    assert busy_minutes(diary, DAY) == 210


def test_normal_overlap_still_grows():
    diary = fill(("10:00", "11:00"), ("10:30", "12:00"))
    assert busy_minutes(diary, DAY) == 120


def test_agenda_total():
    diary = fill(("9:00", "11:00"), ("9:15", "9:30"))
    assert day_agenda(diary, DAY).endswith("busy for 2h")
