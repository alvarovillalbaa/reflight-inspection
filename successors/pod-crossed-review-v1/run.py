"""Evaluate held-out review flags in the NASA crossed worked example."""

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple

from extract import FIELDS, TABLE, pdf_bytes, require
from review import folds, threshold, zero_upper95

HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "source.json", "extract.py", "review.py", "run.py",
          "tests/test_review.py", "source/signals.csv")
ARMS = ("pooled", "individual", "new_inspector_pooled", "source_fixed")


class Site(NamedTuple):
    index: int
    code: str
    size: Q | None
    signals: tuple

    @property
    def flawed(self):
        return self.size is not None


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def decode():
    with TABLE.open(newline="") as f, TABLE.open(newline="") as g:
        primary, alternative = csv.DictReader(f, strict=True), csv.reader(g, strict=True)
        require(tuple(primary.fieldnames) == tuple(next(alternative)) == FIELDS, "exact printed table fields")
        rows = []
        for pos, (row, other) in enumerate(zip(primary, alternative, strict=True), 1):
            size = row[FIELDS[2]]
            numbers = tuple(Q(row[k]) for k in FIELDS[3:])
            require(int(row["index"]) == pos == int(other[0]) and row["specimen_code"] == other[1]
                    and size == other[2] and numbers == tuple(Q(Decimal(t)) for t in other[3:]),
                    "independent CSV signal parsing")
            require((pos <= 40) == bool(size), "printed flawed and unflawed strata")
            rows.append(Site(pos, other[1], Q(size) if size else None, numbers))
    require(len(rows) == 80, "80 original rows with possible repeated codes")
    return rows


def fit(rows, budget, floor):
    columns = list(zip(*(r.signals for r in rows), strict=True))
    shared = threshold([s for c in columns for s in c], budget, floor)
    individual = [threshold(c, budget, floor) for c in columns]
    novel = [threshold([s for j, c in enumerate(columns) if j != i for s in c], budget, floor)
             for i in range(len(columns))]
    return {"pooled": [shared] * len(columns), "individual": individual, "new_inspector_pooled": novel}


def evaluate(rows, fold, budget, plan):
    decisions, calibration = [], {}
    noise = [r for r in rows if not r.flawed]
    for outer in sorted(set(fold.values())):
        train = [r for r in noise if fold[r.code] != outer]
        test = [r for r in rows if fold[r.code] == outer]
        require(not {r.code for r in train} & {r.code for r in test}, "complete specimen-code holdout")
        cards = fit(train, budget, Q(plan["censor_floor"]))
        calibration[str(outer)] = {"training_unflawed_sites": len(train),
                                   "heldout_flawed_sites": sum(r.flawed for r in test),
                                   "heldout_unflawed_sites": sum(not r.flawed for r in test),
                                   "cards": cards}
        thresholds = {a: [row["threshold"] for row in t] for a, t in cards.items()}
        thresholds["source_fixed"] = [Q(plan["comparison_fixed_threshold"])] * 10
        for row in test:
            for i, observed in enumerate(row.signals):
                decisions.append({"index": row.index, "inspector": i + 1, "fold": outer, "flawed": row.flawed,
                                  "flagged": {arm: observed > limits[i] for arm, limits in thresholds.items()}})
    require(len(decisions) == len({(x["index"], x["inspector"]) for x in decisions}) == 800,
            "exact held-out design coverage")
    return calibration, sorted(decisions, key=lambda row: (row["index"], row["inspector"]))


def summarize(records, small):
    groups = {}
    for arm in ARMS:
        per_inspector = defaultdict(Counter)
        flagged_sites = Counter()
        hits = false_calls = small_hits = 0
        for row in records:
            state = row["flagged"][arm]
            if row["flawed"]:
                per_inspector[row["inspector"]]["hits"] += int(state)
                hits += state
                small_hits += state and row["index"] in small
            else:
                per_inspector[row["inspector"]]["false_calls"] += int(state)
                false_calls += state
                flagged_sites[row["index"]] += int(state)
        groups[arm] = {"flawed_calls": hits, "missed_flaws": 400 - hits,
                       "smallest_quartile_flawed_calls": small_hits,
                       "unflawed_calls": false_calls,
                       "unflawed_sites_with_any_call": sum(n > 0 for n in flagged_sites.values()),
                       "unflawed_sites_with_multiple_calls": sum(n > 1 for n in flagged_sites.values()),
                       "inspectors": dict(per_inspector)}
    contrasts = {}
    for arm in ("individual", "new_inspector_pooled"):
        changes = Counter()
        for row in records:
            base, alternate = (row["flagged"][a] for a in ("pooled", arm))
            if base == alternate:
                continue
            state = "flawed" if row["flawed"] else "unflawed"
            change = "additional" if alternate else "removed"
            changes[f"{state}/{change}"] += 1
        contrasts[arm + "_minus_pooled"] = dict(changes)
    return groups, contrasts


def study(plan, pin):
    rows = decode()
    assigned = folds(rows)
    lows = {r.index for r in sorted((r for r in rows if r.flawed), key=lambda r: (r.size, r.index))[:10]}
    budgets = {}
    for label in plan["training_false_call_budgets"]:
        cards, results = evaluate(rows, assigned, Q(label), plan)
        overall, paired = summarize(results, lows)
        budgets[label] = {"overall": overall, "paired": paired, "calibration": cards, "decisions": results}
    fixed = budgets[plan["primary_false_call_budget"]]["overall"]["source_fixed"]
    require(fixed["unflawed_calls"] == fixed["unflawed_sites_with_any_call"] == 0,
            "zero-event demonstration on the fixed published threshold")
    shared_codes = {r.code for r in rows if r.flawed} & {r.code for r in rows if not r.flawed}
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "sample": {"flawed_sites": 40, "unflawed_sites": 40, "inspectors": 10,
                       "shared_specimen_codes_across_tables": sorted(shared_codes),
                       "site_inspector_rows": 800},
            "budgets": budgets,
            "conditional_zero_bounds95": {"site_any_call_fixed_panel_n40": zero_upper95(40),
                                           "naive_single_call_n400": zero_upper95(400)}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    pdf_bytes()
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_threshold_evaluation": True,
               "files_sha256": {n: digest(HERE / n) for n in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as f:
            f.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and unchanged held-out study")
    out = HERE / "results"
    capture = args.action == "capture"
    if capture:
        out.mkdir()

    def retain(name, record):
        path, body = out / name, encoded(record)
        if capture:
            with path.open("xb") as f:
                f.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    result = study(plan, pin)
    retain("study.json", result)
    print(json.dumps({"status": "PASS", "site_inspector_rows": result["sample"]["site_inspector_rows"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
