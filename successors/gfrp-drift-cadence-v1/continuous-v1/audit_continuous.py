"""Check each affine certificate against the unprojected rate model."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise

from run_continuous import admit, bind, encode, need, recorded
from audit_cadence import feasible


def parse(wire, end):
    rows = [(Q(lo), Q(hi), Q(a), Q(b), tuple(label) if isinstance(label, list) else label)
            for lo, hi, a, b, label in wire]
    need(rows and rows[0][0] == 0 and rows[-1][1] == end, "complete continuous domain")
    need(all(lo < hi and b <= 0 and a + b * hi >= 0 for lo, hi, a, b, _ in rows),
         "nonnegative and nonincreasing pieces")
    need(all(hi == lo and a + b * hi == c + d * lo
             for (_, hi, a, b, _), (lo, _, c, d, _) in pairwise(rows)), "continuous piece boundaries")
    return rows


def evaluate(rows, d):
    lo, hi, a, b, _ = next((part for part in rows if d <= part[1]), rows[-1])
    return a + b * min(d, hi)


def audit_points(rows, fixed, inverse):
    for key, expected in fixed.items():
        point = rows[-1][1] if key == "independent" else Q(key)
        need(evaluate(rows, point) == Q(expected), "independent fixed drift readback")
    for rate, drift in inverse.items():
        r = Q(rate)
        if drift is None:
            need(evaluate(rows, rows[-1][1]) > r, "independent drift tail exclusion")
            continue
        d = Q(drift)
        need(0 <= d <= rows[-1][1] and evaluate(rows, d) <= r, "attainable inverse rate")
        if d:
            previous = next(x for x in rows if x[0] < d <= x[1])
            need(previous[3] < 0 and evaluate(rows, d) == r, "inverse rate sharp on the left")
    return len(fixed) + len(inverse)


def audit_bound(curve, inputs, largest):
    comparisons = 0
    for candidate in inputs.values():
        cuts = {part[0] for part in curve + candidate} | {curve[-1][1]}
        for x in cuts:
            a, b = evaluate(curve, x), evaluate(candidate, x)
            need(a >= b if largest else a <= b, "claimed envelope dominates a candidate")
            comparisons += 1
    for left, right, a, slope, name in curve:
        witness = inputs[name]
        cuts = {left, right} | {p[0] for p in witness if left < p[0] < right}
        for x in cuts:
            need(a + slope * x == evaluate(witness, x), "claimed attainer on the whole piece")
            comparisons += 1
    return comparisons


def audit_pivots(registered, intervals, spans, allowance, box, end):
    arms = registered["pivots"]
    need(len(arms) == len(intervals), "all valley pivots")
    curves = {pivot: parse(parts, end) for pivot, parts in enumerate(arms)}
    probes = 0
    for pivot, parts in curves.items():
        need(all(a[3] <= b[3] for a, b in pairwise(parts)), "convex pivot rate")
        checks = {(x, a + b * x) for lo, hi, a, b, _ in parts for x in (lo, (lo + hi) / 2, hi)}
        for x, rate in checks:
            need(feasible(intervals, spans, pivot, allowance, box, x, rate),
                 "unprojected pivot rate attained")
            if rate:
                need(not feasible(intervals, spans, pivot, allowance, box, x, rate, "rate"),
                     "strictly smaller pivot rate excluded")
            probes += 1
    rate = parse(registered["rate"], end)
    comparisons = audit_bound(rate, curves, largest=False)
    return rate, probes, comparisons


def inherited(row, allowance, end):
    common = Q(row["fixed"]["0"])
    floor = Q(row["fixed"]["independent"])
    switch = (common - floor) / allowance
    need(0 <= switch <= end, "inherited exact crossover and tail")
    out = [(Q(0), switch, common, -allowance, None)] if switch else []
    if switch < end:
        out.append((switch, end, floor, Q(0), None))
    return out


def check(plan, spec, allowance, profiles, prior, result, pin):
    end = Q(result["saturation_drift_mm_per_cycle_scale"])
    box = allowance * Q(spec["absolute_bow_mm"])
    gaps = [Q(b - a, spec["cycle_scale"]) for cycles, _ in profiles.values() for a, b in pairwise(cycles)]
    need(end == 2 * Q(spec["absolute_bow_mm"]) / min(gaps)
         and result["study"] == plan["study"] and result["freeze_sha256"] == pin
         and result["cycle_scale"] == spec["cycle_scale"], "pinned study and exact saturation drift")
    added = result["continuous_masks"]
    need(set(added) == set(profiles), "all inherited specimens")
    subsets = {}
    new_masks = 0
    pivot_probes = 0
    comparisons = 0
    parent_controls = 0
    for name, (cycles, inputs) in profiles.items():
        roster = prior["raw_by_mask"][name]
        missing = {str(i) for i, r in enumerate(roster) if r["curve"]["status"] == "unresolved"}
        need(set(added[name]) == missing, "every previously open mask and no replacement of inherited curves")
        subsets[name] = []
        for mask, row in enumerate(roster):
            if str(mask) not in missing:
                curve = inherited(row, allowance, end)
            else:
                take = [i for i in range(8) if mask & (1 << i)]
                spans = [Q(cycles[j] - cycles[i], spec["cycle_scale"]) for i, j in pairwise(take)]
                curve, probes, checks = audit_pivots(added[name][str(mask)], [inputs[i] for i in take],
                                                     spans, allowance, box, end)
                pivot_probes += probes
                comparisons += checks
                new_masks += 1
            parent_controls += audit_points(curve, row["fixed"], row["first_drift_at_or_below"])
            subsets[name].append(curve)
    plans = result["worst_case_by_planned_mask"]
    optimum = result["optimal_by_issue_and_count"]
    need(set(plans) == set(optimum) == set(map(str, spec["omission_budgets"])), "all omission budgets")
    plan_curves = 0
    schedule_cells = 0
    for budget in spec["omission_budgets"]:
        label = str(budget)
        rows = [parse(wire, end) for wire in plans[label]]
        need(len(rows) == 256, "all planned masks")
        for mask, curve in enumerate(rows):
            archive = [i for i in range(8) if mask & (1 << i)]
            remaining = {mask ^ sum(1 << i for i in missing)
                         for k in range(budget + 1) for missing in combinations(archive, k)}
            contenders = {(name, r): subsets[name][r] for name in spec["matched_repeats"] for r in remaining}
            comparisons += audit_bound(curve, contenders, largest=False)
            plan_curves += 1
        need(set(optimum[label]) == set(map(str, range(1, 9))), "all issue ordinals")
        for issue in range(1, 9):
            cards = optimum[label][str(issue)]
            need(len(cards) == issue + 1, "all issue-specific planned counts")
            for n, wire in enumerate(cards):
                curve = parse(wire, end)
                scheduled = {i: rows[i] for i in range(1 << issue) if i.bit_count() == n}
                comparisons += audit_bound(curve, scheduled, largest=True)
                fixed = {d: arm[label][str(issue)][n]["minimum"]
                         for d, arm in prior["fixed_common_by_issue"].items()}
                inverse = {r: arm[label][str(issue)][n]["minimum"]
                           for r, arm in prior["inverse_common_by_issue"].items()}
                parent_controls += audit_points(curve, fixed, inverse)
                schedule_cells += 1
    return {"status": "PASS", "new_mask_curves": new_masks, "all_mask_curves": sum(map(len, subsets.values())),
            "unprojected_pivot_rate_checks": pivot_probes, "envelope_endpoint_comparisons": comparisons,
            "worst_case_planned_curves": plan_curves, "optimal_schedule_curves": schedule_cells,
            "fixed_and_inverse_parent_controls": parent_controls}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, spec, allowance, profiles, prior, freeze = bind()
    marker = admit(plan, freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    audit = check(plan, spec, allowance, profiles, prior, result, args.freeze_sha256)
    print(encode(audit | {"study_sha256": args.study_sha256}).decode(), end="")
