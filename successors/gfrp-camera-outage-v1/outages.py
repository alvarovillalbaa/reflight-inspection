"""Exact failure boundaries for closed acquisition outages."""

from fractions import Fraction as Q
from itertools import groupby, pairwise


def ordinals(mask):
    return tuple(i for i in range(mask.bit_length()) if (1 << i) & mask)


def shortest(cycles, plan, lost, budget):
    """Return the minimum-span closed intervals realizing exactly the lost mask."""
    runs = [tuple(run) for missing, run in
            groupby(ordinals(plan), key=lambda i: bool(lost & (1 << i))) if missing]
    if len(runs) > budget:
        return None
    savings = sorted((-(cycles[j] - cycles[i]), j) for run in runs for i, j in pairwise(run))
    cuts = {j for _, j in savings[:budget - len(runs)]}
    windows = []
    for run in runs:
        starts = [0, *(k for k, i in enumerate(run) if i in cuts), len(run)]
        windows.extend((cycles[run[a]], cycles[run[b - 1]]) for a, b in pairwise(starts))
    return sum(b - a for a, b in windows), tuple(windows)


def plan_curve(cycles, onsets, plan, budget):
    events = []
    for name, timestamps in cycles.items():
        for lost in range(plan + 1):
            if lost & plan != lost:
                continue
            drift = onsets[name][plan ^ lost]
            if drift is None:
                continue
            outcome = shortest(timestamps, plan, lost, budget)
            if outcome is not None:
                width, windows = outcome
                events.append((drift, width, name, lost, windows))
    curve = []
    best = None
    for drift, batch in groupby(sorted(events), key=lambda e: e[0]):
        candidate = min(event[1:] for event in batch)
        if best is None or candidate < best:
            best = candidate
            curve.append((drift, *best))
    if not curve or curve[0][0] != 0:
        raise ValueError("loss of the entire plan must fail at zero drift")
    return curve


def at(curve, drift):
    return next(row for row in reversed(curve) if Q(row[0]) <= drift)


def best_plans(curves, issue, count):
    roster = [mask for mask in range(1 << issue) if mask.bit_count() == count]
    onsets = sorted({row[0] for mask in roster for row in curves[mask]})
    out = []
    for drift in onsets:
        negative_width, _, _, plan = min(
            (-at(curves[mask], drift)[1], mask.bit_length(), ordinals(mask), mask) for mask in roster)
        width = -negative_width
        if not out or out[-1][1:] != (width, plan):
            out.append((drift, width, plan))
    return out
