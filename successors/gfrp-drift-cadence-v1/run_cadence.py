"""Freeze and replay the drift-aware GFRP image-cadence comparison."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

from drift_bounds import measure

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "gfrp-rate-cadence-v1"
sys.path.insert(0, str(PARENT))
import run_rate as previous
from run_rate import ROOT, claim, digest, encode, need, read

METHOD = ("README.md", "protocol.json", "drift_bounds.py", "run_cadence.py",
          "audit_cadence.py", "tests/test_drift.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"


def producer_drift(plan):
    owner = Path("propulsion-durability")
    receipt = owner / "docs/results/2026/11-27/crack-front-bow-drift-verification.json"
    want = plan["producer_bow_drift_receipt_sha256"]
    need(digest(ROOT / receipt) == want, "producer drift receipt pin")
    report = read(ROOT / receipt)
    need(report["status"] == "PASS", "producer drift accepted")
    base = owner / "successors/crack-front-bow-drift-v1"
    pins = {str(receipt): want}
    payloads = []
    versions = ("ae05/crack-front-bow-drift/1.0.0", "ae05/crack-front-bow-drift-continuous/1.0.0")
    need(report["studies"] == list(versions), "same producer versions")
    for stage, version in zip((base, base / "continuous-v1"), versions, strict=True):
        for file in ("freeze.json", "results/study.json"):
            path = stage / file
            expected = report["files_sha256"][str(path.relative_to(owner))]
            need(digest(ROOT / path) == expected, "producer drift artifact pin")
            pins[str(path)] = expected
        freeze = read(ROOT / stage / "freeze.json")
        study = read(ROOT / stage / "results/study.json")
        need(freeze["study"] == study["study"] == version and
             study["freeze_sha256"] == pins[str(stage / "freeze.json")], "drift freeze closure")
        payloads.append(study)
    return payloads, pins


def bind():
    plan = read(HERE / "protocol.json")
    old_plan = read(PARENT / "protocol.json")
    need(old_plan["cycle_rate_scale"] == plan["cycle_scale"] and old_plan["projection"] == plan["projection"] and
         old_plan["specimens"] == plan["specimens"] and old_plan["matched_repeats"] == plan["matched_repeats"] and
         old_plan["omission_budgets"] == plan["omission_budgets"] and old_plan["primary_bow_mm"] == plan["absolute_bow_mm"],
         "same cohort, chronology units and image error domain")
    bound = previous.bind(old_plan)
    old, parent_pins = previous.lineage(Path("reflight-inspection"), "gfrp-rate-cadence",
                                        "ae07/gfrp-rate-cadence/1.0.0", plan["rate_cadence_receipt_sha256"])
    previous.pinned(old_plan, parent_pins[str((PARENT / "freeze.json").relative_to(ROOT))], bound[-1])
    pins = parent_pins | bound[-1]
    pins.update({str((PARENT / f).relative_to(ROOT)): h
                 for f, h in read(PARENT / "freeze.json")["files_sha256"].items()})
    producer, producer_pins = producer_drift(plan)
    pins.update(producer_pins)
    freeze = {"study": plan["study"], "before_first_drift_cadence": True, "input_files_sha256": pins,
              "files_sha256": {f: digest(HERE / f) for f in METHOD}}
    return plan, bound[0], bound[1], old, producer, freeze


def verify_parent_controls(plan, allowance, profiles, old, producer, masks):
    drift, curves = producer
    need(drift["cycle_scale"] == plan["cycle_scale"] and
         Q(drift["single_image_contrast_error_mm2_per_mm_bow"]) == allowance, "producer comparison units")
    for name, (cycles, _) in profiles.items():
        parent_drift = drift["specimens"][name][plan["projection"]]
        parent_curve = curves["specimens"][name][plan["projection"]]
        full = masks[name][255]
        need(cycles == old["cycles"][name] == parent_drift["cycles"] and parent_curve["interpolating_pivot"] is not None,
             "same lineage full checkpoint sequence and certified producer curve")
        need(all(value == Q(parent_drift["at_drift"][d]["minimum"]) for d, value in full["fixed"].items()),
             "full-mask producer rate parity")
        start, floor = (Q(parent_curve[field]) for field in ("zero_drift_rate", "independent_bow_rate"))
        need(full["curve"]["status"] != "unresolved" and (full["fixed"]["0"], full["fixed"]["independent"]) == (start, floor),
             "certified full-mask envelope parity")
        for r, value in full["first_drift_at_or_below"].items():
            expected = None if Q(r) < floor else max(Q(0), (start - Q(r)) / allowance)
            need(value == expected, "producer continuous inverse parity")


def restore_infinity(cards, infinity):
    for issues in cards.values():
        for rows in issues.values():
            for card in rows:
                if card["minimum"] == infinity:
                    card["minimum"] = None
    return cards


def calculate(plan, allowance, profiles, old, producer, pin):
    bow = Q(plan["absolute_bow_mm"])
    scale = plan["cycle_scale"]
    drift_values = plan["fixed_drift_mm_per_cycle_scale"]
    targets = plan["strict_targets_mm2_per_cycle_scale"]
    masks = {}
    for name, (cycles, intervals) in profiles.items():
        known = old["raw_by_mask"][name]
        table = []
        for mask, prior in enumerate(known):
            take = previous.indices(mask)
            positions = [Q(cycles[i] - cycles[0], scale) for i in take]
            chosen = [intervals[i] for i in take]
            common = Q(prior["margins"]["0"][1])
            independent = Q(prior["margins"][str(bow)][1])
            need(0 <= independent <= common, "nested independent and zero-drift rates")
            table.append(measure(chosen, positions, allowance, bow, common, independent, drift_values, targets))
        need(len(table) == 256, "complete subset roster")
        masks[name] = table
    verify_parent_controls(plan, allowance, profiles, old, producer, masks)

    def minimum_spacing():
        return min(Q(b - a, scale) for cycles, _ in profiles.values() for a, b in pairwise(cycles))

    # Every finite drift threshold is at most the box-saturation drift.
    infinity = 2 * bow / minimum_spacing() + 1

    def inverse(row, label):
        value = row["first_drift_at_or_below"][label]
        return infinity if value is None else value

    fixed = {d: previous.common_frontier(plan, masks, lambda row: row["fixed"][d], True)
             for d in drift_values}
    inverse_frontier = {
        r: restore_infinity(previous.common_frontier(plan, masks, lambda row: inverse(row, r), True), infinity)
        for r in targets
    }
    need(encode(fixed["independent"]) == encode(old["primary_common_by_issue"]["rate"]),
         "all independent-bow schedule controls")
    return {"study": plan["study"], "freeze_sha256": pin, "allowance_mm2_per_mm": allowance,
            "cycle_scale": scale, "cycles": {name: val[0] for name, val in profiles.items()},
            "raw_by_mask": masks, "fixed_common_by_issue": fixed, "inverse_common_by_issue": inverse_frontier}


def admit(plan, freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "pinned drift cadence method")
    return {"study": plan["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, study_pin):
    need(read(ATTEMPT) == marker, "first attempt marker")
    need(digest(STUDY) == study_pin, "pinned drift cadence study")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, allowance, profiles, old, producer, freeze = bind()
    if args.action == "seal":
        need(not ATTEMPT.exists(), "version already attempted")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(plan, freeze, args.freeze_sha256)
    if args.action == "capture":
        ATTEMPT.parent.mkdir()
        claim(ATTEMPT, marker)
        claim(STUDY, calculate(plan, allowance, profiles, old, producer, args.freeze_sha256))
    else:
        recorded(marker, args.study_sha256)
        need(STUDY.read_bytes() == encode(calculate(plan, allowance, profiles, old, producer, args.freeze_sha256)),
             "byte-identical drift cadence replay")
    print(digest(STUDY))


if __name__ == "__main__":
    main()
