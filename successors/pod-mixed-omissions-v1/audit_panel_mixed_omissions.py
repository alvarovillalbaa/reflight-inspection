"""Reconstruct local-erasure bounds from packed literal votes."""

from collections import Counter, defaultdict
from itertools import accumulate, combinations, product

from run_panel_mixed_omissions import SCOPES, at_budget, count_at, histogram_states, require, rule_rows
from audit_coherent import read_literal
from audit_differential import tick_probes


def packed_histograms(rows, labels, q, limit, counts):
    columns = tuple(zip(*rows, strict=True))
    stride = len(columns).bit_length()+1
    places = [1 << (i*stride) for i in range(len(rows))]
    guard_bit = 1 << (stride-1)
    ones = sum(places)
    guard = guard_bit*ones
    flawed = guard_bit*sum(place for place, label in zip(places, labels, strict=True) if label)
    clean = guard ^ flawed
    channels = range(len(columns))

    def votes(col, offset):
        return sum(place for place, margin in zip(places, col, strict=True) if margin+offset > 0)

    possibilities = []
    for col in columns:
        distinct = {}
        for offset in sorted(tick_probes(col, limit), key=lambda x: (abs(x), x)):
            distinct.setdefault(votes(col, offset), abs(offset))
        possibilities.append(tuple(distinct.items()))
    nominal = [votes(col, 0) for col in columns]
    histograms = {scope: [{} for _ in range(3)] for scope in SCOPES}
    for i, j in combinations(channels, 2):
        for missing in range(3):
            floor = q-missing
            for drop in combinations(channels, missing):
                fixed = guard+sum(v for k, v in enumerate(nominal) if k not in drop and k not in (i, j))
                left = ((0, 0),) if i in drop else possibilities[i]
                right = ((0, 0),) if j in drop else possibilities[j]
                counts["packed_panel_vote_state_assignments"] += len(left)*len(right)
                for a, first in left:
                    for b, second in right:
                        packed = fixed+a+b
                        refers, possible = (packed-q*ones) & guard, (packed-floor*ones) & guard
                        if (refers & clean) | (flawed & ~possible):
                            raise ValueError("complete and omitted literal panels give no definitive mistakes")
                        bins = [refers ^ possible, 0, 0]
                        for cost in range(1, 3-missing):
                            lower, upper = floor-cost, q+cost-1
                            low_sites = ((packed-lower*ones) ^ (packed-(lower+1)*ones)) & guard
                            high_sites = ((packed-upper*ones) ^ (packed-(upper+1)*ones)) & guard
                            bins[cost] = low_sites | high_sites
                        reach = max(first, second)
                        for scope, mask in zip(SCOPES, (guard, flawed), strict=True):
                            signature = tuple((bits & mask).bit_count() for bits in bins)
                            table = histograms[scope][missing]
                            old = table.get(signature)
                            if old is None or reach < old:
                                table[signature] = reach
    return histograms


def inverse_local_costs(table, radius, sites):
    costs = [None]*(sites+1)
    for (free, one, two), start in table.items():
        if start > radius:
            continue
        prefix = accumulate([0]*free+[1]*one+[2]*two, initial=0)
        for count, paid in enumerate(prefix):
            if costs[count] is None or paid < costs[count]:
                costs[count] = paid
    return costs


def check_witness(witness, radius, shared, budget, scope, rows, labels, q):
    channels, offsets, drop, erased = (witness[k] for k in ("channels", "offsets_ticks", "shared_omitted", "local_erased_cells"))
    allowed = set(range(len(rows[0])))
    require(len(set(channels)) == len(offsets) == 2 and max(map(abs, offsets)) <= radius
            and len(drop) == len(set(drop)) == shared and (set(channels) | set(drop)) <= allowed,
            "admissible common shifts and omitted channels")
    additions = defaultdict(set)
    for i, channel in erased:
        require(0 <= i < len(rows) and channel in allowed and channel not in drop and channel not in additions[i],
                "local cell exists and is not erased twice")
        additions[i].add(channel)
    require(len(erased) <= budget and all(len(cells)+shared <= 2 for cells in additions.values()), "both local budgets hold")
    shifts = dict(zip(channels, offsets, strict=True))
    classes = {"clean": 0, "flawed": 0}
    for i, (row, label) in enumerate(zip(rows, labels, strict=True)):
        missing = {*drop, *additions.get(i, ())}
        seen = sum(row[k]+shifts.get(k, 0) > 0 for k in allowed-missing)
        if seen < q <= seen+len(missing):
            classes["flawed" if label else "clean"] += 1
        else:
            require((seen >= q) == label, "a definitive literal witness decision is correct")
    require(witness["unresolved_by_class"] == classes
            and witness["count"] == (sum(classes.values()) if scope == "all_sites" else classes["flawed"]),
            "literal erasures attain the published groups")


