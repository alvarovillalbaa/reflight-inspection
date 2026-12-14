"""Rebuild first-error thresholds by sweeping literal vote transition radii."""

from collections import Counter
from itertools import combinations, product

from audit_coherent import read_literal
from run_first_error import CLASSES, RULES, SCOPES, require


def calls(a,b,m,quorums):
    pair = tuple(-1 if observed+m<q else 1 if observed>=q else 0
                 for observed,q in zip((a,b),quorums,strict=True))
    present = set(pair) - {0}
    union = next(iter(present)) if len(present)==1 else 0
    intersection = pair[0] if pair[0]==pair[1] else 0
    return (*pair,union,intersection)


def monotonic(missing,quorums):
    n = 0
    for m in missing:
        for a,b in product(range(10-m+1),repeat=2):
            current = calls(a,b,m,quorums)
            for x,y in ((a+1,b),(a,b+1)):
                if max(x,y)<=10-m:
                    require(all(p<=q for p,q in zip(current,calls(x,y,m,quorums),strict=True)),
                            "all four literal decisions monotone under changed vote tallies")
                    n += 1
    return n


def literal_inputs(sites,roles,origin,controls):
    scale = roles["signal_ticks_per_unit"]
    folds = origin.folds(sites)
    rules = [controls["rules"][key] for key in RULES[:2]]
    quorums = tuple(r["quorum"] for r in rules)
    matrix = []
    for site in sites:
        thresholds = [r["thresholds_ticks"][str(folds[site.code])] for r in rules]
        row = []
        for signal in site.signals:
            ticks = int(signal*scale)
            require(ticks==signal*scale,"every literal reading lies on the integer signal grid")
            row.append(tuple(ticks-t for t in thresholds))
        matrix.append(row)
    return matrix,quorums


def sweep_states(matrix,direction,maximum_missing):
    probes = sorted({0,*(y for cells in matrix for x in cells for y in (abs(x),abs(x)+1))})
    last = None
    for radius in probes:
        expanded = tuple((int(a>0),int(b>0),int(a+direction*radius>0),int(b+direction*radius>0)) for a,b in matrix)
        if expanded==last:
            continue
        last = expanded
        frontier = {(0,0,0):0}
        for a,b,x,y in expanded:
            next_counts = {}
            for (missing,p,q),changed in frontier.items():
                options = [((missing,p+a,q+b),changed),((missing,p+x,q+y),changed+1)]
                if missing<maximum_missing:
                    options.append(((missing+1,p,q),changed))
                for key,value in options:
                    next_counts[key] = min(next_counts.get(key,11),value)
            frontier = next_counts
        yield radius,frontier


def verify_witness(card, sites, matrix, quorums, direction, missing_count, budget, rule):
    n = len(matrix[0])
    radius = card["first_error_radius_ticks"]
    shifted,missing = set(card["shifted_channels"]),set(card["missing_channels"])
    require(len(shifted)==len(card["shifted_channels"])<=budget and len(missing)==len(card["missing_channels"])==missing_count
            and shifted.isdisjoint(missing) and shifted.union(missing)<=set(range(n))
            and card["signed_offset_ticks"]==direction*radius,"shared mask and signed constant per-channel deviation")
    replay,target = Counter(),None
    for site,row in zip(sites,matrix,strict=True):
        tallies = [0,0]
        for channel,(a,b) in enumerate(row):
            if channel in missing:
                continue
            shift = card["signed_offset_ticks"] if channel in shifted else 0
            tallies[0] += a+shift>0
            tallies[1] += b+shift>0
        outcome = calls(*tallies,missing_count,quorums)[rule]
        truth = 1 if site.flawed is not None else -1
        key = "review" if outcome==0 else "correct" if outcome==truth else "wrong"
        replay[key] += 1
        if site.code==card["specimen"]:
            target = key
            require(truth==-direction,"specified false-call direction")
    require(target=="wrong" and all(card["panel_outcome"][k]==replay[k] for k in ("review","correct","wrong")),
            "literal shared panel witness attains an actual definitive error")


