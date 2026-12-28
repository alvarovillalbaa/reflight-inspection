"""Preserve the held-out threshold rules and solve shared omissions."""

import argparse
from pathlib import Path
import sys

from shared import count_at, sweep

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-coherent-calibration-v1")
sys.path.insert(0, str(PARENT))
import run_coherent as parent
from run_coherent import claim, digest, encoded, load, require

RECEIPT = OWNER / "docs/results/2026/11-27/pod-coherent-calibration-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "shared.py", "run_shared.py", "audit_shared.py", "tests/test_shared.py")
SIGNS = ((1, "positive_clean"), (-1, "negative_flawed"))


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned coherent calibration receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / f) == h for f, h in receipt["files_sha256"].items()),
            "unchanged coherent calibration results")
    earlier, origin, margin, ancestor = parent.bind()
    path = PARENT / "results/study.json"
    parent_pin = receipt["files_sha256"][str(path.relative_to(OWNER))]
    observed = parent.recorded(parent.admit(ancestor, receipt["freeze_sha256"]), parent_pin)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": parent_pin, "table_sha256": ancestor["table_sha256"],
              "files_sha256": {path: digest(HERE / path) for path in METHOD}}
    return plan, earlier, origin, margin, observed, freeze


def admit(freeze, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned shared omissions method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned shared omissions outcome")
    return load(path)


def reconcile(current, earlier, checkpoints):
    losses = [[t, a] for t, a, _ in earlier["lost_correct_guarantee"]["steps"]]
    wrong = [[t, a] for t, a, _ in earlier["wrong_possible"]["steps"]]
    axis = {t for points in (losses, wrong, *(r["steps"] for r in current.values())) for t, _ in points}
    gaps = []
    for t in axis:
        lost = count_at(current["lost_correct"]["steps"], t)
        gap = count_at(losses, t) - lost
        require(gap >= 0 and count_at(current["wrong_definite"]["steps"], t) == count_at(wrong, t),
                "shared missingness is a subset with identical wrong-definite maxima")
        gaps.append(gap)
    require(all(p["steps"][0] == [0, 0] for p in current.values()), "inherited nominal guarantees")
    return {"parent_varying_omissions_at_checkpoints": {str(t): count_at(losses, t) for t in checkpoints},
            "largest_varying_minus_shared_loss": max(gaps)}


def calculate(plan, earlier, origin, margin, prior, marker):
    sites = origin.decode()
    folds = origin.folds(sites)
    missing, scale = earlier["maximum_omissions"], earlier["signal_ticks_per_unit"]
    rules = {}
    for label, quorum, thresholds, _ in parent.roles(earlier, sites, folds, margin):
        output = {}
        for width in plan["channel_counts"]:
            roles = {}
            for sign, key in SIGNS:
                rows = parent.panels(sites, folds, thresholds, scale, sign < 0)
                metrics = sweep(rows, quorum, missing, sign, width, plan["bias_checkpoints_ticks"])
                previous = prior["rules"][label]["by_affected_channels"][str(width)][key]
                roles[key] = {"metrics": metrics, "comparison": reconcile(metrics, previous, plan["bias_checkpoints_ticks"])}
            output[str(width)] = roles
        rules[label] = {"quorum": quorum, "thresholds_ticks": thresholds, "by_shifted_channels": output}
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"], "sites": len(sites),
            "signal_ticks_per_unit": scale, "maximum_omissions": missing, "rules": rules}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh shared omissions study")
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
        require(path.read_bytes() == encoded(result), "byte-identical shared omissions replay")
    print(digest(path))


if __name__ == "__main__":
    main()
