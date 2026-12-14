"""Invented masks and independent packed-vote checks."""

from collections import Counter
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_shared import packed_curves, witness
from shared import sweep


class SharedTests(unittest.TestCase):
    def test_disjoint_negative_readings_limit_common_omissions(self):
        rows = [((1, 1, 0, 0), 0), ((0, 0, 1, 1), 0)]
        result = sweep(rows, 3, 1, 1, 0, [0])
        self.assertEqual(result["lost_correct"]["steps"], [[0, 1]])
        self.assertEqual(result["unresolved"]["steps"], [[0, 1]])
        self.assertEqual(result["wrong_definite"]["steps"], [[0, 0]])
        self.assertEqual(witness(rows, 3, 1, 0, set(), {0})["lost_correct"], 1)
        self.assertEqual(witness(rows, 3, 1, 0, set(), {2})["lost_correct"], 1)

    def test_omitted_and_shifted_channel_has_no_observed_vote(self):
        rows = [((0, 0, 0, 0), 0)]
        self.assertEqual(witness(rows, 2, 1, 1, {0}, {0})["unresolved"], 0)
        self.assertEqual(witness(rows, 2, 1, 1, {0}, {1})["unresolved"], 1)

    def test_unresolved_maximum_can_fall_at_a_larger_offset(self):
        # All available votes carrying the offset cross together at one tick.
        rows = [((0, 0, 1, 1), 1)]
        result = sweep(rows, 1, 0, 1, 4, [0, 1, 2])
        self.assertEqual(result["wrong_definite"]["steps"], [[0, 0], [1, 1]])
        self.assertEqual(result["unresolved"]["steps"], [[0, 0]])
        rows = [((0, 1, 2), 2)]
        result = sweep(rows, 2, 1, 1, 3, [0, 1, 2, 3])
        self.assertEqual(result["unresolved"]["steps"], [[0, 0], [1, 1], [3, 0]])

    def test_event_curves_match_packed_recount(self):
        random = Random(9094)
        checks = [0, 1, 2, 6, 12]
        for _ in range(45):
            rows = [(tuple(random.randrange(-5, 6) for _ in range(5)), random.randrange(-4, 5)) for _ in range(7)]
            for sign in (1, -1):
                expected = packed_curves(rows, 3, 2, sign, (2, 3), checks, Counter())
                for p in (2, 3):
                    actual = sweep(rows, 3, 2, sign, p, checks)
                    self.assertEqual({k: v["steps"] for k, v in actual.items()}, expected[p])
