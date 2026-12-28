"""Verify the workload maxima with line-segment probes and packed literal votes."""

from fractions import Fraction
from itertools import combinations, pairwise, product
from math import prod

from audit_affine import read_signals
from audit_first_error import calls
from run_workload import PPM, RULES, masks_digest, require


def probes(column, lower, upper, bound):
    # Work in the absolute gain multiplier. Intercept is the vote threshold
    # and slope is minus the printed signal. Include both horizontal box edges.
    lines = sorted({(t, -y) for y, cuts in column for t in cuts} | {(-bound, 0), (bound, 0)})
    samples = set()
    for (t, dy) in lines:
        events = {lower, upper}
        for u, dz in lines:
            if dy == dz:
                continue
            x = Fraction(u - t, dy - dz)
            if lower <= x <= upper and -bound <= t + dy * x <= bound:
                events.add(x)
        coordinates = sorted(events)
        for x in (*coordinates, *((a+b)/2 for a, b in pairwise(coordinates))):
            y = t + dy * x
            if -bound <= y <= bound:
                samples.add((x, y))
    return samples


def packed_states(column, radius, bound):
    gain = Fraction(radius, PPM)
    states = set()
    for x, b in probes(column, 1-gain, 1+gain, bound):
        readings = [x*y+b for y, _ in column]
        for above in (False, True) if b < bound else (False,):
            states.add(tuple(int.from_bytes(bytes(z > cuts[arm] or (above and z == cuts[arm])
                                                     for z, (_, cuts) in zip(readings, column, strict=True)), "little")
                             for arm in (0, 1)))
    return states


def packed_nominal(column):
    return tuple(int.from_bytes(bytes(y > cuts[arm] for y, cuts in column), "little") for arm in (0, 1))


def to_bitmask(packed, n):
    return sum(value << site for site, value in enumerate(packed.to_bytes(n, "little")))


def audit_extrema(choices, nominal, radii, budget, missing, quorums, sites):
    n = len(sites)
    units = int.from_bytes(b"\x01" * n, "little")
    guard = 128 * units
    flawed = int.from_bytes(bytes(128 * site.flawed for site in sites), "little")
    clean = guard ^ flawed
    limits = [(q * units, (q - missing) * units) for q in quorums]
    counts = [0] * len(radii)
    maxima = [[[0] * 4 for name in RULES] for radius in radii]
    for dropped in combinations(range(len(choices)), missing):
        remain = [ch for ch in range(len(choices)) if ch not in dropped]
        for shifted in combinations(remain, budget):
            rest = [ch for ch in remain if ch not in shifted]
            hi, lo = limits[0]
            fixed_a = guard + sum(nominal[i][0] for i in rest)
            pos_a, possible_a = fixed_a - hi, fixed_a - lo
            hi, lo = limits[1]
            fixed_b = guard + sum(nominal[i][1] for i in rest)
            pos_b, possible_b = fixed_b - hi, fixed_b - lo
            options = [choices[ch] for ch in shifted]
            if budget == 2:
                options.append([(0, 0, 0)])
            for (p, q, i), (r, s, j), (t, u, k) in product(*options):
                level = max(i, j, k)
                counts[level] += 1
                first, second = p + r + t, q + s + u
                yes_a, yes_b = (pos_a + first) & guard, (pos_b + second) & guard
                no_a, no_b = guard ^ ((possible_a + first) & guard), guard ^ ((possible_b + second) & guard)
                either_yes, either_no = yes_a | yes_b, no_a | no_b
                for idx, (yes, no) in enumerate(((yes_a, no_a), (yes_b, no_b),
                                                (either_yes & ~either_no, either_no & ~either_yes),
                                                (yes_a & yes_b, no_a & no_b))):
                    referred = guard ^ (yes | no)
                    best = maxima[level][idx]
                    a, b = referred.bit_count(), (referred & flawed).bit_count()
                    c, d = (no & flawed).bit_count(), (yes & clean).bit_count()
                    if a > best[0]:
                        best[0] = a
                    if b > best[1]:
                        best[1] = b
                    if c > best[2]:
                        best[2] = c
                    if d > best[3]:
                        best[3] = d
    for i in range(1, len(radii)):
        counts[i] += counts[i-1]
        maxima[i] = [[max(a, b) for a, b in zip(prev, curr, strict=True)]
                     for prev, curr in zip(maxima[i-1], maxima[i], strict=True)]
    return counts, maxima


