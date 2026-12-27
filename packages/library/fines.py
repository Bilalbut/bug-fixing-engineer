"""Fines for books that come back late. Amounts are cents."""

from library.dates import open_days_between
from library.members import daily_fine

GRACE_DAYS = 2
HIGHEST_FINE = 1000


def fine_for(member, due, returned, holidays=()):
    """Closed days are free, and so are the first two late days."""
    late = open_days_between(due, returned, holidays)
    charged = max(0, late - GRACE_DAYS)
    return min(HIGHEST_FINE, charged * daily_fine(member))


def format_fine(cents):
    if cents == 0:
        return "no fine"
    return f"{cents / 100:.2f} due"
