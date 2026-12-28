"""Exact retained-image schedules and omission tolerance."""

from fractions import Fraction as Q
from itertools import combinations


def ordinals(mask):
    return tuple(i+1 for i in range(mask.bit_length()) if mask & (1 << i))


def as_mask(ordinals):
    return sum(1 << (i-1) for i in ordinals)


def triples(checkpoints, image_error_per_mm):
    result = []
    for i, j, k in combinations(range(len(checkpoints)), 3):
        margin = checkpoints[j][0] - max(checkpoints[i][1], checkpoints[k][1])
        chosen = (i+1, j+1, k+1)
        result.append((as_mask(chosen), chosen, max(Q(0), margin/(2*image_error_per_mm))))
    return result


def retained_scores(count, candidates):
    scores = []
    for kept in range(1 << count):
        score, witness = Q(0), None
        for mask, chosen, threshold in candidates:
            if mask & kept == mask and threshold > score:
                score, witness = threshold, chosen
        scores.append((score, witness))
    return scores


def omission_table(count, candidates, allowed):
    scores = retained_scores(count, candidates)
    result = []
    for schedule in range(1 << count):
        planned = ordinals(schedule)
        row = []
        for q in allowed:
            drops = combinations(planned, min(q, len(planned)))
            omission = min(drops, key=lambda removed: scores[schedule ^ as_mask(removed)][0])
            threshold, witness = scores[schedule ^ as_mask(omission)]
            row.append({"threshold_mm": threshold, "worst_omitted_ordinals": omission,
                        "surviving_triple_ordinals": witness})
        result.append(row)
    return result, scores


def frontiers(table, count, allowed):
    result = []
    for q_index, q in enumerate(allowed):
        per_size = []
        for size in range(count+1):
            masks = (as_mask(s) for s in combinations(range(1, count+1), size))
            best = min(masks, key=lambda mask: (-table[mask][q_index], mask.bit_length(), ordinals(mask)))
            per_size.append({"planned_count": size, "selected_mask": best,
                             "threshold_mm": table[best][q_index]})
        result.append({"max_omissions": q, "by_planned_count": per_size})
    return result


def choices(frontier, budgets):
    return {str(budget): [
        next((row["selected_mask"] for row in arm["by_planned_count"] if row["threshold_mm"] > budget), None)
        for arm in frontier
    ] for budget in budgets}


def first_erasing_omission(scores, count, budget):
    full = (1 << count)-1
    all_ordinals = range(1, count+1)
    for q in range(count+1):
        for omitted in combinations(all_ordinals, q):
            if scores[full ^ as_mask(omitted)][0] <= budget:
                return omitted
    raise ValueError("empty image sequence must be uninformative")


def prefix_assessment(table, schedule, cycles, q_index, budget):
    cutoff = []
    for issue, cycle in enumerate(cycles, 1):
        retained_schedule = schedule & ((1 << issue)-1)
        value = table[retained_schedule][q_index]
        cutoff.append({"issue_cycle": cycle, "scheduled_ordinals": ordinals(retained_schedule),
                       "threshold_mm": value, "certifies": value > budget})
    return {"issues": cutoff, "first_certified_cycle": next((r["issue_cycle"] for r in cutoff if r["certifies"]), None)}