def literal_witness(card, sites, matrix, quorums, metric, arm, m, budget, radius, bound):
    dropped = card["omitted"]
    require(len(dropped) == len(set(dropped)) == m, "admissible erasure count")
    all_channels = set(range(len(matrix[0])))
    affected = {}
    for row in card["calibrations"]:
        ch = row["channel"]
        g, b = Fraction(row["gain"]), Fraction(row["offset_ticks"])
        require(ch not in affected and abs(g)*PPM <= radius and abs(b) <= bound, "admissible calibration")
        affected[ch] = g, b
    require(len(affected) == budget and set(dropped).isdisjoint(affected)
            and (set(dropped) | affected.keys()) <= all_channels, "admissible available channels")
    refer = refer_flaw = false_negative = false_positive = 0
    for site, row in zip(sites, matrix, strict=True):
        positive = [0, 0]
        for ch in sorted(all_channels - set(dropped)):
            raw, cuts = row[ch]
            g, b = affected.get(ch, (0, 0))
            z = raw * (1 + g) + b
            for j, t in enumerate(cuts):
                positive[j] += z > t
        outcome = calls(*positive, m, quorums)[arm]
        refer += outcome == 0
        refer_flaw += outcome == 0 and site.flawed
        false_negative += outcome == -1 and site.flawed
        false_positive += outcome == 1 and not site.flawed
    values = {"reviews": refer, "flawed_reviews": refer_flaw, "false_negatives": false_negative,
              "false_positives": false_positive}
    require(values == card["panel_scores"] and values[metric] == card["maximum"],
            "literal fixed calibrations attain the published maximum")


def geometry_controls():
    # Identical vote lines change together. Exact equality at either edge stays
    # negative, including a cut exactly at the upper offset bound.
    column = [(4, [3, 5]), (4, [3, 3])]
    require(packed_states(column, 0, 1) == {(0, 0), (257, 256)}, "strict degenerate offset segment")
    # Two lines cross at (1, 0). Both one-positive states exist on opposite
    # sides. Strict equality at the crossing belongs to the all-negative state.
    column = [(2, [2, 2]), (4, [4, 4])]
    require(packed_states(column, 250_000, 1) == {(i, i) for i in (0, 1, 256, 257)}, "both sides of line crossing")
    return 2


def audit(plan, roles, origin, margin, controls, previous, marker, saved):
    toy_count = geometry_controls()
    sites, matrix, quorums = read_signals(roles, origin, controls)
    columns = tuple(zip(*matrix, strict=True))
    nominal = list(map(packed_nominal, columns))
    radii = plan["gain_halfwidth_ppm"]
    m = plan["exact_missing_channels"]
    bound = plan["offset_halfwidth_signal_units"] * roles["signal_ticks_per_unit"]
    require(all(saved[key] == value for key, value in marker.items())
            and saved["sites"] == len(sites) and saved["flawed_sites"] == sum(site.flawed for site in sites)
            and saved["offset_halfwidth_ticks"] == bound, "same simulated workload input")
    choices = []
    for channel, col in enumerate(columns):
        first = {}
        for level, radius in enumerate(radii):
            states = packed_states(col, radius, bound)
            require(first.keys() <= states and packed_nominal(col) in states, "nested state sets contain identity")
            exact = masks_digest((to_bitmask(a, len(col)), to_bitmask(b, len(col))) for a, b in states)
            require(exact == saved["channel_masks_sha256"][channel][level], "complete exact channel vote-mask pairs")
            for masks in sorted(states):
                first.setdefault(masks, level)
        choices.append([(a, b, level) for (a, b), level in first.items()])
    sizes = [[sum(s[2] <= k for s in ch) for ch in choices] for k in range(len(radii))]
    require(sizes == saved["channel_state_counts"], "independent channel-state counts")
    witness_count = 0
    panels = {}
    for budget in plan["affected_channel_budgets"]:
        counts, optima = audit_extrema(choices, nominal, radii, budget, m, quorums, sites)
        curve = saved["extrema"][str(budget)]
        panels[str(budget)] = dict(zip(map(str, radii), counts, strict=True))
        for radius, count, extrema, shape in zip(radii, counts, optima, sizes, strict=True):
            expected = sum(prod(shape[ch] for ch in selected)
                           for dropped in combinations(range(len(shape)), m)
                           for selected in combinations(sorted(set(range(len(shape))) - set(dropped)), budget))
            record = curve[str(radius)]
            require(count == record["state_assignments"] == expected, "complete induced panel-state enumeration")
            for index, (arm, maxima) in enumerate(zip(RULES, extrema, strict=True)):
                for metric, maximum in zip(plan["metrics"], maxima, strict=True):
                    witness = record["by_rule"][arm][metric]
                    require(witness["maximum"] == maximum, "same independently recomputed workload maximum")
                    literal_witness(witness, sites, matrix, quorums, metric, index, m, budget, radius, bound)
                    witness_count += 1
    return {"status": "PASS", "independent_geometry_controls": toy_count,
            "channel_rectangle_checks": len(columns)*len(radii), "panel_assignments": panels,
            "unique_assignments_enumerated": sum(curve[str(radii[-1])] for curve in panels.values()),
            "literal_panel_witnesses": witness_count, "literal_witness_site_calls": witness_count*len(sites)}
