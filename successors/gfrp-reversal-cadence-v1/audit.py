"""Reconstruct schedule thresholds by outward valley feasibility."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, permutations, product
import json

from run import HERE, admit, need, read, replay_input


def valley_threshold(intervals, coefficient):
    if not intervals:
        return Q(0)
    best = None
    for pivot in range(len(intervals)):
        required = Q(0)
        for arm in (intervals[:pivot+1][::-1], intervals[pivot:]):
            floor = arm[0][0]
            for lower, upper in arm:
                floor = max(floor, lower)
                required = max(required, floor-upper)
        bow = required / (2*coefficient)
        best = bow if best is None else min(best, bow)
    return best


def verify_prefix(data, table, mask, q_index, cycles, budget, bit_sets):
    reported_first = None
    for n, (row, cycle) in enumerate(zip(data["issues"], cycles, strict=True), 1):
        observed = mask % (2**n)
        value = table[observed][q_index]
        need(row["issue_cycle"] == cycle and tuple(row["scheduled_ordinals"]) == bit_sets[observed] and
             Q(row["threshold_mm"]) == value and row["certifies"] is (value > budget),
             "strict causal prefix assessment")
        if reported_first is None and value > budget:
            reported_first = cycle
    need(data["first_certified_cycle"] == reported_first, "first eligible prefix time")


def verify_frontier(frontier, selections, table, bit_sets, counts, budgets, allowed):
    designed = {}
    for qi, (row, q) in enumerate(zip(frontier, allowed, strict=True)):
        need(row["max_omissions"] == q, "omission role")
        ordered_scores = []
        for m, cell in enumerate(row["by_planned_count"]):
            eligible = counts[m]
            greatest = max(table[s][qi] for s in eligible)
            optimum = min((s for s in eligible if table[s][qi] == greatest),
                          key=lambda s: (bit_sets[s][-1] if s else 0, bit_sets[s]))
            need(cell["planned_count"] == m and cell["selected_mask"] == optimum and
                 Q(cell["threshold_mm"]) == greatest, "complete schedule frontier")
            ordered_scores.append((greatest, optimum))
        need(len(ordered_scores) == len(counts), "frontier count coverage")
        for budget in budgets:
            designed[str(budget), q] = next((s for score, s in ordered_scores if score > budget), None)
            need(selections[str(budget)][qi] == designed[str(budget), q], "minimum certifying image count")
    return designed


def verify_specimen(plan, producer, result, coefficient, bit_sets, counts):
    n = plan["checkpoints_per_specimen"]
    allowed = plan["max_missing_counts"]
    budgets = list(map(Q, plan["bow_budgets_mm"]))
    primary = Q(plan["primary_bow_mm"])
    ledger = producer[plan["projection"]]["checkpoints"]
    cycles = [c["cycle"] for c in ledger]
    intervals = [(Q(c["minimum"][0]), Q(c["maximum"][0])) for c in ledger]
    need(result["cycles"] == cycles and len(cycles) == n and all(a < b for a, b in zip(cycles, cycles[1:])) and
         all(x <= y for x, y in intervals), "producer intervals in cycle order")
    scores = [valley_threshold([intervals[j-1] for j in kept], coefficient) for kept in bit_sets]
    parent = Q(producer[plan["projection"]]["history_models"]["no_outer_then_center"]["selected"]["bow_mm"])
    need(scores[-1] == parent == Q(result["full_history_threshold_mm"]), "producer full-history parity")
    index = {ordinals: i for i, ordinals in enumerate(bit_sets)}
    expected_triples = list(combinations(range(1, n+1), 3))
    for row, triple in zip(result["triples"], expected_triples, strict=True):
        need(tuple(row["ordinals"]) == triple and Q(row["threshold_mm"]) == scores[index[triple]], "exact triple test")

    schedule_table = []
    examined = 0
    for observed_mask, (stored_modes, held) in enumerate(zip(result["subsets_by_mask"], bit_sets, strict=True)):
        row = []
        for q, saved in zip(allowed, stored_modes, strict=True):
            retained_count = max(len(held)-q, 0)
            remaining = (mask for mask in counts[retained_count] if mask & observed_mask == mask)
            ranked = []
            for mask in remaining:
                removed = bit_sets[observed_mask ^ mask]
                ranked.append((scores[mask], removed, mask))
            examined += len(ranked)
            worst, deletion, retained = min(ranked)
            need((Q(saved["threshold_mm"]), tuple(saved["worst_omitted_ordinals"])) == (worst, deletion),
                 "independent worst omission")
            witness = saved["surviving_triple_ordinals"]
            if worst > 0:
                need(witness is not None and len(witness) == 3 and
                     set(witness) <= set(bit_sets[retained]) and scores[index[tuple(witness)]] == worst,
                     "surviving witness triple")
            else:
                need(witness is None, "empty worst-case evidence")
            row.append(worst)
        schedule_table.append(row)

    choices = verify_frontier(result["frontier"], result["smallest_certifying_masks"], schedule_table, bit_sets,
                              counts, budgets, allowed)
    for q_index, prefix in zip(range(len(allowed)), result["full_schedule_prefix_at_primary_bow"], strict=True):
        verify_prefix(prefix, schedule_table, len(bit_sets)-1, q_index, cycles, primary, bit_sets)
    for budget in budgets:
        saved = tuple(result["first_erasing_omissions_full_history"][str(budget)])
        remaining_count = max(mask.bit_count() for mask in range(len(scores)) if scores[mask] <= budget)
        candidates = (bit_sets[(len(scores)-1) ^ mask] for mask in counts[remaining_count] if scores[mask] <= budget)
        need(saved == min(candidates), "minimum deletion erasing the full-series certificate")
    return schedule_table, choices, examined


def audit(plan, data, pin):
    producer, evidence = admit(plan)
    need(data["study"] == plan["study"] and data["freeze_sha256"] == pin and data["producer_files_sha256"] == evidence,
         "producer exchange and consumer study identity")
    n = plan["checkpoints_per_specimen"]
    scale = Q(producer["single_image_contrast_error_mm2_per_mm_bow"])
    need(Q(data["image_error_mm2_per_mm_bow"]) == scale == Q(plan["interior_span_mm"])/4 and
         data["source_coordinate_rows"] == producer["coordinate_rows"], "producer units and denominator")
    allowed = plan["max_missing_counts"]
    budgets = list(map(Q, plan["bow_budgets_mm"]))
    primary = Q(plan["primary_bow_mm"])
    need(data["max_missing_counts_by_column"] == allowed and sorted(data["specimens"]) == plan["specimens"], "consumer roles")
    bit_sets = [tuple(j+1 for j in range(n) if (mask >> j) % 2) for mask in range(2**n)]
    counts = [[mask for mask, bits in enumerate(bit_sets) if len(bits) == k] for k in range(n+1)]
    drop_count = 0
    tables, choices = {}, {}
    for name in plan["specimens"]:
        tables[name], choices[name], examined = verify_specimen(plan, producer["specimens"][name], data["specimens"][name],
                                                               scale, bit_sets, counts)
        drop_count += examined

    repeats = plan["matched_repeats"]
    transfer_roles = [(x, y, bow, q) for (x,y), bow, q in product(permutations(repeats, 2), budgets, allowed)]
    for row, (donor, recipient, budget, q) in zip(data["nominal_repeat_transfer"], transfer_roles, strict=True):
        need((row["donor"], row["recipient"], Q(row["budget_mm"]), row["max_omissions"]) == (donor, recipient, budget, q),
             "preregistered repeat transfer")
        chosen = choices[donor][str(budget), q]
        need(chosen == row["donor_mask"], "selection only from the donor table")
        prefix = row["recipient_prefix_at_primary_bow"]
        if chosen is None:
            need(all(row[k] is None for k in ("donor_threshold_mm", "recipient_threshold_mm", "recipient_certifies")) and
                 prefix is None, "unsuccessful donor schedule retained")
        else:
            qi = allowed.index(q)
            need(Q(row["donor_threshold_mm"]) == tables[donor][chosen][qi], "donor threshold")
            score = tables[recipient][chosen][qi]
            need(Q(row["recipient_threshold_mm"]) == score and row["recipient_certifies"] is (score > budget),
                 "held-out nominal repeat threshold")
            if budget == primary:
                verify_prefix(prefix, tables[recipient], chosen, qi, data["specimens"][recipient]["cycles"], primary, bit_sets)
            else:
                need(prefix is None, "only primary bow has transfer prefixes")

    shared = [[min(tables[s][mask][i] for s in repeats) for i in range(len(allowed))]
              for mask in range(len(bit_sets))]
    verify_frontier(data["common_repeat_frontier"], data["common_repeat_smallest_certifying_masks"], shared, bit_sets,
                    counts, budgets, allowed)
    return {"retained_mask_certificates": len(plan["specimens"])*len(bit_sets),
            "schedule_omission_claims": len(plan["specimens"])*len(bit_sets)*len(allowed),
            "omission_patterns_recomputed": drop_count, "repeat_transfer_roles": len(transfer_roles)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    data = replay_input(plan, args.freeze_sha256, args.study_sha256)
    print(json.dumps(audit(plan, data, args.freeze_sha256), sort_keys=True))
