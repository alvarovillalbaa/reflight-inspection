"""Check rate cadence with independent exact valley propagation."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, product

from run_rate import ATTEMPT, HERE, OUT, bind, digest, encode, marker, need, pinned, read


def has_valley(intervals, times, correction, rate, just_below=False):
    if not intervals:
        return True
    limits = [(left - correction, right + correction) for left, right in intervals]
    for k, (lo, _) in enumerate(limits):
        for sign in (-1, 1):
            previous = (lo, Q(0))
            for j in range(k + sign, len(limits) if sign > 0 else -1, sign):
                step = abs(times[j] - times[j-sign])
                lex = previous[0] - rate * step, previous[1] + just_below * step
                previous = max((limits[j][0], Q(0)), lex)
                if previous > (limits[j][1], 0):
                    break
            else:
                continue
            break
        else:
            return True
    return False


def audit_margins(plan, raw, allow, profiles, strength, cadence):
    roles = positives = caps = 0
    by_specimen = {}
    targets = plan["rate_targets_mm2_per_100000_cycles"]
    for name, (cycles, endpoints) in profiles.items():
        table = raw[name]
        need(len(table) == 256, "complete mask table")
        old = cadence["specimens"][name]["subsets_by_mask"]
        prior = strength["specimens"][name][plan["projection"]]["metrics"]
        for mask, row in enumerate(table):
            keep = [i for i in range(8) if mask >> i & 1]
            box = [endpoints[i] for i in keep]
            times = [Q(cycles[i], plan["cycle_rate_scale"]) for i in keep]
            units = [Q(x) for x in range(len(keep))]
            need(set(row["margins"]) == set(plan["bow_mm"]) and set(row["rate_bow"]) == set(targets),
                 "complete bow and required-rate arms")
            sign = Q(old[mask][0]["threshold_mm"])
            for bow, margins in row["margins"].items():
                need(len(margins) == 2, "both metrics available")
                for coordinates, val, tag in zip((units, times), margins, ("amount", "rate"), strict=True):
                    r = Q(val)
                    correction = Q(bow) * allow
                    need(r >= 0 and has_valley(box, coordinates, correction, r), "feasible sharp bound")
                    need((r > 0) == (sign > Q(bow)), "exact previous sign parity")
                    if r > 0:
                        need(not has_valley(box, coordinates, correction, r, just_below=True),
                             "margin cannot be lowered infinitesimally")
                        positives += 1
                    if mask == 255:
                        need(r == Q(prior[tag]["witnesses"][bow]["minimum"]), "producer magnitude matches exactly")
                    roles += 1
            for target, val in row["rate_bow"].items():
                rate = Q(target)
                need(rate > 0, "positive design target")
                if val is None:
                    need(has_valley(box, times, Q(0), rate, just_below=True), "infeasible positive target at zero bow")
                else:
                    bow = Q(val)
                    need(bow >= 0 and has_valley(box, times, bow*allow, rate) and
                         not has_valley(box, times, bow*allow, rate, just_below=True),
                         "inclusive radius equals positive target exactly")
                caps += 1
        b = plan["primary_bow_mm"]
        edges = []
        for first in range(256):
            for i in range(8):
                if first >> i & 1:
                    last = first - (1 << i)
                    a, r = map(Q, table[first]["margins"][b])
                    c, s = map(Q, table[last]["margins"][b])
                    need(s <= r, "rate monotonic under adding an observation")
                    if c > a:
                        edges.append((c-a, first, last))
        largest = max(edges, default=(Q(0), 0, 0))
        by_specimen[name] = {"amount_increases": len(edges), "largest_increase_mm2": str(largest[0]),
                             "planned_mask": largest[1], "retained_mask": largest[2]}
    return {"subset_margin_checks": roles, "positive_sharpness_checks": positives,
            "positive_rate_bow_checks": caps}, by_specimen


def position_mask(ordinals):
    return sum(1 << (i-1) for i in ordinals)


def audit_frontier(plan, rows, raw, selector, issues):
    count, tested = 0, 0
    need(set(rows) == set(map(str, plan["omission_budgets"])), "all budgets")
    names = plan["matched_repeats"]
    values = {name: [selector(row) for row in raw[name]] for name in names}
    for q in plan["omission_budgets"]:
        found = rows[str(q)]
        need(set(found) == set(map(str, issues)), "all issue prefixes")
        for issue in issues:
            need(len(found[str(issue)]) == issue+1, "complete planned-count sweep")
            for planned_n in range(issue+1):
                best = None
                for selected in combinations(range(1, issue+1), planned_n):
                    lower = None
                    for retained_count in range(max(0, planned_n-q), planned_n+1):
                        for retained in combinations(selected, retained_count):
                            subset = position_mask(retained)
                            for name in names:
                                value = values[name][subset]
                                case = (Q(value) if value is not None else Q(-1), name, subset)
                                if lower is None or case < lower:
                                    lower = case
                                tested += 1
                    last = selected[-1] if selected else 0
                    criterion = (-lower[0], last, selected)
                    if best is None or criterion < best[0]:
                        best = criterion, selected, lower
                _, chosen, (val, name, mask) = best
                saved = found[str(issue)][planned_n]
                got = Q(saved["minimum"]) if saved["minimum"] is not None else Q(-1)
                need((got, saved["limiting_specimen"], saved["retained_mask"]) == (val, name, mask) and
                     saved["ordinals"] == list(chosen) and saved["planned_mask"] == position_mask(chosen),
                     "optimal shared prefix schedule against all omissions")
                count += 1
    return count, tested


def check(plan, pin, study, source):
    allow, profiles, strength, cadence, pins = source
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin and
         study["inputs"] == pins and Q(study["allowance_mm2_per_mm"]) == allow and
         study["cycles"] == {name: v[0] for name, v in profiles.items()}, "same pinned units and horizon")
    raw = study["raw_by_mask"]
    need(set(raw) == set(profiles), "all specimens")
    counts, effect = audit_margins(plan, raw, allow, profiles, strength, cadence)
    need(study["effect_of_single_deletion"] == effect, "deletion effects from exact margins")
    frontiers = study["primary_common_by_issue"]
    threshold = study["common_bow_limits"]
    need(set(frontiers) == {"amount", "rate"} and set(threshold) ==
         set(plan["rate_targets_mm2_per_100000_cycles"]), "complete frontier targets")
    controls = []
    for i, metric in enumerate(("amount", "rate")):
        controls.append(audit_frontier(plan, frontiers[metric], raw,
                        lambda r: r["margins"][plan["primary_bow_mm"]][i], range(1,9)))
    for target in plan["rate_targets_mm2_per_100000_cycles"]:
        controls.append(audit_frontier(plan, threshold[target], raw, lambda r: r["rate_bow"][target], (8,)))
    return {"status": "PASS", **counts, "frontier_cells": sum(a for a, _ in controls),
            "schedule_specimen_loss_cases": sum(b for _, b in controls)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)
    pin = args.freeze_sha256
    pinned(plan, pin, source[-1])
    need(digest(OUT) == args.study_sha256 and ATTEMPT.read_bytes() == encode(marker(pin)),
         "rate cadence study and first capture pins")
    print(encode(check(plan, pin, read(OUT), source) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
