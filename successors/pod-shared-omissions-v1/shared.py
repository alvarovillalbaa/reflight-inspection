"""Event sweep for one affected and one omitted channel mask per panel."""

from bisect import bisect_right
from itertools import combinations


METRICS = ("lost_correct", "unresolved", "wrong_definite")


def masks(n, size, maximum_omissions):
    affected = list(combinations(range(n), size))
    omitted = [group for count in range(maximum_omissions + 1) for group in combinations(range(n), count)]
    return affected, omitted


def event(value, threshold, sign):
    if sign > 0 and value <= threshold:
        return threshold - value + 1
    if sign < 0 and value > threshold:
        return value - threshold
    return None


def when(events, rank):
    if rank <= 0:
        return 0
    return events[rank - 1] if rank <= len(events) else None


def compact(axis, maxima):
    result = []
    for t, count in zip(axis, maxima, strict=True):
        if not result or result[-1][1] != count:
            result.append([t, count])
    return result


def count_at(steps, tick):
    return steps[bisect_right(steps, tick, key=lambda x: x[0]) - 1][1]


def sweep(rows, quorum, maximum_omissions, sign, width, checkpoints):
    n = len(rows[0][0])
    affected, all_omissions = masks(n, width, maximum_omissions)
    transitions = [tuple(event(signal, threshold, sign) for signal in signals) for signals, threshold in rows]
    axis = sorted({0, *checkpoints, *(t for events in transitions for t in events if t is not None)})
    position = {t: i for i, t in enumerate(axis)}
    peak = [[-1] * len(axis) for _ in METRICS]
    witnesses = {position[t]: [None] * len(METRICS) for t in checkpoints}
    for omitted in all_omissions:
        kept = set(range(n)).difference(omitted)
        m = len(omitted)
        base = [sum(signals[i] > threshold for i in kept) for signals, threshold in rows]
        ranks = [(quorum - m - v, quorum - v) if sign > 0 else (v - quorum + 1, v + m - quorum + 1) for v in base]
        for changed in affected:
            visible = [i for i in changed if i in kept]
            losses, errors = [0] * len(axis), [0] * len(axis)
            for flips, (loss_rank, error_rank) in zip(transitions, ranks, strict=True):
                times = sorted(flips[i] for i in visible if flips[i] is not None)
                loss, wrong = when(times, loss_rank), when(times, error_rank)
                if loss is not None:
                    losses[position[loss]] += 1
                if wrong is not None:
                    errors[position[wrong]] += 1
            loss = wrong = 0
            for i, (dl, dw) in enumerate(zip(losses, errors, strict=True)):
                loss += dl
                wrong += dw
                for metric, count in enumerate((loss, loss - wrong, wrong)):
                    if count > peak[metric][i]:
                        peak[metric][i] = count
                        if i in witnesses:
                            witnesses[i][metric] = (changed, omitted)
    return {label: {"steps": compact(axis, peak[index]),
                    "checkpoints": {str(t): {"count": peak[index][position[t]],
                                             "shifted": witnesses[position[t]][index][0],
                                             "omitted": witnesses[position[t]][index][1]}
                                    for t in checkpoints}}
            for index, label in enumerate(METRICS)}
