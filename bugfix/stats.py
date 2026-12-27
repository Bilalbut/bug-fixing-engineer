"""Two small pieces of statistics for a small sample."""

from math import comb, sqrt


def wilson(wins, total, z=1.96):
    """The range that probably holds the true rate (95 percent)."""
    if total == 0:
        return 0.0, 1.0
    rate = wins / total
    middle = rate + z * z / (2 * total)
    spread = z * sqrt(rate * (1 - rate) / total + z * z / (4 * total * total))
    bottom = 1 + z * z / total
    return max(0.0, (middle - spread) / bottom), min(1.0, (middle + spread) / bottom)


def mcnemar(only_first, only_second):
    """Exact two-sided test on pairs.

    Bugs where both setups agree say nothing about which one is better. For the
    others we ask: how likely is a split like this if it was a fair coin?
    """
    n = only_first + only_second
    if n == 0:
        return 1.0
    smaller = min(only_first, only_second)
    tail = sum(comb(n, k) for k in range(smaller + 1)) / 2**n
    return min(1.0, 2 * tail)
