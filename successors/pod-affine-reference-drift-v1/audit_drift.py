"""Reconstruct compatible readings and independently cover reference placement."""

from collections import Counter
from itertools import pairwise, product

from run_drift import PPM, Q, require
from audit_reference_noise import assignments


def separation(flip, reference, gain, drift):
    x, t, p, q = flip

    def endpoints(y, role):
        readings = [(1 + g * gain * role) * (y - reference) + d * drift * role * y
                    for g, d in product((-1, 1), repeat=2)]
        return min(readings), max(readings)

    low, high = endpoints(x, p)
    a, b = endpoints(t, q)
    return low - b if x > t else a - high


def first_threshold(panel, omitted, budget, reference, gain, noise, cap):
    def residual(flip, bound):
        return separation(flip, reference, gain, bound) - 2 * noise

    best = None
    count = 0
    for positive, flips in assignments(panel, omitted, budget, lambda f: residual(f, cap) <= 0):
        bounds = []
        for f in flips:
            at_zero, at_cap = residual(f, Q(0)), residual(f, cap)
            rate = (at_zero - at_cap) / cap
            require(rate > 0, "gain perturbation closes the centered readout gap")
            bounds.append((max(Q(0), at_zero / rate), not positive and at_zero >= 0))
        value = max(bounds, default=(Q(0), False))
        best = value if best is None else min(best, value)
        count += 1
    require(best is not None, "enumerated a first drift ambiguity")
    return best, count


def cover(panel, omitted, budget, lo, hi, gain, noise, drift):
    cache = {}

    def clips(f):
        if f in cache:
            return cache[f]
        cuts = sorted({lo, hi} | {Q(x) for x in f[:2] if lo < x < hi})
        pieces = []
        for a, b in pairwise(cuts):
            u, v = (separation(f, x, gain, drift) - 2 * noise for x in (a, b))
            if u <= 0 and v <= 0:
                pieces.append((a, b))
            elif u <= 0 < v:
                pieces.append((a, (a * v - b * u) / (v - u)))
            elif v <= 0 < u:
                pieces.append(((b * u - a * v) / (u - v), b))
        cache[f] = tuple(pieces)
        return cache[f]

    fragments = []
    count = 0
    for _, flips in assignments(panel, omitted, budget, clips):
        count += 1
        for selection in product(((lo, hi),), *(clips(f) for f in flips)):
            a, b = max(p[0] for p in selection), min(p[1] for p in selection)
            if a <= b:
                fragments.append((a, b))
    right = lo
    for a, b in sorted(fragments):
        require(a <= right, "independent cover leaves no gap in reference placement")
        right = max(right, b)
    require(right == hi, "independent cover reaches every reference level")
    return count, len(fragments)


def literal(panel, card, reference, gain, offset, noise, omitted, budget, cap):
    sites, data, quorums = panel
    site, arm, sign = card["site"], card["arm"], card["nominal_sign"]
    require(0 <= site < len(sites) and arm in (1, 2) and sign == (1 if sites[site].flawed else -1)
            and Q(card["reference_ticks"]) == reference, "matching literal witness role and reference")
    edge, drift = (Q(card[k]) for k in ("drift_halfwidth", "witness_drift"))
    require(0 <= edge <= drift <= cap and (edge < drift) == card["safe_at_bound"],
            "literal witness observes the strict drift boundary")
    row = data[site]
    original = [v[0] for v in row]
    alternate = original.copy()
    lost = set(card["omitted"])
    changed = {r["channel"] for r in card["channels"]}
    require(len(lost) == len(card["omitted"]) == omitted and len(changed) == len(card["channels"])
            and not lost & changed and lost | changed <= set(range(len(row))), "valid shared omissions and witness channels")
    for i in lost:
        alternate[i] = row[i][arm] + int(sign < 0)
    for channel in card["channels"]:
        i = channel["channel"]
        inferred = Q(channel["alternate_source_ticks"])
        require(inferred >= 0, "nonnegative alternative source signal")
        alternate[i] = inferred
        received = []
        for label, x in (("true", original[i]), ("alternate", inferred)):
            g, d, b, e = (Q(channel[f"{label}_{k}"]) for k in ("gain", "drift", "offset_ticks", "error_ticks"))
            require(abs(g) <= gain and abs(d) <= drift and abs(b) <= offset and abs(e) <= noise
                    and (channel[f"{label}_affected"] or g == d == b == 0) and 1 + g + d > 0,
                    "each explanation obeys the calibration and drift limits")
            received.append(((1 + g) * reference + b + e, (1 + g + d) * x + b))
        require(received[0] == received[1], "the two literal readings coincide at the reference and the panel")
    for label in ("true", "alternate"):
        require(sum(ch[f"{label}_affected"] for ch in card["channels"]) <= budget, "separate sparse fault budgets")

    def vote(signals, j):
        return sum(x > item[j] for x, item in zip(signals, row, strict=True)) >= quorums[j - 1]

    require(all(vote(original, j) == (sign == 1) for j in (1, 2)) and vote(alternate, arm) != vote(original, arm),
            "same observations permit conflicting complete-data calls")


def audit(plan, old, panel, offset, scale, prior, saved, marker):
    cap = Q(plan["max_gain_change_ppm"], PPM)
    omitted = old["exact_missing_channels"]
    lo, hi = (r * scale for r in old["reference_design_domain_signal_units"])
    keys = {f"{b}/{p}/{n}" for b in old["affected_channel_budgets"] for p in plan["base_gain_halfwidth_ppm"]
            for n in plan["reference_noise_halfwidth_signal_units"]}
    require(all(saved[k] == v for k, v in marker.items()) and saved["sites"] == len(panel[0])
            and set(saved["checkpoints"]) == keys, "same complete drift matrix")
    counts = Counter()
    for key, result in saved["checkpoints"].items():
        budget, ppm, level = map(int, key.split("/"))
        gain, noise = Q(ppm, PPM), level * scale
        require(hi * gain + 2 * noise <= offset and gain + cap < 1, "joint offset construction is valid")
        best = result["optimal_reference"]
        reference = Q(best["reference_ticks"])
        require(lo <= reference <= hi and set(result["fixed"]) == set(map(str, old["fixed_reference_signal_units"])),
                "audited fixed and optimized reference placements")
        fixed = [(int(r) * scale, card) for r, card in result["fixed"].items()]
        for anchor, card in (*fixed, (reference, best)):
            threshold, checked = first_threshold(panel, omitted, budget, anchor, gain, noise, cap)
            require(threshold == (Q(card["drift_halfwidth"]), card["safe_at_bound"]),
                    "independent exact first-referral drift threshold")
            literal(panel, card, anchor, gain, offset, noise, omitted, budget, cap)
            counts["fixed_flip_assignments"] += checked
            counts["literal_witnesses"] += 1
        a, b = cover(panel, omitted, budget, lo, hi, gain, noise, Q(best["drift_halfwidth"]))
        counts["coverage_assignments"] += a
        counts["placement_fragments"] += b
    return {"status": "PASS", "reference_cases": len(keys), "counts": dict(counts)}
