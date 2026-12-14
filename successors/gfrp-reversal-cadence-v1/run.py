"""Versioned AE-07 consumer of the pinned GFRP contrast envelope."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path

from schedules import choices, first_erasing_omission, frontiers, omission_table, prefix_assessment, triples


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"
METHOD = ("README.md", "protocol.json", "run.py", "schedules.py", "audit.py", "tests/test_schedules.py")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    with path.open("xb") as output:
        output.write(encode(value))


def admit(plan):
    spec = plan["producer"]
    root = WORKSPACE / spec["repository"]
    receipt_path = root / spec["verification"]
    need(digest(receipt_path) == spec["verification_sha256"], "producer receipt pin")
    receipt = read(receipt_path)
    need(receipt["status"] == "PASS" and receipt["study"] == spec["study"], "producer identity and checks")
    pins = {str(Path(spec["repository"]) / spec["verification"]): spec["verification_sha256"]}
    for role in ("freeze", "artifact"):
        relative = spec[role]
        pin = receipt["files_sha256"][relative]
        need(digest(root / relative) == pin, f"producer {role} pin")
        pins[str(Path(spec["repository"]) / relative)] = pin
    source_freeze = read(root / spec["freeze"])
    data = read(root / spec["artifact"])
    need(source_freeze["study"] == data["study"] == spec["study"] and
         data["freeze_sha256"] == receipt["freeze_sha256"] == receipt["files_sha256"][spec["freeze"]],
         "producer freeze link")
    need(data["coordinate_rows"] == receipt["source"]["coordinate_rows"] and
         receipt["source"]["profiles"] == len(plan["specimens"])*plan["checkpoints_per_specimen"],
         "producer denominator")
    return data, pins


def freeze_record(plan):
    _, pins = admit(plan)
    return {"study": plan["study"], "before_first_omission_schedule_evaluation": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD},
            "producer_files_sha256": pins}


def verify(plan, freeze_pin):
    need(digest(FREEZE) == freeze_pin, "freeze pin")
    need(read(FREEZE) == freeze_record(plan), "frozen method and producer pins")


def checkpoints(plan, data):
    span = Q(plan["interior_span_mm"])
    scale = Q(data["single_image_contrast_error_mm2_per_mm_bow"])
    need(Q(data["interior_span_mm"]) == span and scale == span/4 and scale > 0,
         "producer curvature units")
    need(sorted(data["specimens"]) == plan["specimens"], "producer specimen roster")
    profiles = {}
    for name in plan["specimens"]:
        part = data["specimens"][name][plan["projection"]]
        cycles, intervals = [], []
        radius = Q(plan["shift_radius_mm"])
        for row in part["checkpoints"]:
            lo, s0 = map(Q, row["minimum"])
            hi, s1 = map(Q, row["maximum"])
            need(lo <= hi and -radius <= min(s0, s1) <= max(s0, s1) <= radius, "per-image contrast and shift")
            cycles.append(row["cycle"])
            intervals.append((lo, hi))
        need(len(cycles) == plan["checkpoints_per_specimen"] and cycles == sorted(set(cycles)), "strict chronology")
        full = Q(part["history_models"]["no_outer_then_center"]["selected"]["bow_mm"])
        profiles[name] = (cycles, intervals, full)
    return scale, profiles


def solve(plan, freeze_pin):
    data, bindings = admit(plan)
    scale, profiles = checkpoints(plan, data)
    count = plan["checkpoints_per_specimen"]
    allowed = plan["max_missing_counts"]
    budgets = list(map(Q, plan["bow_budgets_mm"]))
    primary = Q(plan["primary_bow_mm"])
    result, tables, choices_by_specimen = {}, {}, {}
    for name, (cycles, intervals, full) in profiles.items():
        candidates = triples(intervals, scale)
        rows, base = omission_table(count, candidates, allowed)
        need(base[-1][0] == full, "exact AE-05 whole-history threshold")
        score_table = [[mode["threshold_mm"] for mode in row] for row in rows]
        frontier = frontiers(score_table, count, allowed)
        decisions = choices(frontier, budgets)
        result[name] = {"cycles": cycles, "full_history_threshold_mm": full,
                        "triples": [{"ordinals": triple, "threshold_mm": threshold} for _, triple, threshold in candidates],
                        "subsets_by_mask": rows, "frontier": frontier, "smallest_certifying_masks": decisions,
                        "first_erasing_omissions_full_history": {
                            str(budget): first_erasing_omission(base, count, budget) for budget in budgets},
                        "full_schedule_prefix_at_primary_bow": [
                            prefix_assessment(score_table, (1 << count)-1, cycles, i, primary)
                            for i in range(len(allowed))]}
        tables[name] = score_table
        choices_by_specimen[name] = decisions

    repeats = plan["matched_repeats"]
    transfers = []
    for donor, recipient in permutations(repeats, 2):
        for budget in budgets:
            for i, q in enumerate(allowed):
                mask = choices_by_specimen[donor][str(budget)][i]
                recipient_score = None if mask is None else tables[recipient][mask][i]
                transfers.append({
                    "donor": donor, "recipient": recipient, "budget_mm": budget, "max_omissions": q,
                    "donor_mask": mask,
                    "donor_threshold_mm": None if mask is None else tables[donor][mask][i],
                    "recipient_threshold_mm": recipient_score,
                    "recipient_certifies": None if recipient_score is None else recipient_score > budget,
                    "recipient_prefix_at_primary_bow": (
                        prefix_assessment(tables[recipient], mask, profiles[recipient][0], i, primary)
                        if budget == primary and mask is not None else None),
                })

    common_table = [[min(tables[name][mask][i] for name in repeats) for i in range(len(allowed))]
                    for mask in range(1 << count)]
    common = frontiers(common_table, count, allowed)
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "producer_files_sha256": bindings,
            "source_coordinate_rows": data["coordinate_rows"], "image_error_mm2_per_mm_bow": scale,
            "max_missing_counts_by_column": allowed, "specimens": result, "nominal_repeat_transfer": transfers,
            "common_repeat_frontier": common, "common_repeat_smallest_certifying_masks": choices(common, budgets)}


def attempt_record(plan, freeze_pin):
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "status": "exclusive_first_capture"}


def replay_input(plan, freeze_pin, study_pin):
    verify(plan, freeze_pin)
    need(ATTEMPT.read_bytes() == encode(attempt_record(plan, freeze_pin)), "first attempt")
    need(digest(STUDY) == study_pin, "study pin")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    if args.action == "seal":
        need(not ATTEMPT.exists() and not STUDY.exists(), "study version already claimed")
        claim(FREEZE, freeze_record(plan))
        print(digest(FREEZE))
    elif args.action == "capture":
        verify(plan, args.freeze_sha256)
        need(not STUDY.exists(), "study version already captured")
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT, attempt_record(plan, args.freeze_sha256))
        claim(STUDY, solve(plan, args.freeze_sha256))
        print(digest(STUDY))
    else:
        replay_input(plan, args.freeze_sha256, args.study_sha256)
        need(STUDY.read_bytes() == encode(solve(plan, args.freeze_sha256)), "byte-identical replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
