"""Certify and stress the complete-panel joint decision using exact arithmetic."""

import argparse
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-affine-workload-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-affine-workload-verification.json"
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_workload as predecessor
from run_workload import PPM, RULES, claim, digest, encoded, load, require


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned affine workload receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS"
            and proof["byte_identical_replay"], "verified affine workload parent")
    for path, expected in proof["files_sha256"].items():
        source = OWNER / path
        require(source.resolve() == source and source.is_relative_to(OWNER)
                and digest(source) == expected, "confined verified parent input")
    parent, roles, origin, margin, controls, _, frozen = predecessor.bind()
    archive_path = PARENT / "results/study.json"
    require(load(predecessor.FREEZE) == frozen and digest(predecessor.FREEZE) == proof["freeze_sha256"]
            and digest(archive_path) == proof["study_sha256"], "same frozen predecessor")
    for key in ("exact_missing_channels", "affected_channel_budgets", "gain_halfwidth_ppm",
                "offset_halfwidth_signal_units"):
        require(plan[key] == parent[key], "same registered calibration envelope")
    require(plan["primary"] == {"affected_channels": 3, "gain_halfwidth_ppm": 50_000}, "registered primary")
    names = ("README.md", "protocol.json", "run_certificate.py", "audit_certificate.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin, "parent_study_sha256": proof["study_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, predecessor.parent.read_panel(roles, origin, margin, controls), load(archive_path), freeze


def overlap(lo, hi, threshold, vote, gain, offset):
    """Intersect a closed observed interval with a threshold category's image."""
    span = gain * abs(threshold) + offset
    return hi > threshold - span if vote else lo <= threshold + span


@lru_cache(maxsize=16384)
def tradeoffs(reading, threshold, gain, offset, forward):
    vote = reading > threshold
    span = gain * abs(reading) + offset if forward else 0
    return tuple((p, q) for p, q in ((1, 0), (0, 1), (1, 1))
                 if (forward or not p)
                 and overlap(reading - p * span, reading + p * span, threshold, not vote, q * gain, q * offset))


def capacity(choices, budget):
    """Maximize flips using forward-only, inverse-only, either or both costs."""
    counts = Counter(choices)
    forward = counts[((1, 0),)] + counts[((1, 0), (1, 1))]
    inverse = counts[((0, 1),)] + counts[((0, 1), (1, 1))]
    either = counts[((1, 0), (0, 1), (1, 1))]
    both = counts[((1, 1),)]
    best = 0
    for used in range(min(both, budget) + 1):
        remaining = budget - used
        p, q = min(forward, remaining), min(inverse, remaining)
        best = max(best, used + p + q + min(either, 2 * remaining - p - q))
    return best


def decision(row, omitted, quorums, gain, offset, budget, forward, expected=None,
             alternatives=tradeoffs, limit=capacity):
    """Return the invariant decision, or check its guarantee against a known source."""
    arms = []
    for arm, quorum in enumerate(quorums, start=1):
        kept = [(item[0], item[arm]) for ch, item in enumerate(row) if ch not in omitted]
        votes = sum(reading > threshold for reading, threshold in kept)
        if expected != -1:
            falls = limit((alternatives(y, t, gain, offset, forward) for y, t in kept if y > t), budget)
            if votes - falls >= quorum:
                arms.append(1)
                continue
        if expected != 1:
            rises = limit((alternatives(y, t, gain, offset, forward) for y, t in kept if y <= t), budget)
            if votes + rises + len(omitted) < quorum:
                arms.append(-1)
                continue
        return 0
    return arms[0] if arms[0] == arms[1] else 0


def largest(counts):
    return max((count, pair) for pair, count in counts.items())


def observed(row, changes):
    return tuple(((1 + changes[ch][0]) * item[0] + changes[ch][1], *item[1:])
                 if ch in changes else item for ch, item in enumerate(row))


def score_panel(matrix, nominal, labels, archive, gain, offset, budget, decide):
    scores = {}
    calls = []
    for rule in RULES:
        for metric, case in archive[rule].items():
            changes = {cal["channel"]: (Fraction(cal["gain"]), Fraction(cal["offset_ticks"]))
                       for cal in case["calibrations"]}
            pair = tuple(case["omitted"])
            require(len(changes) <= budget and not set(changes) & set(pair)
                    and all(abs(g) <= gain and abs(b) <= offset for g, b in changes.values()), "valid archived stress")
            outcomes = [decide(observed(row, changes), pair, False) for row in matrix]
            require(all(call == 0 or call == base for call, base in zip(outcomes, nominal, strict=True)),
                    "certified stress calls agree with nominal")
            calls.extend(outcomes)
            scores[f"{rule}/{metric}"] = {"review": outcomes.count(0),
                                         "review_flawed": sum(not x and y for x, y in zip(outcomes, labels, strict=True))}
    return scores, sha256(encoded(calls)).hexdigest()


def evaluate(plan, panel, archive, marker, alternatives=tradeoffs, limit=capacity):
    sites, matrix, quorums = panel
    labels = [bool(site.flawed) for site in sites]
    require(sum(labels) == 40, "frozen label split")
    nominal = [predecessor.parent.decisions(tuple(sum(item[0] > item[a] for item in obs)
                                                  for a in (1, 2)), 0, quorums)[2] for obs in matrix]
    offset = archive["offset_halfwidth_ticks"]
    pairs = list(combinations(range(10), plan["exact_missing_channels"]))
    result = {}
    role_count = 0
    for budget in plan["affected_channel_budgets"]:
        for ppm in plan["gain_halfwidth_ppm"]:
            gain = Fraction(ppm, PPM)

            def decide(row, pair, forward, expected=None):
                return decision(row, pair, quorums, gain, offset, budget, forward, expected, alternatives, limit)

            possible, identity, possibly_flawed = {}, {}, {}
            rows = []
            for pair in pairs:
                fixed = [decide(row, pair, False, base) if base else 0 for row, base in zip(matrix, nominal, strict=True)]
                robust = [decide(row, pair, True, base) if base else 0 for row, base in zip(matrix, nominal, strict=True)]
                require(all(flag == 0 or flag == clean for flag, clean in zip(robust, fixed, strict=True)),
                        "forward envelope contains identity observations")
                possible[pair] = robust.count(0)
                identity[pair] = fixed.count(0)
                possibly_flawed[pair] = sum(not x and y for x, y in zip(robust, labels, strict=True))
                rows.extend(zip(fixed, robust, strict=True))
            cases = archive["extrema"][str(budget)][str(ppm)]["by_rule"]
            scores, stress_digest = score_panel(matrix, nominal, labels, cases, gain, offset, budget, decide)
            upper, pair = largest(possible)
            flawed, flaw_pair = largest(possibly_flawed)
            unchanged, unchanged_pair = largest(identity)
            lower = max([unchanged, *(s["review"] for s in scores.values())])
            require(lower <= upper, "attaining stress cannot exceed the sitewise sum")
            result[f"{budget}/{ppm}"] = {"shared_panel_review_lower_bound": lower, "shared_panel_review_upper_bound": upper,
                                         "upper_pair": pair, "flawed_review_upper_bound": flawed, "flawed_upper_pair": flaw_pair,
                                         "identity_review_maximum": unchanged, "identity_review_pair": unchanged_pair,
                                         "site_omission_roles_sha256": sha256(encoded(rows)).hexdigest(),
                                         "stress_cases": scores, "stress_calls_sha256": stress_digest}
            role_count += len(rows)
    return marker | {"sites": len(matrix), "nominal_review": nominal.count(0),
                     "nominal_errors": sum(x != (1 if y else -1) and x != 0 for x, y in zip(nominal, labels, strict=True)),
                     "site_omission_checkpoint_roles": role_count, "checkpoints": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, panel, archive, freeze = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(), "fresh affine certificate study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned affine certificate freeze")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256,
              "parent_study_sha256": freeze["parent_study_sha256"]}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first, marker)
        claim(RESULT, evaluate(plan, panel, archive, marker))
        print(digest(RESULT))
        return
    require(load(first) == marker and digest(RESULT) == args.study_sha256, "pinned affine certificate study")
    if args.action == "replay":
        require(encoded(evaluate(plan, panel, archive, marker)) == RESULT.read_bytes(), "byte-identical study replay")
        print(args.study_sha256)
    else:
        from audit_certificate import verify
        print(encoded(verify(plan, panel, archive, marker, RESULT.read_bytes())).decode(), end="")


if __name__ == "__main__":
    main()
