"""Certify mixed-omission referral curves for both quorums together."""

import argparse
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-mixed-omissions-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/pod-mixed-omissions-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_joint_quorum.py", "audit_joint_quorum.py")

sys.path.insert(0, str(PARENT))
import run_panel_mixed_omissions as parent
from run_panel_mixed_omissions import (SCOPES, apply, at_budget, claim, closest, count_at, digest, encoded,
                                      histogram_cells, load, masks, require, rule_rows, states)


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    proof = load(RECEIPT)
    require(pin == digest(RECEIPT) and proof["status"] == proof["independent_audit"]["status"] == "PASS"
            and proof["byte_identical_replay"], "pinned mixed-omission evidence")
    for path, expected in proof["files_sha256"].items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined pinned input")
    mixed, roles, origin, margin, _, method = parent.bind()
    outcome = PARENT / "results/study.json"
    require(digest(parent.FREEZE) == proof["freeze_sha256"] and load(parent.FREEZE) == method
            and digest(outcome) == proof["study_sha256"] and load(PARENT / "results/first-attempt.json") == {
                "study": mixed["study"], "freeze_sha256": proof["freeze_sha256"], "parent_study_sha256": method["parent_study_sha256"]},
            "same first mixed-omission capture")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, mixed, roles, origin, margin, load(outcome), freeze


def joint_states(first, second, limit):
    left = iter(states(first, limit))
    right = iter(states(second, limit))
    a, b = next(left, None), next(right, None)
    while a is not None and b is not None:
        lo, hi = max(a.low, b.low), min(a.high, b.high)
        require(lo <= hi, "two contiguous shift partitions cover the same range")
        yield (a.votes, b.votes, closest(lo, hi))
        if a.high == hi:
            a = next(left, None)
        if b.high == hi:
            b = next(right, None)


def branch_masks(q, shared, compiled, a, b):
    vote = a | b
    both = a & b
    low = q-shared
    reached = {k: apply(selector, vote, both) for k, selector in compiled.items()}
    lo, hi = reached[low], reached[q]
    zero = lo ^ hi
    one = ((hi ^ reached[q+1]) | (reached[low-1] ^ lo)) if shared < 2 else 0
    two = ((reached[q+1] ^ reached[q+2]) | (reached[low-2] ^ reached[low-1])) if shared == 0 else 0
    return lo, hi, zero, one, two


def panel_histograms(rows, labels, quorums, limit):
    columns = [tuple(zip(*row, strict=True)) for row in rows]
    choices = [tuple(joint_states(a, b, limit)) for a, b in zip(*columns, strict=True)]
    nominals = [[sum(1 << i for i, margin in enumerate(col) if margin > 0) for col in matrix] for matrix in columns]
    n = len(labels)
    channels = range(len(choices))
    flaw = sum(1 << i for i, label in enumerate(labels) if label)
    full = (1 << n)-1
    clean = full ^ flaw
    tables = {scope: [{} for _ in range(3)] for scope in SCOPES}
    assignments = 0
    for shared in range(3):
        for dropped in combinations(channels, shared):
            for i, j in combinations(channels, 2):
                excluded = {*dropped, i, j}
                selectors = []
                for nominal, q in zip(nominals, quorums, strict=True):
                    active = [mask for ch, mask in enumerate(nominal) if ch not in excluded]
                    base = [sum((mask >> row) & 1 for mask in active) for row in range(n)]
                    selectors.append({k: masks(base, k) for k in histogram_cells(q, shared)})
                first = ((0, 0, 0),) if i in dropped else choices[i]
                second = ((0, 0, 0),) if j in dropped else choices[j]
                assignments += len(first)*len(second)
                for a4, a5, x in first:
                    for b4, b5, y in second:
                        low4, high4, z4, o4, t4 = branch_masks(quorums[0], shared, selectors[0], a4, b4)
                        low5, high5, z5, o5, t5 = branch_masks(quorums[1], shared, selectors[1], a5, b5)
                        if ((high4 | high5) & clean) | (flaw & (~low4 | ~low5)):
                            raise ValueError("a definitive branch call disagrees with the archived label")
                        if (high4 & ~low5) | (high5 & ~low4):
                            raise ValueError("conflicting definitive calls invalidate monotone workload")
                        z = z4 & z5
                        le1 = (z4 | o4) & (z5 | o5)
                        le2 = (z4 | o4 | t4) & (z5 | o5 | t5)
                        one, two = le1 ^ z, le2 ^ le1
                        radius = max(abs(x), abs(y))
                        for scope, mask in zip(SCOPES, (full, flaw), strict=True):
                            sig = ((z & mask).bit_count(), (one & mask).bit_count(), (two & mask).bit_count())
                            table = tables[scope][shared]
                            old = table.get(sig)
                            if old is None or radius < old[0]:
                                table[sig] = (radius, (i, j), (x, y), dropped)
    return tables, assignments


def branch(positives, quorum, omitted):
    if positives >= quorum:
        return 1
    if positives+omitted < quorum:
        return -1
    return 0


