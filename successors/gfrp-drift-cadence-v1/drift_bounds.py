"""Exact projected inequalities on the signed bow contributions."""

from fractions import Fraction as Q
from itertools import combinations, pairwise, permutations


def path_pairs(count, pivot):
    yield from combinations(range(pivot, -1, -1), 2)
    yield from combinations(range(pivot, count), 2)


def steps(intervals, positions, pivot, allowance, bow, *, drift=None, rate=None):
    size = len(intervals)
    for i, j in permutations(range(size), 2):
        yield i, j, -2 * allowance * bow, Q(0)
    for i, j in path_pairs(size, pivot):
        duration = abs(positions[i] - positions[j])
        required = intervals[i][0] - intervals[j][1]
        if rate is None:
            yield i, j, required, duration
        else:
            yield i, j, required - rate * duration, Q(0)
    if drift is not None or rate is not None:
        for i, (a, b) in enumerate(pairwise(positions)):
            scale = allowance * (b - a)
            fixed, slope = (Q(0), scale) if rate is not None else (-scale * drift, Q(0))
            yield i, i + 1, fixed, slope
            yield i + 1, i, fixed, slope


def positive_cycle(edges, size, x):
    values = [Q(0)] * size
    chosen = [None] * size
    weighted = [(edge, edge[2] - x * edge[3]) for edge in edges]
    for _ in range(size):
        changed = None
        for edge, weight in weighted:
            source, target, _, _ = edge
            if values[target] < values[source] + weight:
                values[target] = values[source] + weight
                chosen[target] = edge
                changed = target
        if changed is None:
            return []
    cursor = changed
    for _ in range(size):
        cursor = chosen[cursor][0]
    root = cursor
    circuit = [chosen[cursor]]
    while circuit[-1][0] != root:
        circuit.append(chosen[circuit[-1][0]])
    if sum(a - x * b for _, _, a, b in circuit) <= 0:
        raise ValueError("Expected a strictly positive circuit")
    return circuit


def attain(intervals, positions, allowance, bow, pivot, drift, rate):
    edges = list(steps(intervals, positions, pivot, allowance, bow, drift=drift))
    return not positive_cycle(edges, len(intervals), rate)


def zero_pivots(intervals, positions, common):
    for pivot in range(len(intervals)):
        if all(intervals[i][0] - intervals[j][1] <= common * abs(positions[i] - positions[j])
               for i, j in path_pairs(len(intervals), pivot)):
            yield pivot


def certify_curve(intervals, positions, allowance, bow, common, independent):
    if common == independent:
        return {"status": "constant"}
    crossover = (common - independent) / allowance
    for pivot in zero_pivots(intervals, positions, common):
        if attain(intervals, positions, allowance, bow, pivot, crossover, independent):
            return {"status": "linear_then_floor", "pivot": pivot}
    return {"status": "unresolved"}


def minimum_over_pivots(intervals, positions, allowance, bow, lower, *, drift=None, rate=None):
    best = None
    size = len(intervals)
    for pivot in range(size):
        constraints = list(steps(intervals, positions, pivot, allowance, bow, drift=drift, rate=rate))
        x = lower
        while best is None or x < best:
            circuit = positive_cycle(constraints, size, x)
            if not circuit:
                best = x
                break
            slope = sum(edge[3] for edge in circuit)
            if not slope:
                break
            # An infeasible cycle advances to a strict new root. Finitely
            # many simple cycles exist for a fixed pivot.
            x = sum(edge[2] for edge in circuit) / slope
        if best == lower:
            break
    return best


def measure(intervals, positions, allowance, bow, common, independent, drift_values, targets):
    curve = certify_curve(intervals, positions, allowance, bow, common, independent)
    has_formula = curve["status"] != "unresolved"
    fixed = {"0": common, "independent": independent}
    for d in drift_values:
        if d in fixed:
            continue
        drift = Q(d)
        lower = max(independent, common - allowance * drift)
        fixed[d] = lower if has_formula else minimum_over_pivots(
            intervals, positions, allowance, bow, lower, drift=drift)
    inverse = {}
    for value in targets:
        target = Q(value)
        if independent > target:
            inverse[value] = None
        elif common <= target:
            inverse[value] = Q(0)
        else:
            lower = (common - target) / allowance
            inverse[value] = lower if has_formula else minimum_over_pivots(
                intervals, positions, allowance, bow, lower, rate=target)
            if inverse[value] is None:
                raise ValueError("Independent feasible arm must saturate at finite drift")
    return {"curve": curve, "fixed": fixed, "first_drift_at_or_below": inverse}
