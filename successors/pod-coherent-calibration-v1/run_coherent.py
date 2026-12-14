"""Check the frozen held-out quorum rules under shared calibration shifts."""

import argparse
from bisect import bisect_right
from pathlib import Path
import sys

from coherent import evaluate

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-quorum-margin-v1")
sys.path.insert(0, str(PARENT))
import run_margin as parent
from run_margin import claim, digest, encoded, load, require, signal_ticks

RECEIPT = OWNER / "docs/results/2026/11-27/pod-quorum-margin-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "coherent.py", "run_coherent.py",
          "audit_coherent.py", "tests/test_coherent.py")


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned quorum-margin release")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
            "unchanged accepted margin artifacts")
    old, origin, _, old_freeze = parent.bind()
    marker = parent.admit(old_freeze, receipt["freeze_sha256"])
    path = PARENT / "results/study.json"
    pin = receipt["files_sha256"][path.relative_to(OWNER).as_posix()]
    previous = parent.recorded(marker, pin)
    require(old["signal_ticks_per_unit"] == plan["signal_ticks_per_unit"]
            and plan["maximum_omissions"] in old["maximum_omissions"], "same omission and signal grid")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pin, "table_sha256": old_freeze["table_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, origin, previous, freeze


def admit(freeze, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned shared calibration method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    file = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == marker, "original shared calibration capture")
    require(digest(file) == pin, "externally pinned shared calibration study")
    return load(file)


def at(curve, magnitude):
    i = bisect_right(curve, magnitude, key=lambda point: point[0]) - 1
    return curve[i][1:]


def report(curves, checkpoints):
    return {key: {
        "steps": curve,
        "first_shared_nonzero_ticks": next((t for t, a, _ in curve if a), None),
        "at_registered_magnitudes": {str(t): at(curve, t) for t in checkpoints},
        "largest_sitewise_minus_shared_count": max(b - a for _, a, b in curve),
    } for key, curve in curves.items()}


def panels(sites, folds, thresholds, scale, flawed):
    return [(tuple(signal_ticks(v, scale) for v in site.signals), thresholds[str(folds[site.code])])
            for site in sites if site.flawed == flawed]


def roles(plan, sites, folds, previous):
    scale, missing = plan["signal_ticks_per_unit"], plan["maximum_omissions"]
    require(len(sites) == 80 and sum(s.flawed for s in sites) == 40 and len(set(folds.values())) == 4
            and all(len(s.signals) == 10 for s in sites), "whole-specimen panel and signal roster")
    for rule, (quorum, fit) in plan["rules"].items():
        prior = previous["by_maximum_omissions"][str(missing)][str(quorum)]
        thresholds = ({fold: model["threshold_ticks"] for fold, model in prior["training"].items()}
                      if fit == "margin_calibrated" else prior["inherited_thresholds_ticks"])
        yield rule, quorum, thresholds, prior[fit]["complete_heldout_radius_ticks"]


def calculate(plan, origin, previous, pin):
    sites = origin.decode()
    folds = origin.folds(sites)
    scale, missing = plan["signal_ticks_per_unit"], plan["maximum_omissions"]
    output = {}
    for rule, quorum, thresholds, inherited in roles(plan, sites, folds, previous):
        cases = {}
        for size in plan["affected_channel_counts"]:
            signs = {}
            for sign, label in ((1, "positive_clean"), (-1, "negative_flawed")):
                rows = panels(sites, folds, thresholds, scale, sign < 0)
                curves = evaluate(rows, quorum, missing, sign, size)
                require(all(steps[0] == [0, 0, 0] for steps in curves.values()), "unchanged nominal guarantees")
                signs[label] = report(curves, plan["report_bias_ticks"])
            cases[str(size)] = signs
        first = min(card["lost_correct_guarantee"]["first_shared_nonzero_ticks"]
                    for card in cases["10"].values())
        require(first == inherited + 1, "all-channel guarantee failure agrees with prior radius")
        output[rule] = {"quorum": quorum, "thresholds_ticks": thresholds, "by_affected_channels": cases}
    return {"study": plan["study"], "freeze_sha256": pin, "signal_ticks_per_unit": scale,
            "maximum_omissions": missing, "sites": len(sites), "rules": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, origin, previous, freeze = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh shared calibration study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(plan, origin, previous, args.freeze_sha256)
    file = OUT / "study.json"
    if args.action == "capture":
        claim(file, result)
    else:
        require(file.read_bytes() == encoded(result), "byte-identical shared calibration replay")
    print(digest(file))


if __name__ == "__main__":
    main()
