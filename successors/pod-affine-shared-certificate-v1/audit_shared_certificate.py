"""Audit the complete line profiles, referral extrema and literal witnesses."""

from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import product

from audit_workload import probes
from run_shared_certificate import (METRICS, PPM, WIDTH, cut_column, encoded, evaluate, lane, literal,
                                    prepare, prior, profiles, referrals, require)


@lru_cache(maxsize=40)
def segment_profiles(column, gain, offset, negate):
    """Use events along threshold segments and their immediate upper neighbors."""
    active = []
    base = [negate] * 4
    path = []
    for i, (raw, cuts) in enumerate(column):
        moving = []
        for j, t in enumerate(cuts):
            d = t - raw
            width = offset + gain * raw
            if d < -width:
                base[j] ^= 1 << (WIDTH*i)
            elif d < width:
                moving.append(t)
                active.append((raw, t.numerator, t.denominator, j, 1 << (WIDTH*i)))
        path.append((raw, moving))
    states = {}
    for multiplier, b in sorted(probes(path, 1-gain, 1+gain, offset)):
        words = base.copy()
        ties = [0] * 4
        x_num, x_den = multiplier.numerator * b.denominator, multiplier.denominator * b.denominator
        b_num = b.numerator * multiplier.denominator
        for raw, t_num, t_den, j, bit in active:
            diff = (x_num*raw+b_num)*t_den - t_num*x_den
            if diff > 0:
                words[j] ^= bit
            elif diff == 0:
                ties[j] ^= bit
        states.setdefault(tuple(words), (multiplier-1, b))
        if b < offset and any(ties):
            nxt = min([Fraction(offset), *(c for y, num, den, _, _ in active
                                           if (c := Fraction(num, den)-multiplier*y) > b)])
            states.setdefault(tuple(a ^ z for a, z in zip(words, ties, strict=True)), (multiplier-1, (b+nxt)/2))
    return states


def geometry(column, gain, offset, negate):
    return segment_profiles(tuple(column), gain, offset, negate)


def deficits(words, unit, guard, need, budget):
    review = 0
    for j, required in enumerate(need):
        fail_protected = guard + required - unit - words[2*j+1]
        fail_ordinary = guard + required + (budget-1)*unit - words[2*j]
        review |= fail_protected & fail_ordinary & guard
    return review


def order(states, column):
    return sorted(states, key=lambda a: (sum(v.bit_count() for v in a), a))


def fixtures():
    checked = 0
    for k, need, protected, ordinary in product(range(4), range(1, 11), range(9), range(9)):
        if protected > ordinary:
            continue
        expected = 16 if max(protected, ordinary-k) < need else 0
        words = (ordinary, protected) * 2
        require(referrals(words, 1, 16, (need, need), k) == deficits(words, 1, 16, (need, need), k) == expected,
                "packed compare fixture")
        checked += 1
    examples = ([(2, (2, 1, 3, 2)), (4, (4, 3, 5, 4))], [(4, (3, 5, 3, 5)), (4, (3, 4, 4, 5))])
    count = 0
    for col, gain, mask in product(examples, (Fraction(0), Fraction(1, 4)), (0, 1, 32, 33)):
        a = profiles(col, gain, 1, mask)
        b = geometry(col, gain, 1, mask)
        require(a.keys() == b.keys(), "same fixture profiles")
        for cases in (a, b):
            require(all(literal(col, *point, mask) == words for words, point in cases.items()), "fixture witness readback")
        count += 1
    return {"packed_compare_fixtures": checked, "strict_geometry_fixtures": count}


def readback(panel, card, gain, offset, budget, missing):
    sites, matrix, quorums = panel
    absent = tuple(card["omitted"])
    changes = {r["channel"]: (Fraction(r["gain"]), Fraction(r["offset_ticks"])) for r in card["changes"]}
    require(len(set(absent)) == missing and len(changes) == len(card["changes"]) <= budget
            and not set(absent) & changes.keys() and set(absent).union(changes) <= set(range(len(matrix[0])))
            and all(abs(g) <= gain and abs(b) <= offset for g, b in changes.values()), "valid calibration witness")
    counts = dict.fromkeys(METRICS, 0)
    for site, row in zip(sites, matrix, strict=True):
        call = prior.decision(prior.observed(row, changes), absent, quorums, gain, offset, budget, False)
        require(call in (0, 1 if site.flawed else -1), "witness call agrees with complete source")
        if not call:
            counts["total"] += 1
            counts["flawed" if site.flawed else "clean"] += 1
    require(counts == {m: card[m] for m in METRICS}, "literal witness referral totals")


def verify(plan, panel, earlier, offset, marker, recorded):
    controls = fixtures()
    found = evaluate(plan, panel, earlier, offset, marker, geometry, deficits, order)
    signs, *_ = prepare(panel, plan["exact_missing_channels"])
    _, matrix, _ = panel
    negate = lane(sign == -1 for sign in signs)
    compared = nodes = groups = witness_count = 0
    for key, entry in recorded["checkpoints"].items():
        k, ppm = map(int, key.split("/"))
        gain = Fraction(ppm, PPM)
        check = found["checkpoints"][key]
        require(check["support_upper_sha256"] == entry["support_upper_sha256"]
                and check["corner_only_total_bounds"] == entry["corner_only_total_bounds"], "support-wise corner bound replay")
        compared += check["supports"]
        nodes += check["profile_nodes"]
        for metric, card in entry["maxima"].items():
            require(check["maxima"][metric][metric] == card[metric], "matching continuous-box maximum")
            readback(panel, card, gain, offset, k, plan["exact_missing_channels"])
            witness_count += 1
        for ch, group in entry["profiles"].items():
            column = cut_column(matrix, signs, int(ch), gain, offset)
            alt = geometry(column, gain, offset, negate)
            require(len(alt) == group["count"] and sha256(encoded(sorted(alt))).hexdigest() == group["sha256"],
                    "matching full channel profile catalog")
            groups += 1
    return {"status": "PASS", "support_bounds_compared": compared, "profile_catalogs_compared": groups,
            "audit_search_nodes": nodes, "literal_witnesses": witness_count, "controls": controls}
