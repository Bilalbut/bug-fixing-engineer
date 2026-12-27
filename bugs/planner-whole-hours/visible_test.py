from datetime import date

from planner.events import make_event


def test_start_as_a_whole_hour():
    event = make_event("Standup", date(2026, 4, 6), "9", "9:15")
    assert event.span == (540, 555)


def test_normal_times():
    event = make_event("Lunch", date(2026, 4, 6), "12:00", "13:00")
    assert event.label() == "12:00-13:00 Lunch"
