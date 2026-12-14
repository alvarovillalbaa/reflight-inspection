"""Capture and replay inspection decisions with missing channels."""

import argparse
import csv
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

from missing import bit, calibrate, state, summarize


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SOURCE = HERE.with_name("pod-crossed-review-v1") / "source/signals.csv"
PARENT = HERE.with_name("pod-site-quorum-v1") / "results/study.json"
RECEIPT = OWNER / "docs/results/2026/11-25/pod-site-quorum-verification.json"
FILES = ("README.md", "protocol.json", "missing.py", "run.py", "audit.py", "tests/test_missing.py")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def deci(text):
    value = 10 * Q(text)
    require(value.denominator == 1, "source one-decimal signal lattice")
    return value.numerator


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned full-panel receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "complete parent input")
    for path, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / path) == pin, f"unchanged parent artifact {path}")
    require(digest(SOURCE) == receipt["source"]["table_sha256"], "pinned NASA signal table")
    with SOURCE.open(newline="", encoding="ascii") as stream:
        rows = {int(row["index"]): row for row in csv.DictReader(stream, strict=True)}
    require(set(rows) == set(range(1, 81)), "same eighty source sites")
    signals = {i: tuple(deci(row[f"inspector_{c + 1}"]) for c in range(10)) for i, row in rows.items()}
    code = {i: row["specimen_code"] for i, row in rows.items()}
    return signals, code, load(PARENT)["budgets"][plan["site_budget"]]["vote_rules"]


def compare_mask(signals, folds, clean_training, full_threshold, allowance, floor, quorum, absent):
    present = set(range(10)) - set(absent)
    panel = {i: tuple(row[p] for p in sorted(present)) for i, row in signals.items()}
    score = {i: sorted(readings, reverse=True)[quorum - 1] for i, readings in panel.items()}
    learned = {fold: calibrate([score[i] for i in train], allowance, floor)
               for fold, train in clean_training.items()}
    require(all(learned[k] <= full_threshold[k] for k in learned), "removing signals cannot raise calibrated rank threshold")
    bits = dict.fromkeys(("fixed_threshold", "available_calibration", "original_positive", "original_negative", "indeterminate"), 0)
    for i, readings in panel.items():
        fold = folds[i]
        if score[i] > learned[fold]:
            bits["available_calibration"] |= bit(i)
        if score[i] > full_threshold[fold]:
            bits["fixed_threshold"] |= bit(i)
        positive = sum(x > full_threshold[fold] for x in readings)
        verdict = state(positive, len(absent), quorum)
        bits[verdict if verdict == "indeterminate" else "original_" + verdict] |= bit(i)
    require(bits["fixed_threshold"] == bits["original_positive"], "every observed quorum is a definite original referral")
    return {"missing_inspectors": [i + 1 for i in absent], "thresholds_deci_signal": learned,
            "site_bits": {k: format(v, "020x") for k, v in bits.items()}}


def old_design(signals, code, evidence, budget, floor, quorum):
    rows = evidence["sites"]
    folds = {row["index"]: str(row["fold"]) for row in rows}
    require(folds.keys() == signals.keys(), "same held-out site identities")
    clean = {r["index"] for r in rows if not r["flawed"]}
    flaw = {r["index"] for r in rows if r["flawed"]}
    small = {r["index"] for r in rows if r["smallest_quartile"]}
    require(len(clean) == len(flaw) == 40 and len(small) == 10, "original cohort sizes")
    training, full = {}, {}
    for fold, record in evidence["calibration"].items():
        roster = {i for i in clean if folds[i] != fold}
        holdout = {code[i] for i in folds if folds[i] == fold}
        require(len(roster) == 30 and not ({code[i] for i in roster} & holdout)
                and roster == set(record["training_site_indices"]), "specimen-code-disjoint clean training")
        training[fold] = sorted(roster)
        full[fold] = deci(record["threshold"])
        require(int(30 * budget) == record["allowed_calls"] and full[fold] >= floor, "unchanged calibration budget")
    for row in rows:
        i = row["index"]
        positives = sum(x > full[folds[i]] for x in signals[i])
        require(positives == row["positive_reads"] and (positives >= quorum) == row["referred"], "same full-panel outcomes")
    return folds, training, full, {key: sum(map(bit, inds)) for key, inds in (
        ("unflawed", clean), ("flawed", flaw), ("smallest", small))}


def study(plan, signals, code, comparisons, pin):
    budget, floor = Q(plan["site_budget"]), deci(plan["floor"])
    outcomes = {}
    thresholds = roles = common_checks = 0
    for quorum in plan["vote_counts"]:
        source = comparisons[str(quorum)]
        folds, training, full, cohorts = old_design(signals, code, source, budget, floor, quorum)
        for count in plan["missing_counts"]:
            masks = [compare_mask(signals, folds, training, full, int(30 * budget), floor, quorum, absent)
                     for absent in combinations(range(10), count)]
            require(all(max(m["thresholds_deci_signal"][f] for m in masks) == full[f] for f in full),
                    "full threshold is minimal common budget-preserving threshold")
            thresholds += len(masks) * len(full)
            roles += len(masks) * len(signals)
            common_checks += len(full)
            outcomes[f"{quorum}/{count}"] = {"masks": masks, "summary": summarize(masks, cohorts)}
    primary = plan["primary"]
    result = outcomes[f'{primary["votes"]}/{primary["missing"]}']["summary"]

    def added(stratum):
        return result[stratum]["available_calibration"]["site_mask_roles"] - result[stratum]["fixed_threshold"]["site_mask_roles"]

    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "outcomes": outcomes,
            "primary_criterion_met": added("smallest") > 0 and added("unflawed") == 0,
            "counts": {"calibrated_thresholds": thresholds, "heldout_site_mask_roles": roles,
                       "common_threshold_certificates": common_checks}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    inputs = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_missing_mask_scores": True,
                "files_sha256": {p: digest(HERE / p) for p in FILES}}

    def record(data):
        return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()

    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(record(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == payload, "external pin and unchanged study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def keep(name, data):
        path, body = out / name, record(data)
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical {name}")

    keep("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = study(plan, *inputs, pin)
    keep("study.json", result)
    print(json.dumps({"status": "PASS", "criterion_met": result["primary_criterion_met"],
                      "counts": result["counts"], "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
