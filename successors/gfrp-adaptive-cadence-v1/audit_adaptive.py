"""Verify exact losses, attempts, clean branches and policy trees."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache

from audit_outages import lookup, onsets_for
from run_outages import need


def fixed(issue, losses, good):
    results = []
    for mask in range(1 << issue):
        survivors = mask
        while True:
            if (mask ^ survivors).bit_count() <= losses and not good[survivors]:
                break
            if not survivors:
                positions = [i for i in range(1, issue + 1) if mask & (1 << (i - 1))]
                for n, i in enumerate(positions, 1):
                    if good[mask & ((1 << i) - 1)]:
                        results.append((len(positions), n, i, positions, mask))
                        break
                break
            survivors = (survivors - 1) & mask
    return min(results, default=None)


def decisions(issue, good):
    @cache
    def wins(last, seen, left, budget):
        if good[seen]:
            return True
        return budget > 0 and any(
            wins(i, seen | (1 << (i - 1)), left, budget - 1)
            and (left == 0 or wins(i, seen, left - 1, budget - 1))
            for i in range(last + 1, issue + 1)
        )

    def adaptive(losses):
        limit = next((k for k in range(issue + 1) if wins(0, 0, losses, k)), None)
        if limit is None:
            return None
        values = []
        for clean in range(1, 1 << issue):
            bits = clean.bit_count()
            if bits > limit or not good[clean]:
                continue
            earlier = 0
            for j in range(1, clean.bit_length() + 1):
                bit = 1 << (j - 1)
                if not clean & bit:
                    continue
                if good[earlier] or (losses and not wins(j, earlier, losses - 1, limit - earlier.bit_count() - 1)):
                    break
                earlier |= bit
            if earlier == clean:
                values.append((bits, clean.bit_length()))
        return [limit, *min(values)]

    return adaptive


def inspect(node, good, issue, previous, mask, left, counts):
    if "retained_mask" in node:
        need(node == {"retained_mask": mask} and good[mask], "replayed terminal certificate")
        counts["terminal_policy_histories"] += 1
        return 0, 0, previous
    n = node["attempt_ordinal"]
    need(not good[mask] and type(n) is int and previous < n <= issue and
         node.keys() == ({"attempt_ordinal", "received", "missing"} if left else {"attempt_ordinal", "received"}),
         "causal ordinal choices and all admissible outcomes")
    success, steps, last = inspect(node["received"], good, issue, n, mask | (1 << (n - 1)), left, counts)
    failure = inspect(node["missing"], good, issue, n, mask, left - 1, counts)[0] if left else 0
    return 1 + max(success, failure), 1 + steps, last


def audit(plan, context, old, saved, marker):
    _, cycles, raw, continuous, allowance = context
    target = Q(plan["strict_target_mm2_per_100000_cycles"])
    separate = onsets_for(cycles, raw, continuous, allowance, target)
    horizon = len(next(iter(cycles.values())))
    onsets = [min((s[m] for s in separate.values() if s[m] is not None), default=None) for m in range(1 << horizon)]
    cap = Q(continuous["saturation_drift_mm_per_cycle_scale"])
    need(all(saved[k] == v for k, v in marker.items()) and saved["cycles"] == cycles and
         Q(saved["saturation_drift"]) == cap and
         [None if x is None else Q(x) for x in saved["joint_first_failing_drift"]] == onsets,
         "literal exact archive identities and joint thresholds")
    cuts = sorted({d for d in onsets if d is not None})
    steps = saved["steps"]
    need(cuts == [Q(r["from_drift"]) for r in steps] and cuts[0] == 0 and cuts[-1] <= cap,
         "complete exact decision grid and constant independent-bow tail")
    checks = plan["comparison_drifts_mm_per_100000_cycles"]
    need(saved["checkpoints"].keys() == set(checks), "complete display checkpoints")
    points = {}
    for label in checks:
        point = cap if label == "independent" else Q(label)
        need(Q(saved["checkpoints"][label]["drift"]) == point, "correct registered checkpoint coordinate")
        points.setdefault(point, []).append(label)

    ct = Counter()
    for drift in sorted(set(cuts) | set(points)):
        step = steps[bisect_right(cuts, drift) - 1]
        need(len(step["by_issue"]) == horizon, "eight complete issue horizons")
        good = [d is None or drift < d for d in onsets]
        need(not good[0] and all(not present or all(good[m | (1 << i)] for i in range(horizon))
                                  for m, present in enumerate(good)), "success under adding an observed ordinal")
        for issue, decisions_at_issue in enumerate(step["by_issue"], 1):
            choose = decisions(issue, good)
            for losses, values in zip(plan["loss_budgets"], decisions_at_issue, strict=True):
                baseline = fixed(issue, losses, good)
                f = None if baseline is None else list(baseline[:3])
                a = choose(losses)
                need(values == {"adaptive": a, "fixed": f}, "independent winning budget and best clean path")
                if losses:
                    source_curves = old["optimal_by_issue_and_count"][str(losses)][str(issue)]
                    no_point_failure = next((n for n, row in enumerate(source_curves) if lookup(row, drift)[0] > 0), None)
                    need((f[0] if f is not None else None) == no_point_failure, "same parent zero-duration blackout capability")
                    ct["parent_fixed_controls"] += 1
                ct["issue_loss_drift_decisions"] += 1
                if issue != horizon:
                    continue
                for label in points.get(drift, []):
                    checkpoint = saved["checkpoints"][label]
                    need(checkpoint["decision"] == decisions_at_issue and len(checkpoint["witnesses"]) == len(plan["loss_budgets"]),
                         "checkpoint values and role roster")
                    witness = checkpoint["witnesses"][losses]
                    need(witness["fixed_mask"] == (None if baseline is None else baseline[-1]), "same attaining fixed schedule")
                    if a is None:
                        need(witness["adaptive"] is None, "no fabricated certificate beyond allowed losses")
                    else:
                        actual = inspect(witness["adaptive"], good, issue, 0, 0, losses, ct)
                        need(list(actual) == a, "all branches replay to the stated worst and clean costs")
                        ct["adaptive_witness_trees"] += 1
    return {"status": "PASS", "distinct_joint_drift_cuts": len(cuts), "counts": dict(ct)}
