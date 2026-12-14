"""Compute exact review and error extrema for bounded shared-panel calibration."""

import argparse
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-affine-calibration-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-affine-calibration-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_affine as parent
from run_affine import RULES, claim, digest, encoded, load, require

PPM = 1_000_000


def bind():
    plan = load(HERE / "protocol.json")
    receipt_pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == receipt_pin, "pinned affine calibration evidence")
    proof = load(RECEIPT)
    require(proof["byte_identical_replay"]
            and proof["status"] == proof["independent_audit"]["status"] == "PASS", "verified affine parent")
    for path, expected in proof["files_sha256"].items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified parent input")
    _, _, roles, origin, margin, controls, _, method = parent.bind()
    before = PARENT / "results/study.json"
    require(load(parent.FREEZE) == method and digest(parent.FREEZE) == proof["freeze_sha256"]
            and digest(before) == proof["study_sha256"], "same frozen panel and decision rules")
    require(plan["exact_missing_channels"] == 2 and plan["affected_channel_budgets"] == [2, 3]
            and plan["gain_halfwidth_ppm"] == [0, 30_000, 50_000, 150_000]
            and plan["offset_halfwidth_signal_units"] == 50, "registered affine workload scope")
    names = ("README.md", "protocol.json", "run_workload.py", "audit_workload.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": receipt_pin,
              "parent_study_sha256": proof["study_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, roles, origin, margin, controls, load(before), freeze


def channel_states(col, gain, offset):
    """Keep one exact (gain, offset) per attainable pair of strict vote masks."""
    lines = [(raw, t - raw, arm, 1 << idx) for idx, (raw, *cuts) in enumerate(col)
             for arm, t in enumerate(cuts)]
    active = [line for line in lines if abs(line[1]) <= offset + gain * line[0]]
    base = [0, 0]
    for y, d, arm, bit in lines:
        if d < -offset - gain * y:
            base[arm] |= bit
    events = {-gain, gain}
    for y, d, _, _ in active:
        events.update(x for edge in (-offset, offset) if -gain <= (x := Fraction(d - edge, y)) <= gain)
    for (y, d, _, _), (z, e, _, _) in combinations(active, 2):
        if y != z:
            x = Fraction(d - e, y - z)
            if -gain <= x <= gain and abs(d - y * x) <= offset:
                events.add(x)
    ordered = sorted(events)
    states = {}
    for x in (*ordered, *((left + right) / 2 for left, right in pairwise(ordered))):
        votes = base.copy()
        switches = {}
        for y, d, arm, bit in active:
            cut = d - y * x
            if cut < -offset:
                votes[arm] |= bit
            elif cut < offset:
                switches.setdefault(cut, [0, 0])[arm] |= bit
        states.setdefault(tuple(votes), (x, Fraction(-offset)))
        for low, high in pairwise([*sorted(switches), Fraction(offset)]):
            left, right = switches[low]
            votes[0] |= left
            votes[1] |= right
            states.setdefault(tuple(votes), (x, (low + high) / 2))
    return states


def nominal_masks(col):
    return tuple(sum(1 << i for i, row in enumerate(col) if row[0] > row[arm]) for arm in (1, 2))


def masks_digest(pairs):
    return sha256(encoded(sorted(pairs))).hexdigest()


def base_counts(nominal, kept, site_count):
    columns = [[nominal[ch][arm] for ch in kept] for arm in (0, 1)]
    groups = []
    for column in columns:
        group = [0] * (len(kept) + 1)
        for site in range(site_count):
            bit = 1 << site
            group[sum(bool(col & bit) for col in column)] |= bit
        groups.append(group)
    return groups


def cut_masks(counts, cut):
    exact = [counts[cut-i] if 0 <= cut-i < len(counts) else 0 for i in (1, 2, 3)]
    return (sum(counts[cut:]), *exact)


def reached(cut, one, two, three):
    base, a, b, c = cut
    return base | (a & one) | (b & two) | (c & three)


def panel_arms(cuts, selected, full):
    arms = []
    for (high, low), (a, b, c) in zip(cuts, selected, strict=True):
        one = a | b | c
        two = (a & b) | (c & (a | b))
        three = a & b & c
        arms.append((reached(high, one, two, three), full ^ reached(low, one, two, three)))
    (p, n), (q, m) = arms
    positive = p | q
    negative = n | m
    return (*arms, (positive & ~negative, negative & ~positive), (p & q, n & m))


def evaluate(plan, roles, origin, margin, controls, previous, marker):
    sites, matrix, quorums = parent.read_panel(roles, origin, margin, controls)
    columns = tuple(zip(*matrix, strict=True))
    channels = range(len(columns))
    nominal = list(map(nominal_masks, columns))
    missing = plan["exact_missing_channels"]
    radii = plan["gain_halfwidth_ppm"]
    metrics = plan["metrics"]
    offset = plan["offset_halfwidth_signal_units"] * roles["signal_ticks_per_unit"]
    choices = []
    fingerprints = []
    for col in columns:
        levels = {}
        signatures = []
        for level, radius in enumerate(radii):
            states = channel_states(col, Fraction(radius, PPM), offset)
            require(levels.keys() <= states.keys(), "nested gain rectangles")
            signatures.append(masks_digest(states))
            for masks, point in states.items():
                levels.setdefault(masks, (level, *point))
        choices.append([(a, b, level, g, d) for (a, b), (level, g, d) in levels.items()])
        fingerprints.append(signatures)
    sizes = [[sum(state[2] <= k for state in col) for col in choices] for k in range(len(radii))]
    full = (1 << len(sites)) - 1
    flaw = sum(1 << i for i, site in enumerate(sites) if site.flawed)
    clean = full ^ flaw
    extrema = {}
    for budget in plan["affected_channel_budgets"]:
        counts = [0] * len(radii)
        best = [[[-1] * len(metrics) for name in RULES] for radius in radii]
        cards = [[{} for name in RULES] for radius in radii]
        for omitted in combinations(channels, missing):
            present = sorted(set(channels) - set(omitted))
            for affected in combinations(present, budget):
                counts_by_vote = base_counts(nominal, sorted(set(present) - set(affected)), len(sites))
                cuts = tuple((cut_masks(c, q), cut_masks(c, q - missing))
                             for c, q in zip(counts_by_vote, quorums, strict=True))
                states = [choices[ch] for ch in affected]
                if budget == 2:
                    states.append([(0, 0, 0, None, None)])
                for a, b, c in product(*states):
                    level = max(a[2], b[2], c[2])
                    counts[level] += 1
                    for arm, (yes, no) in enumerate(panel_arms(cuts, ((a[0], b[0], c[0]), (a[1], b[1], c[1])), full)):
                        review = full ^ (yes | no)
                        scores = (review.bit_count(), (review & flaw).bit_count(),
                                  (no & flaw).bit_count(), (yes & clean).bit_count())
                        old = best[level][arm]
                        for k, score in enumerate(scores):
                            if score > old[k]:
                                old[k] = score
                                cards[level][arm][metrics[k]] = {
                                    "maximum": score, "panel_scores": dict(zip(metrics, scores, strict=True)),
                                    "omitted": list(omitted),
                                    "calibrations": [{"channel": ch, "gain": str(s[3]), "offset_ticks": str(s[4])}
                                                     for ch, s in zip(affected, (a, b, c)[:budget], strict=True)],
                                }
        curve = extrema[str(budget)] = {}
        for level, radius in enumerate(radii):
            if level > 0:
                for arm, name in enumerate(RULES):
                    for metric in metrics:
                        earlier = cards[level-1][arm][metric]
                        if metric not in cards[level][arm] or earlier["maximum"] >= cards[level][arm][metric]["maximum"]:
                            cards[level][arm][metric] = earlier
            for name, card in zip(RULES, cards[level], strict=True):
                for label in ("false_negatives", "false_positives"):
                    prior = previous["first_error"][str(plan["offset_halfwidth_signal_units"])][str(missing)][name][label[:-1]][str(budget)]
                    require(bool(card[label]["maximum"]) == (prior is not None and prior["first_gain_radius_ppm"] <= radius),
                            "registered checkpoints agree with prior first-error existence")
            curve[str(radius)] = {"state_assignments": sum(counts[:level+1]), "by_rule": dict(zip(RULES, cards[level], strict=True))}
    return marker | {"sites": len(sites), "flawed_sites": flaw.bit_count(), "channel_state_counts": sizes,
                     "channel_masks_sha256": fingerprints, "offset_halfwidth_ticks": offset, "extrema": extrema}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh workload study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned affine workload freeze")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256,
              "parent_study_sha256": freeze["parent_study_sha256"]}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(*inputs, marker))
        print(digest(study))
        return
    require(load(first) == marker and digest(study) == args.study_sha256, "pinned affine workload result")
    if args.action == "replay":
        require(study.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical affine workload replay")
        print(args.study_sha256)
    else:
        from audit_workload import audit
        proof = audit(*inputs, marker, load(study))
        sys.stdout.buffer.write(encoded(proof | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
