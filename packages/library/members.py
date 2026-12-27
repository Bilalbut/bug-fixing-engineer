"""Members and what their membership level allows."""

from dataclasses import dataclass

LEVELS = {
    "child": {"loans": 3, "days": 14, "daily_fine": 5},
    "standard": {"loans": 5, "days": 21, "daily_fine": 20},
    "senior": {"loans": 8, "days": 28, "daily_fine": 10},
}


@dataclass(frozen=True)
class Member:
    number: int
    name: str
    level: str = "standard"
    blocked: bool = False


def loan_limit(member):
    return LEVELS[member.level]["loans"]


def loan_days(member):
    return LEVELS[member.level]["days"]


def daily_fine(member):
    return LEVELS[member.level]["daily_fine"]


def can_borrow(member, open_loans):
    """A member can borrow until the limit for their level is reached."""
    if member.blocked:
        return False
    return open_loans < loan_limit(member)
