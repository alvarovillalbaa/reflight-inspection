"""Verify the coherent error curves with literal votes and omission masks."""

import argparse
from collections import Counter
import csv
from decimal import Decimal
from itertools import combinations

from run_coherent import admit, bind, encoded, recorded, report, require, roles
from coherent import METRICS


def mask_table(channels, missing, quorum, flawed, audit_counts):
    full = (1 << channels) - 1
    masks = [sum(1 << i for i in selected)
             for n in range(missing + 1) for selected in combinations(range(channels), n)]
    good, bad = ("refer", "negative") if flawed else ("negative", "refer")
    states = []
    for votes in range(channels + 1):
        positives = (1 << votes) - 1
        decisions = []
        for omitted in masks:
            sure = (positives & (full ^ omitted)).bit_count()
            possible = sure + omitted.bit_count()
            decisions.append("refer" if sure >= quorum else "negative" if possible < quorum else "unresolved")
            audit_counts["literal_omission_states_checked"] += 1
        states.append((any(x != good for x in decisions), bad in decisions, all(x == bad for x in decisions)))
    return states


def direct_curves(rows, quorum, missing, sign, sizes, counts):
    n = len(rows[0][0])
    # Six bits for each site count. A stratum never has more than 40 sites.
    require(len(rows) < 64, "separate six-bit audit counts")
    states = [sum(int(value) << (6 * i) for i, value in enumerate(code))
              for code in mask_table(n, missing, quorum, sign < 0, counts)]
    # An integer offset changes a vote only at the threshold or one tick after it.
    probes = sorted({0, *(t for signals, cutoff in rows for x in signals
                          for t in (abs(x - cutoff), abs(x - cutoff) + 1))})
    masks = {p: [sum(1 << i for i in selected) for selected in combinations(range(n), p)] for p in sizes}
    curves = {p: {key: [] for key in METRICS} for p in sizes}
    previous = {p: [None] * len(METRICS) for p in sizes}
    base = [sum(x > cutoff for x in signals) for signals, cutoff in rows]
    for t in probes:
        flips = [sum(1 << i for i, x in enumerate(signals) if (x > cutoff) != (x + sign * t > cutoff))
                 for signals, cutoff in rows]
        panel = list(zip(base, flips, strict=True))
        for size, cases in masks.items():
            shared = [0] * len(METRICS)
            union = [0] * len(rows)
            for mask in cases:
                total = 0
                for i, (votes, changed) in enumerate(panel):
                    state = states[votes + sign * (mask & changed).bit_count()]
                    total += state
                    union[i] |= state
                for i in range(len(METRICS)):
                    shared[i] = max(shared[i], (total >> (6 * i)) & 63)
            sitewise = sum(union)
            counts["panel_channel_assignments_checked"] += len(cases)
            for i, key in enumerate(METRICS):
                status = (shared[i], (sitewise >> (6 * i)) & 63)
                if status != previous[size][i]:
                    curves[size][key].append([t, *status])
                    previous[size][i] = status
                    counts["exact_curve_steps_checked"] += 1
        counts["signal_shift_magnitudes_checked"] += 1
    return curves


def read_literal(origin):
    out = []
    with origin.TABLE.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        require(tuple(next(reader)) == origin.FIELDS, "published source table")
        for i, (index, code, flaw, *signals) in enumerate(reader, start=1):
            require(int(index) == i and bool(flaw) == (i <= 40) and len(signals) == 10, "literal crossed panel")
            out.append(origin.Site(i, code, Decimal(flaw) if flaw else None, tuple(map(Decimal, signals))))
    return out


def audit(plan, origin, previous, saved, pin):
    rows = read_literal(origin)
    folds = origin.folds(rows)
    scale, missing = plan["signal_ticks_per_unit"], plan["maximum_omissions"]
    require(saved["study"] == plan["study"] and saved["freeze_sha256"] == pin
            and saved["sites"] == len(rows) and saved["signal_ticks_per_unit"] == scale
            and saved["maximum_omissions"] == missing, "matching study identity")
    counts = Counter()
    require(set(saved["rules"]) == set(plan["rules"]), "same fixed rules")
    for rule, quorum, thresholds, baseline in roles(plan, rows, folds, previous):
        target = saved["rules"][rule]
        require(target["quorum"] == quorum and target["thresholds_ticks"] == thresholds, "preserved held-out thresholds")
        cases = {str(p): {} for p in plan["affected_channel_counts"]}
        for sign, label in ((1, "positive_clean"), (-1, "negative_flawed")):
            values = []
            for row in rows:
                if (row.size is not None) == (sign < 0):
                    tick_values = [v * scale for v in row.signals]
                    require(all(v == v.to_integral_value() for v in tick_values), "unaltered printed signal grid")
                    values.append((tuple(map(int, tick_values)), thresholds[str(folds[row.code])]))
            curves = direct_curves(values, quorum, missing, sign, plan["affected_channel_counts"], counts)
            for size, arm in curves.items():
                cases[str(size)][label] = report(arm, plan["report_bias_ticks"])
        require(target["by_affected_channels"] == cases, "independent exact shared calibration curves")
        first = min(c["lost_correct_guarantee"]["first_shared_nonzero_ticks"] for c in cases["10"].values())
        require(first == baseline + 1, "complete-coverage margin equals parent")
    return {"status": "PASS", "source_sites_checked": len(rows), "source_readings_checked": 10 * len(rows), **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, origin, previous, freeze = bind()
    saved = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    print(encoded(audit(plan, origin, previous, saved, args.freeze_sha256)
                  | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
