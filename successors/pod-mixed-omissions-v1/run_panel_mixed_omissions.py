"""Compute exact review-load curves with shared omissions and local erasures."""

import argparse
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-differential-bias-v1")
RECEIPT = OWNER / "docs/results/2026/11-28/pod-differential-bias-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_panel_mixed_omissions.py", "audit_panel_mixed_omissions.py")
SCOPES = ("all_sites", "flawed_sites")

sys.path.insert(0, str(PARENT))
import run_differential as parent
from differential import apply, closest, masks, states
from run_differential import claim, count_at, digest, encoded, load, require, rule_rows


def bind():
    plan = load(HERE / "protocol.json")
    receipt_pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == receipt_pin, "pinned differential bias receipt")
    receipt = load(RECEIPT)
    pins = receipt["files_sha256"]
    manifest = PARENT / "results/export-manifest.json"
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in pins.items()),
            "unchanged parent study and export receipt")
    require(load(manifest)["byte_identical_replay"], "verified parent differential bias replay")
    prior, roles, origin, margin, _, method = parent.bind()
    result_name = (PARENT / "results/study.json").relative_to(OWNER).as_posix()
    study = parent.recorded(parent.admit(method, receipt["files_sha256"][(PARENT / "freeze.json").relative_to(OWNER).as_posix()]),
                            pins[result_name])
    require(study["sites"] == plan["panel_sites"] and study["maximum_omissions"] == roles["maximum_omissions"] == 2
            and plan["maximum_local_cells"] == plan["panel_sites"]*roles["maximum_omissions"]
            and max(plan["calibration_radius_checkpoints_ticks"]) == prior["maximum_radius_ticks"],
            "same panel, vote thresholds and per-site omission bound")
    freeze = {
        "study": plan["study"], "parent_receipt_sha256": receipt_pin, "parent_study_sha256": pins[result_name],
        "files_sha256": {name: digest(HERE / name) for name in FILES},
    }
    return plan, roles, origin, margin, study, freeze


def histogram_cells(q, shared):
    """Vote thresholds that distinguish cost zero, one and two."""
    low, high = q-shared, q
    thresholds = {low, high}
    for cost in range(1, 3-shared):
        thresholds.update((low-cost, low-cost+1, high+cost-1, high+cost))
    return tuple(sorted(thresholds))


def histogram_states(rows, labels, q, limit):
    columns = tuple(zip(*rows, strict=True))
    channel_ids = range(len(columns))
    choices = [tuple((part.votes, closest(part.low, part.high)) for part in states(col, limit)) for col in columns]
    nominal = [sum(1 << i for i, margin in enumerate(col) if margin > 0) for col in columns]
    flaws = sum(1 << i for i, flaw in enumerate(labels) if flaw)
    clean = ((1 << len(rows))-1) ^ flaws
    tables = {scope: [{} for _ in range(3)] for scope in SCOPES}
    assignments = 0
    for shared in range(3):
        low = q-shared
        thresholds = histogram_cells(q, shared)
        for dropped in combinations(channel_ids, shared):
            for i, j in combinations(channel_ids, 2):
                active = [mask for ch, mask in enumerate(nominal) if ch not in dropped and ch not in (i, j)]
                base_tally = [sum((mask >> row) & 1 for mask in active) for row in range(len(rows))]
                selectors = tuple(masks(base_tally, value) for value in thresholds)
                left = ((0, 0),) if i in dropped else choices[i]
                right = ((0, 0),) if j in dropped else choices[j]
                assignments += len(left)*len(right)
                for a, x in left:
                    for b, y in right:
                        high_vote, both = a | b, a & b
                        reached = {n: apply(s, high_vote, both) for n, s in zip(thresholds, selectors, strict=True)}
                        open_sites = reached[low] ^ reached[q]
                        if (reached[q] & clean) | (flaws & ~reached[low]):
                            raise ValueError("the inherited family must have no definite mistakes")
                        one = ((reached[q] ^ reached[q+1]) | (reached[low-1] ^ reached[low])) if shared < 2 else 0
                        two = ((reached[q+1] ^ reached[q+2]) | (reached[low-2] ^ reached[low-1])) if shared == 0 else 0
                        radius = max(abs(x), abs(y))
                        for scope, bins in zip(SCOPES, ((open_sites, one, two), (open_sites & flaws, one & flaws, two & flaws)), strict=True):
                            signature = tuple(bits.bit_count() for bits in bins)
                            table = tables[scope][shared]
                            old = table.get(signature)
                            if old is None or radius < old[0]:
                                table[signature] = (radius, (i, j), (x, y), dropped)
    return tables, assignments


