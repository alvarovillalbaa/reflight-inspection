"""Check threshold boundaries, mixed directions and exhaustive small panels."""

from collections import Counter
from itertools import combinations, product
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_differential import count_at
from audit_differential import literal_score, packed
from differential import METRICS, MODELS, evaluate, states


class DifferentialTests(unittest.TestCase):
    def test_strict_transition_and_negative_ties(self):
        self.assertEqual(list(states((2, 0, -1), 2)), [(-2, -2, 0), (-1, 0, 1), (1, 1, 3), (2, 2, 7)])

    def test_opposite_offsets_can_leave_both_classes_unresolved(self):
        card = evaluate([(-1, -5, -5, -5), (4, 1, 4, -5)], [False, True], 2, 1, 2, (0, 2))
        self.assertEqual(card["equal"]["min_unresolved_per_class"]["steps"], [[0, 0]])
        self.assertEqual(card["independent"]["min_unresolved_per_class"]["steps"], [[0, 0], [2, 1]])

    def test_integer_interval_and_packed_curves_agree(self):
        rows = [(1, 0, -1, 3), (-1, 2, -3, 2), (1, -1, 0, 1)]
        truth, limit = [True, False, True], 5
        exact = evaluate(rows, truth, 2, 1, limit, (0, limit))
        for mode, output in packed(rows, truth, 2, 1, limit, Counter()):
            self.assertEqual(output, {k: v["steps"] for k, v in exact[mode].items()})

    def test_all_signed_shifts_on_small_fixtures(self):
        rng = Random(23)
        for _ in range(18):
            rows = [tuple(rng.randint(-4, 4) for _ in range(4)) for _ in range(6)]
            labels = [i % 2 == 0 for i in range(6)]
            exact = evaluate(rows, labels, 2, 1, 3, (0, 3))
            drops = [(), *((i,) for i in range(4))]
            for mode in MODELS:
                for r in range(4):
                    ticks = range(-r, r + 1)
                    offsets = list(product(ticks, repeat=2)) if mode == "independent" else [(v, v) for v in ticks]
                    outcomes = [literal_score(rows, labels, 2, pair, shift, omit)
                                for pair, shift, omit in product(combinations(range(4), 2), offsets, drops)]
                    observed = [count_at(exact[mode][name]["steps"], r) for name in METRICS]
                    self.assertEqual(observed, [max(group) for group in zip(*outcomes, strict=True)])
