import pytest

from courier.tracking import Tracker


def test_new_parcel_can_be_recorded():
    tracker = Tracker()
    tracker.record("P1", "created", 10)
    tracker.record("P1", "collected", 60)
    assert tracker.status("P1") == "collected"
    assert tracker.status("P2") is None


def test_wrong_first_step_is_refused():
    with pytest.raises(ValueError):
        Tracker().record("P1", "delivered", 5)


def test_waiting_and_attempts():
    tracker = Tracker()
    for step, when in [("created", 0), ("collected", 5), ("in van", 9), ("missed", 30), ("in van", 50)]:
        tracker.record("P1", step, when)
    assert tracker.waiting() == ["P1"]
    assert tracker.attempts("P1") == 2
