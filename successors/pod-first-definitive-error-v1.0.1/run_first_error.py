"""Compute first definitive error radii for the frozen simulated panel."""

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-outage-diversity-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-outage-diversity-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0,str(PARENT))
import run_outage_diversity as parent
from run_outage_diversity import branch, claim, digest, encoded, joined, load, require, rule_rows

RULES = ("four_vote","five_vote","joint","consensus")
CLASSES = ("false_positive","false_negative")
SCOPES = ("all","clean","flawed")


def bind():
    plan = load(HERE/"protocol.json")
    proof = load(RECEIPT)
    pin = plan["outage_diversity_receipt_sha256"]
    require(pin==digest(RECEIPT) and proof["byte_identical_replay"]
            and proof["status"]==proof["independent_audit"]["status"]=="PASS","pinned outage-diversity verification")
    for path,expected in proof["files_sha256"].items():
        src = OWNER/path
        require(src.resolve()==src and src.is_relative_to(OWNER) and digest(src)==expected,"confined pinned prior input")
    _,_,roles,origin,margin,controls,_,method = parent.bind()
    before = PARENT/"results/study.json"
    require(load(parent.FREEZE)==method and digest(parent.FREEZE)==proof["freeze_sha256"]
            and digest(before)==proof["study_sha256"] and plan["rules"]==list(RULES),"same frozen panel and fusion")
    deviation = load(HERE/"deviation.json")
    original = HERE.with_name("pod-first-definitive-error-v1")
    require(digest(original/"freeze.json")==deviation["parent_freeze_sha256"]
            and digest(original/"results/first-attempt.json")==deviation["parent_first_attempt_sha256"]
            and digest(original/"results/study.json")==deviation["parent_study_sha256"],"same frozen rejected audit and result")
    original_method = load(original/"freeze.json")
    require(all(digest(original/name)==expected for name,expected in original_method["files_sha256"].items()),
            "unchanged original scientific method")
    files = ("protocol.json","README.md","run_first_error.py","audit_first_error.py","deviation.json")
    frozen = {"study":plan["study"],"outage_diversity_receipt_sha256":pin,
              "files_sha256":{name:digest(HERE/name) for name in files}}
    return plan,roles,origin,margin,controls,frozen


def decisions(votes, missing, quorums):
    a,b = (branch(v,q,missing) for v,q in zip(votes,quorums,strict=True))
    return a,b,joined(a,b),a if a==b else 0


def options(margins, direction):
    events = {0}
    for x in margins:
        if direction==1 and x<=0:
            events.add(1-x)
        if direction==-1 and x>0:
            events.add(x)
    return [(radius, tuple(int(x+direction*radius>0) for x in margins)) for radius in sorted(events)]


def site_states(matrix,direction,max_missing):
    states = {(0,0,0,0):(0,0,0)}
    for index,margins in enumerate(matrix):
        reached = {}
        bit = 1 << index
        choices = options(margins,direction)
        for (m,k,p,q),(cost,shifted,omitted) in states.items():
            if m<max_missing:
                key = (m+1,k,p,q)
                candidate = (cost,shifted,omitted|bit)
                if key not in reached or candidate<reached[key]:
                    reached[key] = candidate
            for radius,(a,b) in choices:
                changed = bool(radius)
                key = (m,k+changed,p+a,q+b)
                candidate = (max(cost,radius),shifted | (bit if changed else 0),omitted)
                if key not in reached or candidate<reached[key]:
                    reached[key] = candidate
        states = reached
    return states


def indices(mask):
    return [i for i in range(mask.bit_length()) if mask & (1 << i)]


def panel_witness(sites,matrix,quorums,rule,site_index,radius,shifted,erased,direction):
    affected = indices(shifted)
    missing = indices(erased)
    score = Counter()
    for site,reading in zip(sites,matrix,strict=True):
        votes = tuple(sum(channel not in missing and p+direction*radius*(channel in affected)>0
                          for channel,p in enumerate(branch)) for branch in zip(*reading,strict=True))
        value = decisions(votes,len(missing),quorums)[rule]
        score["review" if value==0 else "correct" if value==(1 if site.flawed else -1) else "wrong"] += 1
        if site.code==sites[site_index].code:
            require(value==direction,"literal first-error witness at the signed radius")
    return {"first_error_radius_ticks":radius,"specimen":sites[site_index].code,"shifted_channels":affected,
            "signed_offset_ticks":direction*radius,"missing_channels":missing,
            "panel_outcome":{key:score[key] for key in ("correct","review","wrong")}}


