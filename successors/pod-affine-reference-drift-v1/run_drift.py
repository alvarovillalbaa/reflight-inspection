"""Certify gain drift margins for fixed and optimized reference levels."""

import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-affine-reference-noise-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-affine-reference-noise-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_reference_noise as parent
from run_reference_noise import (
    FLAGS, PPM, Role, claim, design_events, digest, direction, encoded,
    first_referral, load, require, shared,
)


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["reference_noise_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"] and receipt["gitless"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "certified reference-noise baseline")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want, "confined verified panel inputs")
    old, panel, exact, offset, scale, previous = parent.bind()
    require(load(parent.FREEZE) == previous and digest(parent.FREEZE) == receipt["freeze_sha256"]
            and digest(parent.STUDY) == receipt["study_sha256"], "same audited reference-noise result")
    require(set(plan["base_gain_halfwidth_ppm"]) <= set(old["gain_halfwidth_ppm"]), "registered base gain bounds")
    names = ("README.md", "protocol.json", "run_drift.py", "audit_drift.py")
    marker = {"study": plan["study"], "source_sha256": paths, "files_sha256": {p: digest(HERE / p) for p in names}}
    return plan, old, panel, offset, scale, load(parent.STUDY), marker


@dataclass(frozen=True, order=True)
class DriftFlip:
    channel: int
    x: int
    t: int
    a: int
    c: int
    noise: Q

    def raw_cost(self, reference, gain):
        baseline = abs(self.x - self.t) - gain * (self.a * abs(self.x - reference) + self.c * abs(self.t - reference))
        return (baseline - 2 * self.noise) / (self.a * self.x + self.c * self.t)


def candidate_roles(panel, omitted, lo, hi, gain, noise, cap):
    _, matrix, quorums = panel
    signs, *_ = shared.prepare(panel, omitted)
    for site, (row, sign) in enumerate(zip(matrix, signs, strict=True)):
        for arm, quorum in enumerate(quorums, 1):
            votes = [(i, x[0], x[arm]) for i, x in enumerate(row) if (x[0] > x[arm]) == (sign == 1)]
            needed = len(votes) - (quorum if sign == 1 else len(row) - quorum + 1) + 1 - omitted
            options = []
            for ch, x, t in votes:
                options_at_channel = [DriftFlip(ch, x, t, p, q, noise) for p, q in FLAGS]
                viable = tuple(f for f in options_at_channel if min(f.raw_cost(lo, gain), f.raw_cost(hi, gain)) <= cap)
                if viable:
                    options.append(viable)
            if len(options) >= needed:
                yield Role(site, arm, sign, tuple(v[0] for v in votes), needed, tuple(options))


def witness(reference, gain, noise, omitted, cap, first):
    (edge, opened), changes, role = first
    drift = edge + min(Q(1, 100000), (cap - edge) / 2) if opened else edge
    require(not opened or drift > edge, "strict endpoint admits an interior drift witness")
    sign = role.sign
    changed = {f.channel for f in changes}
    lost = tuple(i for i in role.supporting if i not in changed)[:omitted]
    require(len(lost) == omitted, "erase the required supporting readings")
    cards = []
    for f in changes:
        g = -sign * f.a * gain * direction(f.x - reference)
        h = sign * f.c * gain * direction(f.t - reference)
        d, q = -sign * f.a * drift, sign * f.c * drift
        ref_gap = 2 * sign * noise
        offset_gap = -reference * (g - h) - ref_gap
        b, c = f.a * offset_gap / (f.a + f.c), -f.c * offset_gap / (f.a + f.c)
        x = ((1 + h) * reference + (1 + g) * (f.x - reference) + d * f.x - ref_gap) / (1 + h + q)
        cards.append({"channel": f.channel, "true_affected": bool(f.a), "alternate_affected": bool(f.c),
                      "true_gain": g, "alternate_gain": h, "true_drift": d, "alternate_drift": q,
                      "true_offset_ticks": b, "alternate_offset_ticks": c, "true_error_ticks": ref_gap / 2,
                      "alternate_error_ticks": -ref_gap / 2, "alternate_source_ticks": x})
    return {"reference_ticks": reference, "drift_halfwidth": edge, "safe_at_bound": opened, "witness_drift": drift,
            "site": role.site, "arm": role.arm, "nominal_sign": sign, "omitted": lost, "channels": cards}


def build(plan, old, panel, offset, scale, prior, marker):
    lo, hi = (r * scale for r in old["reference_design_domain_signal_units"])
    cap = Q(plan["max_gain_change_ppm"], PPM)
    omitted = old["exact_missing_channels"]
    require(len(panel[0]) == prior["sites"] == 80 and all(x > 0 for row in panel[1] for vals in row for x in vals),
            "same positive simulated panel")
    checkpoints = {}
    for ppm in plan["base_gain_halfwidth_ppm"]:
        gain = Q(ppm, PPM)
        for level in plan["reference_noise_halfwidth_signal_units"]:
            noise = level * scale
            require(gain + cap < 1 and hi * gain + 2 * noise <= offset, "positive gains and joint offset feasibility")
            roles = tuple(candidate_roles(panel, omitted, lo, hi, gain, noise, cap))
            zero = tuple(candidate_roles(panel, omitted, Q(0), Q(0), gain, noise, cap))
            events = design_events(roles, lo, hi, gain, cap)
            for budget in old["affected_channel_budgets"]:
                fixed = {}
                for nominal in old["fixed_reference_signal_units"]:
                    reference = nominal * scale
                    found = first_referral(roles if reference else zero, reference, gain, budget, cap)
                    inherited = prior["checkpoints"][f"{budget}/{ppm}"]["fixed"][str(nominal)]
                    old_noise = Q(inherited["radius_ticks"])
                    require((found[0] == (Q(0), False)) ==
                            (noise > old_noise or noise == old_noise and not inherited["safe_at_radius"]),
                            "zero gain change matches the earlier reference-noise threshold")
                    fixed[str(nominal)] = witness(reference, gain, noise, omitted, cap, found)
                rows = [(r, first_referral(roles, r, gain, budget, cap)) for r in events]
                best = max(item[0][0] for _, item in rows)
                for (a, u), (b, v) in pairwise(rows.copy()):
                    if u[0][0] == v[0][0] == best:
                        r = (a + b) / 2
                        rows.append((r, first_referral(roles, r, gain, budget, cap)))
                r, winner = max(rows, key=lambda x: (x[1][0], -x[0]))
                checkpoints[f"{budget}/{ppm}/{level}"] = {"fixed": fixed,
                    "optimal_reference": witness(r, gain, noise, omitted, cap, winner), "placement_events": len(events)}
    return marker | {"sites": len(panel[0]), "checkpoints": checkpoints}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh reference drift study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned reference drift method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned reference drift outcome")
    if args.action == "replay":
        require(encoded(build(*inputs, marker)) == STUDY.read_bytes(), "byte-identical reference drift replay")
        print(args.study_sha256)
    else:
        from audit_drift import audit
        output = audit(*inputs, load(STUDY), marker) | {"study_sha256": args.study_sha256}
        sys.stdout.buffer.write(encoded(output))


if __name__ == "__main__":
    main()