def zero_bias(sites,matrix,quorums,missing_counts):
    bitmasks = [(sum((a>0)<<i for i,(a,_) in enumerate(row)),sum((b>0)<<i for i,(_,b) in enumerate(row))) for row in matrix]
    classes = [frozenset(range(len(sites))),
               frozenset(i for i,s in enumerate(sites) if s.flawed is None),
               frozenset(i for i,s in enumerate(sites) if s.flawed is not None)]
    n = len(matrix[0])
    table = {}
    for m in missing_counts:
        reviewed = [set() for _ in RULES]
        for excluded in combinations(range(n),m):
            mask = ((1<<n)-1) ^ sum(1<<j for j in excluded)
            per_rule = [set() for _ in RULES]
            for i,(a,b) in enumerate(bitmasks):
                for j,call in enumerate(calls((a&mask).bit_count(),(b&mask).bit_count(),m,quorums)):
                    if call==0:
                        per_rule[j].add(i)
            for accumulation,one in zip(reviewed,per_rule,strict=True):
                accumulation.add(frozenset(one))
        table[str(m)] = {
            rule: {"shared":{k:max(len(option&scope) for option in reviewed[j]) for k,scope in zip(SCOPES,classes,strict=True)},
                   "site_specific":{k:len(set().union(*reviewed[j])&scope) for k,scope in zip(SCOPES,classes,strict=True)}}
            for j,rule in enumerate(RULES)
        }
    return table


def audit(plan,roles,origin,margin,controls,saved,marker):
    sites = read_literal(origin)
    matrix,quorums = literal_inputs(sites,roles,origin,controls)
    missing_counts,budgets = (plan[k] for k in ("exact_missing_channels","shifted_channel_budgets"))
    require(all(saved[k]==v for k,v in marker.items()) and saved["specimens"]==len(sites)==80
            and saved["channels"]==len(matrix[0])==10 and saved["signal_ticks_per_unit"]==roles["signal_ticks_per_unit"],
            "literal table and tick units bound")
    counts = Counter(monotone_edges_checked=monotonic(missing_counts,quorums))
    minima = {}
    for site,reading in zip(sites,matrix,strict=True):
        direction = 1 if site.flawed is None else -1
        for radius,states in sweep_states(reading,direction,max(missing_counts)):
            counts["literal_vote_transition_states_checked"] += 1
            for (m,a,b),k in states.items():
                for j,call in enumerate(calls(a,b,m,quorums)):
                    if call==direction:
                        key = (direction,m,j,k)
                        minima[key] = min(minima.get(key,radius),radius)
    for m in missing_counts:
        for j,name in enumerate(RULES):
            for direction,label in zip((1,-1),CLASSES,strict=True):
                curve = saved["first_error"][str(m)][name][label]
                require(sorted(map(int,curve))==budgets,"complete shift budget roster")
                best = None
                for k in budgets:
                    found = minima.get((direction,m,j,k))
                    if found is not None:
                        best = found if best is None else min(best,found)
                    card = curve[str(k)]
                    if best is None:
                        require(card is None,"no definitive error at any integer radius")
                        counts["unattainable_thresholds"] += 1
                    else:
                        require(card["first_error_radius_ticks"]==best,"first attainable integer radius over the full panel")
                        verify_witness(card,sites,matrix,quorums,direction,m,k,j)
                        counts["literal_panel_witnesses_checked"] += 1
                    counts["error_thresholds_checked"] += 1
    require(saved["zero_bias_review"]==zero_bias(sites,matrix,quorums,missing_counts),"separate literal zero-bias workload maxima")
    tickscale = saved["signal_ticks_per_unit"]
    for rule in RULES[:3]:
        for curve in saved["first_error"]["2"][rule].values():
            earlier = curve["2"]
            require(earlier is None or earlier["first_error_radius_ticks"]>300*tickscale,
                    "consistent with older two-shift paired-omission safety checks")
    return {"status":"PASS","source_readings_checked":800,**counts}
