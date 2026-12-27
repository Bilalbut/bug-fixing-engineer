"""Date helpers that know when the library is closed."""

from datetime import timedelta

SATURDAY = 5
SUNDAY = 6


def is_open(day, holidays=()):
    """The library is closed on Sundays and on holidays."""
    return day.weekday() != SUNDAY and day not in holidays


def next_open_day(day, holidays=()):
    """Return this day, or the first open day after it."""
    while not is_open(day, holidays):
        day += timedelta(days=1)
    return day


def days_after(start, end):
    """Return how many days `end` is after `start`, never below 0."""
    return max(0, (end - start).days)


def open_days_between(start, end, holidays=()):
    """Count the open days after `start`, up to and including `end`."""
    count = 0
    day = start + timedelta(days=1)
    while day <= end:
        if is_open(day, holidays):
            count += 1
        day += timedelta(days=1)
    return count
