"""Independently verify joint panel states and literal erasure witnesses."""

from collections import Counter, defaultdict
from itertools import combinations, product

from run_joint_quorum import SCOPES, count_at, require, rule_rows
from audit_coherent import read_literal
from audit_differential import tick_probes
from audit_panel_mixed_omissions import inverse_local_costs


def packed_histograms(rows, labels, quorums, limit):
    columns = [list(zip(*matrix, strict=True)) for matrix in rows]
    channels = range(len(columns[0]))
    stride = len(channels).bit_length()+1
    unit = [1 << (i*stride) for i in range(len(labels))]
    all_units = sum(unit)
    guard_bit = 1 << (stride-1)
    guard = guard_bit*all_units
    flaw = guard_bit*sum(v for v, label in zip(unit, labels, strict=True) if label)
    clean = guard ^ flaw

    def votes(col, offset):
        return sum(v for v, margin in zip(unit, col, strict=True) if margin+offset > 0)

    nominal, states = [], []
    for a, b in zip(*columns, strict=True):
        nominal.append((votes(a, 0), votes(b, 0)))
        representatives = {}
        offsets = set(tick_probes(a, limit)) | set(tick_probes(b, limit))
        for offset in sorted(offsets, key=lambda x: (abs(x), x)):
            representatives.setdefault((votes(a, offset), votes(b, offset)), abs(offset))
        states.append([(x, y, radius) for (x, y), radius in representatives.items()])
    assignments = 0
    tables = {scope: [{} for _ in range(3)] for scope in SCOPES}
    for i, j in combinations(channels, 2):
        for shared in range(3):
            tests = [((q-shared-cost)*all_units, (q+cost)*all_units) for cost in range(3-shared) for q in quorums]
            for dropped in combinations(channels, shared):
                kept = [v for k, v in enumerate(nominal) if k not in dropped and k not in (i, j)]
                first = guard+sum(a for a, _ in kept)
                second = guard+sum(b for _, b in kept)
                left = ((0, 0, 0),) if i in dropped else states[i]
                right = ((0, 0, 0),) if j in dropped else states[j]
                assignments += len(left)*len(right)
                for a4, a5, x in left:
                    for b4, b5, y in right:
                        p4, p5 = first+a4+b4, second+a5+b5
                        (l4, h4), (l5, h5) = tests[:2]
                        possible4, refers4 = (p4-l4) & guard, (p4-h4) & guard
                        possible5, refers5 = (p5-l5) & guard, (p5-h5) & guard
                        if ((refers4 | refers5) & clean) | (flaw & (~possible4 | ~possible5)):
                            raise ValueError("a definitive branch call disagrees with literal source truth")
                        if (refers4 & ~possible5) | (refers5 & ~possible4):
                            raise ValueError("literal definitive conflict")
                        previous = (possible4 ^ refers4) & (possible5 ^ refers5)
                        masks = [previous, 0, 0]
                        for k in range(1, 3-shared):
                            (l4, h4), (l5, h5) = tests[2*k:2*k+2]
                            available = ((p4-l4) ^ (p4-h4)) & ((p5-l5) ^ (p5-h5)) & guard
                            masks[k] = available ^ previous
                            previous = available
                        radius = max(x, y)
                        for scope, guard_mask in zip(SCOPES, (guard, flaw), strict=True):
                            sig = tuple((v & guard_mask).bit_count() for v in masks)
                            table = tables[scope][shared]
                            if radius < table.get(sig, limit+1):
                                table[sig] = radius
    return tables, assignments


def check_witness(card, rows, labels, quorums, radius, shared, budget, scope):
    pair, bias, dropped, erased = (card[key] for key in ("channels", "offsets_ticks", "shared_omitted", "local_erased_cells"))
    allowed = set(range(len(rows[0][0])))
    require(len(pair) == len(set(pair)) == len(bias) == 2 and max(map(abs, bias)) <= radius
            and len(dropped) == len(set(dropped)) == shared and set(pair+dropped) <= allowed,
            "admissible shifts and shared omissions")
    local = defaultdict(set)
    for site, ch in erased:
        require(0 <= site < len(labels) and ch in allowed-set(dropped)-local[site], "valid distinct additional missing cell")
        local[site].add(ch)
    require(len(erased) <= budget and all(len(a)+shared <= 2 for a in local.values()), "every omission budget is satisfied")
    biases = dict(zip(pair, bias, strict=True))
    unresolved = {"flawed": 0, "clean": 0}
    for site, expected in enumerate(labels):
        absent = set(dropped) | local[site]
        yes, no = False, False
        for matrix, q in zip(rows, quorums, strict=True):
            votes = sum(matrix[site][ch]+biases.get(ch, 0) > 0 for ch in allowed-absent)
            if votes >= q:
                require(expected, "definitive positive witness branch is correct")
                yes = True
            elif votes+len(absent) < q:
                require(not expected, "definitive negative witness branch is correct")
                no = True
        require(not (yes and no), "no conflict in witness panel")
        if not (yes or no):
            unresolved["flawed" if expected else "clean"] += 1
    total = sum(unresolved.values()) if scope == "all_sites" else unresolved["flawed"]
    require(card["unresolved_by_class"] == unresolved and card["count"] == total, "literal common erasures attain workload")


