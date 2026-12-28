"""Check every reference workload bound and read back literal calibrations."""

from fractions import Fraction
from functools import reduce
from hashlib import sha256
from itertools import combinations, pairwise, product
from operator import and_

from audit_shared_certificate import deficits
from run_reference_certificate import METRICS, PPM, add, columns_for, encoded, lane, profiles, require, shared


def inverse_profiles(column, radius, negate):
    low, high = 1/(1+radius), 1/(1-radius)
    events = {low, high}
    for raw, cuts in column:
        events.update(x for t in cuts if t and low <= (x := raw/t) <= high)
    ordered = sorted(events)
    samples = (*ordered, *((a+b)/2 for a, b in pairwise(ordered)))
    return {tuple(lane(raw > u*cuts[j] for raw, cuts in column) ^ negate for j in range(4)) for u in samples}


def constrain(reference, shift, radius, offset):
    if reference == 0:
        require(abs(shift) <= offset, "admissible zero-input reference")
        return -radius, radius
    lo = max(-radius, Fraction(shift-offset, reference))
    hi = min(radius, Fraction(shift+offset, reference))
    require(lo <= hi, "admissible reference shift")
    return lo, hi


def decision(channels, missing, quorums, reference, radius, offset, budget):
    """Exhaust possible vote counts using received signals and reference shifts."""
    data = [(u-shift-reference, shift, cuts, constrain(reference, shift, radius, offset))
            for u, shift, cuts in channels]
    decisions = []
    for arm, quorum in enumerate(quorums):
        states = {(0, 0)}
        for centered, shift, cuts, gains in data:
            cut = cuts[arm]-reference
            ratios = [centered/(1+g) for g in gains]
            choices = set()
            if not shift:
                choices.add((0, int(centered > cut)))
            if min(ratios) <= cut:
                choices.add((1, 0))
            if max(ratios) > cut:
                choices.add((1, 1))
            states = {(used+fault, count+vote) for used, count in states for fault, vote in choices if used+fault <= budget}
        require(states, "reference fault budget is feasible")
        low, high = min(v for _, v in states), max(v for _, v in states) + missing
        decisions.append(1 if low >= quorum else -1 if high < quorum else 0)
    return decisions[0] if decisions[0] == decisions[1] else 0


def readback(panel, witness, reference, radius, offset, budget, omitted):
    sites, matrix, quorums = panel
    omitted_ch = set(witness["omitted"])
    fixed = {r["channel"]: (Fraction(r["gain"]), Fraction(r["offset_ticks"])) for r in witness["changes"]}
    require(len(omitted_ch) == omitted and len(fixed) == len(witness["changes"]) <= budget
            and not omitted_ch & fixed.keys() and omitted_ch.union(fixed) <= set(range(len(matrix[0])))
            and all(abs(g) <= radius and abs(b) <= offset and g*reference+b == 0 for g,b in fixed.values()),
            "admissible full-reference calibration witness")
    counts = dict.fromkeys(METRICS, 0)
    for site, row in zip(sites, matrix, strict=True):
        observed = []
        for ch, (raw, a, b) in enumerate(row):
            if ch not in omitted_ch:
                gain, bias = fixed.get(ch, (Fraction(0), Fraction(0)))
                observed.append(((1+gain)*raw+bias, gain*reference+bias, (a,b)))
        call = decision(observed, omitted, quorums, reference, radius, offset, budget)
        require(call in (0, 1 if site.flawed else -1), "witness preserves the nominal decision on a definite call")
        if not call:
            counts["total"] += 1
            counts["flawed" if site.flawed else "clean"] += 1
    require(all(counts[k] == witness[k] for k in METRICS), "literal workload matches attaining calibration")


def prove_bounds(columns, catalogs, absent, budget, mask, score, maxima):
    """Reject any excess via independent channel-by-channel prefix bounds."""
    all_channels = range(len(columns))
    contributions = [tuple(reduce(and_, word) for word in zip(*catalog, strict=True)) for catalog in catalogs]
    supports = prefixes = 0

    def bounded(review):
        return all((review & role).bit_count() <= count for role, count in zip(mask, maxima, strict=True))

    for dropped in combinations(all_channels, absent):
        present = [ch for ch in all_channels if ch not in dropped]
        for affected in combinations(present, budget):
            supports += 1
            fixed = add(*(columns[ch] for ch in present if ch not in affected))
            order = sorted(affected, key=lambda ch: len(catalogs[ch]))
            floors = [(0,)*4] * (len(order)+1)
            for i, ch in reversed(list(enumerate(order))):
                floors[i] = add(floors[i+1], contributions[ch])
            stack = [(0, fixed)]
            while stack:
                depth, partial = stack.pop()
                prefixes += 1
                if bounded(score(add(partial, floors[depth]))):
                    continue
                require(depth < len(order), "an attained profile contradicts a recorded upper bound")
                stack.extend((depth+1, add(partial, state)) for state in catalogs[order[depth]])
    return supports, prefixes


