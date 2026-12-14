"""Verify delayed attempt budgets using a Boolean information-state proof."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache
from itertools import product

from audit_adaptive import decisions, fixed, onsets_for
from run_adaptive import need


def audit_clock(calendars, delay):
    return tuple(tuple(frozenset(i for i, t in enumerate(row[:j]) if t+delay <= row[j])
                       for j in range(len(row))) for row in calendars)


def flag_visibility(tried, visible):
    return sum(1 << i for i in visible if tried & (1 << i))


def verify_budget(clock, issue, losses, good, lower, upper):
    worlds = tuple((row, failure) for row in range(len(clock)) for failure in range(1 << issue)
                   if failure.bit_count() <= losses)
    if lower == upper:
        # A fixed mask is feasible at the immediate optimum, or even trying everything is infeasible.
        return lower

    @cache
    def wins(epoch, tried, possible, budget):
        if all(good[tried & ~lost] for _, lost in possible):
            return True
        if epoch == issue:
            return False
        groups = defaultdict(list)
        for repeat, lost in possible:
            arrived = flag_visibility(tried, clock[repeat][epoch])
            groups[arrived, lost & arrived].append((repeat, lost))
        for known in groups.values():
            state = tuple(known)
            if wins(epoch+1, tried, state, budget):
                continue
            if budget and wins(epoch+1, tried | (1 << epoch), state, budget-1):
                continue
            return False
        return True

    value = next((k for k in range(lower, upper+1) if wins(0, 0, worlds, k)), None)
    need(value is not None, "predetermined upper bound remains attainable under latency")
    return value


def audit_policy(rows, clock, good, best, counts):
    horizon = len(clock[0])
    roster = [(s, lost) for s in range(len(clock)) for lost in range(1 << horizon) if lost.bit_count() <= 1]
    need([tuple(row[:2]) for row in rows] == roster, "every calendar and one-loss pattern appears")
    actions = {}
    worst = 0
    for repeat, lost, tried, kept in rows:
        need(0 <= tried < 1 << horizon and kept == tried & ~lost and good[kept], "eventual retained image certificate")
        observed = []
        prior = 0
        for i in range(horizon):
            arrived = flag_visibility(prior, clock[repeat][i])
            observed.append((arrived, arrived & lost))
            state = (i, prior, tuple(observed))
            chosen = bool(tried & (1 << i))
            need(actions.setdefault(state, chosen) == chosen, "one acquisition choice per observable history")
            if chosen:
                prior |= 1 << i
        worst = max(worst, tried.bit_count())
        counts["terminal_worlds_verified"] += 1
    need(worst == best, "policy attains the minimal worst-case budget")


def audit(previous, context, archived, saved, marker):
    _, cycles, raw, continuous, allowance = context
    calendars = tuple(cycles[name] for name in previous["matched_repeats"])
    horizon = len(calendars[0])
    cap = Q(continuous["saturation_drift_mm_per_cycle_scale"])
    target = Q(previous["strict_target_mm2_per_100000_cycles"])
    per_repeat = onsets_for(cycles, raw, continuous, allowance, target)
    joint = [min((v[i] for v in per_repeat.values() if v[i] is not None), default=None) for i in range(1 << horizon)]
    cuts = sorted({q for q in joint if q is not None})
    gaps = sorted({row[j]-row[i] for row in calendars for i in range(horizon) for j in range(i+1, horizon)})
    need(all(saved[k] == v for k, v in marker.items()) and saved["cycles"] == cycles
         and saved["calendar_order"] == previous["matched_repeats"] and Q(saved["independent_bow_at"]) == cap
         and list(map(Q, saved["drift_starts"])) == cuts == [Q(r["from_drift"]) for r in archived["steps"]]
         and [r["through_cycles"] for r in saved["latency_classes"]] == [*gaps, None], "complete physical clock and drift grid")
    need([None if x is None else Q(x) for x in archived["joint_first_failing_drift"]] == joint,
         "both repeats' independently computed rate onsets")
    counts = Counter()
    controls = []
    for drift, step in zip(cuts, archived["steps"], strict=True):
        good = tuple(q is None or drift < q for q in joint)
        bounds = []
        for issue in range(1, horizon+1):
            instant = decisions(issue, good)
            pair = []
            for loss, former in zip(previous["loss_budgets"], step["by_issue"][issue-1], strict=True):
                lo, hi = instant(loss), fixed(issue, loss, good)
                need(former["adaptive"] == lo and former["fixed"] == (list(hi[:3]) if hi else None),
                     "independent exact immediate and fixed comparators")
                pair.append((lo[0] if lo else None, hi[0] if hi else None))
                counts["inherited_comparators_verified"] += 1
            bounds.append(pair)
        controls.append((good, bounds))

    for delay, record in zip([*gaps, gaps[-1]+1], saved["latency_classes"], strict=True):
        clock = audit_clock(calendars, delay)
        for (good, bounds), by_issue in zip(controls, record["attempts"], strict=True):
            for issue, (optima, entries) in enumerate(zip(by_issue, bounds, strict=True), 1):
                for loss, value, (lower, upper) in zip(previous["loss_budgets"], optima, entries, strict=True):
                    expected = verify_budget(clock, issue, loss, good, lower, upper)
                    need(value == expected and (delay != gaps[0] or value == lower)
                         and (delay <= gaps[-1] or value == upper), "minimal attempts with this information and deadline")
                    counts["latency_budget_roles_verified"] += 1
        audit_policy(record["independent_one_loss_policy"], clock, controls[-1][0], record["attempts"][-1][-1][1], counts)
    return {"status": "PASS", **counts, "latency_classes": len(gaps)+1, "joint_drift_regimes": len(cuts)}
