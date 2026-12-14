"""Independently check each fold, site decision, and stopping distribution."""

from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
import json
from math import comb
from pathlib import Path


HERE = Path(__file__).resolve().parent


def lookup(path):
    return json.loads(path.read_bytes())


def stop_index(positive, n, needed):
    if len(positive) >= needed:
        return positive[needed - 1]
    missing = [i for i in range(1, n + 1) if i not in positive]
    return missing[n - needed]


@lru_cache
def ordered_subsets(n, positives, needed):
    stops = Counter(stop_index(order, n, needed) for order in combinations(range(1, n + 1), positives))
    assert sum(stops.values()) == comb(n, positives)
    return Q(sum(i * freq for i, freq in stops.items()), sum(stops.values())), min(stops), max(stops)


def tail(n, budget, allowed):
    a, d = budget.as_integer_ratio()
    return Q(sum(comb(n, k) * a**k * (d - a)**(n - k) for k in range(allowed + 1, n + 1)), d**n)


def check_sites(outcomes, source, assignment, focus, k):
    assert len(outcomes["sites"]) == 80
    for stored, (index, code, flaw, signals) in zip(outcomes["sites"], source, strict=True):
        fold = assignment[code]
        assert stored["index"] == index and stored["fold"] == fold
        assert stored["flawed"] == bool(flaw) and stored["smallest_quartile"] == (index in focus)
        cutoff = Q(outcomes["calibration"][str(fold)]["threshold"])
        positive = [i for i, value in enumerate(signals, 1) if value > cutoff]
        mean, earliest, latest = ordered_subsets(10, len(positive), k)
        assert stored["positive_reads"] == len(positive) and stored["referred"] == (len(positive) >= k)
        assert stored["reads_in_printed_order"] == stop_index(positive, 10, k)
        assert mean == Q(stored["expected_reads_random_order"])
        assert (earliest, latest) == (stored["minimum_possible_reads"], stored["maximum_possible_reads"])
    for label, part in outcomes["summary"].items():
        if label == "smallest_quartile":
            rows = [r for r in outcomes["sites"] if r["smallest_quartile"]]
        else:
            rows = [r for r in outcomes["sites"] if r["flawed"] == (label == "flawed")]
        assert part["sites"] == len(rows) and part["referrals"] == sum(x["referred"] for x in rows)
        mean = sum(Q(r["expected_reads_random_order"]) for r in rows) / len(rows)
        assert mean == Q(part["random_order_mean_reads"])


def verify():
    protocol = lookup(HERE / "protocol.json")
    result = lookup(HERE / "results/study.json")
    path = HERE.with_name("pod-crossed-review-v1") / "source/signals.csv"
    with path.open(newline="") as stream:
        table = csv.reader(stream, strict=True)
        next(table)
        source = [(int(i), c, Q(Decimal(a)) if a else None, tuple(Q(Decimal(x)) for x in signals))
                  for i, c, a, *signals in table]
    noisy = source[40:]
    assert len(source) == 80 and all(v[2] is None for v in noisy)
    assignment = {}
    for index, code, _, _ in noisy + source[:40]:
        if code not in assignment:
            assignment[code] = (index - 1) % 4
    focus = {a[0] for a in sorted(source[:40], key=lambda a: (a[2], a[0]))[:10]}
    assert sorted(focus) == result["smallest_flawed_site_indices"]
    checked = thresholds = 0
    for label, case in result["budgets"].items():
        budget = Q(label)
        allowed = int(budget * 30)
        for needed, learned in case["vote_rules"].items():
            k = int(needed)
            for outer, card in learned["calibration"].items():
                training = [(i, row) for i, code, _, row in noisy if assignment[code] != int(outer)]
                assert card["training_site_indices"] == [i for i, _ in training]
                floor = protocol["censor_floor"]
                signals = {floor, *(value for _, row in training for value in row if value > floor)}
                def calls(decision):
                    return sum(sum(value > decision for value in row) >= k for _, row in training)
                smallest = min(x for x in signals if calls(x) <= allowed)
                assert smallest == Q(card["threshold"]) and calls(smallest) == card["calibration_calls"]
                assert allowed == card["allowed_calls"] and len(training) == card["calibration_rows"] == 30
                thresholds += 1
            check_sites(learned, source, assignment, focus, k)
            checked += len(source)
        for control in case["inherited_any_vote"].values():
            check_sites(control, source, assignment, focus, 1)
            checked += len(source)
        assurance = case["assurance"]
        assert tail(30, budget, allowed) == Q(assurance["confidence_lower_bound"])
        for allowance, key in ((allowed, "fixed_allowance"), (0, "zero_allowance")):
            minimum = assurance[f"minimum_sites_at_{key}_for_95_percent"]
            assert tail(minimum - 1, budget, allowance) < Q(95, 100) <= tail(minimum, budget, allowance)
    return {"status": "PASS", "site_roles": checked, "threshold_minimality_checks": thresholds,
            "independently_enumerated_workload_cases": ordered_subsets.cache_info().misses,
            "assurance_tail_and_sample_size_checks": len(result["budgets"]) * 3}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
