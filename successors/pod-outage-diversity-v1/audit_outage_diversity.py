"""Reproduce the coverage bounds using independent counters and unions."""

from bisect import bisect_left
from functools import lru_cache
from itertools import combinations, product

from run_outage_diversity import LIMITS, count_at, require, rule_rows
from audit_coherent import read_literal
from audit_differential import tick_probes


@lru_cache(maxsize=8192)
def bounded_unions(profile):
    complete = 0
    for mask in profile:
        complete |= mask
    final = complete.bit_count()
    unions = {0}
    frontier = []
    for _ in LIMITS[:-1]:
        if not frontier or frontier[-1] < final:
            unions = {current | mask for current in unions for mask in profile}
        frontier.append(max(mask.bit_count() for mask in unions))
    return tuple(frontier + [final])


def independent_scores(rows, quorums, radii, labels):
    columns = [list(zip(*matrix, strict=True)) for matrix in rows]
    stride = len(columns[0]).bit_length() + 1
    unit = [1 << (i * stride) for i in range(len(labels))]
    all_units = sum(unit)
    high_bit = 1 << (stride - 1)
    guard = high_bit * all_units
    flaws = high_bit * sum(u for u, label in zip(unit, labels, strict=True) if label)
    clean = guard ^ flaws

    def tally(column, offset):
        return sum(u for u, margin in zip(unit, column, strict=True) if margin + offset > 0)

    states, nominal = [], []
    for a, b in zip(*columns, strict=True):
        nominal.append((tally(a, 0), tally(b, 0)))
        closest = {}
        probes = tick_probes(a, max(radii)) | tick_probes(b, max(radii))
        for offset in sorted(probes, key=abs):
            closest.setdefault((tally(a, offset), tally(b, offset)), abs(offset))
        states.append([(p, q, radius) for (p, q), radius in closest.items()])

    pairs = tuple(combinations(range(len(nominal)), 2))
    [(lo4, hi4), (lo5, hi5)] = [((q - 2) * all_units, q * all_units) for q in quorums]
    buckets = [[[(0,) * len(LIMITS) for _ in range(2)] for _ in range(3)] for _ in radii]
    assignments = 0
    for i, j in pairs:
        configurations = []
        for dropped in pairs:
            active = [vote for ch, vote in enumerate(nominal) if ch not in {*dropped, i, j}]
            configurations.append((guard + sum(a for a, _ in active), guard + sum(b for _, b in active),
                                   int(i not in dropped), int(j not in dropped)))
        for (a4, a5, x), (b4, b5, y) in product(states[i], states[j]):
            assignments += 1
            profiles = (set(), set(), set())
            for base4, base5, left, right in configurations:
                v4, v5 = base4 + left*a4 + right*b4, base5 + left*a5 + right*b5
                p4, p5 = (v4 - hi4) & guard, (v5 - hi5) & guard
                n4, n5 = guard ^ ((v4 - lo4) & guard), guard ^ ((v5 - lo5) & guard)
                require(not (((p4 | p5) & clean) | ((n4 | n5) & flaws)), "packed definitive call agrees with truth")
                require(not ((p4 & n5) | (p5 & n4)), "packed definite calls agree")
                unresolved4, unresolved5 = guard ^ (p4 | n4), guard ^ (p5 | n5)
                profiles[0].add(unresolved4)
                profiles[1].add(unresolved5)
                profiles[2].add(unresolved4 & unresolved5)
            bucket = buckets[bisect_left(radii, max(x, y))]
            for profile, scores in zip(profiles, bucket, strict=True):
                for s, masked in enumerate((profile, {mask & flaws for mask in profile})):
                    candidate = bounded_unions(frozenset(masked))
                    scores[s] = tuple(max(a, b) for a, b in zip(scores[s], candidate, strict=True))
    for i in range(1, len(radii)):
        for rule in range(3):
            for scope in range(2):
                buckets[i][rule][scope] = tuple(max(a, b) for a, b in
                                                zip(buckets[i-1][rule][scope], buckets[i][rule][scope], strict=True))
    return buckets, assignments


