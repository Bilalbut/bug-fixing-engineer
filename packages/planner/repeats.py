"""Events that come back every day, week or month."""

import calendar
from datetime import date, timedelta


def every_days(event, step, count):
    """Return `count` copies, `step` days apart, starting with the event."""
    return [event.on(event.day + timedelta(days=step * i)) for i in range(count)]


def weekly(event, count):
    return every_days(event, 7, count)


def on_workdays(event, count):
    """Return `count` copies on Monday to Friday."""
    copies = []
    day = event.day
    while len(copies) < count:
        if day.weekday() < 5:
            copies.append(event.on(day))
        day += timedelta(days=1)
    return copies


def add_months(day, months):
    """Move a date by months. Short months use their last day."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = index // 12, index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def monthly(event, count):
    return [event.on(add_months(event.day, i)) for i in range(count)]