def small_exhaustive_controls():
    rows = ((1, 1, -1, -1), (-1, 1, 1, 1), (-1, -1, -1, 1))
    channels = range(4)
    checked = 0
    for q in (2, 3):
        labels = [sum(x > 0 for x in row) >= q for row in rows]
        tables, _ = histogram_states(rows, labels, q, 0)
        for shared in range(3):
            best = {scope: [0]*7 for scope in SCOPES}
            for same in combinations(channels, shared):
                retained = set(channels)-set(same)
                local = [extra for cost in range(3-shared) for extra in combinations(sorted(retained), cost)]
                for erasures in product(local, repeat=len(rows)):
                    paid = sum(map(len, erasures))
                    found = []
                    for row, erased in zip(rows, erasures, strict=True):
                        seen = sum(row[k] > 0 for k in retained-set(erased))
                        found.append(seen < q <= seen+shared+len(erased))
                    counts = sum(found), sum(hit and flaw for hit, flaw in zip(found, labels, strict=True))
                    for scope, count in zip(SCOPES, counts, strict=True):
                        for budget in range(paid, 7):
                            best[scope][budget] = max(best[scope][budget], count)
            for scope in SCOPES:
                for budget in range(7):
                    expected = max(at_budget(sig, budget) for sig in tables[scope][shared])
                    require(best[scope][budget] == expected, "literal toy erasure layouts match the cost formula")
                    checked += 1
    return checked


def check_no_local(tables, before, limit, counts):
    for scope, metric in zip(SCOPES, ("unresolved", "flawed_unresolved"), strict=True):
        by_radius = [-1]*(limit+1)
        for table in tables[scope]:
            for sig, radius in table.items():
                by_radius[radius] = max(by_radius[radius], sig[0])
        curve = before["models"]["independent"][metric]["steps"]
        for r, count in enumerate(accumulate(by_radius, max)):
            require(count == count_at(curve, r), "literal zero budget matches every original calibration radius")
            counts["parent_no_local_controls"] += 1


def audit(plan, roles, origin, margin, prior, saved, marker):
    literal = read_literal(origin)
    labels = [s.flawed for s in literal]
    limit = prior["maximum_radius_ticks"]
    maximum = plan["maximum_local_cells"]
    counts = Counter()
    require(all(saved[k] == v for k, v in marker.items()) and len(literal) == saved["sites"] == plan["panel_sites"]
            and saved["signal_ticks_per_unit"] == roles["signal_ticks_per_unit"], "same frozen panel and resolution")
    for rule, q, thresholds, rows in rule_rows(roles, origin, margin, literal):
        card = saved["rules"][rule]
        require(card["quorum"] == q and card["thresholds_ticks"] == thresholds, "literal held-out thresholds and votes")
        before = counts["packed_panel_vote_state_assignments"]
        tables = packed_histograms(rows, labels, q, limit, counts)
        require(counts["packed_panel_vote_state_assignments"]-before == card["panel_vote_state_assignments"]
                and card["reachable_histograms"] == {scope: [len(t) for t in tables[scope]] for scope in SCOPES},
                "same panel enumeration coverage")
        old_count = counts["parent_no_local_controls"]
        check_no_local(tables, prior["rules"][rule], limit, counts)
        require(counts["parent_no_local_controls"]-old_count == card["parent_no_local_controls"], "complete inherited controls")
        for radius in plan["calibration_radius_checkpoints_ticks"]:
            for shared in range(3):
                for scope in SCOPES:
                    sites = len(rows) if scope == "all_sites" else sum(labels)
                    costs = inverse_local_costs(tables[scope][shared], radius, sites)
                    curve = card["mixed_omission_curves"][str(radius)][str(shared)][scope]
                    expected = [max(i for i, cost in enumerate(costs) if cost is not None and cost <= b)
                                for b in range(maximum+1)]
                    steps = [[b, value] for b, value in enumerate(expected) if b == 0 or value > expected[b-1]]
                    require(curve["steps"] == steps, "inverse literal costs reproduce the exact entire local budget frontier")
                    counts["entire_budget_curves_checked"] += 1
                    for budget in plan["local_budget_checkpoints"]:
                        witness = curve["witnesses"][str(budget)]
                        require(witness["count"] == expected[budget], "witness reports the audited optimum")
                        check_witness(witness, radius, shared, budget, scope, rows, labels, q)
                        counts["witnesses_checked"] += 1
    return {"status": "PASS", "sites_checked": len(literal),
            "printed_signals_checked": sum(len(s.signals) for s in literal),
            "small_exhaustive_controls": small_exhaustive_controls(), **counts}
