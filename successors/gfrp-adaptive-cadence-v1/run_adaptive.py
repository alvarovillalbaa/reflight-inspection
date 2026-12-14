"""Optimize causal image attempts on exact inherited drift breakpoints."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-camera-outage-v1")
sys.path.insert(0, str(PARENT))
import run_outages as previous
from run_outages import claim, digest, encode, need, ordinals, read

RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-camera-outage-verification.json"
STUDY = HERE / "results/study.json"
FIRST = HERE / "results/first-attempt.json"
FREEZE = HERE / "freeze.json"
FILES = ("README.md", "protocol.json", "run_adaptive.py", "audit_adaptive.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["outage_receipt_sha256"], "pinned blackout receipt")
    receipt = read(RECEIPT)
    paths = receipt["files_sha256"]
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in paths.items()), "unchanged blackout evidence")
    context, upstream = previous.bind()
    prefix = f"successors/{PARENT.name}/"
    saved = previous.recorded(previous.admission(upstream, paths[prefix + "freeze.json"]),
                              paths[prefix + "results/study.json"])
    blackout = context[0]
    need(plan["matched_repeats"] == blackout["matched_repeats"] and
         plan["strict_target_mm2_per_100000_cycles"] == blackout["strict_target_mm2_per_cycle_scale"] and
         plan["comparison_drifts_mm_per_100000_cycles"] == blackout["comparison_drifts_mm_per_cycle_scale"] and
         plan["loss_budgets"] == [0] + blackout["maximum_outage_intervals"], "registered loss and drift controls")
    method = {"study": plan["study"], "outage_receipt_sha256": plan["outage_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, context, saved, method


def joint_onsets(raw, names, target):
    results = []
    for copies in zip(*(raw["raw_by_mask"][name] for name in names), strict=True):
        losses = [row["first_drift_at_or_below"][target] for row in copies]
        results.append(min((Q(v) for v in losses if v is not None), default=None))
    return results


def fixed_options(issue, limit, good):
    options = []
    for mask in range(1 << issue):
        frames = ordinals(mask)
        if not all(good[mask ^ sum(1 << i for i in lost)]
                   for k in range(min(limit, len(frames)) + 1) for lost in combinations(frames, k)):
            continue
        prefix = 0
        for used, i in enumerate(frames, 1):
            prefix |= 1 << i
            if good[prefix]:
                options.append((len(frames), used, i + 1, frames, mask))
                break
    return min(options, default=None)


class Causal:
    def __init__(self, issue, good):
        self.issue = issue
        self.good = good
        self.impossible = issue + 1
        self.worst = cache(self.worst)
        self.clean = cache(self.clean)

    def worst(self, i, mask, losses):
        if self.good[mask]:
            return 0
        if i == self.issue:
            return self.impossible
        success = self.worst(i + 1, mask | (1 << i), losses)
        failure = self.worst(i + 1, mask, losses - 1) if losses else 0
        return min(self.worst(i + 1, mask, losses), 1 + max(success, failure))

    def clean(self, i, mask, losses, budget):
        """Find the best clean branch with a certified budget on all branches."""
        if self.good[mask]:
            return 0, mask.bit_length(), None
        candidates = []
        for frame in range(i, self.issue):
            after = frame + 1
            received = mask | (1 << frame)
            if self.worst(after, received, losses) >= budget:
                continue
            if losses and self.worst(after, mask, losses - 1) >= budget:
                continue
            count, last, _ = self.clean(after, received, losses, budget - 1)
            candidates.append((count + 1, last, frame))
        return min(candidates)

    def tree(self, i, mask, losses, budget):
        _, _, frame = self.clean(i, mask, losses, budget)
        if frame is None:
            return {"retained_mask": mask}
        after = frame + 1
        result = {"attempt_ordinal": after, "received": self.tree(after, mask | (1 << frame), losses, budget - 1)}
        if losses:
            result["missing"] = self.tree(after, mask, losses - 1, budget - 1)
        return result


def evaluate(plan, context, old, marker):
    _, cycles, raw, continuous, _ = context
    horizon = len(next(iter(cycles.values())))
    onsets = joint_onsets(raw, cycles, plan["strict_target_mm2_per_100000_cycles"])
    cap = Q(continuous["saturation_drift_mm_per_cycle_scale"])
    need(len(onsets) == 1 << horizon and onsets[0] == 0 and
         all(x is None or 0 <= x <= cap for x in onsets), "complete finite rate decision changes")
    checkpoints = {name: cap if name == "independent" else Q(name) for name in plan["comparison_drifts_mm_per_100000_cycles"]}
    cuts = sorted({d for d in onsets if d is not None})
    comparison = {}
    steps = []
    for drift in sorted(set(cuts) | set(checkpoints.values())):
        good = tuple(x is None or drift < x for x in onsets)
        need(all(not ready or all(good[m | (1 << i)] for i in range(horizon)) for m, ready in enumerate(good)),
             "certificate persists when a frame is added")
        by_issue = []
        for issue in range(1, horizon + 1):
            engine = Causal(issue, good)
            rows = []
            if issue == horizon:
                witnesses = []
            for losses in plan["loss_budgets"]:
                bound = engine.worst(0, 0, losses)
                fixed = fixed_options(issue, losses, good)
                adaptive = None if bound == engine.impossible else [bound, *engine.clean(0, 0, losses, bound)[:2]]
                if fixed is not None:
                    need(adaptive is not None and adaptive[0] <= fixed[0], "causal problem includes fixed schedules")
                rows.append({"adaptive": adaptive, "fixed": None if fixed is None else list(fixed[:3])})
                if issue == horizon and drift in checkpoints.values():
                    witnesses.append({"adaptive": None if adaptive is None else engine.tree(0, 0, losses, bound),
                                      "fixed_mask": None if fixed is None else fixed[-1]})
            by_issue.append(rows)
        if drift in cuts:
            steps.append({"from_drift": drift, "by_issue": by_issue})
        for name, point in checkpoints.items():
            if drift == point:
                comparison[name] = {"drift": drift, "decision": by_issue[-1], "witnesses": witnesses}
    return marker | {"cycles": old["cycles"], "saturation_drift": cap, "joint_first_failing_drift": onsets,
                     "steps": steps, "checkpoints": comparison}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, context, old, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh adaptive comparison")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == method, "pinned adaptive method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(FIRST, marker)
        claim(STUDY, evaluate(plan, context, old, marker))
        print(digest(STUDY))
        return
    need(read(FIRST) == marker and digest(STUDY) == args.study_sha256, "pinned first adaptive capture")
    if args.action == "replay":
        need(STUDY.read_bytes() == encode(evaluate(plan, context, old, marker)), "byte-identical adaptive comparison")
        print(digest(STUDY))
    else:
        from audit_adaptive import audit
        out = audit(plan, context, old, read(STUDY), marker)
        sys.stdout.buffer.write(encode(out | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
