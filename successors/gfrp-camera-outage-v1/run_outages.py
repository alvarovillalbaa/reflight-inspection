"""Bind and replay the continuous GFRP camera-outage schedule comparison."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

from outages import at, best_plans, ordinals, plan_curve

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-drift-cadence-v1") / "continuous-v1"
RECEIPT = OWNER / "docs/results/2026/11-27/gfrp-continuous-cadence-verification.json"
METHOD = ("README.md", "protocol.json", "outages.py", "run_outages.py", "audit_outages.py",
          "tests/test_outages.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_continuous as previous
from run_continuous import claim, digest, encode, need, read


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned continuous cadence receipt")
    verified = read(RECEIPT)
    pins = verified["files_sha256"]
    need(verified["status"] == "PASS" and all(digest(OWNER / path) == sha for path, sha in pins.items()),
         "unchanged continuous cadence artifacts")
    old_plan, spec, allowance, profiles, discrete, old_freeze = previous.bind()
    directory = PARENT.relative_to(OWNER).as_posix()
    marker = previous.admit(old_plan, old_freeze, pins[f"{directory}/freeze.json"])
    continuous = previous.recorded(marker, pins[f"{directory}/results/study.json"])
    target = plan["strict_target_mm2_per_cycle_scale"]
    need(plan["matched_repeats"] == spec["matched_repeats"] and
         plan["cycle_scale"] == spec["cycle_scale"] == continuous["cycle_scale"] and
         plan["maximum_outage_intervals"] == spec["omission_budgets"][1:] and
         target in spec["strict_targets_mm2_per_cycle_scale"],
         "same matched specimens, inverse target and cycle scale")
    cycles = {name: discrete["cycles"][name] for name in plan["matched_repeats"]}
    need(all(times == profiles[name][0] and len(times) == 8 and all(a < b for a, b in pairwise(times))
             for name, times in cycles.items()), "ordered measured cycles for both specimens")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pins[f"{directory}/results/study.json"],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return (plan, cycles, discrete, continuous, allowance), freeze


def execute(context, marker):
    plan, cycles, discrete, previous_curves, _ = context
    target = plan["strict_target_mm2_per_cycle_scale"]
    onsets = {}
    for name in cycles:
        thresholds = [row["first_drift_at_or_below"][target] for row in discrete["raw_by_mask"][name]]
        onsets[name] = [None if d is None else Q(d) for d in thresholds]
    largest_issue = len(next(iter(cycles.values())))
    before = discrete["inverse_common_by_issue"][target]
    by_mask = {}
    best = {}
    comparisons = {}
    for budget in plan["maximum_outage_intervals"]:
        label = str(budget)
        curves = [plan_curve(cycles, onsets, mask, budget) for mask in range(1 << largest_issue)]
        by_mask[label] = curves
        best[label] = {}
        for issue in range(1, largest_issue + 1):
            rows = [best_plans(curves, issue, count) for count in range(issue + 1)]
            for count, curve in enumerate(rows):
                zero_span = next((d for d, w, _ in curve if w == 0), None)
                expected = before[label][str(issue)][count]["minimum"]
                if expected is not None:
                    expected = Q(expected)
                need(zero_span == expected, "point outages reproduce arbitrary omissions")
            best[label][str(issue)] = rows
        cap = Q(previous_curves["saturation_drift_mm_per_cycle_scale"])
        comparisons[label] = {}
        for drift in plan["comparison_drifts_mm_per_cycle_scale"]:
            d = cap if drift == "independent" else Q(drift)
            rows = []
            for curve in best[label][str(largest_issue)]:
                _, width, mask = at(curve, d)
                _, _, specimen, lost, windows = at(curves[mask], d)
                rows.append({"first_failing_duration_cycles": width, "planned_mask": mask,
                             "scheduled_ordinals": [i + 1 for i in ordinals(mask)], "limiting_repeat": specimen,
                             "lost_mask": lost, "blackout_intervals_cycles": windows})
            comparisons[label][drift] = rows
    return marker | {"status": "PASS", "target_mm2_per_cycle_scale": Q(target),
                     "cycle_scale": plan["cycle_scale"], "cycles": cycles,
                     "drift_saturation": previous_curves["saturation_drift_mm_per_cycle_scale"],
                     "by_planned_mask": by_mask, "optimal_by_issue_and_count": best,
                     "last_issue_comparisons": comparisons}


def admission(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned camera outage experiment")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(digest(path) == pin and read(OUT / "first-attempt.json") == marker, "pinned camera outage capture")
    return read(path)


def cli(actions=False):
    parser = argparse.ArgumentParser(description=__doc__)
    if actions:
        parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256", required=not actions)
    parser.add_argument("--study-sha256", required=not actions)
    return parser.parse_args()


if __name__ == "__main__":
    args = cli(actions=True)
    context, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh camera outage trial")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
    else:
        marker = admission(freeze, args.freeze_sha256)
        if args.action == "capture":
            OUT.mkdir()
            claim(OUT / "first-attempt.json", marker)
            claim(OUT / "study.json", execute(context, marker))
        else:
            result = recorded(marker, args.study_sha256)
            need(encode(result) == encode(execute(context, marker)), "byte-identical outage replay")
        print(digest(OUT / "study.json"))
