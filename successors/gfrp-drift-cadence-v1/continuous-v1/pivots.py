"""Recover convex rate branches from exact projected cycle supports."""

from fractions import Fraction as Q

from drift_bounds import positive_cycle, steps
from envelopes import Piece, append, cross


def affine_edges(intervals, times, pivot, allowance, bow):
    start = steps(intervals, times, pivot, allowance, bow, drift=Q(0))
    next_unit = steps(intervals, times, pivot, allowance, bow, drift=Q(1))
    return [(i, j, a, a - b, rate) for (i, j, a, rate), (_, _, b, _) in zip(start, next_unit, strict=True)]


def support(edges, n, drift):
    terms = {}
    for i, j, intercept, drift_coeff, rate_coeff in edges:
        key = i, j, intercept - drift_coeff * drift, rate_coeff
        terms.setdefault(key, (intercept, drift_coeff))
    rate = Q(0)
    intercept, slope = Q(0), Q(0)
    while circuit := positive_cycle(list(terms), n, rate):
        beta = sum(edge[3] for edge in circuit)
        if beta <= 0:
            raise ValueError("Bow constraints are feasible with unbounded comparison rate")
        intercept = sum(terms[edge][0] for edge in circuit) / beta
        slope = -sum(terms[edge][1] for edge in circuit) / beta
        rate = intercept + slope * drift
    return rate, intercept, slope


def convex_curve(oracle, end):
    start = Q(0)
    stack = [(start, end, oracle(start), oracle(end))]
    output = []
    while stack:
        left, right, lo, hi = stack.pop()
        if lo[1] + lo[2] * right == hi[0]:
            append(output, Piece(left, right, lo[1], lo[2]))
        elif hi[1] + hi[2] * left == lo[0]:
            append(output, Piece(left, right, hi[1], hi[2]))
        else:
            intersection = cross(lo[1], lo[2], hi[1], hi[2])
            if intersection is None or not left < intersection < right:
                raise ValueError("Distinct active supports must cross inside the interval")
            choice = oracle(intersection)
            stack.append((intersection, right, choice, hi))
            stack.append((left, intersection, lo, choice))
    return output


def all_pivots(intervals, times, allowance, bow, end):
    curves = []
    for pivot in range(len(intervals)):
        edges = affine_edges(intervals, times, pivot, allowance, bow)
        curves.append(convex_curve(lambda d: support(edges, len(intervals), d), end))
    return curves
