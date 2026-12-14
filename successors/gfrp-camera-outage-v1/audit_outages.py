"""Verify outage unions, rate onsets and schedule maxima independently."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations_with_replacement, pairwise
import sys

from run_outages import admission, bind, cli, encode, need, recorded


def first_loss(pieces, target):
    for left, right, intercept, slope, _ in pieces:
        a, b, c, m = map(Q, (left, right, intercept, slope))
        y, z = c + a*m, c + b*m
        if y <= target:
            return a
        if z <= target:
            return a + (b - a)*(y - target)/(y - z)
    return None


def onsets_for(cycles, prior, continuous, allowance, target):
    events = {}
    for name in cycles:
        altered = continuous["continuous_masks"][name]
        rows = {}
        for mask, original in enumerate(prior["raw_by_mask"][name]):
            if str(mask) in altered:
                onset = first_loss(altered[str(mask)]["rate"], target)
            else:
                before = Q(original["fixed"]["0"])
                after = Q(original["fixed"]["independent"])
                onset = max(Q(0), (before - target)/allowance) if after <= target else None
            archived = original["first_drift_at_or_below"][str(target)]
            need(onset == (None if archived is None else Q(archived)), "independent inverse of retained rate")
            rows[mask] = onset
        events[name] = rows
    return events


def brute_windows(times, plan, budget):
    points = [(t, 1 << i) for i, t in enumerate(times) if plan & (1 << i)]
    candidates = [(0, 0)]
    for i, (start, _) in enumerate(points):
        erased = 0
        for end, bit in points[i:]:
            erased |= bit
            candidates.append((end - start, erased))
    if budget == 1:
        return {lost: cost for cost, lost in candidates}
    widths = {}
    for (first, a), (second, b) in combinations_with_replacement(candidates, 2):
        lost, used = a | b, first + second
        widths[lost] = min(used, widths.get(lost, used))
    return widths


def lookup(curve, drift):
    cuts = [Q(row[0]) for row in curve]
    return curve[bisect_right(cuts, drift) - 1][1:]


def valid_steps(curve, event_set):
    starts = [Q(row[0]) for row in curve]
    return (starts and starts[0] == 0 and set(starts) <= event_set and
            all(a < b for a, b in pairwise(starts)))


def audit(context, marker, saved):
    plan, cycles, old, continuous, allowance = context
    target = Q(plan["strict_target_mm2_per_cycle_scale"])
    end = Q(continuous["saturation_drift_mm_per_cycle_scale"])
    size = len(next(iter(cycles.values())))
    reported = saved["by_planned_mask"]
    optimal = saved["optimal_by_issue_and_count"]
    checkpoints = saved["last_issue_comparisons"]
    need(saved["status"] == "PASS" and all(saved[k] == v for k, v in marker.items()) and
         saved["cycles"] == cycles and Q(saved["target_mm2_per_cycle_scale"]) == target and
         saved["cycle_scale"] == plan["cycle_scale"] and Q(saved["drift_saturation"]) == end,
         "registered complete archive, geometry and units")
    expected_budgets = set(map(str, plan["maximum_outage_intervals"]))
    need(reported.keys() == optimal.keys() == checkpoints.keys() == expected_budgets, "complete outage counts")
    events = onsets_for(cycles, old, continuous, allowance, target)
    count = Counter()
    for label, curves in reported.items():
        budget = int(label)
        need(len(curves) == 1 << size and optimal[label].keys() == set(map(str, range(1, size + 1))),
             "all planned masks and issue horizons")
        for mask, curve in enumerate(curves):
            failures = []
            for name, times in cycles.items():
                widths = brute_windows(times, mask, budget)
                count["minimum_loss_spans"] += len(widths)
                for lost, duration in widths.items():
                    onset = events[name][mask ^ lost]
                    if onset is not None:
                        failures.append((onset, duration, name, lost))
            cuts = {d for d, *_ in failures}
            need(valid_steps(curve, cuts), "only actual failure onsets enter each exact staircase")
            for start in sorted(cuts):
                exact = min((w, n, lost) for d, w, n, lost in failures if d <= start)
                w, name, lost, spans = lookup(curve, start)
                need((w, name, lost) == exact, "minimum duration at every onset including equality")
                times = cycles[name]
                erased = sum(1 << i for i, time in enumerate(times)
                             if mask & (1 << i) and any(a <= time <= b for a, b in spans))
                need(len(spans) <= budget and erased == lost and sum(b - a for a, b in spans) == w and
                     all(a <= b and a in times and b in times for a, b in spans) and
                     all(b < c for (_, b), (c, _) in pairwise(spans)), "closed attaining outage intervals")
                count["fixed_plan_onsets"] += 1
            zero = next((Q(d) for d, width, *_ in curve if width == 0), None)
            need(first_loss(continuous["worst_case_by_planned_mask"][label][mask], target) == zero,
                 "independent parent fixed-mask point-outage control")
            count["point_outage_controls"] += 1
        for issue in range(1, size + 1):
            rows = optimal[label][str(issue)]
            need(len(rows) == issue + 1, "complete scheduled counts at each issue")
            ascending = sorted(range(1 << issue),
                               key=lambda m: (m.bit_length(), tuple(i for i in range(issue) if m & (1 << i))))
            for n, curve in enumerate(rows):
                options = [i for i in ascending if i.bit_count() == n]
                cuts = {Q(d) for i in options for d, *_ in curves[i]}
                need(valid_steps(curve, cuts), "maximizing schedule changes only at an inherited event")
                for d in cuts:
                    chosen = max(options, key=lambda i: lookup(curves[i], d)[0])
                    need(lookup(curve, d) == [lookup(curves[chosen], d)[0], chosen],
                         "earliest maximizing plan across the complete partition")
                    count["optimal_plan_onsets"] += 1
        need(checkpoints[label].keys() == set(plan["comparison_drifts_mm_per_cycle_scale"]),
             "complete registered checkpoint comparisons")
        for drift, rows in checkpoints[label].items():
            d = end if drift == "independent" else Q(drift)
            for row, curve in zip(rows, optimal[label][str(size)], strict=True):
                width, mask = lookup(curve, d)
                _, specimen, lost, spans = lookup(curves[mask], d)
                expected = {"first_failing_duration_cycles": width, "planned_mask": mask,
                            "scheduled_ordinals": [i+1 for i in range(size) if mask & (1 << i)],
                            "limiting_repeat": specimen, "lost_mask": lost, "blackout_intervals_cycles": spans}
                need(row == expected, "same published attainer at each checkpoint")
                count["report_checkpoint_cells"] += 1
    return {"status": "PASS", "retained_rate_onsets": sum(map(len, events.values())), **count}


if __name__ == "__main__":
    args = cli()
    context, freeze = bind()
    marker = admission(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    out = audit(context, marker, saved)
    sys.stdout.buffer.write(encode(out | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}))
