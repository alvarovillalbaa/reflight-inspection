"""Compute minimax GFRP image attempts with fixed delivery latency."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from functools import cache
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("gfrp-adaptive-cadence-v1")
sys.path.insert(0, str(PRIOR))
import run_adaptive as parent
from run_adaptive import claim, digest, encode, need, read

RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-adaptive-cadence-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_latency.py", "audit_latency.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["adaptive_receipt_sha256"], "pinned adaptive receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and all(digest(OWNER.parent / p) == h for p, h in receipt["files_sha256"].items()), "verified two-owner inputs")
    previous, context, _, method = parent.bind()
    outcome = PRIOR / "results/study.json"
    need(digest(PRIOR / "freeze.json") == receipt["freeze_sha256"]
         and read(PRIOR / "freeze.json") == method and digest(outcome) == receipt["study_sha256"],
         "pinned immediate-feedback outcome")
    freeze = {"study": plan["study"], "adaptive_receipt_sha256": plan["adaptive_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, previous, context, read(outcome), freeze


def availability(calendars, latency):
    return tuple(tuple(sum(1 << i for i in range(j) if row[j]-row[i] >= latency)
                       for j in range(len(row))) for row in calendars)


class Observation:
    def __init__(self, calendars, horizon, losses):
        self.calendars = calendars
        self.horizon = horizon
        self.worlds = tuple((s, lost) for s in range(len(calendars)) for lost in range(1 << horizon)
                            if lost.bit_count() <= losses)
        self.all = (1 << len(self.worlds))-1
        self.split = cache(self.split)

    def split(self, i, attempted):
        groups = defaultdict(int)
        for index, (s, lost) in enumerate(self.worlds):
            arrived = self.calendars[s][i] & attempted
            groups[arrived, lost & arrived] |= 1 << index
        return tuple(groups.values())


class Planner:
    def __init__(self, observation, good):
        self.obs = observation
        self.fail = observation.horizon+1
        self.cost = cache(self.cost)
        self.ready = cache(self.ready)

        self.winning_worlds = tuple(sum(1 << index for index, (_, lost) in enumerate(observation.worlds)
                                        if good[mask & ~lost]) for mask in range(1 << observation.horizon))

    def ready(self, i, attempted, belief):
        if i == self.obs.horizon:
            return self.cost(i, attempted, belief)[0]
        return max(self.cost(i, attempted, belief & group)[0]
                   for group in self.obs.split(i, attempted) if belief & group)

    def cost(self, i, attempted, belief):
        if belief & ~self.winning_worlds[attempted] == 0:
            return 0, "stop"
        if i == self.obs.horizon:
            return self.fail, "fail"
        skip = self.ready(i+1, attempted, belief)
        take = min(self.fail, 1 + self.ready(i+1, attempted | (1 << i), belief))
        return (take, "attempt") if take <= skip else (skip, "skip")

    def minimum(self):
        value = self.ready(0, 0, self.obs.all)
        return None if value == self.fail else value

    def action_table(self):
        rows = []
        for index, (repeat, lost) in enumerate(self.obs.worlds):
            attempted, belief = 0, self.obs.all
            for i in range(self.obs.horizon):
                group = next(group for group in self.obs.split(i, attempted) if group & (1 << index))
                belief &= group
                _, action = self.cost(i, attempted, belief)
                if action == "stop":
                    break
                if action == "attempt":
                    attempted |= 1 << i
            rows.append([repeat, lost, attempted, attempted & ~lost])
        return rows


def evaluate(previous, cycles, archived, marker):
    calendars = tuple(tuple(cycles[name]) for name in previous["matched_repeats"])
    horizon = len(calendars[0])
    need(all(len(c) == horizon and sorted(set(c)) == list(c) for c in calendars), "strict common ordinal support")
    points = sorted({b-a for row in calendars for a, b in combinations(row, 2)})
    latencies = [*points, points[-1]+1]
    onsets = archived["joint_first_failing_drift"]
    cuts = [(Q(row["from_drift"]), row["by_issue"]) for row in archived["steps"]]
    tail = Q(archived["saturation_drift"])
    records = []
    for limit in latencies:
        maps = availability(calendars, limit)
        models = {(h, losses): Observation(maps, h, losses)
                  for h in range(1, horizon+1) for losses in previous["loss_budgets"]}
        all_drift = []
        independent = None
        for drift, reference in cuts:
            good = tuple(x is None or drift < Q(x) for x in onsets)
            by_issue = []
            for h, row in enumerate(reference, 1):
                values = []
                for loss, proof in zip(previous["loss_budgets"], row, strict=True):
                    lo = proof["adaptive"][0] if proof["adaptive"] else None
                    hi = proof["fixed"][0] if proof["fixed"] else None
                    solver = None
                    if lo == hi:
                        value = lo
                    else:
                        solver = Planner(models[h, loss], good)
                        value = solver.minimum()
                        need(lo <= value <= hi, "delayed optimum between immediate feedback and fixed cadence")
                    if limit == points[0]:
                        need(value == lo, "first latency class is immediate at every acquisition decision")
                    if drift == cuts[-1][0] and h == horizon and loss == 1:
                        need(drift <= tail and hi is not None, "same independent-bow checkpoint")
                        solver = solver or Planner(models[h, loss], good)
                        need(solver.minimum() == value, "attaining archived slow-drift-tail policy")
                        independent = solver.action_table()
                    values.append(value)
                by_issue.append(values)
            all_drift.append(by_issue)
        need(independent is not None, "one full witness for every latency class")
        records.append({"through_cycles": limit if limit <= points[-1] else None,
                        "attempts": all_drift, "independent_one_loss_policy": independent})
    return marker | {"calendar_order": previous["matched_repeats"], "cycles": cycles,
                     "independent_bow_at": tail, "drift_starts": [d for d, _ in cuts], "latency_classes": records}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    _, previous, context, archived, method = bind()
    cycles = context[1]
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh latency successor")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == method, "pinned feedback latency method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(previous, cycles, archived, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first latency capture")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(previous, cycles, archived, marker)), "byte-identical latency replay")
        print(args.study_sha256)
    else:
        from audit_latency import audit
        checked = audit(previous, context, archived, read(result), marker)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
