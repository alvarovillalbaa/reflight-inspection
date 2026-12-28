"""Independently count masked votes and enumerate missing-vote completions."""

from collections import defaultdict
import csv
from decimal import Decimal
from fractions import Fraction as Q
from itertools import combinations, product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def check():
    table = HERE.with_name("pod-crossed-review-v1") / "source/signals.csv"
    with table.open(newline="", encoding="ascii") as handle:
        reading = csv.reader(handle)
        next(reading)
        sizes, codes, signals = {}, {}, {}
        for index, code, size, *values in reading:
            i = int(index)
            if size:
                sizes[i] = Decimal(size)
            codes[i] = code
            signals[i] = [Decimal(v) for v in values]
    strata = {"flawed": set(sizes), "unflawed": set(codes) - set(sizes),
              "smallest": set(sorted(sizes, key=lambda i: (sizes[i], i))[:10])}
    code_fold = {}
    for i in sorted(codes, key=lambda i: (i in sizes, i)):
        code_fold.setdefault(codes[i], str((i - 1) % 4))
    by_site = {i: code_fold[codes[i]] for i in codes}
    training = {str(k): {i for i in strata["unflawed"] if by_site[i] != str(k)} for k in range(4)}
    assert all(len(sites) == 30 for sites in training.values())
    result = json.loads((HERE / "results/study.json").read_bytes())
    plan = json.loads((HERE / "protocol.json").read_bytes())
    parent_source = HERE.with_name("pod-site-quorum-v1") / "results/study.json"
    inherited = json.loads(parent_source.read_bytes())["budgets"][plan["site_budget"]]["vote_rules"]
    allowance = int(30 * Q(plan["site_budget"]))
    floor = Decimal(plan["floor"])
    thresholds = site_roles = completions = common_certificates = 0
    for quorum, count in product(plan["vote_counts"], plan["missing_counts"]):
        old = {k: Decimal(Q(v["threshold"]).numerator) / Decimal(Q(v["threshold"]).denominator)
               for k, v in inherited[str(quorum)]["calibration"].items()}
        evaluations = defaultdict(list)
        max_thresholds = defaultdict(lambda: floor)
        block = result["outcomes"][f"{quorum}/{count}"]
        for row, pattern in zip(block["masks"], combinations(range(1, 11), count), strict=True):
            assert tuple(row["missing_inspectors"]) == pattern
            channels = [j for j in range(1, 11) if j not in pattern]
            fit = {k: Decimal(v) / 10 for k, v in row["thresholds_deci_signal"].items()}

            def positives(i, cut):
                return sum(signals[i][j - 1] > cut for j in channels)

            for fold, train in training.items():
                cutoff = fit[fold]
                assert floor <= cutoff <= old[fold]
                assert sum(positives(i, cutoff) >= quorum for i in train) <= allowance
                if cutoff > floor:
                    assert sum(positives(i, cutoff - Decimal("0.1")) >= quorum for i in train) > allowance
                max_thresholds[fold] = max(max_thresholds[fold], cutoff)
                thresholds += 1
            derived = {key: set() for key in row["site_bits"]}
            for i, fold in by_site.items():
                tally = positives(i, old[fold])
                if tally >= quorum:
                    derived["fixed_threshold"].add(i)
                if positives(i, fit[fold]) >= quorum:
                    derived["available_calibration"].add(i)
                possibilities = {tally + sum(hidden) >= quorum for hidden in product((0, 1), repeat=count)}
                label = {frozenset({True}): "original_positive", frozenset({False}): "original_negative"}.get(
                    frozenset(possibilities), "indeterminate")
                derived[label].add(i)
                site_roles += 1
                completions += 2**count
            for label, group in derived.items():
                encoded = int(row["site_bits"][label], 16)
                assert encoded >> 80 == 0
                assert group == {i for i in codes if (encoded >> (i - 1)) & 1}
                evaluations[label].append(group)
        assert dict(max_thresholds) == old
        common_certificates += len(old)
        for name, cohort in strata.items():
            for arm, seen in evaluations.items():
                groups = [group & cohort for group in seen]
                counts = list(map(len, groups))
                totals = block["summary"][name][arm]
                assert Q(totals["fixed_mask_mean"]) == Q(sum(counts), len(counts))
                assert totals["site_mask_roles"] == sum(counts)
                assert totals["fixed_mask_minimum"] == min(counts) and totals["fixed_mask_maximum"] == max(counts)
                assert totals["ever_sites"] == len(set.union(*groups))
                assert totals["always_sites"] == len(set.intersection(*groups))
    return {"status": "PASS", "threshold_minimality_checks": thresholds, "site_mask_roles": site_roles,
            "binary_completion_checks": completions, "common_threshold_certificates": common_certificates}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