def joined(a, b):
    return a or b if a*b >= 0 else 0


def literal_witness(rows, labels, quorums, scope, budget, state):
    _, pair, offsets, shared = state
    shifts = dict(zip(pair, offsets, strict=True))
    remaining = set(range(len(rows[0][0])))-set(shared)
    votes = [{ch for ch in remaining if source[ch]+shifts.get(ch, 0) > 0} for matrix in rows for source in matrix]
    candidates = []
    n = len(labels)
    for i, label in enumerate(labels):
        if scope == "flawed_sites" and not label:
            continue
        local = (votes[i], votes[n+i])
        if joined(*(branch(len(pos), q, len(shared)) for pos, q in zip(local, quorums, strict=True))) == 0:
            continue
        least = next((erased for k in range(1, 3-len(shared)) for erased in combinations(sorted(remaining), k)
                      if all(branch(len(pos-set(erased)), q, len(shared)+k) == 0
                             for pos, q in zip(local, quorums, strict=True))), None)
        if least is not None:
            candidates.append((len(least), i, least))
    added = {}
    for cost, i, omitted in sorted(candidates):
        if cost > budget:
            break
        budget -= cost
        added[i] = omitted
    counts = {"clean": 0, "flawed": 0}
    for i, label in enumerate(labels):
        omitted = set(added.get(i, ()))
        calls = [branch(len(votes[j*n+i]-omitted), q, len(shared)+len(omitted)) for j, q in enumerate(quorums)]
        decision = joined(*calls)
        require(not decision or (decision == 1) == label, "joined call agrees with protected label")
        if not decision:
            counts["flawed" if label else "clean"] += 1
    return {"channels": pair, "offsets_ticks": offsets, "shared_omitted": shared,
            "local_erased_cells": [[i, ch] for i, group in sorted(added.items()) for ch in group],
            "unresolved_by_class": counts}


def curve(rows, labels, quorums, scope, table, radius, maximum, budgets, originals):
    options = [(sig, witness) for sig, witness in table.items() if witness[0] <= radius]
    steps, witnesses = [], {}
    for budget in range(maximum+1):
        best, state = max(((at_budget(sig, budget), value) for sig, value in options), key=lambda card: card[0])
        require(best <= min(count_at(before, budget) for before in originals), "joint workload bounded by both predecessors")
        if not steps or steps[-1][1] < best:
            steps.append([budget, best])
        if budget in budgets:
            record = literal_witness(rows, labels, quorums, scope, budget, state)
            classes = record["unresolved_by_class"]
            require(best == (sum(classes.values()) if scope == "all_sites" else classes["flawed"]), "literal erasures attain workload")
            witnesses[str(budget)] = {"count": best, **record}
    return {"steps": steps, "witnesses": witnesses}


def evaluate(plan, mixed, roles, origin, margin, before, marker):
    data = origin.decode()
    branches = list(rule_rows(roles, origin, margin, data))
    require([rule for rule, *_ in branches] == plan["rules"], "same frozen rule roster")
    for rule, q, threshold, rows in branches:
        require(q == before["rules"][rule]["quorum"] and threshold == before["rules"][rule]["thresholds_ticks"]
                and len(rows) == mixed["panel_sites"], "exact held-out thresholds and panel")
    matrices = [rows for _, _, _, rows in branches]
    quorums = [q for _, q, _, _ in branches]
    labels = [site.flawed for site in data]
    for a, b in zip(*matrices, strict=True):
        require(all(x <= y for x, y in zip(a, b, strict=True)) or all(x >= y for x, y in zip(a, b, strict=True)),
                "votes are nested at each site for every shifted reading")
    radii = [str(x) for x in mixed["calibration_radius_checkpoints_ticks"]]
    tables, assignments = panel_histograms(matrices, labels, quorums, int(radii[-1]))
    maximum, budgets = mixed["maximum_local_cells"], set(mixed["local_budget_checkpoints"])
    scores = {}
    for radius in radii:
        scores[radius] = {}
        for shared in range(3):
            key = str(shared)
            scores[radius][key] = {}
            for scope in SCOPES:
                originals = [before["rules"][name]["mixed_omission_curves"][radius][key][scope]["steps"] for name in plan["rules"]]
                scores[radius][key][scope] = curve(matrices, labels, quorums, scope, tables[scope][shared], int(radius),
                                                   maximum, budgets, originals)
    return marker | {"sites": len(data), "signal_ticks_per_unit": roles["signal_ticks_per_unit"],
                     "panel_assignments": assignments, "curves": scores}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh joint quorum study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned joint quorum method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    require(digest(result) == args.study_sha256 and load(first) == marker, "pinned first joint quorum result")
    if args.action == "replay":
        require(result.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical joint quorum replay")
        print(args.study_sha256)
    else:
        from audit_joint_quorum import audit
        proof = audit(*inputs, load(result), marker)
        sys.stdout.buffer.write(encoded(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
