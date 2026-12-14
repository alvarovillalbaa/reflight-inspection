"""Site-level scores, early stopping and exact rank-calibration assurance."""

from collections import defaultdict
from fractions import Fraction as Q
from math import comb


def site_score(signals, needed):
    return sorted(signals, reverse=True)[needed - 1]


def sequential(votes, needed):
    n = len(votes)
    positive = 0
    for i, vote in enumerate(votes, 1):
        positive += vote
        if positive == needed:
            return True, i
        if i - positive > n - needed:
            return False, i
    raise ValueError("panel did not finish")


def expected_reads(n, count, needed):
    if count >= needed:
        return Q(needed * (n + 1), count + 1), needed, n - count + needed
    required_misses = n - needed + 1
    return Q(required_misses * (n + 1), n - count + 1), required_misses, count + required_misses


def outcome(signals, threshold, k):
    labels = tuple(value > threshold for value in signals)
    count = sum(labels)
    state, actual = sequential(labels, k)
    mean, minimum, maximum = expected_reads(len(labels), count, k)
    if state != (count >= k) or not minimum <= actual <= maximum:
        raise ValueError("same decision and admissible stopping index")
    return {"positive_reads": count, "referred": state, "reads_in_printed_order": actual,
            "expected_reads_random_order": mean, "minimum_possible_reads": minimum,
            "maximum_possible_reads": maximum}


def assurance(n, budget, allowed):
    return 1 - sum(comb(n, k) * budget**k * (1 - budget)**(n - k) for k in range(allowed + 1))


def minimum_sites(budget, allowed, desired):
    low, high = allowed, max(1, allowed + 1)
    while assurance(high, budget, allowed) < desired:
        high *= 2
    while high - low > 1:
        middle = (low + high) // 2
        if assurance(middle, budget, allowed) >= desired:
            high = middle
        else:
            low = middle
    return high


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["flawed"]:
            groups["flawed"].append(row)
            if row["smallest_quartile"]:
                groups["smallest_quartile"].append(row)
        else:
            groups["unflawed"].append(row)
    return {label: {"sites": len(items), "referrals": sum(x["referred"] for x in items),
                    "random_order_mean_reads": sum(x["expected_reads_random_order"] for x in items) / len(items),
                    "printed_order_mean_reads": Q(sum(x["reads_in_printed_order"] for x in items), len(items)),
                    "maximum_possible_reads": max(x["maximum_possible_reads"] for x in items)}
            for label, items in sorted(groups.items())}
