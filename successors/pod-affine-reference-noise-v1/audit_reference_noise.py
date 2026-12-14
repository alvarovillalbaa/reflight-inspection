"""Verify error thresholds by flip assignments and exact interval coverage."""

from fractions import Fraction
from itertools import combinations, pairwise, product

from run_reference_noise import PPM, require


def assignments(panel, omissions, budget, feasible):
    sites, data, quorums = panel
    for i, row in enumerate(data):
        counts = [sum(x > item[j] for item in row for x in (item[0],)) for j in (1, 2)]
        positive = all(v >= q for v, q in zip(counts, quorums, strict=True))
        require(positive or all(v < q for v, q in zip(counts, quorums, strict=True)), "nominal arms agree")
        require(positive == sites[i].flawed, "nominal calls agree with panel labels")
        for arm, (v, q) in enumerate(zip(counts, quorums, strict=True), start=1):
            need = v-q+1 if positive else q-v
            cut = max(0, need-omissions)
            options = []
            for item in row:
                x, t = item[0], item[arm]
                if (x > t) == positive:
                    choices = [f for p, q in ((0, 1), (1, 0), (1, 1))
                               if feasible(f := (x, t, p, q))]
                    if choices:
                        options.append(choices)
            for chosen in combinations(options, cut):
                for flips in product(*chosen):
                    if sum(f[2] for f in flips) <= budget and sum(f[3] for f in flips) <= budget:
                        yield positive, flips


def exposed(flip, r, gain):
    """Minimum remaining separation from the comparison with the alternate cut."""
    x, t, p, q = flip
    source = [(1+s*p*gain)*(x-r) for s in (-1, 1)]
    boundary = [(1+s*q*gain)*(t-r) for s in (-1, 1)]
    true_is_high = x > t
    return min(source)-max(boundary) if true_is_high else min(boundary)-max(source)


def fixed_radius(panel, omitted, budget, r, gain, cap):
    best = None
    count = 0
    for positive, flips in assignments(panel, omitted, budget, lambda f: exposed(f, r, gain) <= 2*cap):
        gap = max((exposed(f, r, gain) for f in flips), default=Fraction(-1))
        value = max(Fraction(0), gap/2), gap >= 0 and not positive
        best = value if best is None else min(best, value)
        count += 1
    require(best is not None, "enumeration found an attaining flip assignment")
    return best, count


def interval_cuts(flip, lo, hi, gain, radius):
    knots = {lo, hi} | {Fraction(k) for k in flip[:2] if lo < k < hi}
    for a, b in pairwise(sorted(knots)):
        left, right = exposed(flip, a, gain)-2*radius, exposed(flip, b, gain)-2*radius
        if left <= 0 and right <= 0:
            yield a, b
        elif left <= 0 < right:
            yield a, (a*right-b*left)/(right-left)
        elif right <= 0 < left:
            yield (b*left-a*right)/(left-right), b


def placement_cover(panel, omitted, budget, lo, hi, gain, radius):
    """Cover placements by closures of assignments that can force a referral."""
    cache = {}

    def clips(f):
        if f not in cache:
            cache[f] = tuple(interval_cuts(f, lo, hi, gain, radius))
        return cache[f]

    fragments = []
    assigned = 0
    for _, flips in assignments(panel, omitted, budget, clips):
        assigned += 1
        for parts in product(((lo, hi),), *(clips(f) for f in flips)):
            a, b = max(p[0] for p in parts), min(p[1] for p in parts)
            if a <= b:
                fragments.append((a, b))
    frontier = lo
    for a, b in sorted(fragments):
        require(a <= frontier, "optimum covers every lower reference placement")
        frontier = max(frontier, b)
    require(frontier == hi, "optimum cover reaches the upper reference placement")
    return assigned, len(fragments)


