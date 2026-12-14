"""Exact finite-sample threshold rules and denominator checks."""

from fractions import Fraction as Q


def threshold(values, budget, lower_limit):
    if not values or not 0 <= budget < 1:
        raise ValueError("nonempty threshold data and valid budget")
    adjusted = sorted(max(x, lower_limit) for x in values)
    capacity = len(values) * budget.numerator // budget.denominator
    pick = adjusted[-capacity - 1]
    calls = sum(x > pick for x in values)
    if calls > capacity or (pick > lower_limit and sum(x >= pick for x in values) <= capacity):
        raise ValueError("minimal threshold with controlled training count")
    return {"threshold": pick, "calibration_calls": calls,
            "calibration_rows": len(values), "allowed_calls": capacity}


def folds(rows, n=4):
    assignment = {}
    for row in sorted(rows, key=lambda r: (r.flawed, r.index)):
        assignment.setdefault(row.code, (row.index - 1) % n)
    return assignment


def zero_upper95(n, scale=10**9):
    """Bracket the exact binomial zero-event bound without floating arithmetic."""
    if n < 1:
        raise ValueError("at least one event unit")
    lo, hi = 0, scale
    powered = scale**n
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if 20 * (scale - mid)**n <= powered:
            hi = mid
        else:
            lo = mid
    return Q(lo, scale), Q(hi, scale)
