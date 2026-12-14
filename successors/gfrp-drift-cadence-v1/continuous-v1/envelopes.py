"""Exact affine partitions and envelopes with attaining input labels."""

from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import pairwise


@dataclass(frozen=True)
class Piece:
    start: Q
    end: Q
    intercept: Q
    slope: Q
    label: object = None

    def at(self, drift):
        return self.intercept + self.slope * drift


def append(pieces, part):
    if pieces:
        last = pieces[-1]
        if (last.intercept, last.slope, last.label) == (part.intercept, part.slope, part.label):
            pieces[-1] = replace(last, end=part.end)
            return
    pieces.append(part)


def cross(intercept, slope, alternate_intercept, alternate_slope):
    if slope == alternate_slope:
        return None
    return (alternate_intercept - intercept) / (slope - alternate_slope)


def merge(left, right, largest):
    cuts = sorted({part.end for part in left + right} | {left[0].start})
    output = []
    i = j = 0
    for start, end in pairwise(cuts):
        if left[i].end <= start:
            i += 1
        if right[j].end <= start:
            j += 1
        a, b = left[i], right[j]
        crossing = cross(a.intercept, a.slope, b.intercept, b.slope)
        subdomain = (start, crossing, end) if crossing is not None and start < crossing < end else (start, end)
        for x, y in pairwise(subdomain):
            m = (x + y) / 2
            prefer_right = b.at(m) > a.at(m) if largest else b.at(m) < a.at(m)
            append(output, replace(b if prefer_right else a, start=x, end=y))
    return output


def envelope(candidates, largest=False):
    sources = iter(candidates)

    def labeled(label, parts):
        return [replace(part, label=label) for part in parts]

    chosen = labeled(*next(sources))
    for label, parts in sources:
        chosen = merge(chosen, labeled(label, parts), largest)
    return chosen


def endpoints_curve(common, independent, allowance, end):
    if common == independent:
        return [Piece(Q(0), end, common, Q(0))]
    meeting = (common - independent) / allowance
    pieces = [Piece(Q(0), meeting, common, -allowance)]
    if meeting < end:
        pieces.append(Piece(meeting, end, independent, Q(0)))
    return pieces


def first_at_most(curve, rate):
    for part in curve:
        if part.at(part.start) <= rate:
            return part.start
        if part.at(part.end) <= rate:
            return (rate - part.intercept) / part.slope
    return None


def value(curve, d):
    for part in curve:
        if d <= part.end:
            return part.at(d)
    return curve[-1].at(curve[-1].end)


def pack(curve):
    return [[p.start, p.end, p.intercept, p.slope, p.label] for p in curve]
