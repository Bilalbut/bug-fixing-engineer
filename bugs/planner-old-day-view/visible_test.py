from datetime import date

from planner.diary import Diary
from planner.events import make_event

MONDAY = date(2026, 4, 6)
TUESDAY = date(2026, 4, 7)


def test_deleted_meeting_is_gone():
    diary = Diary()
    event = diary.add(make_event("Review", MONDAY, "9:00", "10:00"))
    assert diary.on_day(MONDAY) == [event]
    diary.remove(event)
    assert diary.on_day(MONDAY) == []


def test_moved_meeting_leaves_its_old_day():
    diary = Diary()
    event = diary.add(make_event("Review", MONDAY, "9:00", "10:00"))
    assert diary.on_day(MONDAY) == [event]
    diary.move(event, TUESDAY)
    assert diary.on_day(MONDAY) == []


def test_moved_meeting_is_on_its_new_day():
    diary = Diary()
    event = diary.add(make_event("Review", MONDAY, "9:00", "10:00"))
    moved = diary.move(event, TUESDAY)
    assert diary.on_day(TUESDAY) == [moved]