def nominal_workload(sites,matrix,quorums,missing_counts):
    table = {}
    channels = range(len(matrix[0]))
    for m in missing_counts:
        peak = [[0]*len(SCOPES) for _ in RULES]
        individual = [set() for _ in RULES]
        for erased in combinations(channels,m):
            counts = [[0]*len(SCOPES) for _ in RULES]
            for i,(site,reading) in enumerate(zip(sites,matrix,strict=True)):
                votes = tuple(sum(x>0 for channel,x in enumerate(column) if channel not in erased)
                              for column in zip(*reading,strict=True))
                for j,call in enumerate(decisions(votes,m,quorums)):
                    if call==0:
                        counts[j][0] += 1
                        counts[j][2 if site.flawed else 1] += 1
                        individual[j].add(i)
            for j,row in enumerate(counts):
                peak[j] = list(map(max,zip(peak[j],row,strict=True)))
        table[str(m)] = {name:{
            "shared":dict(zip(SCOPES,peak[j],strict=True)),
            "site_specific":{"all":len(individual[j]),"flawed":sum(sites[i].flawed for i in individual[j]),
                             "clean":sum(not sites[i].flawed for i in individual[j])}}
            for j,name in enumerate(RULES)}
    return table


def evaluate(plan,roles,origin,margin,controls,marker):
    sites = origin.decode()
    branches = list(rule_rows(roles,origin,margin,sites))
    for name,q,thresholds,_ in branches:
        require(controls["rules"][name]["quorum"]==q
                and controls["rules"][name]["thresholds_ticks"]==thresholds,"same label-blind frozen thresholds")
    quorums = tuple(q for _,q,_,_ in branches)
    matrix = [list(zip(*rows,strict=True)) for rows in zip(*(source for _,_,_,source in branches),strict=True)]
    missing_counts,budgets = (plan[key] for key in ("exact_missing_channels","shifted_channel_budgets"))
    require(len(sites)==len(matrix)==80 and len({site.code for site in sites})==80
            and all(len(row)==10 for row in matrix),"complete literal table roster")
    minima = {}
    states_checked = 0
    for i,(site,reading) in enumerate(zip(sites,matrix,strict=True)):
        direction = -1 if site.flawed else 1
        states = site_states(reading,direction,max(missing_counts))
        states_checked += len(states)
        for (m,k,p,q),(radius,shifted,erased) in states.items():
            for rule,call in enumerate(decisions((p,q),m,quorums)):
                if call==direction:
                    marker_key = (direction,m,k,rule)
                    candidate = (radius,i,shifted,erased)
                    if marker_key not in minima or candidate<minima[marker_key]:
                        minima[marker_key] = candidate
    curves = {}
    for m in missing_counts:
        curves[str(m)] = {}
        for rule,name in enumerate(RULES):
            series = {}
            for direction,label in zip((1,-1),CLASSES,strict=True):
                best = None
                rows = {}
                for k in budgets:
                    trial = minima.get((direction,m,k,rule))
                    if trial is not None and (best is None or trial<best):
                        best = trial
                    if best is None:
                        rows[str(k)] = None
                    else:
                        radius,i,shifted,erased = best
                        rows[str(k)] = panel_witness(sites,matrix,quorums,rule,i,radius,shifted,erased,direction)
                series[label] = rows
            curves[str(m)][name] = series
    workload = nominal_workload(sites,matrix,quorums,missing_counts)
    original = load(HERE.with_name("pod-first-definitive-error-v1")/"results/study.json")
    require(curves==original["first_error"] and all(
        row["shared"]==original["zero_bias_review"][m][name]["shared"]
        and row["site_specific"]["all"]==original["zero_bias_review"][m][name]["site_specific"]["all"]
        for m,rules in workload.items() for name,row in rules.items()), "only the nominal site-specific class totals change")
    return marker | {"specimens":len(sites),"channels":len(matrix[0]),
                     "signal_ticks_per_unit":roles["signal_ticks_per_unit"],"site_states_checked":states_checked,
                     "first_error":curves,"zero_bias_review":workload}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action=="seal":
        require(not OUT.exists(),"fresh first-error sensitivity study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE)==method and digest(FREEZE)==args.freeze_sha256,"pinned first-error method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,evaluate(*inputs,marker))
        print(digest(study))
        return
    require(load(first)==marker and digest(study)==args.study_sha256,"pinned first-error result")
    if args.action=="audit":
        from audit_first_error import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(study),marker) | {"study_sha256":args.study_sha256}))
    else:
        require(study.read_bytes()==encoded(evaluate(*inputs,marker)),"byte-identical first-error replay")
        print(args.study_sha256)


if __name__=="__main__":
    main()
