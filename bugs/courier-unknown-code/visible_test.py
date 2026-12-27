from courier.tracking import NEXT_STEPS, Tracker


def test_status_of_unknown_code():
    assert Tracker().status("P9") is None


def test_steps_have_an_order():
    assert NEXT_STEPS["created"] == ("collected", "cancelled")
