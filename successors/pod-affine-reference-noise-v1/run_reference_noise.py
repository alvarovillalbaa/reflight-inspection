"""Find exact first-referral reference error margins and best placement."""

import argparse
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-affine-reference-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-affine-reference-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"
FLAGS = ((1, 0), (0, 1), (1, 1))

sys.path.insert(0, str(PARENT))
import run_reference_certificate as parent
from run_reference_certificate import PPM, claim, digest, encoded, load, require, shared


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned exact reference receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
            "verified exact reference parent")
    for path, want in proof["files_sha256"].items():
        source = OWNER / path
        require(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == want,
                "confined verified parent input")
    old, panel, _, offset, scale, frozen = parent.bind()
    require(load(parent.FREEZE) == frozen and digest(parent.FREEZE) == proof["freeze_sha256"]
            and digest(parent.STUDY) == proof["study_sha256"], "same frozen predecessor")
    for field in ("exact_missing_channels", "affected_channel_budgets", "gain_halfwidth_ppm", "offset_halfwidth_signal_units"):
        require(plan[field] == old[field], "same calibration envelope")
    require(plan["fixed_reference_signal_units"] == old["reference_signal_units"]
            and plan["reference_design_domain_signal_units"] == [200, 240]
            and plan["maximum_reference_readout_error_signal_units"] == 7, "registered reference error study")
    names = ("README.md", "protocol.json", "run_reference_noise.py", "audit_reference_noise.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin, "parent_study_sha256": proof["study_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, panel, load(parent.STUDY), offset, scale, freeze


@dataclass(frozen=True, order=True)
class Flip:
    channel: int
    x: int
    t: int
    a: int
    c: int

    def raw_cost(self, reference, gain):
        return (abs(self.x-self.t)-gain*(self.a*abs(self.x-reference)+self.c*abs(self.t-reference)))/2


@dataclass(frozen=True)
class Role:
    site: int
    arm: int
    sign: int
    supporting: tuple
    flips: int
    choices: tuple


def roles(panel, omitted, lo, hi, gain, cap):
    _, matrix, quorums = panel
    signs, *_ = shared.prepare(panel, omitted)
    for i, (row, sign) in enumerate(zip(matrix, signs, strict=True)):
        for arm, q in enumerate(quorums, start=1):
            cuts = [(ch, item[0], item[arm]) for ch, item in enumerate(row)
                    if (item[0] > item[arm]) == (sign == 1)]
            wanted = len(cuts) - (q if sign == 1 else len(row)-q+1) + 1 - omitted
            options = []
            for ch, y, t in cuts:
                flips = [Flip(ch, y, t, a, c) for a, c in FLAGS]
                viable = tuple(f for f in flips if min(f.raw_cost(lo, gain), f.raw_cost(hi, gain)) <= cap)
                if viable:
                    options.append(viable)
            if len(options) >= wanted:
                yield Role(i, arm, sign, tuple(ch for ch, _, _ in cuts), wanted, tuple(options))


def bottleneck(role, reference, gain, budget):
    def cost(flip):
        raw = flip.raw_cost(reference, gain)
        return max(Fraction(0), raw), role.sign == -1 and raw >= 0

    if role.flips <= 0:
        return (Fraction(0), False), ()
    states = {(0, 0, 0): ((Fraction(0), False), ())}
    for group in role.choices:
        extra = {}
        for f in group:
            threshold = cost(f)
            for (p, q, n), (value, used) in states.items():
                key = p+f.a, q+f.c, n+1
                if max(key[:2]) <= budget and key[2] <= role.flips:
                    candidate = max(value, threshold), used+(f,)
                    if key not in extra or candidate < extra[key]:
                        extra[key] = candidate
        for key, candidate in extra.items():
            if key not in states or candidate < states[key]:
                states[key] = candidate
    return min((v for key, v in states.items() if key[-1] == role.flips), default=None)


def first_referral(role_list, reference, gain, budget, cap):
    values = []
    for role in role_list:
        got = bottleneck(role, reference, gain, budget)
        if got and got[0][0] <= cap:
            values.append((got[0], role.site, role.arm, got[1], role))
    require(values, "a first referral lies in the registered error strip")
    result = min(values, key=lambda v: v[:4])
    return result[0], result[3], result[4]


def design_events(role_list, lo, hi, gain, cap):
    flips = sorted({f for role in role_list for group in role.choices for f in group})
    knots = {lo, hi} | {Fraction(k) for f in flips for k in (f.x, f.t) if lo < k < hi}
    events = set(knots)
    for a, b in pairwise(sorted(knots)):
        lines = {(Fraction(0), Fraction(0)), (Fraction(0), cap)}
        for f in flips:
            s, t = f.raw_cost(a, gain), f.raw_cost(b, gain)
            if min(s, t) <= cap:
                m = (t-s)/(b-a)
                lines.add((m, s-m*a))
        for (m, c), (n, d) in combinations(sorted(lines), 2):
            if m != n and a < (r := (d-c)/(m-n)) < b:
                events.add(r)
    return sorted(events)


def direction(value):
    return (value > 0) - (value < 0)


def witness(panel, reference, gain, budget, omitted, first, cap):
    (_, matrix, _), ((edge, opened), changes, role) = panel, first
    noise = edge + min(Fraction(1, 100), (cap-edge)/2) if opened else edge
    require(not opened or noise > edge, "strict endpoint has an interior witness")
    lost = tuple(ch for ch in role.supporting if ch not in {f.channel for f in changes})[:omitted]
    require(len(lost) == omitted, "witness can erase supporting channels")
    cards = []
    for f in changes:
        g = -role.sign*f.a*gain*direction(f.x-reference)
        h = role.sign*f.c*gain*direction(f.t-reference)
        d = 2*role.sign*noise
        diff = -reference*(g-h)-d
        b, c = f.a*diff/(f.a+f.c), -f.c*diff/(f.a+f.c)
        alt = reference+((1+g)*(f.x-reference)-d)/(1+h)
        cards.append({"channel": f.channel, "true_affected": bool(f.a), "alternate_affected": bool(f.c),
                      "true_gain": str(g), "alternate_gain": str(h), "true_offset_ticks": str(b),
                      "alternate_offset_ticks": str(c), "true_error_ticks": str(d/2),
                      "alternate_error_ticks": str(-d/2), "alternate_source_ticks": str(alt)})
    return {"radius_ticks": str(edge), "safe_at_radius": opened, "witness_error_ticks": str(noise),
            "anchor_ticks": str(reference), "site": role.site, "arm": role.arm, "nominal_sign": role.sign,
            "omitted": list(lost), "channel_witnesses": cards, "budget": budget}


def evaluate(plan, panel, old, offset, scale, marker):
    lo, hi = (r*scale for r in plan["reference_design_domain_signal_units"])
    cap = plan["maximum_reference_readout_error_signal_units"]*scale
    omit = plan["exact_missing_channels"]
    result = {}
    for ppm in plan["gain_halfwidth_ppm"]:
        gain = Fraction(ppm, PPM)
        require(hi*gain+2*cap <= offset, "offset feasibility over the full design strip")
        design = tuple(roles(panel, omit, lo, hi, gain, cap))
        zero = tuple(roles(panel, omit, 0, 0, gain, cap))
        events = design_events(design, lo, hi, gain, cap)
        for budget in plan["affected_channel_budgets"]:
            fixed = {}
            for level in plan["fixed_reference_signal_units"]:
                ref = level*scale
                value = first_referral(design if level else zero, ref, gain, budget, cap)
                prior = old["checkpoints"][f"{level}/{budget}/{ppm}"]["maxima"]["total"]["total"]
                require((value[0] == (0, False)) == bool(prior), "zero-noise limit matches the exact-reference result")
                fixed[str(level)] = witness(panel, ref, gain, budget, omit, value, cap)
            samples = [(r, first_referral(design, r, gain, budget, cap)) for r in events]
            best_numeric = max(value[0][0] for _, value in samples)
            for (a, v), (b, w) in pairwise(samples.copy()):
                if v[0][0] == w[0][0] == best_numeric:
                    r = (a+b)/2
                    samples.append((r, first_referral(design, r, gain, budget, cap)))
            r, value = max(samples, key=lambda p: (p[1][0], -p[0]))
            result[f"{budget}/{ppm}"] = {"fixed": fixed, "optimum": witness(panel, r, gain, budget, omit, value, cap),
                                         "design_event_count": len(events), "design_events_sha256": sha256(encoded([str(x) for x in events])).hexdigest()}
    return marker | {"sites": len(panel[0]), "checkpoints": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh reference noise study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned reference noise freeze")
    marker = {"study": freeze["study"], "parent_study_sha256": freeze["parent_study_sha256"],
              "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned reference noise study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical reference noise replay")
        print(args.study_sha256)
    else:
        from audit_reference_noise import verify
        print(encoded(verify(*inputs, marker, load(STUDY)) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
