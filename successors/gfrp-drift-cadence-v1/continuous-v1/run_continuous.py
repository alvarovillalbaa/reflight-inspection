"""Freeze and calculate the continuous drift schedule comparison."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

from envelopes import endpoints_curve, envelope, first_at_most, pack, value

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_cadence as parent
from run_cadence import claim, digest, encode, need, read
from pivots import all_pivots

METHOD = ("README.md", "protocol.json", "envelopes.py", "pivots.py", "run_continuous.py",
          "audit_continuous.py", "tests/test_continuous.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"


def bind():
    plan = read(HERE / "protocol.json")
    spec, allowance, profiles, _, _, method = parent.bind()
    base = HERE.parent.relative_to(parent.ROOT)
    receipt = base.parents[1] / "docs/results/2026/11-27/gfrp-drift-cadence-verification.json"
    pin = plan["parent_receipt_sha256"]
    need(digest(parent.ROOT / receipt) == pin, "prior cadence receipt pin")
    prior_receipt = read(parent.ROOT / receipt)
    need(prior_receipt["status"] == "PASS" and prior_receipt["study"] == spec["study"], "accepted parent receipt")
    pins = method["input_files_sha256"] | {str(receipt): pin}
    pin_map = {"freeze.json": plan["parent_freeze_sha256"], "results/study.json": plan["parent_study_sha256"]}
    for path, h in pin_map.items():
        need(prior_receipt["files_sha256"][str(base.relative_to(base.parents[1]) / path)] == h,
             "same parent evidence")
    marker = parent.admit(spec, method, plan["parent_freeze_sha256"])
    old = parent.recorded(marker, plan["parent_study_sha256"])
    pins.update({str(base / name): h for name, h in (method["files_sha256"] | pin_map).items()})
    pins[str(base / "results/first-attempt.json")] = digest(parent.ATTEMPT)
    freeze = {"study": plan["study"], "input_files_sha256": pins, "before_first_continuous_cadence": True,
              "files_sha256": {f: digest(HERE / f) for f in METHOD}}
    return plan, spec, allowance, profiles, old, freeze


def check_parent(curve, fixed, inverse):
    need(all(value(curve, Q(d) if d != "independent" else curve[-1].end) == Q(rate)
             for d, rate in fixed.items()), "all registered point rates")
    need(all(first_at_most(curve, Q(rate)) == (None if hit is None else Q(hit))
             for rate, hit in inverse.items()), "all registered inverse drift limits")


def restore_masks(spec, allowance, profiles, prior, end):
    bow = Q(spec["absolute_bow_mm"])
    pieces = {}
    alternatives = {}
    for name, (cycles, intervals) in profiles.items():
        pieces[name] = []
        alternatives[name] = {}
        for mask, row in enumerate(prior["raw_by_mask"][name]):
            common, floor = map(Q, (row["fixed"]["0"], row["fixed"]["independent"]))
            if row["curve"]["status"] == "unresolved":
                chosen = parent.previous.indices(mask)
                times = [Q(cycles[i] - cycles[0], spec["cycle_scale"]) for i in chosen]
                arms = all_pivots([intervals[i] for i in chosen], times, allowance, bow, end)
                curve = envelope(enumerate(arms))
                alternatives[name][str(mask)] = {"pivots": [pack(p) for p in arms], "rate": pack(curve)}
            else:
                curve = endpoints_curve(common, floor, allowance, end)
            check_parent(curve, row["fixed"], row["first_drift_at_or_below"])
            pieces[name].append(curve)
    return pieces, alternatives


def plan_curves(spec, by_mask, budget):
    result = []
    for plan in range(256):
        retained = sorted(parent.previous.retained_masks(plan, budget))
        candidates = [((name, mask), by_mask[name][mask])
                      for name in spec["matched_repeats"] for mask in retained]
        result.append(envelope(candidates))
    return result


def optimize_plans(schedules, issue):
    available = sorted(range(1 << issue), key=lambda m: (m.bit_length(), parent.previous.indices(m)))
    return [envelope(((mask, schedules[mask]) for mask in available if mask.bit_count() == count), largest=True)
            for count in range(issue + 1)]


def calculate(plan, spec, allowance, profiles, prior, pin):
    min_step = min(Q(b - a, spec["cycle_scale"]) for cycles, _ in profiles.values() for a, b in pairwise(cycles))
    end = 2 * Q(spec["absolute_bow_mm"]) / min_step
    pieces, alternatives = restore_masks(spec, allowance, profiles, prior, end)
    per_plan = {}
    optima = {}
    for k in spec["omission_budgets"]:
        loss = str(k)
        curves = plan_curves(spec, pieces, k)
        per_plan[loss] = [pack(p) for p in curves]
        optima[loss] = {}
        for issue in range(1, 9):
            name = str(issue)
            rows = optimize_plans(curves, issue)
            for count, curve in enumerate(rows):
                fixed = {d: by_loss[loss][name][count]["minimum"]
                         for d, by_loss in prior["fixed_common_by_issue"].items()}
                inverse = {r: by_loss[loss][name][count]["minimum"]
                           for r, by_loss in prior["inverse_common_by_issue"].items()}
                check_parent(curve, fixed, inverse)
            optima[loss][name] = [pack(p) for p in rows]
    return {"study": plan["study"], "freeze_sha256": pin, "saturation_drift_mm_per_cycle_scale": end,
            "cycle_scale": spec["cycle_scale"], "continuous_masks": alternatives,
            "worst_case_by_planned_mask": per_plan, "optimal_by_issue_and_count": optima}


def admit(plan, freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "pinned continuous cadence")
    return {"study": plan["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(ATTEMPT) == marker, "continuous attempt marker")
    need(digest(STUDY) == pin, "pinned continuous study")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, spec, allowance, profiles, prior, freeze = bind()
    if args.action == "seal":
        need(not ATTEMPT.exists(), "already attempted")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(plan, freeze, args.freeze_sha256)
    if args.action == "capture":
        ATTEMPT.parent.mkdir()
        claim(ATTEMPT, marker)
        claim(STUDY, calculate(plan, spec, allowance, profiles, prior, args.freeze_sha256))
    else:
        recorded(marker, args.study_sha256)
        need(STUDY.read_bytes() == encode(calculate(plan, spec, allowance, profiles, prior, args.freeze_sha256)),
             "byte-identical continuous cadence")
    print(digest(STUDY))


if __name__ == "__main__":
    main()
