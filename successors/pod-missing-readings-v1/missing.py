"""Exact available-panel thresholds and decidability of hidden votes."""

from fractions import Fraction as Q
from functools import reduce
from operator import and_, or_


def state(positive, missing, quorum):
    if positive >= quorum:
        return "positive"
    if positive + missing < quorum:
        return "negative"
    return "indeterminate"


def calibrate(training, allowance, floor):
    if not 0 <= allowance < len(training):
        raise ValueError("allowance below training roster size")
    return max(floor, sorted(training)[len(training) - allowance - 1])


def bit(index):
    return 1 << (index - 1)


def summarize(masks, cohorts):
    result = {}
    for key, group in cohorts.items():
        by_arm = {}
        for arm in masks[0]["site_bits"]:
            outcomes = [group & int(row["site_bits"][arm], 16) for row in masks]
            counts = [bits.bit_count() for bits in outcomes]
            by_arm[arm] = {"site_mask_roles": sum(counts), "fixed_mask_minimum": min(counts),
                           "fixed_mask_maximum": max(counts), "fixed_mask_mean": Q(sum(counts), len(outcomes)),
                           "ever_sites": reduce(or_, outcomes).bit_count(),
                           "always_sites": reduce(and_, outcomes).bit_count()}
        result[key] = by_arm
    return result
