"""Verify unprojected histories and exhaustively rescore shared schedules."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise
import json
from math import lcm

from run_cadence import admit, bind, encode, need, recorded


def feasible(intervals, spans, pivot, allowance, box, drift, rate, before=None):
    size = len(intervals)
    origin = 2 * size
    arcs = []
    for i, (low, high) in enumerate(intervals):
        bias = size + i
        arcs.extend(((origin, bias, -box, Q(0)), (bias, origin, -box, Q(0)),
                     (bias, i, low, Q(0)), (i, bias, -high, Q(0))))
    for i, span in enumerate(spans):
        start, stop = (i + 1, i) if i < pivot else (i, i + 1)
        arcs.append((start, stop, -span * rate, span if before == "rate" else Q(0)))
        if drift is not None:
            span *= allowance
            weight = -span * drift
            gradient = span if before == "drift" else Q(0)
            arcs.extend(((size + i, size + i + 1, weight, gradient),
                         (size + i + 1, size + i, weight, gradient)))
    scale = lcm(*(value.denominator for _, _, a, b in arcs for value in (a, b)))
    integer_arcs = [(i, j, int(a * scale), int(b * scale)) for i, j, a, b in arcs]
    paths = [(0, 0)] * (origin + 1)
    for _ in paths:
        next_paths = paths.copy()
        for i, j, scalar, infinitesimal in integer_arcs:
            a, b = paths[i]
            rank = (a + scalar, b + infinitesimal)
            if rank > next_paths[j]:
                next_paths[j] = rank
        if next_paths == paths:
            return True
        paths = next_paths
    return False


def sharp_rate(is_feasible, pivots, drift, rate):
    need(any(is_feasible(p, drift, rate) for p in pivots), "attainable ordered rate")
    if rate:
        need(not any(is_feasible(p, drift, rate, "rate") for p in pivots),
             "strictly smaller ordered rate excluded")


def audit_curve(row, intervals, spans, allowance, box, fixed_keys, targets, prior, bow):
    common = Q(prior["margins"]["0"][1])
    floor = Q(prior["margins"][bow][1])
    need(set(row["fixed"]) == set(fixed_keys) and set(row["first_drift_at_or_below"]) == set(targets),
         "all point and inverse targets")
    need(Q(row["fixed"]["0"]) == common and Q(row["fixed"]["independent"]) == floor,
         "pinned subset endpoints")
    pivots = range(len(intervals))

    def can(pivot, drift, rate, before=None):
        return feasible(intervals, spans, pivot, allowance, box, drift, rate, before)

    if len(intervals) < 3:
        need(common == floor == 0, "fewer than two intervals")
    else:
        sharp_rate(can, pivots, Q(0), common)
        sharp_rate(can, pivots, None, floor)
    if common == floor:
        expected = {"status": "constant"}
    else:
        cross = (common - floor) / allowance
        matching = [p for p in pivots if can(p, Q(0), common) and can(p, cross, floor)]
        expected = {"status": "linear_then_floor", "pivot": matching[0]} if matching else {"status": "unresolved"}
    need(row["curve"] == expected, "unprojected continuous crossover certificate")
    unresolved = expected["status"] == "unresolved"
    for d, saved in row["fixed"].items():
        if d in ("0", "independent"):
            continue
        value = Q(saved)
        if unresolved:
            sharp_rate(can, pivots, Q(d), value)
        else:
            need(value == max(floor, common - allowance * Q(d)), "all certified continuous scores")
    for r, saved in row["first_drift_at_or_below"].items():
        target = Q(r)
        if target < floor:
            need(saved is None, "independent control excludes inverse rate")
            continue
        value = Q(saved)
        if unresolved and common > target:
            need(any(can(p, value, target) for p in pivots), "attainable inverse drift threshold")
            need(not any(can(p, value, target, "drift") for p in pivots), "strictly smaller inverse drift excluded")
        else:
            need(value == max(0, (common - target) / allowance), "continuous inverse threshold")
    return expected["status"]


def score_order(value):
    return (1, Q(0)) if value is None else (0, Q(value))


def worst_role(plan, table, ordinals, budget):
    cases = []
    for dropped_count in range(min(budget, len(ordinals)) + 1):
        for dropped in combinations(ordinals, dropped_count):
            retained = sum(1 << i for i in ordinals if i not in dropped)
            for specimen in plan["matched_repeats"]:
                cases.append((score_order(table[specimen][retained]), specimen, retained))
    return min(cases), len(cases)


def audit_frontier(plan, table, observed):
    count = 0
    need(set(observed) == set(map(str, plan["omission_budgets"])), "all loss budgets")
    for budget in plan["omission_budgets"]:
        scores = {}
        for mask in range(256):
            ordinals = tuple(i for i in range(8) if mask & (1 << i))
            outcome, roles = worst_role(plan, table, ordinals, budget)
            scores[ordinals] = outcome
            count += roles
        for issue in range(1, 9):
            rows = observed[str(budget)][str(issue)]
            need(len(rows) == issue + 1, "one optimum per planned count")
            for length, card in enumerate(rows):
                candidates = [(order, figures[-1] if figures else -1, figures, specimen, retained)
                              for figures, (order, specimen, retained) in scores.items()
                              if len(figures) == length and all(k < issue for k in figures)]
                peak = max(r[0] for r in candidates)
                order, _, chosen, specimen, retained = min(r for r in candidates if r[0] == peak)
                wanted = {"planned_mask": sum(1 << i for i in chosen), "ordinals": [i + 1 for i in chosen],
                          "minimum": None if order[0] else order[1], "limiting_specimen": specimen,
                          "retained_mask": retained}
                need(card == json.loads(encode(wanted)), "exact shared schedule and limiting omission")
    return count


def check(plan, allowance, profiles, prior, producer, saved, pin):
    need(saved["study"] == plan["study"] and saved["freeze_sha256"] == pin and Q(saved["allowance_mm2_per_mm"]) == allowance
         and saved["cycle_scale"] == plan["cycle_scale"], "study identity and units")
    box = allowance * Q(plan["absolute_bow_mm"])
    fixed, targets = plan["fixed_drift_mm_per_cycle_scale"], plan["strict_targets_mm2_per_cycle_scale"]
    tables = saved["raw_by_mask"]
    need(set(tables) == set(profiles), "complete specimen roster")
    status_counts = {"constant": 0, "linear_then_floor": 0, "unresolved": 0}
    subset_checks = 0
    for specimen, (cycles, intervals) in profiles.items():
        need(saved["cycles"][specimen] == cycles and len(tables[specimen]) == 256, "complete retained masks and source chronology")
        for mask, row in enumerate(tables[specimen]):
            take = [i for i in range(8) if mask & (1 << i)]
            gaps = [Q(cycles[j] - cycles[i], plan["cycle_scale"]) for i, j in pairwise(take)]
            source = [intervals[i] for i in take]
            status = audit_curve(row, source, gaps, allowance, box, fixed, targets,
                                 prior["raw_by_mask"][specimen][mask], plan["absolute_bow_mm"])
            status_counts[status] += 1
            for i in take:
                reduced = tables[specimen][mask ^ (1 << i)]
                for kind in ("fixed", "first_drift_at_or_below"):
                    need(all(score_order(reduced[kind][key]) <= score_order(value) for key, value in row[kind].items()),
                         "one-observation deletion cannot improve the rate or inverse guarantees")
                subset_checks += 1
        parent = producer[0]["specimens"][specimen][plan["projection"]]
        need(all(Q(value) == Q(parent["at_drift"][d]["minimum"]) for d, value in tables[specimen][255]["fixed"].items()),
             "producer full-mask rates")
    case_count = 0
    for roster, key, output in ((fixed, "fixed", "fixed_common_by_issue"),
                                (targets, "first_drift_at_or_below", "inverse_common_by_issue")):
        need(set(saved[output]) == set(roster), "all schedule frontiers")
        for label in roster:
            table = {n: [row[key][label] for row in values] for n, values in tables.items()}
            case_count += audit_frontier(plan, table, saved[output][label])
    need(saved["fixed_common_by_issue"]["independent"] == prior["primary_common_by_issue"]["rate"],
         "all independent schedule controls")
    return {"status": "PASS", "curve_status_counts": status_counts, "full_mask_rate_controls": 3 * len(fixed),
            "one_image_deletions_checked": subset_checks,
            "schedule_specimen_loss_roles": case_count,
            "schedule_frontier_cells": (len(fixed) + len(targets)) * len(plan["omission_budgets"]) * sum(range(2, 10))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, allowance, profiles, prior, producer, metadata = bind()
    marker = admit(plan, metadata, args.freeze_sha256)
    observed = recorded(marker, args.study_sha256)
    audit = check(plan, allowance, profiles, prior, producer, observed, args.freeze_sha256)
    print(encode(audit | {"study_sha256": args.study_sha256}).decode(), end="")