def at_budget(signature, budget):
    base, one, two = signature
    paid = min(budget, one)
    return base+paid+min(two, (budget-paid)//2)


def literal_witness(rows, labels, q, scope, budget, state):
    _, pair, offsets, shared = state
    shifts = dict(zip(pair, offsets, strict=True))
    candidates = []
    positives = []
    unknown = len(shared)
    for i, margins in enumerate(rows):
        pos = [ch for ch, value in enumerate(margins) if ch not in shared and value+shifts.get(ch, 0) > 0]
        positives.append(set(pos))
        if scope == "flawed_sites" and not labels[i]:
            continue
        v = len(pos)
        if v >= q:
            cost, options = v-q+1, pos
        elif v+unknown < q:
            cost = q-v-unknown
            options = [ch for ch in range(len(margins)) if ch not in shared and ch not in pos]
        else:
            continue
        if cost <= 2-unknown:
            require(len(options) >= cost, "enough observed votes to remove")
            candidates.append((cost, i, options[:cost]))
    local = {}
    left = budget
    for cost, i, options in sorted(candidates):
        if cost > left:
            break
        left -= cost
        local[i] = options
    unresolved = {"clean": 0, "flawed": 0}
    for i, (pos, flawed) in enumerate(zip(positives, labels, strict=True)):
        removed = local.get(i, [])
        yes = len(pos.difference(removed))
        if yes < q <= yes+unknown+len(removed):
            unresolved["flawed" if flawed else "clean"] += 1
    return {"channels": pair, "offsets_ticks": offsets, "shared_omitted": shared,
            "local_erased_cells": [[i, ch] for i, chosen in sorted(local.items()) for ch in chosen],
            "unresolved_by_class": unresolved}


def work_curve(rows, labels, q, scope, table, radius, maximum, budgets):
    available = tuple((sig, witness) for sig, witness in table.items() if witness[0] <= radius)
    steps, witnesses = [], {}
    for budget in range(maximum+1):
        best, state = max(((at_budget(sig, budget), witness) for sig, witness in available), key=lambda card: card[0])
        if not steps or steps[-1][1] < best:
            steps.append([budget, best])
        if budget in budgets:
            witness = literal_witness(rows, labels, q, scope, budget, state)
            classes = witness["unresolved_by_class"]
            total = sum(classes.values()) if scope == "all_sites" else classes["flawed"]
            require(total == best, "literal erasures attain the exact count")
            witnesses[str(budget)] = {"count": best, **witness}
    return {"steps": steps, "witnesses": witnesses}


def parent_controls(tables, before, limit):
    controls = 0
    for scope, metric in zip(SCOPES, ("unresolved", "flawed_unresolved"), strict=True):
        histogram = [-1]*(limit+1)
        for table in tables[scope]:
            for sig, state in table.items():
                radius = state[0]
                histogram[radius] = max(histogram[radius], sig[0])
        best = -1
        for radius, count in enumerate(histogram):
            best = max(best, count)
            require(best == count_at(before["models"]["independent"][metric]["steps"], radius),
                    "zero local budget reproduces the parent curve at every radius")
            controls += 1
    return controls


def evaluate(plan, roles, origin, margin, prior, marker):
    data = origin.decode()
    labels = [s.flawed for s in data]
    rules = {}
    for rule, q, thresholds, rows in rule_rows(roles, origin, margin, data):
        inherited = prior["rules"][rule]
        require(inherited["quorum"] == q and inherited["thresholds_ticks"] == thresholds and len(rows) == plan["panel_sites"],
                "all sites and original held-out quorums")
        limit = prior["maximum_radius_ticks"]
        tables, assignments = histogram_states(rows, labels, q, limit)
        controls = parent_controls(tables, inherited, limit)
        cards = {
            str(radius): {
                str(shared): {scope: work_curve(rows, labels, q, scope, tables[scope][shared], radius, plan["maximum_local_cells"],
                                                set(plan["local_budget_checkpoints"])) for scope in SCOPES}
                for shared in range(3)}
            for radius in plan["calibration_radius_checkpoints_ticks"]}
        rules[rule] = {
            "quorum": q, "thresholds_ticks": thresholds, "mixed_omission_curves": cards,
            "panel_vote_state_assignments": assignments, "parent_no_local_controls": controls,
            "reachable_histograms": {scope: [len(t) for t in tables[scope]] for scope in SCOPES},
        }
    return marker | {"sites": len(data), "signal_ticks_per_unit": roles["signal_ticks_per_unit"], "rules": rules}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh mixed-omission study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned mixed-omission method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256, "parent_study_sha256": method["parent_study_sha256"]}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    require(load(first) == marker and digest(result) == args.study_sha256, "pinned first mixed-omission outcome")
    if args.action == "replay":
        require(result.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical mixed-omission replay")
        print(args.study_sha256)
    else:
        from audit_panel_mixed_omissions import audit
        proof = audit(*inputs, load(result), marker)
        sys.stdout.buffer.write(encoded(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
