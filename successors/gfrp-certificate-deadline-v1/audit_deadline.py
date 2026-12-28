"""Verify readiness deadlines by independently checking Boolean policy budgets."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache

from audit_adaptive import onsets_for
from audit_latency import audit_clock, flag_visibility
from run_adaptive import need


def fixed_budget(horizon, worlds, eligible, good):
    terminal = {eligible[s] & ~lost for s,lost in worlds}
    fixed = [mask.bit_count() for mask in range(1 << horizon)
             if all(good[mask & ready] for ready in terminal)]
    return min(fixed, default=None)


def smallest_budget(clock, worlds, eligible, good, lower, upper):
    if lower == upper or upper is None:
        return upper
    horizon = len(clock[0])

    @cache
    def wins(ordinal, attempted, possible, budget):
        if all(good[attempted & eligible[s] & ~lost] for s,lost in possible):
            return True
        if ordinal == horizon or budget == 0:
            return False
        groups = defaultdict(list)
        for s, lost in possible:
            arrived = flag_visibility(attempted, clock[s][ordinal])
            groups[arrived, arrived & lost].append((s, lost))
        for group in groups.values():
            state = tuple(group)
            if not (wins(ordinal+1, attempted, state, budget)
                    or wins(ordinal+1, attempted | (1 << ordinal), state, budget-1)):
                return False
        return True

    best = next((b for b in range(lower, upper+1) if wins(0, 0, worlds, b)), None)
    wins.cache_clear()
    need(best is not None, "winning fixed budget is also adaptive")
    return best


def inspect_policy(rows, worlds, clock, eligible, good, expected):
    need([tuple(row[:2]) for row in rows] == list(worlds), "complete calendar/loss witness roster")
    horizon = len(clock[0])
    actions = {}
    worst = 0
    for specimen, lost, tried, delivered in rows:
        need(0 <= tried < 1 << horizon and delivered == tried & ~lost & eligible[specimen]
             and good[delivered], "same delivered certificate by the deadline")
        flags = []
        prior = 0
        for i in range(horizon):
            arrived = flag_visibility(prior, clock[specimen][i])
            flags.append((arrived, arrived & lost))
            key = i, prior, tuple(flags)
            taking = bool(tried & (1 << i))
            need(actions.setdefault(key, taking) == taking, "causal identical histories choose the same action")
            if taking:
                prior |= 1 << i
        worst = max(worst, tried.bit_count())
    need(worst == expected, "witness attains the optimal attempt count")


def audit(plan, previous, context, immediate, old, study, marker):
    _, cycles, raw, continuous, allowance = context
    names = previous["matched_repeats"]
    calendars = tuple(cycles[name] for name in names)
    horizon = len(calendars[0])
    losses = previous["loss_budgets"]
    result_by_repeat = onsets_for(cycles, raw, continuous, allowance, Q(previous["strict_target_mm2_per_100000_cycles"]))
    joint = [min((v[i] for v in result_by_repeat.values() if v[i] is not None), default=None) for i in range(1 << horizon)]
    drift = sorted({q for q in joint if q is not None})
    need(joint == [Q(x) if x is not None else None for x in immediate["joint_first_failing_drift"]]
         and drift == list(map(Q, old["drift_starts"])), "independently reconstructed joint evidence threshold")
    clock_cutoffs = sorted({t-u for row in calendars for j,t in enumerate(row) for u in row[:j]})
    delivery_cutoffs = sorted({row[-1]-t for row in calendars for t in row})
    need(all(study[k] == v for k,v in marker.items())
         and study["cycles"] == cycles and study["calendar_order"] == names
         and horizon == plan["acquisition_opportunities"] and study["loss_budgets"] == losses
         and list(map(Q, study["drift_starts"])) == drift
         and [r["through_delay_cycles"] for r in study["latency_classes"]] == [*clock_cutoffs,None]
         and study["remaining_delay_through_cycles"] == [*delivery_cutoffs,None],
         "both complete source clocks and drift/loss grid")
    elapsed = [*delivery_cutoffs, delivery_cutoffs[-1]+1]
    ready = [tuple(sum(2**i for i,t in enumerate(row) if t+lag <= row[-1]) for row in calendars) for lag in elapsed]
    worlds = {loss: tuple((s,mask) for s in range(len(calendars)) for mask in range(1 << horizon)
                         if mask.bit_count() <= loss) for loss in losses}
    predicates = [tuple(q is None or d < q for q in joint) for d in drift]
    fixed = [[[fixed_budget(horizon, worlds[loss], eligible, good) for eligible in ready] for loss in losses]
             for good in predicates]
    need(study["fixed_attempts"] == fixed, "minimum predetermined masks for every terminal clock")
    counts = Counter()
    pairs = zip([*clock_cutoffs, clock_cutoffs[-1]+1], old["latency_classes"], study["latency_classes"], strict=True)
    for delay, former, actual in pairs:
        need(former["through_cycles"] == actual["through_delay_cycles"], "same frozen feedback class")
        clock = audit_clock(calendars, delay)
        for good, old_row, fixed_row, row in zip(predicates, former["attempts"], fixed, actual["attempts"], strict=True):
            for loss, bound, upper, values in zip(losses, old_row[-1], fixed_row, row, strict=True):
                need(values[0] == bound, "eventual arrival parity")
                for eligible, cap, value in zip(ready, upper, values, strict=True):
                    if cap is not None:
                        need(bound is not None and bound <= cap, "valid old lower and new fixed upper")
                    expected = cap if delay > clock_cutoffs[-1] else smallest_budget(
                        clock, worlds[loss], eligible, good, bound, cap)
                    need(value == expected, "independently feasible minimum attempts by certificate deadline")
                    counts["calendar_drift_loss_deadline_roles_verified"] += 1
        named = {"zero": 0, "independent": len(drift)-1}
        policies = actual["policies_at_eventual_budget"]
        need(set(policies) == {f"{name}:{loss}" for name,loss in plan["attaining_policy_roles"]},
             "all focal clock policies retained")
        for name, loss in plan["attaining_policy_roles"]:
            d, k = named[name], losses.index(loss)
            costs = actual["attempts"][d][k]
            i = max(i for i, cost in enumerate(costs) if cost == costs[0])
            proof = policies[f"{name}:{loss}"]
            need(proof["lag_through_cycles"] == elapsed[i], "last admissible lag at the eventual attempt budget")
            inspect_policy(proof["worlds"], worlds[loss], clock, ready[i], predicates[d], costs[0])
            counts["terminal_worlds_verified"] += len(worlds[loss])
            counts["policy_tables_verified"] += 1
    return {"status": "PASS", **counts, "fixed_roles_verified": len(drift)*len(losses)*len(ready),
            "acquisition_delay_classes": len(clock_cutoffs)+1, "readiness_classes": len(ready)}
