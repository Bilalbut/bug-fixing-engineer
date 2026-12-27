"""The functions that a formula can call."""

from sheet.tokens import FormulaError


def numbers(values):
    """Keep numbers only. Empty cells and text do not count."""
    return [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]


def total(values):
    return sum(numbers(values))


def average(values):
    found = numbers(values)
    if not found:
        raise FormulaError("AVERAGE needs at least one number")
    return sum(found) / len(found)


def smallest(values):
    return min(numbers(values), default=0)


def largest(values):
    return max(numbers(values), default=0)


def count(values):
    return len(numbers(values))


def round_to(values):
    """ROUND(number, digits). Digits is 0 when it is left out."""
    digits = int(values[1]) if len(values) > 1 else 0
    return round(values[0], digits)


def join(values):
    return "".join(show(v) for v in values)


def show(value):
    """Write a value the way a cell shows it."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


FUNCTIONS = {
    "SUM": total,
    "AVERAGE": average,
    "MIN": smallest,
    "MAX": largest,
    "COUNT": count,
    "ROUND": round_to,
    "JOIN": join,
}
