from planner.times import format_length


def test_other_lengths():
    assert format_length(125) == "2h 5m"
    assert format_length(61) == "1h 1m"


def test_short_and_whole_lengths():
    assert format_length(45) == "45m"
    assert format_length(180) == "3h"
    assert format_length(0) == "0m"
