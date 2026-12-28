"""Construct exact damage curves from the ranked signal flips."""

from itertools import combinations

METRICS = ("lost_correct_guarantee", "wrong_possible", "wrong_guaranteed")


def levels(votes, quorum, missing, sign):
    if sign > 0:
        return [quorum - missing - votes, quorum - votes, quorum + missing - votes]
    return [votes - (quorum + missing - 1), votes - (quorum - 1), votes - (quorum - missing - 1)]


def flip_events(signals, threshold, sign):
    return [threshold - s + 1 if s <= threshold else None for s in signals] if sign > 0 else [
        s - threshold if s > threshold else None for s in signals]


def prepare(rows, quorum, missing, sign):
    parsed = []
    for signals, threshold in rows:
        events = flip_events(signals, threshold, sign)
        votes = sum(signal > threshold for signal in signals)
        parsed.append((events, levels(votes, quorum, missing, sign)))
    return parsed


def changes(rows, channels):
    for events, ranks in rows:
        selected = sorted(events[i] for i in channels if events[i] is not None)
        yield [0 if n <= 0 else selected[n - 1] if n <= len(selected) else None for n in ranks]


def compact(axes, shared, separated):
    events, previous = [], None
    for t, first, second in zip(axes, shared, separated, strict=True):
        current = (first, second)
        if current != previous:
            events.append([t, first, second])
        previous = current
    return events


def evaluate(rows, quorum, missing, sign, size):
    parsed = prepare(rows, quorum, missing, sign)
    axis = sorted({0, *(t for events, _ in parsed for t in events if t is not None)})
    shared = [[0] * len(axis) for _ in METRICS]
    separated = [[None] * len(parsed) for _ in METRICS]
    for channels in combinations(range(len(rows[0][0])), size):
        by_site = list(changes(parsed, channels))
        for index, events in enumerate(zip(*by_site, strict=True)):
            for i, value in enumerate(events):
                if value is not None:
                    mark = separated[index][i]
                    separated[index][i] = value if mark is None else min(mark, value)
            sorted_events = iter(sorted(t for t in events if t is not None))
            change = next(sorted_events, None)
            total = 0
            for i, t in enumerate(axis):
                while change is not None and change <= t:
                    total += 1
                    change = next(sorted_events, None)
                shared[index][i] = max(shared[index][i], total)
    curves = {}
    for label, common, site_bound in zip(METRICS, shared, separated, strict=True):
        independent = [sum(e is not None and e <= t for e in site_bound) for t in axis]
        if any(a > b for a, b in zip(common, independent, strict=True)):
            raise ValueError("a shared-channel maximum must fit the site-by-site envelope")
        curves[label] = compact(axis, common, independent)
    return curves
