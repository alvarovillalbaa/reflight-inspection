"""Audit every shared mask by translating literal signals into packed votes."""

import argparse
from collections import Counter
from itertools import combinations

from run_shared import SIGNS, admit, bind, encoded, parent, reconcile, recorded, require
from audit_coherent import read_literal
from shared import METRICS


def packed_curves(rows, quorum, missing, sign, widths, checkpoints, counts):
    n = len(rows[0][0])
    stride = n.bit_length() + 1
    places = [1 << (stride * i) for i in range(len(rows))]
    ones, guard = sum(places), sum(places) << (stride - 1)
    columns = list(zip(*(tuple(x - threshold for x in signals) for signals, threshold in rows), strict=True))
    nominal = [sum(w for w, v in zip(places, col, strict=True) if v > 0) for col in columns]
    probes = sorted({0, *checkpoints, *(abs(v) + step for col in columns for v in col for step in (0, 1))})
    combos = {p: list(combinations(range(n), p)) for p in widths}
    scenarios = {p: [] for p in widths}
    needed = set()
    for count in range(missing + 1):
        for drop in combinations(range(n), count):
            base = sum(nominal) - sum(nominal[i] for i in drop)
            refer, possible = guard + base - quorum * ones, guard + base - (quorum - count) * ones
            for p in widths:
                effective = [tuple(i for i in mask if i not in drop) for mask in combos[p]]
                needed.update(effective)
                scenarios[p].append((refer, possible, effective))
    output = {p: {k: [] for k in METRICS} for p in widths}
    for t in probes:
        changes = [sum(w for w, v in zip(places, col, strict=True) if v + sign * t > 0) - old
                   for col, old in zip(columns, nominal, strict=True)]
        deltas = {key: sum(changes[i] for i in key) for key in needed}
        for p, cases in scenarios.items():
            loss = open_sites = wrong = 0
            for refer, possible, effective in cases:
                for key in effective:
                    delta = deltas[key]
                    above = (refer + delta) & guard
                    might = (possible + delta) & guard
                    bad, lost = (above, might) if sign > 0 else (guard ^ might, guard ^ above)
                    loss = max(loss, lost.bit_count())
                    wrong = max(wrong, bad.bit_count())
                    open_sites = max(open_sites, (lost ^ bad).bit_count())
                counts["shared_mask_pairs_checked"] += len(effective)
            for key, value in zip(METRICS, (loss, open_sites, wrong), strict=True):
                curve = output[p][key]
                if not curve or curve[-1][1] != value:
                    curve.append([t, value])
        counts["signal_magnitudes_checked"] += 1
    return output


def witness(rows, quorum, sign, tick, shifted, omitted):
    decisions = Counter()
    truth = "negative" if sign > 0 else "refer"
    for signals, threshold in rows:
        votes = sum(x + (sign * tick if i in shifted else 0) > threshold
                    for i, x in enumerate(signals) if i not in omitted)
        status = "refer" if votes >= quorum else "negative" if votes + len(omitted) < quorum else "unresolved"
        decisions[status] += 1
    return {"unresolved": decisions["unresolved"], "lost_correct": len(rows) - decisions[truth],
            "wrong_definite": decisions["refer" if truth == "negative" else "negative"]}


def audit(plan, earlier, origin, margin, previous, marker, saved):
    literal = read_literal(origin)
    folds = origin.folds(literal)
    scale, missing = earlier["signal_ticks_per_unit"], earlier["maximum_omissions"]
    widths, checks = plan["channel_counts"], plan["bias_checkpoints_ticks"]
    require(saved["study"] == plan["study"] and saved["freeze_sha256"] == marker["freeze_sha256"]
            and saved["sites"] == len(literal) and saved["signal_ticks_per_unit"] == scale
            and saved["maximum_omissions"] == missing, "same literal source and method")
    counts = Counter()
    for label, quorum, thresholds, _ in parent.roles(earlier, literal, folds, margin):
        direct = saved["rules"][label]
        require(direct["quorum"] == quorum and direct["thresholds_ticks"] == thresholds, "unchanged rule")
        for sign, key in SIGNS:
            strata = [s for s in literal if s.flawed == (sign < 0)]
            rows = [(tuple(int(x * scale) for x in s.signals), thresholds[str(folds[s.code])]) for s in strata]
            require(all(x == signal * scale for (xs, _), s in zip(rows, strata, strict=True)
                        for x, signal in zip(xs, s.signals, strict=True)), "exact printed tick grid")
            curves = packed_curves(rows, quorum, missing, sign, widths, checks, counts)
            for size, output in curves.items():
                card = direct["by_shifted_channels"][str(size)][key]
                metrics = card["metrics"]
                for metric, steps in output.items():
                    require(metrics[metric]["steps"] == steps, "all coherent dropout steps agree")
                    for t in checks:
                        point = metrics[metric]["checkpoints"][str(t)]
                        shifted, omitted = set(point["shifted"]), set(point["omitted"])
                        require(len(shifted) == size and len(omitted) <= missing and (shifted | omitted) <= set(range(10)),
                                "same changed and missing channels at every site")
                        b = next(c for a, c in reversed(steps) if a <= t)
                        require(witness(rows, quorum, sign, t, shifted, omitted)[metric] == point["count"] == b,
                                "literal checkpoint witness attains the exact maximum")
                        counts["witnesses_checked"] += 1
                parent_case = previous["rules"][label]["by_affected_channels"][str(size)][key]
                require(card["comparison"] == reconcile(metrics, parent_case, checks), "matches parent comparison")
    return {"status": "PASS", "source_sites_checked": len(literal), "source_signals_checked": 10 * len(literal), **counts}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    *inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    result = audit(*inputs, marker, saved)
    print(encoded(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
