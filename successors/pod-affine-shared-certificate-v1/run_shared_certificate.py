"""Maximize certification referrals over fixed continuous calibration boxes."""

import argparse
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, pairwise, product
from operator import and_
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-affine-certificate-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pod-affine-certificate-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_certificate as prior
from run_certificate import PPM, claim, digest, encoded, load, require

WIDTH = 5
METRICS = ("total", "flawed", "clean")


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned affine certificate receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS"
            and proof["byte_identical_replay"], "verified affine certificate parent")
    for path, expected in proof["files_sha256"].items():
        source = OWNER / path
        require(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == expected,
                "confined verified parent input")
    rules, panel, archived, frozen = prior.bind()
    require(load(prior.FREEZE) == frozen and digest(prior.FREEZE) == proof["freeze_sha256"]
            and digest(prior.RESULT) == proof["study_sha256"], "same frozen predecessor")
    for field in ("exact_missing_channels", "affected_channel_budgets", "gain_halfwidth_ppm",
                  "offset_halfwidth_signal_units", "primary"):
        require(plan[field] == rules[field], "same registered calibration envelope")
    names = ("README.md", "protocol.json", "run_shared_certificate.py", "audit_shared_certificate.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin, "parent_study_sha256": proof["study_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, panel, load(prior.RESULT), archived["offset_halfwidth_ticks"], freeze


def lane(values):
    return sum(int(v) << (WIDTH * i) for i, v in enumerate(values))


def prepare(panel, missing):
    sites, matrix, quorums = panel
    signs = []
    for row in matrix:
        votes = tuple(sum(item[0] > item[j] for item in row) for j in (1, 2))
        signs.append(prior.predecessor.parent.decisions(votes, 0, quorums)[2])
    require(all(sign == (1 if site.flawed else -1) for sign, site in zip(signs, sites, strict=True)),
            "frozen nominal calls are definitive and agree with scoring labels")
    unit = lane([1] * len(sites))
    guard = unit << (WIDTH - 1)
    flaw = lane(site.flawed for site in sites) << (WIDTH - 1)
    need = [lane(q if sign == 1 else len(matrix[0]) - q + 1 for sign in signs) for q in quorums]
    require(len(matrix[0]) - missing + 3 < 1 << (WIDTH - 1), "packed lane capacity")
    return signs, unit, guard, flaw, need


def cut_column(matrix, signs, ch, gain, offset):
    column = []
    for row, sign in zip(matrix, signs, strict=True):
        y, *cuts = row[ch]
        require(y > 0, "positive source signals for the corner proof")
        column.append((y, tuple(v for t in cuts for v in (t, t + sign * (gain * abs(t) + offset)))))
    return column


def literal(column, g, b, negate):
    return tuple(lane((1 + g) * y + b > cuts[j] for y, cuts in column) ^ negate for j in range(4))


def profiles(column, gain, offset, negate):
    """Sweep offset at each endpoint and each open interval in gain."""
    lines = [(y, t - y, j, 1 << (WIDTH * i)) for i, (y, cuts) in enumerate(column) for j, t in enumerate(cuts)]
    active = []
    base = [negate] * 4
    events = {-gain, gain}
    for raw, delta, j, bit in lines:
        reach = offset + gain * raw
        if delta < -reach:
            base[j] ^= bit
        elif delta < reach:
            active.append((raw, delta, j, bit))
            for edge in (-offset, offset):
                x = Fraction(delta - edge, raw)
                if -gain <= x <= gain:
                    events.add(x)
    for (y, d, _, _), (z, e, _, _) in combinations(active, 2):
        if y != z:
            x = Fraction(d - e, y - z)
            if -gain <= x <= gain and abs(d - y*x) <= offset:
                events.add(x)
    ordered = sorted(events)
    out = {}
    for x in (*ordered, *((a+b)/2 for a, b in pairwise(ordered))):
        words = base.copy()
        switches = {}
        for raw, delta, j, bit in active:
            cut = delta - raw*x
            if cut < -offset:
                words[j] ^= bit
            elif cut < offset:
                switches.setdefault(cut, []).append((j, bit))
        out.setdefault(tuple(words), (x, Fraction(-offset)))
        for a, b in pairwise([*sorted(switches), Fraction(offset)]):
            for j, bit in switches[a]:
                words[j] ^= bit
            out.setdefault(tuple(words), (x, (a+b)/2))
    return out


def add(*vectors):
    return tuple(map(sum, zip(*vectors, strict=True)))


def referrals(words, unit, guard, need, budget):
    joint = guard
    for i, target in enumerate(need):
        ordinary, protected = words[2*i:2*i+2]
        joint &= (guard + protected - target) | (guard + ordinary - target - budget*unit)
    return guard ^ joint


@dataclass(frozen=True)
class Node:
    floor: tuple
    sample: tuple
    children: tuple
    size: int


def tree(states):
    if len(states) == 1:
        return Node(states[0], states[0], (), 1)
    middle = len(states) // 2
    children = tree(states[:middle]), tree(states[middle:])
    return Node(tuple(map(and_, *(x.floor for x in children))), states[middle], children, len(states))


def ordered(profiles, column):
    mid = sorted(raw for raw, _ in column)[len(column)//2]
    return sorted(profiles, key=lambda a: (profiles[a][0]*mid + profiles[a][1], a))


def search(fixed, roots, score, observe, best, counts):
    def upper(nodes):
        return score(add(fixed, *(n.floor for n in nodes))).bit_count()

    stack = [(upper(roots), roots)]
    while stack:
        bound, nodes = stack.pop()
        counts[0] += 1
        if bound <= best():
            continue
        chosen = tuple(n.sample for n in nodes)
        observe(chosen, score(add(fixed, *chosen)))
        if bound <= best():
            continue
        pos = max(range(len(nodes)), key=lambda i: nodes[i].size)
        require(nodes[pos].children, "singleton bound is attained")
        children = [nodes[:pos] + (n,) + nodes[pos+1:] for n in nodes[pos].children]
        stack.extend(sorted(((upper(child), child) for child in children), key=lambda x: x[0]))


def card(mask, flaw, missing, affected, points):
    return {"total": mask.bit_count(), "flawed": (mask & flaw).bit_count(), "clean": (mask & ~flaw).bit_count(),
            "omitted": list(missing), "changes": [{"channel": ch, "gain": str(g), "offset_ticks": str(b)}
                                                   for ch, (g, b) in zip(affected, points, strict=True)]}


def evaluate(plan, panel, earlier, offset, marker, geometry=profiles, reduce_votes=referrals, order=ordered):
    _, matrix, _ = panel
    signs, unit, guard, flaw, need = prepare(panel, plan["exact_missing_channels"])
    negate = lane(sign == -1 for sign in signs)
    channels = tuple(range(len(matrix[0])))
    result = {}
    for ppm in plan["gain_halfwidth_ppm"]:
        gain = Fraction(ppm, PPM)
        columns = [cut_column(matrix, signs, ch, gain, offset) for ch in channels]
        mesh = tuple(product(sorted({-gain, Fraction(0), gain}), (-offset, 0, offset)))
        mesh_profiles = [{point: literal(c, *point, negate) for point in mesh} for c in columns]
        geometry_cache = {}
        for budget in plan["affected_channel_budgets"]:
            def score(words):
                return reduce_votes(words, unit, guard, need, budget)

            best = {metric: {metric: -1} for metric in METRICS}

            def offer(mask, pair, shifted, points, metrics=METRICS):
                candidate = card(mask, flaw, pair, shifted, points)
                for metric in metrics:
                    if candidate[metric] > best[metric][metric]:
                        best[metric] = candidate

            supports = []
            for pair in combinations(channels, plan["exact_missing_channels"]):
                remaining = [ch for ch in channels if ch not in pair]
                for shifted in combinations(remaining, budget):
                    fixed = add(*(mesh_profiles[ch][(0, 0)] for ch in remaining if ch not in shifted))
                    low, high = mesh[0], mesh[-1]
                    m = score(add(fixed, *(mesh_profiles[ch][low] for ch in shifted)))
                    n = score(add(fixed, *(mesh_profiles[ch][high] for ch in shifted)))
                    offer(m, pair, shifted, (low,) * budget)
                    offer(n, pair, shifted, (high,) * budget)
                    upper = ((m & flaw) | (n & (guard ^ flaw))).bit_count()
                    supports.append((upper, pair, shifted, fixed))
            corners = [best["total"]["total"], max(u for u, *_ in supports)]
            counts = [0]
            census = []
            expanded = []
            for upper, pair, shifted, fixed in sorted(supports, key=lambda s: -s[0]):
                census.append((pair, shifted, upper))
                if upper <= best["total"]["total"]:
                    continue
                for points in product(mesh, repeat=budget):
                    m = score(add(fixed, *(mesh_profiles[ch][p] for ch, p in zip(shifted, points, strict=True))))
                    offer(m, pair, shifted, points, ("total",))
                if upper <= best["total"]["total"]:
                    continue
                expanded.append((pair, shifted))
                for ch in shifted:
                    if ch not in geometry_cache:
                        states = geometry(columns[ch], gain, offset, negate)
                        geometry_cache[ch] = states, tree(order(states, columns[ch]))
                catalogs, roots = zip(*(geometry_cache[ch] for ch in shifted), strict=True)

                def observe(words, mask):
                    offer(mask, pair, shifted, tuple(states[v] for states, v in zip(catalogs, words, strict=True)), ("total",))

                search(fixed, roots, score, observe, lambda: best["total"]["total"], counts)
            key = f"{budget}/{ppm}"
            minimum, maximum = (earlier["checkpoints"][key][f"shared_panel_review_{name}_bound"]
                                for name in ("lower", "upper"))
            require(minimum <= best["total"]["total"] <= maximum, "optimum lies inside the retained bounds")
            result[key] = {"maxima": best, "corner_only_total_bounds": corners, "supports": len(supports),
                           "support_upper_sha256": sha256(encoded(census)).hexdigest(), "expanded": expanded,
                           "profile_nodes": counts[0], "profiles": {str(ch): {"count": len(states),
                                       "sha256": sha256(encoded(sorted(states))).hexdigest()}
                                       for ch, (states, _) in geometry_cache.items()}}
    return marker | {"sites": len(matrix), "checkpoints": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh shared certificate study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned shared certificate freeze")
    marker = {"study": freeze["study"], "parent_study_sha256": freeze["parent_study_sha256"],
              "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned shared certificate study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical shared certificate replay")
        print(args.study_sha256)
    else:
        from audit_shared_certificate import verify
        print(encoded(verify(*inputs, marker, load(STUDY)) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
