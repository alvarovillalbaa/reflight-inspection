"""Exact reviewer workload for two shared channels with bounded signed offsets."""

from collections import defaultdict
from itertools import combinations
from typing import NamedTuple


METRICS = ("unresolved", "min_unresolved_per_class", "wrong_definite", "clean_unresolved", "flawed_unresolved")
MODELS = ("independent", "equal")


class Interval(NamedTuple):
    low: int
    high: int
    votes: int


def closest(low, high):
    return max(low, min(0, high))


def states(column, limit):
    events = defaultdict(int)
    votes = 0
    for site, margin in enumerate(column):
        point = 1 - margin
        if point <= -limit:
            votes |= 1 << site
        elif point <= limit:
            events[point] |= 1 << site
    low = -limit
    for high, changes in sorted(events.items()):
        yield Interval(low, high - 1, votes)
        low, votes = high, votes | changes
    yield Interval(low, limit, votes)


def masks(base, q):
    return tuple(sum(1 << i for i, v in enumerate(base) if v >= q - count) for count in range(3))


def apply(mask, any_extra, both_extra):
    zero, one, two = mask
    return zero | (one & any_extra) | (two & both_extra)


def empty_buckets(limit):
    return {mode: [[None] * (limit + 1) for _ in METRICS] for mode in MODELS}


def mark(buckets, radius, scores, witness):
    for row, count in zip(buckets, scores, strict=True):
        hit = row[radius]
        if hit is None or hit[0] < count:
            row[radius] = (count, witness)


def report(buckets, checkpoints):
    output = {}
    for metric, records in zip(METRICS, buckets, strict=True):
        steps, witnesses = [], {}
        best = (-1, None)
        for tick, record in enumerate(records):
            if record is not None and best[0] < record[0]:
                best = record
                steps.append([tick, best[0]])
            if tick in checkpoints:
                count, (offsets, pair, missing, counts) = best
                witnesses[str(tick)] = {"count": count, "channels": pair, "offsets_ticks": offsets,
                                        "omitted": missing, "unresolved_by_class": counts}
        output[metric] = {"steps": steps, "checkpoints": witnesses}
    return output


def evaluate(margins, flawed, q, omissions, limit, checkpoints):
    columns = tuple(zip(*margins, strict=True))
    intervals = [tuple(states(col, limit)) for col in columns]
    nominal = [sum(1 << s for s, margin in enumerate(col) if margin > 0) for col in columns]
    flaw = sum(1 << i for i, yes in enumerate(flawed) if yes)
    clean = ((1 << len(margins)) - 1) ^ flaw
    channels = range(len(columns))
    flat = (Interval(-limit, limit, 0),)
    tables = empty_buckets(limit)
    for n in range(omissions + 1):
        for drop in combinations(channels, n):
            for i, j in combinations(channels, 2):
                excluded = {*drop, i, j}
                active = [b for k, b in enumerate(nominal) if k not in excluded]
                base = [sum((b >> s) & 1 for b in active) for s in range(len(margins))]
                refer, possible = masks(base, q), masks(base, q - n)
                for a in flat if i in drop else intervals[i]:
                    x = closest(a.low, a.high)
                    for b in flat if j in drop else intervals[j]:
                        y = closest(b.low, b.high)
                        resolved = apply(refer, a.votes | b.votes, a.votes & b.votes)
                        may = apply(possible, a.votes | b.votes, a.votes & b.votes)
                        unresolved = may ^ resolved
                        c, f = (unresolved & clean).bit_count(), (unresolved & flaw).bit_count()
                        wrong = ((resolved & clean) | (flaw & ~may)).bit_count()
                        scores = c + f, min(c, f), wrong, c, f
                        mark(tables["independent"], max(abs(x), abs(y)), scores, ((x, y), (i, j), drop, (c, f)))
                        lo, hi = max(a.low, b.low), min(a.high, b.high)
                        if lo <= hi:
                            z = closest(lo, hi)
                            mark(tables["equal"], abs(z), scores, ((z, z), (i, j), drop, (c, f)))
    return {mode: report(buckets, set(checkpoints)) for mode, buckets in tables.items()}
