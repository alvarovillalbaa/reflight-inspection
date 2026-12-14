"""Freeze and evaluate rate-aware ordinal inspection schedules."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

from margins import indices, ordered_margin, permissible_bow

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
METHOD = ("README.md", "protocol.json", "margins.py", "run_rate.py", "audit_rate.py", "tests/test_rate.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
OUT = HERE / "results/study.json"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    with path.open("xb") as output:
        output.write(encode(value))


def lineage(repository, slug, version, expected):
    receipt = repository / f"docs/results/2026/11-27/{slug}-verification.json"
    stage = f"successors/{slug}-v1"
    need(digest(ROOT / receipt) == expected, f"{slug} receipt pin")
    card = read(ROOT / receipt)
    need(card["status"] == "PASS" and card["study"] == version, f"{slug} identity")
    pins = {str(receipt): expected}
    artifacts = {}
    for path in ("freeze.json", "results/study.json"):
        relative = f"{stage}/{path}"
        pin = card["files_sha256"][relative]
        need(digest(ROOT / repository / relative) == pin, f"{slug} artifact pin {path}")
        pins[str(repository / relative)] = pin
        artifacts[path] = read(ROOT / repository / relative)
    payload = artifacts["results/study.json"]
    need(artifacts["freeze.json"]["study"] == payload["study"] == version and
         payload["freeze_sha256"] == pins[str(repository / stage / "freeze.json")], "immutable study lineage")
    return payload, pins


def bind(plan):
    producer = Path("propulsion-durability")
    old, first = lineage(producer, "crack-front-curvature", "ae05/crack-front-curvature/1.0.0",
                         plan["producer_curvature_receipt_sha256"])
    strength, second = lineage(producer, "crack-front-reversal-strength", "ae05/crack-front-reversal-strength/1.0.0",
                               plan["producer_strength_receipt_sha256"])
    cadence, third = lineage(Path("reflight-inspection"), "gfrp-reversal-cadence", "ae07/gfrp-reversal-cadence/1.0.0",
                             plan["parent_cadence_receipt_sha256"])
    allow = Q(old["single_image_contrast_error_mm2_per_mm_bow"])
    need(Q(old["interior_span_mm"]) == 135 and old["coordinate_rows"] == 43640 and allow == Q(135, 4) and
         Q(strength["single_image_contrast_error_mm2_per_mm_bow"]) == allow ==
         Q(cadence["image_error_mm2_per_mm_bow"]) and
         strength["cycle_rate_scale"] == plan["cycle_rate_scale"], "span, units, allowance and source cohort")
    need(set(old["specimens"]) == set(strength["specimens"]) == set(cadence["specimens"]) == set(plan["specimens"]),
         "same specimen controls")
    profiles = {}
    for name in plan["specimens"]:
        part = old["specimens"][name][plan["projection"]]
        magnitude = strength["specimens"][name][plan["projection"]]
        rows = part["checkpoints"]
        cycles = [r["cycle"] for r in rows]
        need(len(cycles) == 8 and cycles == sorted(set(cycles)) == magnitude["cycles"] ==
             cadence["specimens"][name]["cycles"], "original specimen cycle chronology")
        box = [(Q(r["minimum"][0]), Q(r["maximum"][0])) for r in rows]
        need(all(a <= b for a, b in box) and all(abs(Q(r[k][1])) <= 5
             for r in rows for k in ("minimum", "maximum")), "ordered independent 5 mm bounds")
        profiles[name] = (cycles, box)
    return allow, profiles, strength, cadence, first | second | third


def manifest(plan, pins):
    return {"study": plan["study"], "before_first_rate_cadence": True,
            "files_sha256": {path: digest(HERE / path) for path in METHOD}, "input_files_sha256": pins}


def marker(pin):
    return {"exclusive_first_capture": True, "freeze_sha256": pin}


def pinned(plan, pin, pins):
    need(digest(FREEZE) == pin and read(FREEZE) == manifest(plan, pins), "frozen rate cadence and artifacts")


def scores(plan, allow, profiles, strength, cadence):
    rows = {}
    for name, (cycles, box) in profiles.items():
        presaved = cadence["specimens"][name]["subsets_by_mask"]
        prior = strength["specimens"][name][plan["projection"]]["metrics"]
        table = []
        for mask in range(256):
            take = indices(mask)
            area = [Q(i) for i in range(len(take))]
            times = [Q(cycles[i]-cycles[0], plan["cycle_rate_scale"]) for i in take]
            selected = [box[i] for i in take]
            amounts = {}
            zero_threshold = Q(presaved[mask][0]["threshold_mm"])
            computed = permissible_bow(selected, times, allow, Q(0)) or Q(0)
            need(computed == zero_threshold, "zero-rate bow threshold matches cadence v1")
            for b in plan["bow_mm"]:
                both = [ordered_margin(selected, t, allow, Q(b)) for t in (area, times)]
                need(all((v > 0) == (zero_threshold > Q(b)) for v in both), "strict sign parity")
                if mask == 255:
                    need(both == [Q(prior[tag]["witnesses"][b]["minimum"]) for tag in ("amount", "rate")],
                         "AE-05 full magnitude parity")
                amounts[b] = both
            table.append({"margins": amounts, "rate_bow": {
                r: permissible_bow(selected, times, allow, Q(r)) for r in plan["rate_targets_mm2_per_100000_cycles"]}})
        rows[name] = table
    return rows


def retained_masks(mask, loss_count):
    remaining = mask
    while True:
        if mask.bit_count() - remaining.bit_count() <= loss_count:
            yield remaining
        if not remaining:
            return
        remaining = (remaining - 1) & mask


def less(value):
    return Q(-1) if value is None else value


def common_frontier(plan, tables, key, by_issue):
    repeats = plan["matched_repeats"]
    values = {name: [key(row) for row in tables[name]] for name in repeats}
    answer = {}
    for budget in plan["omission_budgets"]:
        scores = [min((less(values[name][seen]), name, seen)
                      for seen in retained_masks(mask, budget) for name in repeats) for mask in range(256)]
        issue_keys = range(1, 9) if by_issue else (8,)
        issues = {}
        for issue in issue_keys:
            cards = []
            for count in range(issue+1):
                chosen = min((s for s in range(1 << issue) if s.bit_count() == count),
                             key=lambda s: (-scores[s][0], s.bit_length(), indices(s)))
                value, name, seen = scores[chosen]
                cards.append({"planned_mask": chosen, "ordinals": [i+1 for i in indices(chosen)],
                              "minimum": None if value < 0 else value, "limiting_specimen": name,
                              "retained_mask": seen})
            issues[str(issue)] = cards
        answer[str(budget)] = issues
    return answer


def single_deletions(plan, rows):
    b = plan["primary_bow_mm"]
    examples = {}
    for name, table in rows.items():
        best = (Q(0), 0, 0)
        increases = 0
        for mask in range(256):
            area, rate = table[mask]["margins"][b]
            for j in indices(mask):
                reduced = mask ^ (1 << j)
                next_area, next_rate = table[reduced]["margins"][b]
                need(next_rate <= rate, "adding a reading never reduces the rate margin")
                increases += next_area > area
                best = max(best, (next_area-area, mask, reduced)) if next_area > area else best
        examples[name] = {"amount_increases": increases, "largest_increase_mm2": best[0],
                          "planned_mask": best[1], "retained_mask": best[2]}
    return examples


def solve(plan, pin, bound):
    allow, profiles, prior, cadence, pins = bound
    raw = scores(plan, allow, profiles, prior, cadence)
    b = plan["primary_bow_mm"]
    by_margin = {tag: common_frontier(plan, raw, lambda row: row["margins"][b][i], True)
                 for i, tag in enumerate(("amount", "rate"))}
    by_bow = {r: common_frontier(plan, raw, lambda row: row["rate_bow"][r], False)
              for r in plan["rate_targets_mm2_per_100000_cycles"]}
    return {"study": plan["study"], "freeze_sha256": pin, "inputs": pins, "allowance_mm2_per_mm": allow,
            "cycles": {name: x[0] for name, x in profiles.items()}, "raw_by_mask": raw,
            "primary_common_by_issue": by_margin, "common_bow_limits": by_bow,
            "effect_of_single_deletion": single_deletions(plan, raw)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)
    pins = source[-1]
    if args.action == "freeze":
        need(not ATTEMPT.exists() and not OUT.exists(), "version already attempted")
        claim(FREEZE, manifest(plan, pins))
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    pinned(plan, pin, pins)
    if args.action == "capture":
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT, marker(pin))
        claim(OUT, solve(plan, pin, source))
    else:
        need(ATTEMPT.read_bytes() == encode(marker(pin)), "exclusive first capture")
        need(OUT.read_bytes() == encode(solve(plan, pin, source)), "byte-exact rate cadence")
    print(digest(OUT))


if __name__ == "__main__":
    main()
