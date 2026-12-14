"""Freeze and replay site-calibrated decisions for NASA's worked example."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from panel import assurance, minimum_sites, outcome, site_score, summarize


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-crossed-review-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pod-crossed-review-verification.json"
FILES = ("README.md", "protocol.json", "panel.py", "audit.py", "run.py", "tests/test_panel.py")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned parent panel receipt")
    proof = load(RECEIPT)
    require(proof["status"] == "PASS" and proof["source_extraction"]["matched_signals"] == 800,
            "accepted crossed panel")
    for name, expected in proof["sha256"].items():
        require(digest(OWNER / name) == expected, f"unchanged worked example {name}")
    for name, expected in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == expected, f"unchanged parent source {name}")
    spec = importlib.util.spec_from_file_location("crossed_panel_source", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    return parent, load(PARENT / "protocol.json"), load(PARENT / "results/study.json")


def decisions(rows, assignments, cards, small, k):
    result = []
    for row in rows:
        fold = assignments[row.code]
        cutoff = Q(cards[str(fold)]["threshold"])
        result.append({"index": row.index, "fold": fold, "flawed": row.flawed,
                       "smallest_quartile": row.index in small,
                       **outcome(row.signals, cutoff, k)})
    return result


def learned(rows, assignments, small, budget, floor, k, fit):
    clean = [r for r in rows if not r.flawed]
    cards = {}
    for fold in sorted(set(assignments.values())):
        training = [r for r in clean if assignments[r.code] != fold]
        require(len(training) == 30 and not {r.code for r in training} &
                {r.code for r in rows if assignments[r.code] == fold}, "same specimen-code holdout")
        fit_card = fit([site_score(r.signals, k) for r in training], budget, floor)
        cards[str(fold)] = {**fit_card, "training_site_indices": [r.index for r in training]}
    evaluated = decisions(rows, assignments, cards, small, k)
    return {"calibration": cards, "sites": evaluated, "summary": summarize(evaluated)}


def inherited(rows, assignments, small, earlier, fixed_threshold):
    flags = {arm: defaultdict(list) for arm in ("pooled", "source_fixed")}
    for old in earlier["decisions"]:
        for arm, by_site in flags.items():
            by_site[old["index"]].append(old["flagged"][arm])
    result = {}
    for arm in flags:
        if arm == "pooled":
            cards = {fold: record["cards"]["pooled"][0] for fold, record in earlier["calibration"].items()}
        else:
            cards = {fold: {"threshold": fixed_threshold} for fold in earlier["calibration"]}
        sight = decisions(rows, assignments, cards, small, 1)
        for row in sight:
            prior = flags[arm][row["index"]]
            require(len(prior) == 10 and row["positive_reads"] == sum(prior) and row["referred"] == any(prior),
                    "exact original reading flags under site-any aggregation")
        result[arm] = {"calibration": cards, "sites": sight, "summary": summarize(sight)}
    return result


def changed(one, two):
    counts = Counter()
    for a, b in zip(one["sites"], two["sites"], strict=True):
        require(a["index"] == b["index"] and a["flawed"] == b["flawed"], "same test site")
        labels = ("flawed", "smallest_quartile") if a["smallest_quartile"] else (
            ("flawed",) if a["flawed"] else ("unflawed",))
        change = "additional" if b["referred"] and not a["referred"] else (
            "removed" if a["referred"] and not b["referred"] else "tied")
        for label in labels:
            counts[f"{label}/{change}"] += 1
    return dict(counts)


def study(plan, parent, previous_plan, previous, pin):
    parent.pdf_bytes()
    rows = parent.decode()
    assignments = parent.folds(rows)
    flawed = [r for r in rows if r.flawed]
    small = {r.index for r in sorted(flawed, key=lambda r: (r.size, r.index))[:10]}
    n = plan["inspectors"]
    require(len(rows) == 80 and len(flawed) == 40 and all(len(r.signals) == n for r in rows)
            and n == 10 and plan["censor_floor"] == previous_plan["censor_floor"],
            "same fixed panel and threshold floor")
    cases = {}
    for label in plan["site_false_call_budgets"]:
        budget = Q(label)
        comparisons = {str(k): learned(rows, assignments, small, budget, Q(plan["censor_floor"]), k, parent.threshold)
                       for k in plan["referral_votes"]}
        control = inherited(rows, assignments, small, previous["budgets"][label],
                            Q(previous_plan["comparison_fixed_threshold"]))
        sizes = {v["calibration_rows"] for value in comparisons.values() for v in value["calibration"].values()}
        allowed = {v["allowed_calls"] for value in comparisons.values() for v in value["calibration"].values()}
        require(sizes == {30} and allowed == {int(30 * budget)}, "same finite site budget for all vote counts")
        limit, = allowed
        desired = Q(95, 100)
        cases[label] = {"vote_rules": comparisons, "inherited_any_vote": control, "two_vs_one": changed(
            comparisons["1"], comparisons["2"]), "assurance": {
            "training_sites": 30, "allowed_calls": limit, "population_false_call_target": budget,
            "confidence_lower_bound": assurance(30, budget, limit),
            "minimum_sites_at_fixed_allowance_for_95_percent": minimum_sites(budget, limit, desired),
            "minimum_sites_at_zero_allowance_for_95_percent": minimum_sites(budget, 0, desired)
        }}
    primary = cases[plan["primary_site_budget"]]["vote_rules"]
    a, b = (primary[k]["summary"] for k in ("1", "2"))
    success = (b["smallest_quartile"]["referrals"] > a["smallest_quartile"]["referrals"]
               and b["unflawed"]["referrals"] <= a["unflawed"]["referrals"])
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "primary_criterion_met": success,
            "counts": {"source_sites": len(rows), "source_signal_readings": len(rows) * n,
                       "calibrated_site_thresholds": len(cases) * len(plan["referral_votes"]) * 4,
                       "heldout_primary_and_control_site_roles": len(rows) * len(cases) * (len(plan["referral_votes"]) + 2)},
            "smallest_flawed_site_indices": sorted(small), "budgets": cases}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    refs = bind(plan)
    path = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_site_calibration": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with path.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(path))
        return
    pin = args.freeze_sha256
    require(pin == digest(path) and load(path) == payload, "external pin and unchanged panel study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, value):
        target, body = out / name, encoded(value)
        if args.action == "capture":
            with target.open("xb") as stream:
                stream.write(body)
        else:
            require(target.read_bytes() == body, f"exact replay of {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = study(plan, *refs, pin)
    retain("study.json", result)
    print(json.dumps({"status": "PASS", "criterion_met": result["primary_criterion_met"],
                      "study_sha256": digest(out / "study.json"), "counts": result["counts"]}))


if __name__ == "__main__":
    main()
