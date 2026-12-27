from datetime import date

from planner.diary import Diary
from planner.events import make_event
from planner.freetime import first_gap, free_ranges

DAY = date(2026, 4, 6)


def test_short_call_during_a_workshop():
    diary = Diary()
    diary.add(make_event("Workshop", DAY, "9:00", "12:00", "main", ["ana"]))
    diary.add(make_event("Call", DAY, "10:30", "11:00", "phone", ["ana"]))
    assert first_gap(diary, DAY, 30, person="ana") == 12 * 60


def test_two_separate_meetings():
    diary = Diary()
    diary.add(make_event("A", DAY, "9:00", "10:00"))
    diary.add(make_event("B", DAY, "13:00", "17:00"))
    assert free_ranges(diary, DAY) == [(600, 780)]
