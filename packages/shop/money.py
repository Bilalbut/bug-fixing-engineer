"""Money helpers. All amounts are whole cents."""

from decimal import ROUND_HALF_UP, Decimal


def to_cents(amount):
    """Turn 12.5 or "12.50" into 1250."""
    cents = Decimal(str(amount)) * 100
    return int(cents.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def percent_of(cents, percent):
    """Return a percentage of an amount, rounded to a whole cent."""
    share = Decimal(cents) * Decimal(str(percent)) / 100
    return int(share.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def split_evenly(cents, parts):
    """Split an amount into parts that add up to the same amount."""
    if parts < 1:
        raise ValueError("parts must be at least 1")
    base, extra = divmod(cents, parts)
    return [base + 1] * extra + [base] * (parts - extra)


def format_cents(cents, symbol="$"):
    """Return text such as $1,204.50."""
    sign = "-" if cents < 0 else ""
    whole, rest = divmod(abs(cents), 100)
    return f"{sign}{symbol}{whole:,}.{rest:02d}"
