"""Find exact review counts with bounded diversity of specimen outages."""

import argparse
from bisect import bisect_left
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-joint-quorum-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-joint-quorum-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_outage_diversity.py", "audit_outage_diversity.py")
LIMITS = (1, 2, 3, 4, "unrestricted")

sys.path.insert(0, str(PARENT))
import run_joint_quorum as parent
from run_joint_quorum import apply, branch, claim, count_at, digest, encoded, joined, joint_states, load, masks, require, rule_rows


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin and receipt["byte_identical_replay"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "pinned parent verification")
    for path, expected in receipt["files_sha256"].items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined pinned input")
    ancestor, mixed, roles, origin, margin, controls, frozen = parent.bind()
    before = PARENT / "results/study.json"
    require(load(parent.FREEZE) == frozen and digest(parent.FREEZE) == receipt["freeze_sha256"]
            and digest(before) == receipt["study_sha256"] and load(PARENT / "results/first-attempt.json") == {
                "study": ancestor["study"], "freeze_sha256": receipt["freeze_sha256"]}, "pinned parent first capture")
    method = {"study": plan["study"], "parent_receipt_sha256": pin, "parent_study_sha256": digest(before),
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, mixed, roles, origin, margin, controls, load(before), method


def inputs(plan, roles, origin, margin, sites, controls):
    require(len(sites) == len({row.code for row in sites}) == plan["specimens"]
            and all(len(row.signals) == plan["channels"] for row in sites)
            and plan["omissions_per_specimen"] == roles["maximum_omissions"] == 2
            and plan["maximum_distinct_pairs"] == list(LIMITS), "exact specimen and outage domain")
    branches = list(rule_rows(roles, origin, margin, sites))
    require([rule for rule, *_ in branches] + ["joint"] == plan["rules"], "same frozen rule roster")
    for name, quorum, thresholds, _ in branches:
        require(controls["rules"][name]["quorum"] == quorum
                and controls["rules"][name]["thresholds_ticks"] == thresholds, "same frozen thresholds")
    return [rows for _, _, _, rows in branches], [q for _, q, _, _ in branches]


@lru_cache(maxsize=8192)
def coverage(profile):
    """Return each exact maximum with one attaining collection of sets."""
    ranked = sorted(profile, key=lambda mask: (-mask.bit_count(), mask))
    maximal = []
    for mask in ranked:
        if not any(mask & superset == mask for superset in maximal):
            maximal.append(mask)
    union = 0
    for mask in maximal:
        union |= mask
    full = union.bit_count()
    best = (-1, ())
    results = []
    for k in LIMITS[:-1]:
        if best[0] < full and k <= len(maximal):
            for selection in combinations(maximal, k):
                bits = 0
                for mask in selection:
                    bits |= mask
                count = bits.bit_count()
                if count > best[0]:
                    best = count, selection
                if count == full:
                    break
        results.append(best)
    results.append(best if best[0] == full else (full, tuple(maximal)))
    return tuple(results)


def enumerated_profiles(rows, quorums, radii, flaws):
    columns = [list(zip(*matrix, strict=True)) for matrix in rows]
    choices = [tuple(joint_states(a, b, max(radii))) for a, b in zip(*columns, strict=True)]
    nominal = [[sum(1 << i for i, margin in enumerate(col) if margin > 0) for col in matrix] for matrix in columns]
    n = len(rows[0])
    clean = ((1 << n) - 1) ^ flaws
    pairs = tuple(combinations(range(len(choices)), 2))
    for i, j in pairs:
        selectors = []
        for dropped in pairs:
            omit_i, omit_j = i in dropped, j in dropped
            excluded = {*dropped, i, j}
            thresholds = []
            for votes, quorum in zip(nominal, quorums, strict=True):
                active = [mask for ch, mask in enumerate(votes) if ch not in excluded]
                base = [sum((mask >> index) & 1 for mask in active) for index in range(n)]
                thresholds += [masks(base, quorum - 2), masks(base, quorum)]
            selectors.append((dropped, omit_i, omit_j, *thresholds))
        for a4, a5, x in choices[i]:
            for b4, b5, y in choices[j]:
                profiles = ({}, {}, {})
                for dropped, omit_i, omit_j, lo4, hi4, lo5, hi5 in selectors:
                    left4, left5 = (0, 0) if omit_i else (a4, a5)
                    right4, right5 = (0, 0) if omit_j else (b4, b5)
                    any4, both4 = left4 | right4, left4 & right4
                    any5, both5 = left5 | right5, left5 & right5
                    low4, high4 = apply(lo4, any4, both4), apply(hi4, any4, both4)
                    low5, high5 = apply(lo5, any5, both5), apply(hi5, any5, both5)
                    require(not (((high4 | high5) & clean) | (flaws & (~low4 | ~low5))), "definitive calls agree with labels")
                    require(not ((high4 & ~low5) | (high5 & ~low4)), "compatible definitive calls")
                    open4, open5 = low4 ^ high4, low5 ^ high5
                    profiles[0][open4] = profiles[1][open5] = profiles[2][open4 & open5] = dropped
                yield max(abs(x), abs(y)), (i, j), (x, y), profiles


def witness(sites, rows, quorums, rule, state):
    count, channels, offsets, selected = state
    dropped = [next((pair for mask, pair in selected if mask & (1 << i)), selected[0][1])
               for i in range(len(sites))]
    biases = dict(zip(channels, offsets, strict=True))
    calls = {"flawed": 0, "clean": 0}
    for i, (site, missing) in enumerate(zip(sites, dropped, strict=True)):
        votes = [sum(value + biases.get(ch, 0) > 0 for ch, value in enumerate(matrix[i]) if ch not in missing)
                 for matrix in rows]
        decisions = [branch(v, q, len(missing)) for v, q in zip(votes, quorums, strict=True)]
        call = joined(*decisions) if rule == 2 else decisions[rule]
        if not call:
            calls["flawed" if site.flawed else "clean"] += 1
    return {"count": count, "channels": channels, "offsets_ticks": offsets, "used_pairs": sorted(set(dropped)),
            "omitted_by_specimen": {site.code: pair for site, pair in zip(sites, dropped, strict=True)},
            "review_by_class": calls}


def evaluate(plan, mixed, roles, origin, margin, controls, before, marker):
    sites = origin.decode()
    rows, quorums = inputs(plan, roles, origin, margin, sites, controls)
    flaws = sum(1 << i for i, site in enumerate(sites) if site.flawed)
    radii = mixed["calibration_radius_checkpoints_ticks"]
    best = [[[[(-1, None, None, ()) for _ in LIMITS] for _ in parent.SCOPES] for _ in plan["rules"]] for _ in radii]
    states = 0
    for radius, channels, offsets, profiles in enumerated_profiles(rows, quorums, radii, flaws):
        states += 1
        first = bisect_left(radii, radius)
        for profile, scores in zip(profiles, best[first], strict=True):
            flawed_profile = {mask & flaws: pair for mask, pair in profile.items()}
            for source, scope in zip((profile, flawed_profile), scores, strict=True):
                for i, (count, selected) in enumerate(coverage(frozenset(source))):
                    if count > scope[i][0]:
                        scope[i] = (count, channels, offsets, tuple((mask, source[mask]) for mask in selected))
    results = {}
    for r, radius in enumerate(radii):
        results[str(radius)] = {}
        for j, name in enumerate(plan["rules"]):
            results[str(radius)][name] = {}
            for s, scope in enumerate(parent.SCOPES):
                scores = best[r][j][s]
                if r:
                    scores[:] = [max(a, b, key=lambda state: state[0]) for a, b in zip(scores, best[r-1][j][s], strict=True)]
                shared = before["curves"][str(radius)]["2"][scope]["steps"] if name == "joint" else (
                    controls["rules"][name]["mixed_omission_curves"][str(radius)]["2"][scope]["steps"])
                local = before["curves"][str(radius)]["0"][scope]["steps"] if name == "joint" else (
                    controls["rules"][name]["mixed_omission_curves"][str(radius)]["0"][scope]["steps"])
                require(scores[0][0] == count_at(shared, 0)
                        and scores[-1][0] == count_at(local, mixed["maximum_local_cells"]), "inherited boundary controls")
                results[str(radius)][name][scope] = {str(k): witness(sites, rows, quorums, j, state)
                                                    for k, state in zip(LIMITS, scores, strict=True)}
    return marker | {"specimens": len(sites), "signal_ticks_per_unit": roles["signal_ticks_per_unit"],
                     "calibration_states": states, "outage_pairs": 45, "curves": results}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *bound, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh outage-diversity study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned outage-diversity method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*bound, marker))
        print(digest(result))
        return
    require(digest(result) == args.study_sha256 and load(first) == marker, "pinned first outage-diversity result")
    if args.action == "replay":
        require(result.read_bytes() == encoded(evaluate(*bound, marker)), "byte-identical outage-diversity replay")
        print(args.study_sha256)
    else:
        from audit_outage_diversity import audit
        proof = audit(*bound, load(result), marker)
        sys.stdout.buffer.write(encoded(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