def toy():
    checks = 0
    channels = range(4)
    # Each reading can vote for neither branch, only the lower threshold,
    # or for both branches. Exclude contradictory full-panel decisions.
    for signs in product(range(3), repeat=len(channels)):
        votes = ({i for i in channels if signs[i] == 2}, {i for i in channels if signs[i] >= 1})
        if (len(votes[0]) >= 2) != (len(votes[1]) >= 3):
            continue
        for m in range(3):
            for shared in combinations(channels, m):
                remain = set(channels)-set(shared)
                for k in range(3-m):
                    feasible = any(all(q-m-k <= len(v & (remain-set(local))) < q
                                       for v, q in zip(votes, (2, 3), strict=True))
                                   for local in combinations(sorted(remain), k))
                    envelope = all(q-m-k <= len(v & remain) < q+k for v, q in zip(votes, (2, 3), strict=True))
                    require(feasible == envelope, "literal joint deletion agrees with independent radius at toy site")
                    checks += 1
    return checks


def audit(plan, mixed, roles, origin, margin, before, saved, marker):
    require(all(saved[k] == value for k, value in marker.items()), "same joint-quorum capture")
    literal = read_literal(origin)
    labels = [r.flawed for r in literal]
    branches = list(rule_rows(roles, origin, margin, literal))
    require([name for name, *_ in branches] == plan["rules"] and len(labels) == saved["sites"] == mixed["panel_sites"]
            and saved["signal_ticks_per_unit"] == roles["signal_ticks_per_unit"], "same input resolution and branches")
    for name, quorum, thresholds, _ in branches:
        require(before["rules"][name]["quorum"] == quorum and before["rules"][name]["thresholds_ticks"] == thresholds,
                "unchanged rule thresholds")
    rows = [row for _, _, _, row in branches]
    quorums = [q for _, q, _, _ in branches]
    for pair in zip(*rows, strict=True):
        gaps = {x-y for x, y in zip(*pair, strict=True)}
        require(len(gaps) == 1, "same readings imply nested vote sets for every offset")
    radii = mixed["calibration_radius_checkpoints_ticks"]
    tables, assignments = packed_histograms(rows, labels, quorums, max(radii))
    require(saved["panel_assignments"] == assignments, "same joint offset-state coverage")
    maximum = mixed["maximum_local_cells"]
    counts = Counter()
    require(saved["curves"].keys() == set(map(str, radii)), "all calibration checkpoints")
    for radius in radii:
        for shared in range(3):
            for scope in SCOPES:
                previous = [before["rules"][name]["mixed_omission_curves"][str(radius)][str(shared)][scope]["steps"] for name in plan["rules"]]
                possible = inverse_local_costs(tables[scope][shared], radius, len(labels) if scope == "all_sites" else sum(labels))
                outcomes = [max(i for i, payment in enumerate(possible) if payment is not None and payment <= budget)
                            for budget in range(maximum+1)]
                require(all(count <= min(count_at(before, k) for before in previous) for k, count in enumerate(outcomes)),
                        "joint workload never exceeds either individual control")
                card = saved["curves"][str(radius)][str(shared)][scope]
                require(card["steps"] == [[k, value] for k, value in enumerate(outcomes) if k == 0 or value > outcomes[k-1]],
                        "independent inverse budget reproduces all frontier steps")
                require(card["witnesses"].keys() == set(map(str, mixed["local_budget_checkpoints"])), "complete witness checkpoints")
                for budget in mixed["local_budget_checkpoints"]:
                    witness = card["witnesses"][str(budget)]
                    require(witness["count"] == outcomes[budget], "witness of maximum achievable workload")
                    check_witness(witness, rows, labels, quorums, radius, shared, budget, scope)
                    counts["literal_witnesses_checked"] += 1
                counts["budget_curves_checked"] += 1
    return {"status": "PASS", "printed_signals_checked": sum(len(site.signals) for site in literal),
            "joint_panel_assignments_checked": assignments, "toy_erasure_controls": toy(), **counts}
