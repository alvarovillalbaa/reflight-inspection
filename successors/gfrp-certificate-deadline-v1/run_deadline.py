"""Compute exact attempt counts and post-acquisition waits for ready GFRP evidence."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-feedback-latency-v1")
sys.path.insert(0, str(PARENT))
import run_latency as latency
from run_latency import claim, digest, encode, need, read

RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-feedback-latency-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_deadline.py", "audit_deadline.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["latency_receipt_sha256"], "pinned latency receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and all(digest(OWNER.parent / p) == h for p, h in receipt["files_sha256"].items()), "verified prior sources")
    _, previous, context, immediate, old_method = latency.bind()
    outcome = PARENT / "results/study.json"
    need(read(PARENT / "freeze.json") == old_method and digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and digest(outcome) == receipt["study_sha256"], "pinned latency result and earlier study")
    method = {"study": plan["study"], "latency_receipt_sha256": plan["latency_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, previous, context, immediate, read(outcome), method


def readiness(calendars, wait_lag):
    return tuple(sum(1 << i for i,t in enumerate(row) if row[-1]-t >= wait_lag) for row in calendars)


def winning_masks(obs, ready, good):
    cohorts = defaultdict(int)
    for i, (specimen, lost) in enumerate(obs.worlds):
        cohorts[ready[specimen] & ~lost] |= 1 << i
    win = tuple(sum(group for kept, group in cohorts.items() if good[mask & kept])
                for mask in range(1 << obs.horizon))
    fixed = min((m.bit_count() for m,bits in enumerate(win) if bits == obs.all), default=None)
    return win, fixed


class DeadlinePlanner(latency.Planner):
    """Reuse the information-state recurrence with a deadline-specific goal mask."""

    def __init__(self, observation, winning):
        self.obs = observation
        self.fail = observation.horizon+1
        self.winning_worlds = winning
        self.cost = cache(self.cost)
        self.ready = cache(self.ready)

    def solve(self, deliver=None):
        value = self.minimum()
        rows = None
        if deliver is not None and value is not None:
            rows = [[s, lost, tried, mask & deliver[s]] for s,lost,tried,mask in self.action_table()]
        self.ready.cache_clear()
        self.cost.cache_clear()
        return value, rows


def evaluate(plan, previous, context, immediate, old, marker):
    cycles = context[1]
    names = previous["matched_repeats"]
    calendars = tuple(cycles[name] for name in names)
    horizon = plan["acquisition_opportunities"]
    need(all(len(c) == horizon and sorted(set(c)) == list(c) for c in calendars), "both complete source calendars")
    full = (1 << horizon)-1
    losses = previous["loss_budgets"]
    delays = [r["through_cycles"] for r in old["latency_classes"]]
    lag_ends = sorted({row[-1]-t for row in calendars for t in row})
    lags = [*lag_ends, lag_ends[-1]+1]
    due = [readiness(calendars, lag) for lag in lags]
    drift = list(map(Q, old["drift_starts"]))
    predicate = [tuple(q is None or d < Q(q) for q in immediate["joint_first_failing_drift"]) for d in drift]
    immediate_obs = {loss: latency.Observation(latency.availability(calendars, 0), horizon, loss) for loss in losses}
    certificates = [
        [[winning_masks(immediate_obs[loss], ready, good) for ready in due] for loss in losses]
        for good in predicate
    ]
    named = {"zero": 0, "independent": len(drift)-1}
    records = []
    for through, prev in zip(delays, old["latency_classes"], strict=True):
        clock = latency.availability(calendars, delays[-2]+1 if through is None else through)
        obs = {loss: latency.Observation(clock, horizon, loss) for loss in losses}
        grid = []
        for row, old_row in zip(certificates, prev["attempts"], strict=True):
            by_loss = []
            for loss, probes, lower in zip(losses, row, old_row[-1], strict=True):
                attempts = []
                for win, fixed in probes:
                    value = None
                    if fixed is not None:
                        need(lower is not None and lower <= fixed and win[full] == obs[loss].all,
                             "eventual arrival bound and feasible full mask")
                        value = fixed if lower == fixed or through is None else DeadlinePlanner(obs[loss], win).solve()[0]
                        need(value is not None and lower <= value <= fixed, "exact certified attempts between comparators")
                    attempts.append(value)
                need(attempts[0] == lower, "eventual delivery parity across both studies")
                need(all(b is None or (a is not None and a <= b) for a,b in zip(attempts, attempts[1:])),
                     "more remaining delay cannot improve certification")
                by_loss.append(attempts)
            grid.append(by_loss)
        witnesses = {}
        for name, loss in plan["attaining_policy_roles"]:
            d, k = named[name], losses.index(loss)
            costs = grid[d][k]
            need(costs[0] is not None, "registered focal setting has an eventual certificate")
            i = max(i for i, cost in enumerate(costs) if cost == costs[0])
            value, table = DeadlinePlanner(obs[loss], certificates[d][k][i][0]).solve(due[i])
            need(value == costs[0] and table is not None, "attaining action table at the tightest deadline")
            witnesses[f"{name}:{loss}"] = {"lag_through_cycles": lags[i], "worlds": table}
        records.append({"through_delay_cycles": through, "attempts": grid, "policies_at_eventual_budget": witnesses})
    return marker | {"calendar_order": names, "cycles": cycles, "drift_starts": drift, "loss_budgets": losses,
                     "remaining_delay_through_cycles": [*lag_ends,None], "latency_classes": records,
                     "fixed_attempts": [[[fixed for _,fixed in probes] for probes in row] for row in certificates]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, previous, context, immediate, old, method = bind()
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh certification deadline")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned certification method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, previous, context, immediate, old, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first certification result")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(plan, previous, context, immediate, old, marker)),
             "byte-identical certification replay")
        print(args.study_sha256)
    else:
        from audit_deadline import audit
        checked = audit(plan, previous, context, immediate, old, read(result), marker)
        sys.stdout.buffer.write(encode(checked | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
