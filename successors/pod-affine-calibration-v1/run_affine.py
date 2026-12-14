"""Compute exact first-error gain thresholds for fixed offset allowances."""

import argparse
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-first-definitive-error-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-first-definitive-error-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_first_error as prior
from run_first_error import CLASSES, RULES, claim, decisions, digest, encoded, indices, load, require, rule_rows


def bind():
    plan = load(HERE / "protocol.json")
    receipt_pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == receipt_pin, "pinned first-error verification")
    receipt = load(RECEIPT)
    require(receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified first-error archive")
    for path, h in receipt["files_sha256"].items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == h, "confined verified parent inputs")
    old, roles, origin, margin, controls, method = prior.bind()
    before = PARENT / "results/study.json"
    require(load(prior.FREEZE) == method and digest(prior.FREEZE) == receipt["freeze_sha256"]
            and digest(before) == receipt["study_sha256"], "same first-error rules and thresholds")
    files = ("protocol.json", "README.md", "run_affine.py", "audit_affine.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": receipt_pin,
              "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in files}}
    return plan, old, roles, origin, margin, controls, load(before), freeze


def read_panel(roles, origin, margin, controls):
    sites = origin.decode()
    branches = list(rule_rows(roles, origin, margin, sites))
    for name, quorum, thresholds, _ in branches:
        require(controls["rules"][name]["quorum"] == quorum
                and controls["rules"][name]["thresholds_ticks"] == thresholds, "same label-blind rule thresholds")
    matrix = []
    for index, site in enumerate(sites):
        readings = []
        for ch, y in enumerate(site.signals):
            ticks = y*roles["signal_ticks_per_unit"]
            require(ticks == int(ticks) and ticks > 0, "positive exact signal for affine extrema")
            t = int(ticks)
            readings.append((t, *(t-b[3][index][ch] for b in branches)))
        matrix.append(readings)
    require(len(sites) == 80 and all(len(row) == 10 for row in matrix), "complete simulated panel")
    return sites, matrix, tuple(b[1] for b in branches)


def votes(row, signed_gain, signed_offset, scale):
    y, a, b = row
    transformed = y*(scale+signed_gain)+signed_offset*scale
    return int(transformed > a*scale), int(transformed > b*scale)


def options(row, direction, offset, scale, maximum):
    baseline = votes(row, 0, 0, scale)
    y, *thresholds = row
    levels = {0}
    for t in thresholds:
        cross = ((t-y-offset)*scale)//y+1 if direction > 0 else -(((t+offset-y)*scale)//y)
        if 0 < cross <= maximum:
            levels.add(cross)
    yield 0, False, baseline
    previous = baseline
    for g in sorted(levels):
        altered = votes(row, direction*g, direction*offset, scale)
        if altered != previous:
            yield g, True, altered
            previous = altered


def reached(readings, direction, offset, scale, maximum, max_missing):
    states = {(0, 0, 0, 0): (0, 0, 0)}
    for index, row in enumerate(readings):
        bit = 1 << index
        choices = list(options(row, direction, offset, scale, maximum))
        next_states = {}
        for (m, k, v, w), (radius, gain_mask, miss_mask) in states.items():
            if m < max_missing:
                key = m+1, k, v, w
                candidate = radius, gain_mask, miss_mask | bit
                if key not in next_states or candidate < next_states[key]:
                    next_states[key] = candidate
            for value, changed, (a, b) in choices:
                key = m, k+changed, v+a, w+b
                candidate = max(value, radius), gain_mask | (bit if changed else 0), miss_mask
                if key not in next_states or candidate < next_states[key]:
                    next_states[key] = candidate
        states = next_states
    return states


def witness(sites, readings, quorums, arm, best, direction, offset, scale):
    radius, target, changed, missing = best
    out = Counter()
    for i, (site, tape) in enumerate(zip(sites, readings, strict=True)):
        tallies = [0, 0]
        for ch, row in enumerate(tape):
            bit = 1 << ch
            if missing & bit:
                continue
            altered = bool(changed & bit)
            a,b = votes(row, direction*radius*altered, direction*offset*altered, scale)
            tallies[0] += a
            tallies[1] += b
        call = decisions(tuple(tallies), missing.bit_count(), quorums)[arm]
        truth = 1 if site.flawed else -1
        if i == target:
            require(call == direction == -truth, "same fixed assignment attains a definitive error")
        out["review" if call == 0 else "correct" if call == truth else "wrong"] += 1
    return {"first_gain_radius_ppm": radius, "specimen": sites[target].code, "shifted_channels": indices(changed),
            "missing_channels": indices(missing), "signed_gain_ppm": direction*radius,
            "signed_offset_ticks": direction*offset, "panel_outcome": {k: out[k] for k in ("correct", "review", "wrong")}}


def evaluate(plan, old, roles, origin, margin, controls, before, marker):
    sites, readings, quorums = read_panel(roles, origin, margin, controls)
    scale, ceiling = (plan[k] for k in ("gain_ticks_per_unit", "maximum_gain_radius_ppm"))
    require(scale == ceiling == 1000000 and old["rules"] == list(RULES), "same rules and bounded affine distortion")
    missing, budgets = old["exact_missing_channels"], old["shifted_channel_budgets"]
    fits = {}
    for units in plan["offset_halfwidth_signal_units"]:
        offset = units*roles["signal_ticks_per_unit"]
        minima = {}
        for i,(site,tape) in enumerate(zip(sites,readings,strict=True)):
            direction = -1 if site.flawed else 1
            for (m,k,p,q),(g,affected,erased) in reached(tape,direction,offset,scale,ceiling,max(missing)).items():
                for arm,call in enumerate(decisions((p,q),m,quorums)):
                    if call == direction:
                        key = m, k, direction, arm
                        candidate = g, i, affected, erased
                        if key not in minima or candidate < minima[key]:
                            minima[key] = candidate
        curves = fits[str(units)] = {}
        for m in missing:
            by_rule = curves[str(m)] = {}
            for arm,name in enumerate(RULES):
                by_direction = by_rule[name] = {}
                for direction,label in zip((1,-1),CLASSES,strict=True):
                    curve = by_direction[label] = {}
                    best = None
                    for k in budgets:
                        trial = minima.get((m,k,direction,arm))
                        if trial is not None and (best is None or trial < best):
                            best = trial
                        previous = before["first_error"][str(m)][name][label][str(k)]
                        require((best is not None and best[0] == 0)
                                == (previous is not None and previous["first_error_radius_ticks"] <= offset),
                                "exact offset-only limit recovered")
                        curve[str(k)] = None if best is None else witness(
                            sites,readings,quorums,arm,best,direction,offset,scale)
    return marker | {"specimens":len(sites),"channels":len(readings[0]),"gain_limit_ppm":ceiling,
                     "signal_ticks_per_unit":roles["signal_ticks_per_unit"],"first_error":fits}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh affine calibration study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned affine calibration method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256,
              "parent_study_sha256":method["parent_study_sha256"]}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(*inputs, marker))
        print(digest(study))
        return
    require(load(first) == marker and digest(study) == args.study_sha256, "pinned affine calibration result")
    if args.action == "replay":
        require(study.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical affine replay")
        print(args.study_sha256)
    else:
        from audit_affine import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, load(study), marker) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
