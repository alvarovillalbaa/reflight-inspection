"""Maximize simulated certification workload with an exact reference input."""

import argparse
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-affine-shared-certificate-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-affine-shared-certificate-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_shared_certificate as shared
from run_shared_certificate import METRICS, PPM, add, card, claim, digest, encoded, lane, load, require, search, tree


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned shared certificate receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
            "verified shared certificate parent")
    for path, want in proof["files_sha256"].items():
        source = OWNER / path
        require(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == want,
                "confined verified parent input")
    parent, panel, _, offset, frozen = shared.bind()
    require(load(shared.FREEZE) == frozen and digest(shared.FREEZE) == proof["freeze_sha256"]
            and digest(shared.STUDY) == proof["study_sha256"], "same frozen predecessor")
    for field in ("exact_missing_channels", "affected_channel_budgets", "gain_halfwidth_ppm", "offset_halfwidth_signal_units"):
        require(plan[field] == parent[field], "same registered calibration envelope")
    require(plan["reference_signal_units"] == [0, 200, 220, 240] and plan["primary_reference_signal_units"] == 220
            and plan["reference_readout_error_signal_units"] == 0, "registered reference scope")
    names = ("README.md", "protocol.json", "run_reference_certificate.py", "audit_reference_certificate.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin, "parent_study_sha256": proof["study_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in names}}
    ticks_per_unit = Fraction(offset, plan["offset_halfwidth_signal_units"])
    return plan, panel, load(shared.STUDY), offset, ticks_per_unit, freeze


def columns_for(matrix, signs, reference, radius):
    return [[(y-reference, tuple(value for t in (a-reference, b-reference) for value in (t, t+sign*radius*abs(t))))
             for row, sign in zip(matrix, signs, strict=True) for y, a, b in (row[ch],)]
            for ch in range(len(matrix[0]))]


def profiles(column, radius, negate):
    events = {-radius, radius}
    for centered, cuts in column:
        if centered:
            events.update(g for t in cuts if -radius <= (g := t/centered - 1) <= radius)
    events = sorted(events)
    masks = {}
    for g in (*events, *((a+b)/2 for a, b in pairwise(events))):
        masks.setdefault(shared.literal(column, g, 0, negate), g)
    return masks


def evaluate(plan, panel, earlier, offset, ticks_per_unit, marker):
    _, matrix, _ = panel
    omitted = plan["exact_missing_channels"]
    signs, unit, guard, flaw, need = shared.prepare(panel, omitted)
    negate = lane(sign == -1 for sign in signs)
    channels = tuple(range(len(matrix[0])))
    masks = dict(zip(METRICS, (guard, flaw, guard ^ flaw), strict=True))
    result = {}
    for level in plan["reference_signal_units"]:
        anchor = ticks_per_unit * level
        for ppm in plan["gain_halfwidth_ppm"]:
            radius = Fraction(ppm, PPM)
            require(anchor * radius <= offset, "admissible silent offsets cover all gains")
            columns = columns_for(matrix, signs, anchor, radius)
            catalogs = [profiles(col, radius, negate) for col in columns]
            roots = [tree(sorted(p, key=lambda words: (p[words], words))) for p in catalogs]
            nominal = [shared.literal(col, Fraction(0), 0, negate) for col in columns]
            fingerprint = sha256(encoded([sorted(p) for p in catalogs])).hexdigest()
            for budget in plan["affected_channel_budgets"]:
                best = {metric: {metric: -1} for metric in METRICS}

                def score(words):
                    return shared.referrals(words, unit, guard, need, budget)

                def offer(words):
                    mask = score(add(fixed, *words))
                    gains = [catalogs[ch][v] for ch, v in zip(shifted, words, strict=True)]
                    points = tuple((g, -anchor*g) for g in gains)
                    witness = card(mask, flaw, pair, shifted, points)
                    for metric in METRICS:
                        if witness[metric] > best[metric][metric]:
                            best[metric] = witness

                supports = nodes = 0
                for pair in combinations(channels, omitted):
                    remaining = [ch for ch in channels if ch not in pair]
                    for shifted in combinations(remaining, budget):
                        supports += 1
                        fixed = add(*(nominal[ch] for ch in remaining if ch not in shifted))
                        setup = tuple(roots[ch] for ch in shifted)
                        ceiling = score(add(fixed, *(root.floor for root in setup)))
                        for metric, cohort in masks.items():
                            if (ceiling & cohort).bit_count() <= best[metric][metric]:
                                continue
                            counts = [0]
                            search(fixed, setup, lambda w: score(w) & cohort, lambda w, mask: offer(w),
                                   lambda: best[metric][metric], counts)
                            nodes += counts[0]
                comparator = earlier["checkpoints"][f"{budget}/{ppm}"]["maxima"]
                require(all(best[m][m] <= comparator[m][m] for m in METRICS), "side data can only reduce referrals")
                result[f"{level}/{budget}/{ppm}"] = {"maxima": best, "supports": supports, "search_nodes": nodes,
                                                       "profile_counts": [len(x) for x in catalogs], "profiles_sha256": fingerprint}
    return marker | {"sites": len(matrix), "checkpoints": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh reference certificate study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned reference certificate freeze")
    marker = {"study": freeze["study"], "parent_study_sha256": freeze["parent_study_sha256"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned reference certificate study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical reference certificate replay")
        print(args.study_sha256)
    else:
        from audit_reference_certificate import verify
        print(encoded(verify(*inputs, marker, load(STUDY)) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