def literal_witness(card, sites, rows, quorums, arm, scope, limit, radius):
    channels, offsets = card["channels"], card["offsets_ticks"]
    allowed = set(range(len(sites[0].signals)))
    require(len(channels) == len(set(channels)) == len(offsets) == 2 and set(channels) <= allowed
            and max(map(abs, offsets)) <= radius and all(type(x) is int for x in offsets), "admissible integer offsets")
    biases = dict(zip(channels, offsets, strict=True))
    missing = card["omitted_by_specimen"]
    require(set(missing) == {site.code for site in sites}, "one outage per specimen")
    used = sorted({tuple(p) for p in missing.values()})
    require(card["used_pairs"] == [list(pair) for pair in used]
            and all(len(pair) == 2 and pair[0] < pair[1] and set(pair) <= allowed for pair in used)
            and (limit == "unrestricted" or len(used) <= limit), "admissible diversity and two channels absent")
    counts = {"flawed": 0, "clean": 0}
    for i, site in enumerate(sites):
        calls = set()
        for j, (matrix, threshold) in enumerate(zip(rows, quorums, strict=True)):
            positives = sum(matrix[i][c] + biases.get(c, 0) > 0 for c in allowed - set(missing[site.code]))
            if positives >= threshold:
                require(site.flawed, "literal true positive")
                decision = 1
            elif positives + 2 < threshold:
                require(not site.flawed, "literal true negative")
                decision = -1
            else:
                decision = 0
            if arm in (j, 2) and decision:
                calls.add(decision)
        require(len(calls) <= 1, "literal joint call agrees")
        if not calls:
            counts["flawed" if site.flawed else "clean"] += 1
    require(card["review_by_class"] == counts and card["count"] == (
        sum(counts.values()) if scope == "all_sites" else counts["flawed"]), "literal coverage witness attains bound")


def toy():
    from run_outage_diversity import coverage

    checked = 0
    for profile in combinations(range(8), 3):
        expected = [0] * len(LIMITS)
        for assignment in product(range(3), repeat=3):
            count = sum(bool(profile[key] & (1 << site)) for site, key in enumerate(assignment))
            for i, limit in enumerate(LIMITS):
                if limit == "unrestricted" or len(set(assignment)) <= limit:
                    expected[i] = max(expected[i], count)
        values = frozenset(profile)
        require(tuple(expected) == bounded_unions(values) == tuple(n for n, _ in coverage(values)),
                "cover solvers match literal toy assignment")
        checked += 1
    return checked


def audit(plan, mixed, roles, origin, margin, controls, before, saved, marker):
    require(all(saved[k] == value for k, value in marker.items()), "same outage-diversity capture")
    sites = read_literal(origin)
    require(len({site.code for site in sites}) == saved["specimens"] == plan["specimens"] == 80
            and saved["signal_ticks_per_unit"] == roles["signal_ticks_per_unit"] and saved["outage_pairs"] == 45,
            "same literal specimen and channel domain")
    branches = list(rule_rows(roles, origin, margin, sites))
    for name, quorum, thresholds, _ in branches:
        require(controls["rules"][name]["quorum"] == quorum
                and controls["rules"][name]["thresholds_ticks"] == thresholds, "same frozen thresholds")
    rows = [values for _, _, _, values in branches]
    quorums = [quorum for _, quorum, _, _ in branches]
    radii = mixed["calibration_radius_checkpoints_ticks"]
    require(set(saved["curves"]) == set(map(str, radii)), "all checkpoints")
    scores, assignments = independent_scores(rows, quorums, radii, [site.flawed for site in sites])
    require(assignments == saved["calibration_states"], "independent vote-state coverage")
    checked = 0
    for r, radius in enumerate(radii):
        key = str(radius)
        require(set(saved["curves"][key]) == set(plan["rules"]), "complete rule roster")
        for j, name in enumerate(plan["rules"]):
            for s, scope in enumerate(("all_sites", "flawed_sites")):
                cards = saved["curves"][key][name][scope]
                expected = scores[r][j][s]
                require(set(cards) == set(map(str, LIMITS)) and tuple(cards[str(k)]["count"] for k in LIMITS) == expected,
                        "independent exact coverage frontier")
                shared = before["curves"][key]["2"][scope]["steps"] if name == "joint" else (
                    controls["rules"][name]["mixed_omission_curves"][key]["2"][scope]["steps"])
                independent = before["curves"][key]["0"][scope]["steps"] if name == "joint" else (
                    controls["rules"][name]["mixed_omission_curves"][key]["0"][scope]["steps"])
                require(expected[0] == count_at(shared, 0) and expected[-1] == count_at(independent, mixed["maximum_local_cells"]),
                        "shared pair and unrestricted omission controls")
                for k in LIMITS:
                    literal_witness(cards[str(k)], sites, rows, quorums, j, scope, k, radius)
                    checked += 1
    return {"status": "PASS", "printed_signals_checked": sum(len(site.signals) for site in sites),
            "calibration_states_checked": assignments, "calibration_outage_pairs_checked": assignments * 45,
            "literal_witnesses_checked": checked, "toy_profiles_checked": toy()}
