"""Check every role through inversion and bounded integer reachability."""

from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import product

from run_certificate import capacity, decision, encoded, evaluate, require, tradeoffs


@lru_cache(maxsize=16384)
def inverse_options(reading, threshold, gain, offset, forward):
    options = []
    for p, q in ((1, 0), (0, 1), (1, 1)):
        if p and not forward:
            continue
        observations = [(1 + pg) * reading + pb for pg, pb in product((-p * gain, p * gain), (-p * offset, p * offset))]
        candidates = [(obs - qb) / (1 + qg) for obs, qg, qb in
                      product(observations, (-q * gain, q * gain), (-q * offset, q * offset))]
        if (min(candidates) <= threshold if reading > threshold else max(candidates) > threshold):
            options.append((p, q))
    return tuple(options)


def reachable(choices, budget):
    states = {(0, 0): 0}
    for alternatives in choices:
        if not alternatives:
            continue
        updated = states.copy()
        for (used_p, used_q), flips in states.items():
            for p, q in alternatives:
                key = used_p + p, used_q + q
                if max(key) <= budget:
                    updated[key] = max(updated.get(key, 0), flips + 1)
        states = updated
    return max(states.values())


def controls():
    count = 0
    for gain, offset, t, y, forward in product((Fraction(0), Fraction(1, 2)), (0, 5),
                                               range(-6, 7), range(-9, 10), (False, True)):
        require(tradeoffs(y, t, gain, offset, forward) == inverse_options(y, t, gain, offset, forward),
                "signed, strict and closed interval controls")
        count += 1
    costs = ((), ((0, 1), (1, 1)), ((1, 0), (1, 1)), ((1, 0), (0, 1), (1, 1)), ((1, 1),))
    products = 0
    for choices in product(costs, repeat=4):
        for budget in range(4):
            expected = max(sum(option != (0, 0) for option in assignment)
                           for assignment in product(*(((0, 0), *row) for row in choices))
                           if max(map(sum, zip(*assignment, strict=True))) <= budget)
            require(capacity(choices, budget) == reachable(choices, budget) == expected, "exhaustive budget control")
            products += 1
    # Equal-to-threshold is a no-vote. At a delivered zero both categories
    # become possible with one inverse fault. An erasure also admits both.
    row = ((0, 0, 0),)
    require(decision(row, (), (1, 1), 0, 0, 0, False) == -1, "nominal threshold tie")
    require(decision(row, (), (1, 1), 0, 1, 1, False) == 0, "alternative threshold crossing")
    require(decision(row, (0,), (1, 1), 0, 0, 0, False) == 0, "free erased vote")
    return {"signed_threshold_roles": count, "exhaustive_budget_roles": products, "decision_fixtures": 3}


def verify(plan, panel, archive, marker, recorded):
    fixtures = controls()
    # Reuse the pinned inputs, target rule and aggregation. Reverse the
    # interval geometry and replace the budget optimizer in every decision.
    result = evaluate(plan, panel, archive, marker, inverse_options, reachable)
    require(encoded(result) == recorded, "independent inversion and reachability agree on all outcomes")
    return {"status": "PASS", "study_sha256": sha256(recorded).hexdigest(), "controls": fixtures,
            "site_omission_checkpoint_roles": result["site_omission_checkpoint_roles"],
            "archived_panel_cases": sum(len(v["stress_cases"]) for v in result["checkpoints"].values()),
            "shared_inputs_and_aggregation": True}