def readback(panel, card, radius, offset, omitted, budget, ref, cap):
    sites, rows, quorums = panel
    row = rows[card["site"]]
    polarity = card["nominal_sign"]
    require(card["budget"] == budget and Fraction(card["anchor_ticks"]) == ref, "right witness role")
    require(polarity == (1 if sites[card["site"]].flawed else -1), "right nominal sign")
    bound, error = (Fraction(card[name]) for name in ("radius_ticks", "witness_error_ticks"))
    require(0 <= bound <= error <= cap and (error > bound) == card["safe_at_radius"], "right witness radius")
    original = [item[0] for item in row]
    alternative = original.copy()
    lost = set(card["omitted"])
    channels = [item["channel"] for item in card["channel_witnesses"]]
    require(len(lost) == len(card["omitted"]) == omitted and len(channels) == len(set(channels))
            and not lost.intersection(channels) and lost.union(channels) <= set(range(len(row))), "admissible erasures")
    for ch in lost:
        alternative[ch] = row[ch][card["arm"]] + (polarity < 0)
    for item in card["channel_witnesses"]:
        ch = item["channel"]
        outputs = []
        y = Fraction(item["alternate_source_ticks"])
        alternative[ch] = y
        for prefix, source in (("true", original[ch]), ("alternate", y)):
            g, b, e = (Fraction(item[f"{prefix}_{key}"]) for key in ("gain", "offset_ticks", "error_ticks"))
            require(abs(g) <= radius and abs(b) <= offset and abs(e) <= error
                    and (item[f"{prefix}_affected"] or g == b == 0), "both explanations satisfy their error box")
            outputs.append(((1+g)*source+b, (1+g)*ref+b+e))
        require(outputs[0] == outputs[1], "identical observed specimen and reference")
    for prefix in ("true", "alternate"):
        require(sum(item[f"{prefix}_affected"] for item in card["channel_witnesses"]) <= budget, "sparse fault assignment")
    expected = all((sum(x > item[j] for x, item in zip(original, row, strict=True)) >= q) == (polarity == 1)
                   for j, q in enumerate(quorums, 1))
    branch = card["arm"]
    alt_vote = sum(x > item[branch] for x, item in zip(alternative, row, strict=True)) >= quorums[branch-1]
    require(expected and alt_vote != (polarity == 1), "same observations lose a definitive unanimous decision")


def fixtures():
    f = (16, 20, 1, 1)
    gain = Fraction(1, 5)
    require(exposed(f, 18, gain) == Fraction(16, 5), "negative vote becomes ambiguous strictly above equality")
    require(tuple(interval_cuts(f, Fraction(10), Fraction(30), gain, Fraction(3, 2)))
            == ((Fraction(10), Fraction(31, 2)), (Fraction(41, 2), Fraction(30))), "split feasible reference locations")
    require(exposed((20, 16, 1, 0), 16, gain) == Fraction(16, 5), "positive vote and one disturbed world")
    return 3


def verify(plan, panel, earlier, offset, scale, marker, recorded):
    test_count = fixtures()
    cap = plan["maximum_reference_readout_error_signal_units"]*scale
    lo, hi = (r*scale for r in plan["reference_design_domain_signal_units"])
    omitted = plan["exact_missing_channels"]
    count = combinations_checked = coverage_assignments = fragments = 0
    for key, entry in recorded["checkpoints"].items():
        budget, ppm = map(int, key.split("/"))
        gain = Fraction(ppm, PPM)
        require(hi*gain+2*cap <= offset, "joint offset feasibility")
        r = Fraction(entry["optimum"]["anchor_ticks"])
        require(lo <= r <= hi, "optimal reference lies in the registered domain")
        risks = [(int(level)*scale, card) for level, card in entry["fixed"].items()]
        for reference, card in (*risks, (r, entry["optimum"])):
            found, checked = fixed_radius(panel, omitted, budget, reference, gain, cap)
            require(found == (Fraction(card["radius_ticks"]), card["safe_at_radius"]), "fixed-reference infimum and boundary verified")
            readback(panel, card, gain, offset, omitted, budget, reference, cap)
            count += 1
            combinations_checked += checked
        n, m = placement_cover(panel, omitted, budget, lo, hi, gain, Fraction(entry["optimum"]["radius_ticks"]))
        coverage_assignments += n
        fragments += m
    return {"status": "PASS", "controls": test_count, "literal_counterexamples": count,
            "enumerated_fixed_flip_assignments": combinations_checked,
            "design_coverage_assignments": coverage_assignments, "design_coverage_fragments": fragments}
