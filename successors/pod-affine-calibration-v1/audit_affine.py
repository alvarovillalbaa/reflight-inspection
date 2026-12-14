"""Verify first-error affine thresholds by independent literal event sweeps."""

from collections import Counter

from audit_first_error import calls, monotonic, read_literal
from run_affine import CLASSES, RULES, require


def read_signals(roles, origin, controls):
    sites = read_literal(origin)
    folds = origin.folds(sites)
    rules = [controls["rules"][name] for name in RULES[:2]]
    matrix = []
    for site in sites:
        thresholds = [r["thresholds_ticks"][str(folds[site.code])] for r in rules]
        batch = []
        for value in site.signals:
            ticks = value*roles["signal_ticks_per_unit"]
            require(ticks == int(ticks) and ticks > 0, "positive exact literal signals")
            batch.append((int(ticks), thresholds))
        matrix.append(batch)
    return sites, matrix, tuple(r["quorum"] for r in rules)


def literal_pair(row, gain, offset, scale):
    raw, cuts = row
    correction = raw*gain+offset*scale
    return tuple(int(correction > (limit-raw)*scale) for limit in cuts)


def first_transition(row, idx, direction, offset, scale, limit):
    target = int(direction > 0)
    signed_offset = direction*offset
    if literal_pair(row, 0, signed_offset, scale)[idx] == target:
        return 0
    if literal_pair(row, direction*limit, signed_offset, scale)[idx] != target:
        return None
    left, right = 0, limit
    while right-left > 1:
        mid = (right+left)//2
        if literal_pair(row, direction*mid, signed_offset, scale)[idx] == target:
            right = mid
        else:
            left = mid
    return right


def first_by_budget(matrix, sites, quorums, missing, offset, scale, limit, counts):
    best = {}
    for row, site in zip(matrix, sites, strict=True):
        direction = -1 if site.flawed else 1
        transitions = {first_transition(cell, i, direction, offset, scale, limit) for cell in row for i in (0, 1)}
        nominal = [literal_pair(cell, 0, 0, scale) for cell in row]
        for r in sorted({0, *(t for t in transitions if t is not None)}):
            counts["vote_event_sweeps"] += 1
            altered = [literal_pair(cell, direction*r, direction*offset, scale) for cell in row]
            states = {(0,0,0):0}
            for (p,q),(u,v) in zip(nominal, altered, strict=True):
                following = {}
                for (m,a,b), k in states.items():
                    options = [((m,a+p,b+q), k), ((m,a+u,b+v), k+1)]
                    if m < max(missing):
                        options.append(((m+1,a,b), k))
                    for nxt, count in options:
                        following[nxt] = min(following.get(nxt, 11), count)
                states = following
            for (m,a,b),k in states.items():
                for index,value in enumerate(calls(a,b,m,quorums)):
                    if value == direction:
                        key = m,k,index,direction
                        best[key] = min(best.get(key, limit+1),r)
    return best


def verify_witness(record, sites, matrix, quorums, rule, m, k, direction, offset, scale):
    g = record["first_gain_radius_ppm"]
    affected = set(record["shifted_channels"])
    missing = set(record["missing_channels"])
    require(len(affected) == len(record["shifted_channels"]) <= k
            and len(missing) == len(record["missing_channels"]) == m
            and not affected & missing and affected | missing <= set(range(10))
            and record["signed_gain_ppm"] == direction*g and record["signed_offset_ticks"] == direction*offset,
            "same shared omission and affine coefficients")
    score = Counter()
    found = False
    for site, row in zip(sites, matrix, strict=True):
        votes = [literal_pair(tape, direction*g*(i in affected), direction*offset*(i in affected), scale)
                 for i,tape in enumerate(row) if i not in missing]
        a,b = map(sum,zip(*votes,strict=True))
        emitted = calls(a,b,m,quorums)[rule]
        truth = 1 if site.flawed else -1
        score["review" if emitted == 0 else "correct" if emitted == truth else "wrong"] += 1
        if site.code == record["specimen"]:
            require(emitted == direction == -truth, "literal witness reaches observed simulated error direction")
            found = True
    require(found and record["panel_outcome"] == {key:score[key] for key in ("correct","review","wrong")},
            "independent replay of full panel witness")


def audit(plan, old, roles, origin, margin, controls, before, saved, marker):
    sites, matrix, quorums = read_signals(roles, origin, controls)
    require(all(saved[k] == v for k,v in marker.items()) and saved["specimens"] == len(sites) == 80
            and saved["signal_ticks_per_unit"] == roles["signal_ticks_per_unit"]
            and saved["channels"] == len(matrix[0]) == 10, "same frozen panel")
    ceiling, scale = saved["gain_limit_ppm"], plan["gain_ticks_per_unit"]
    require(ceiling == plan["maximum_gain_radius_ppm"] == scale, "same affine domain")
    missing,budgets = (old[k] for k in ("exact_missing_channels","shifted_channel_budgets"))
    counts = Counter(monotone_edges_checked=monotonic(missing,quorums))
    require(set(saved["first_error"]) == set(map(str,plan["offset_halfwidth_signal_units"])), "complete offset grid")
    for units in plan["offset_halfwidth_signal_units"]:
        offset = units*roles["signal_ticks_per_unit"]
        minima = first_by_budget(matrix,sites,quorums,missing,offset,scale,ceiling,counts)
        fits = saved["first_error"][str(units)]
        for m in missing:
            for index,name in enumerate(RULES):
                for direction,label in zip((1,-1),CLASSES,strict=True):
                    curve = fits[str(m)][name][label]
                    require(sorted(map(int,curve)) == budgets, "all calibration budgets represented")
                    bound = ceiling+1
                    for k in budgets:
                        bound = min(bound,minima.get((m,k,index,direction),ceiling+1))
                        record = curve[str(k)]
                        require((record is None if bound > ceiling else record is not None
                                 and record["first_gain_radius_ppm"] == bound), "exact bounded gain threshold")
                        if record is not None:
                            verify_witness(record,sites,matrix,quorums,index,m,k,direction,offset,scale)
                            counts["panel_witnesses"] += 1
                        previous = before["first_error"][str(m)][name][label][str(k)]
                        require((bound == 0) == (previous is not None and previous["first_error_radius_ticks"] <= offset),
                                "same offset-only limit")
                        counts["thresholds"] += 1
    require(counts["thresholds"] == 1320, "all gain, offset and loss cases")
    return {"status":"PASS","counts":dict(counts)}
