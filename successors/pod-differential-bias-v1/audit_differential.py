"""Independently enumerate native vote transitions with packed counters."""

import argparse
from collections import Counter
from itertools import combinations

from run_differential import admit, bind, compare, encoded, recorded, require, rule_rows
from audit_coherent import read_literal
from differential import METRICS, MODELS
from shared import count_at


def tick_probes(col, limit):
    return {0, -limit, limit} | {v for margin in col for v in (-margin, 1 - margin) if -limit <= v <= limit}


def update(maxima, radius, counts):
    prior = maxima[radius]
    maxima[radius] = [max(a, b) for a, b in zip(prior, counts, strict=True)]


def decode_scores(referred, possible, clean, flawed):
    unresolved = possible ^ referred
    c, f = (unresolved & clean).bit_count(), (unresolved & flawed).bit_count()
    wrong = ((referred & clean) | (flawed & ~possible)).bit_count()
    return c + f, min(c, f), wrong, c, f


def packed(margins, labels, q, omissions, limit, count):
    columns = tuple(zip(*margins, strict=True))
    sites, channels = len(margins), range(len(columns))
    stride = len(columns).bit_length() + 1
    places = [1 << (i * stride) for i in range(sites)]
    block = 1 << (stride - 1)
    guard, ones = sum(p * block for p in places), sum(places)
    flawed = sum(p * block for p, bad in zip(places, labels, strict=True) if bad)
    clean = guard ^ flawed

    def vote(col, tick):
        return sum(p for p, d in zip(places, col, strict=True) if d + tick > 0)

    nominal = [vote(col, 0) for col in columns]
    probes = [tick_probes(col, limit) for col in columns]
    distinct = []
    for col, grid in zip(columns, probes, strict=True):
        chosen = {}
        for tick in sorted(grid, key=lambda t: (abs(t), t)):
            chosen.setdefault(vote(col, tick), abs(tick))
        distinct.append(tuple(chosen.items()))

    ceilings = {mode: [[-1] * len(METRICS) for _ in range(limit + 1)] for mode in MODELS}
    for i, j in combinations(channels, 2):
        same = [(abs(t), vote(columns[i], t), vote(columns[j], t)) for t in sorted(probes[i] | probes[j])]
        for missing in range(omissions + 1):
            for drop in combinations(channels, missing):
                base = sum(nominal[k] for k in channels if k not in drop and k not in (i, j))
                fixed = guard + base - q * ones
                allowed = fixed + missing * ones
                left = ((0, 0),) if i in drop else distinct[i]
                right = ((0, 0),) if j in drop else distinct[j]
                for a, rad_a in left:
                    for b, rad_b in right:
                        total = a + b
                        scores = decode_scores((fixed + total) & guard, (allowed + total) & guard, clean, flawed)
                        update(ceilings["independent"], max(rad_a, rad_b), scores)
                count["independent_vote_state_assignments_checked"] += len(left) * len(right)
                for rad, a, b in same:
                    total = (0 if i in drop else a) + (0 if j in drop else b)
                    scores = decode_scores((fixed + total) & guard, (allowed + total) & guard, clean, flawed)
                    update(ceilings["equal"], rad, scores)
                count["equal_shift_probes_checked"] += len(same)
    for mode, rows in ceilings.items():
        output = {key: [] for key in METRICS}
        for r, values in enumerate(rows):
            for key, value in zip(METRICS, values, strict=True):
                steps = output[key]
                if value >= 0 and (not steps or value > steps[-1][1]):
                    steps.append([r, value])
        yield mode, output


def literal_score(rows, labels, q, channels, offsets, drop):
    bias = dict(zip(channels, offsets, strict=True))
    unresolved = Counter()
    wrong = 0
    for signal, flaw in zip(rows, labels, strict=True):
        votes = sum(x + bias.get(k, 0) > 0 for k, x in enumerate(signal) if k not in drop)
        if votes >= q:
            wrong += not flaw
        elif votes + len(drop) < q:
            wrong += flaw
        else:
            unresolved[flaw] += 1
    clean, flawed = unresolved[False], unresolved[True]
    return (clean + flawed, min(clean, flawed), wrong, clean, flawed)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan, earlier, origin, margin, prior, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    literal = read_literal(origin)
    labels = [s.flawed for s in literal]
    limit, checkpoints = plan["maximum_radius_ticks"], plan["checkpoints_ticks"]
    omissions = earlier["maximum_omissions"]
    require(saved["study"] == marker["study"] and saved["freeze_sha256"] == args.freeze_sha256
            and saved["sites"] == len(literal) and saved["maximum_omissions"] == omissions
            and saved["maximum_radius_ticks"] == limit and saved["signal_ticks_per_unit"] == earlier["signal_ticks_per_unit"],
            "same dataset, bounds and decision metadata")
    counts = Counter()
    for rule, quorum, thresholds, rows in rule_rows(earlier, origin, margin, literal):
        card = saved["rules"][rule]
        require(card["quorum"] == quorum and card["thresholds_ticks"] == thresholds, "same held-out fold thresholds")
        for mode, curves in packed(rows, labels, quorum, omissions, limit, counts):
            actual = card["models"][mode]
            for i, key in enumerate(METRICS):
                steps = curves[key]
                require(actual[key]["steps"] == steps, "packed and interval maxima at every radius")
                counts["entire_curves_checked"] += 1
                for tick in checkpoints:
                    witness = actual[key]["checkpoints"][str(tick)]
                    channels, offsets, drop = (witness[k] for k in ("channels", "offsets_ticks", "omitted"))
                    require(len(set(channels)) == 2 and len(offsets) == 2 and max(map(abs, offsets)) <= tick
                            and len(set(drop)) == len(drop) <= omissions and (set(channels) | set(drop)) <= set(range(10))
                            and (mode != "equal" or offsets[0] == offsets[1]), "admitted common masks and offsets")
                    scores = literal_score(rows, labels, quorum, channels, offsets, drop)
                    require(witness["count"] == scores[i] == count_at(steps, tick)
                            and witness["unresolved_by_class"] == list(scores[-2:]), "literal witness attains each maximum")
                    counts["checkpoint_witnesses_checked"] += 1
        require(compare(card["models"], prior["rules"][rule], limit, set(checkpoints)) == card["comparison"],
                "comparison against prior class-specific maxima")
    print(encoded({"status": "PASS", "study_sha256": args.study_sha256, "sites_checked": len(literal),
                   "printed_signals_checked": sum(len(s.signals) for s in literal), **counts}).decode(), end="")


if __name__ == "__main__":
    main()
