"""Enumerate masks and verify discrete optimum and held-out outcomes."""

import argparse
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction
from itertools import combinations

from run_margin import admit, bind, encoded, evaluate, recorded, require


def mask_extremes(signals, k, missing, counts):
    quiet, loud = [], []
    for size in range(missing + 1):
        for lost in combinations(range(len(signals)), size):
            kept = sorted((x for i, x in enumerate(signals) if i not in lost), reverse=True)
            quiet.append(kept[k - size - 1] if k > size else None)
            loud.append(kept[k - 1] if len(kept) >= k else None)
            counts["literal_mask_cases"] += 1
    return None if None in quiet else max(quiet), None if None in loud else min(loud)


def interval(sets, floor, radius):
    above, below = [], [floor]
    for flaw, (quiet, loud) in sets:
        if flaw:
            above.append(loud - radius - 1)
        else:
            below.append(quiet + radius)
    lo, hi = max(below), min(above)
    return lo if lo <= hi else None


def independent_fit(sets, floor):
    lower = [b[0] for flawed, b in sets if not flawed]
    upper = [b[1] for flawed, b in sets if flawed]
    if any(v is None for v in (*lower, *upper)):
        return {"status": "unattainable", "reason": "quorum_and_omissions"}
    maximum_clean, minimum_flawed = max(lower), min(upper)
    limits = {"max_clean_ticks": maximum_clean, "min_flawed_ticks": minimum_flawed}
    low, high = 0, 1 + max(0, max(upper) - floor)
    if interval(sets, floor, low) is None:
        return {"status": "unattainable", "reason": "training_overlap", **limits}
    while high - low > 1:
        r = (low + high) // 2
        if interval(sets, floor, r) is None:
            high = r
        else:
            low = r
    return {"status": "fit", "threshold_ticks": interval(sets, floor, low), "radius_ticks": low, **limits}


def decision(bounds, threshold, radius):
    if threshold is None:
        return "unresolved"
    can_only_refer = bounds[1] is not None and threshold + radius < bounds[1]
    can_only_be_negative = bounds[0] is not None and threshold - radius >= bounds[0]
    require(not (can_only_refer and can_only_be_negative), "mutually exclusive definite decisions")
    return "refer" if can_only_refer else "negative" if can_only_be_negative else "unresolved"


def limit(bounds, cutoff, flaw):
    expected = "refer" if flaw else "negative"
    if decision(bounds, cutoff, 0) != expected:
        return None
    low = 0
    high = 1 + max(abs(v - cutoff) for v in bounds if v is not None)
    while high - low > 1:
        trial = (low + high) // 2
        if decision(bounds, cutoff, trial) == expected:
            low = trial
        else:
            high = trial
    return low


def audit(plan, origin, old, actual, pin):
    counts = Counter()
    rows = []
    with origin.TABLE.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, strict=True)
        require(tuple(next(reader)) == origin.FIELDS, "same literal specimen table")
        for line, row in enumerate(reader, 1):
            index, code, label, *signals = row
            require(int(index) == line and len(signals) == 10 and bool(label) == (line <= 40),
                    "complete printed signal rows")
            data = tuple(Fraction(Decimal(x)) for x in signals)
            rows.append(origin.Site(line, code, Fraction(Decimal(label)) if label else None, data))
    folds = origin.folds(rows)

    def threshold(*args):
        counts["training_intersections"] += 1
        return independent_fit(*args)

    expected = evaluate(plan, rows, folds, old, pin, lambda *args: mask_extremes(*args, counts),
                        threshold, decision, limit)
    require(encoded(actual) == encoded(expected), "independent exact quorum-margin result")
    return {"status": "PASS", "source_sites_checked": len(rows), "source_signals_checked": len(rows) * 10, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    verified = audit(*inputs, result, args.freeze_sha256)
    print(encoded(verified | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