def controls():
    tests = 0
    col = ((Fraction(0), (0, 1, -1, 0)), (Fraction(5), (4, 5, 6, 7)),
           (Fraction(-5), (-4, -5, -6, -7)))
    for radius, negate in product((Fraction(0), Fraction(1, 5), Fraction(2, 5)), (0, 1, 32, 1024)):
        require(profiles(col, radius, negate).keys() == inverse_profiles(col, radius, negate), "strict and signed profiles")
        tests += 1
    require(decision([(11, 0, (10, 10))], 0, (1, 1), 0, Fraction(1, 5), 10, 1) == 0,
            "exact zero reference leaves gain ambiguity")
    require(decision([(11, 0, (10, 10))], 0, (1, 1), 10, Fraction(1, 5), 10, 1) == 1,
            "threshold reference protects the vote")
    require(decision([(15, 2, (10, 10)), (11, 0, (10, 10))], 0, (2, 2), 0, Fraction(1, 5), 10, 1) == 1,
            "nonzero shift consumes the single available fault")
    return {"profile_fixtures": tests, "full_reference_fixtures": 3}


def verify(plan, panel, earlier, offset, ticks_per_unit, marker, recorded):
    tests = controls()
    sites, matrix, quorums = panel
    missing = plan["exact_missing_channels"]
    signs, unit, guard, flaw, need = shared.prepare(panel, missing)
    negate = lane(sign == -1 for sign in signs)
    witness_count = supports = prefixes = profiles_checked = paired_readbacks = 0
    for level in plan["reference_signal_units"]:
        reference = level*ticks_per_unit
        for ppm in plan["gain_halfwidth_ppm"]:
            radius = Fraction(ppm, PPM)
            require(reference*radius <= offset, "full gain range fits under silent shifts")
            cols = columns_for(matrix, signs, reference, radius)
            catalogs = [inverse_profiles(col, radius, negate) for col in cols]
            fingerprint = sha256(encoded([sorted(values) for values in catalogs])).hexdigest()
            profiles_checked += len(catalogs)
            nominal = [tuple(lane(x > cuts[j] for x, cuts in col) ^ negate for j in range(4)) for col in cols]
            for budget in plan["affected_channel_budgets"]:
                key = f"{level}/{budget}/{ppm}"
                saved = recorded["checkpoints"][key]
                require(saved["profiles_sha256"] == fingerprint and saved["profile_counts"] == [len(s) for s in catalogs],
                        "reciprocal gain profile census matches")
                for witness in saved["maxima"].values():
                    readback(panel, witness, reference, radius, offset, budget, missing)
                    witness_count += 1
                n, visited = prove_bounds(nominal, catalogs, missing, budget, (guard, flaw, guard ^ flaw),
                                          lambda w: deficits(w, unit, guard, need, budget),
                                          [saved["maxima"][k][k] for k in METRICS])
                require(saved["supports"] == n, "all shared omissions and supports revisited")
                supports += n
                prefixes += visited
                previous = earlier["checkpoints"][f"{budget}/{ppm}"]["maxima"]["total"]
                shifts = {c["channel"]: (Fraction(c["gain"]), Fraction(c["offset_ticks"])) for c in previous["changes"]}
                for site, row in zip(sites, matrix, strict=True):
                    actual, silent = [], []
                    for ch, (x, *cuts) in enumerate(row):
                        if ch in previous["omitted"]:
                            continue
                        g, b = shifts.get(ch, (Fraction(0), Fraction(0)))
                        actual.append(((1+g)*x+b, g*reference+b, cuts))
                        silent.append(((1+g)*x-g*reference, Fraction(0), cuts))
                    full = decision(actual, missing, quorums, reference, radius, offset, budget)
                    null = decision(silent, missing, quorums, reference, radius, offset, budget)
                    require(null == 0 or null == full == (1 if site.flawed else -1), "silent references dominate real shifts")
                    paired_readbacks += 1
    return {"status": "PASS", "controls": tests, "supports": supports, "prefixes": prefixes,
            "profile_catalogs": profiles_checked, "literal_witnesses": witness_count,
            "original_and_silent_reference_pairs": paired_readbacks}
