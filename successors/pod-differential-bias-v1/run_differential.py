"""Bind the two frozen NASA quorum rules and solve joint review workload."""

import argparse
from pathlib import Path
import sys

from differential import MODELS, evaluate

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("pod-shared-omissions-v1")
sys.path.insert(0, str(PREVIOUS))
import run_shared as parent
from run_shared import claim, digest, encoded, load, require
from shared import count_at

RECEIPT = OWNER / "docs/results/2026/11-28/pod-shared-omissions-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "differential.py", "run_differential.py", "audit_differential.py",
          "tests/test_differential.py")


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned shared omissions receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
            "unchanged shared omissions artifacts")
    _, earlier, origin, margin, _, prior_freeze = parent.bind()
    path = (PREVIOUS / "results/study.json").relative_to(OWNER).as_posix()
    pin = receipt["files_sha256"][path]
    saved = parent.recorded(parent.admit(prior_freeze, receipt["freeze_sha256"]), pin)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pin, "table_sha256": prior_freeze["table_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, earlier, origin, margin, saved, freeze


def rule_rows(earlier, origin, margin, sites):
    folds = origin.folds(sites)
    scale = earlier["signal_ticks_per_unit"]
    for rule, quorum, thresholds, _ in parent.parent.roles(earlier, sites, folds, margin):
        rows = [tuple(parent.parent.signal_ticks(x, scale) - thresholds[str(folds[s.code])] for x in s.signals)
                for s in sites]
        yield rule, quorum, thresholds, rows


def compare(cards, previous, limit, checkpoints):
    before = previous["by_shifted_channels"]["2"]
    prior = [before[sign]["metrics"]["unresolved"]["steps"] for sign in ("positive_clean", "negative_flawed")]
    marks, gains, gaps = {}, [], []
    for tick in range(limit + 1):
        group = [count_at(curve, tick) for curve in prior]
        by_model = {}
        for mode in MODELS:
            metrics = {key: count_at(card["steps"], tick) for key, card in cards[mode].items()}
            require([metrics["clean_unresolved"], metrics["flawed_unresolved"]] == group
                    and metrics["wrong_definite"] == 0, "separate maxima and no definitive wrong decisions carry over")
            by_model[mode] = metrics
        large, small = (by_model[name]["unresolved"] for name in MODELS)
        require(small <= large <= sum(group), "single-offset subset and separate-maxima envelope")
        gains.append(large - small)
        gaps.append(sum(group) - large)
        if tick in checkpoints:
            marks[str(tick)] = {"sum_of_separate_maxima": sum(group), "same_assignment_by_model": by_model}
    return {"checkpoints": marks, "largest_independent_minus_equal": max(gains),
            "first_independent_gain_ticks": next((r for r, g in enumerate(gains) if g), None),
            "largest_separate_sum_minus_independent": max(gaps),
            "first_largest_separate_gap_ticks": gaps.index(max(gaps))}


def calculate(plan, earlier, origin, margin, prior, marker):
    data = origin.decode()
    truth = [s.flawed for s in data]
    limit, checkpoints = plan["maximum_radius_ticks"], plan["checkpoints_ticks"]
    rules = {}
    for rule, quorum, thresholds, rows in rule_rows(earlier, origin, margin, data):
        inherited = prior["rules"][rule]
        require(inherited["quorum"] == quorum and inherited["thresholds_ticks"] == thresholds,
                "same held-out thresholds and quorum")
        models = evaluate(rows, truth, quorum, earlier["maximum_omissions"], limit, checkpoints)
        rules[rule] = {"quorum": quorum, "thresholds_ticks": thresholds, "models": models,
                       "comparison": compare(models, inherited, limit, set(checkpoints))}
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"],
            "sites": len(data), "signal_ticks_per_unit": earlier["signal_ticks_per_unit"],
            "maximum_omissions": earlier["maximum_omissions"], "maximum_radius_ticks": limit, "rules": rules}


def admit(expected, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == expected, "externally pinned differential bias method")
    return {"study": expected["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned differential bias result")
    return load(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh signed bias study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(*inputs, marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        require(path.read_bytes() == encoded(result), "byte-identical differential bias replay")
    print(digest(path))


if __name__ == "__main__":
    main()
