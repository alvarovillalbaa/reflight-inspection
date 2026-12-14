"""Sharp ordered-change margins from incompatible valley pivots."""

from fractions import Fraction as Q


def indices(mask, count=8):
    return [i for i in range(count) if mask & (1 << i)]


def conflict(intervals, times, score):
    rises, falls = [], []
    for k, (lower, _) in enumerate(intervals):
        rises.append(max((score(lower - intervals[i][1], times[k] - times[i]) for i in range(k)), default=None))
        falls.append(max((score(lower - intervals[i][1], times[i] - times[k])
                          for i in range(k+1, len(intervals))), default=None))
    return max((min(raise_at, drop_from)
                for end, raise_at in enumerate(rises) if raise_at is not None
                for start, drop_from in enumerate(falls) if drop_from is not None and end <= start + 1),
               default=None)


def ordered_margin(intervals, times, allowance, bow):
    value = conflict(intervals, times, lambda gap, dt: (gap - 2 * allowance * bow) / dt)
    return max(Q(0), value) if value is not None else Q(0)


def permissible_bow(intervals, times, allowance, target):
    gap = conflict(intervals, times, lambda difference, dt: difference - target * dt)
    return gap / (2 * allowance) if gap is not None and gap >= 0 else None
