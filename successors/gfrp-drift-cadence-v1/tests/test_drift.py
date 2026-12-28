from fractions import Fraction as Q
import unittest

from audit_cadence import feasible
from drift_bounds import measure, minimum_over_pivots


class DriftCadenceTests(unittest.TestCase):
    def test_nonuniform_elapsed_time(self):
        intervals = [(Q(0), Q(0)), (Q(2), Q(2)), (Q(0), Q(0))]
        row = measure(intervals, [Q(0), Q(2), Q(3)], Q(1), Q(1, 2), Q(1), Q(1, 2),
                      ("0", "1/4", "2", "independent"), ("1/4", "1/2", "3/4", "1"))
        self.assertEqual(row["curve"], {"status": "linear_then_floor", "pivot": 2})
        self.assertEqual(row["fixed"]["1/4"], Q(3, 4))
        self.assertEqual(row["fixed"]["2"], Q(1, 2))
        self.assertEqual(row["first_drift_at_or_below"],
                         {"1/4": None, "1/2": Q(1, 2), "3/4": Q(1, 4), "1": Q(0)})

    def test_projected_problem_direct_rate_and_inverse(self):
        intervals = [(Q(0), Q(0)), (Q(2), Q(2)), (Q(0), Q(0))]
        args = (intervals, [Q(0), Q(2), Q(3)], Q(1), Q(1, 2), Q(0))
        self.assertEqual(minimum_over_pivots(*args, drift=Q(1, 4)), Q(3, 4))
        self.assertEqual(minimum_over_pivots(*args, rate=Q(3, 4)), Q(1, 4))
        self.assertIsNone(minimum_over_pivots(*args, rate=Q(1, 4)))

    def test_empty_mask_and_no_positive_reversal(self):
        row = measure([], [], Q(1), Q(4), Q(0), Q(0), ("0", "1"), ("0",))
        self.assertEqual(row["curve"], {"status": "constant"})
        self.assertEqual(row["fixed"]["1"], 0)
        self.assertEqual(row["first_drift_at_or_below"]["0"], 0)

    def test_distinct_pivots_can_invalidate_the_simple_formula(self):
        intervals = [tuple(map(Q, bounds)) for bounds in ((0, 1), (11, 14), (11, 13), (18, 19), (11, 14))]
        positions = list(map(Q, (0, 3, 4, 6, 7)))
        row = measure(intervals, positions, Q(1), Q(2), Q(10, 3), Q(0),
                      ("0", "10/3", "independent"), ("0",))
        self.assertEqual(row["curve"], {"status": "unresolved"})
        self.assertEqual(row["fixed"]["10/3"], Q(2, 3))
        self.assertEqual(row["first_drift_at_or_below"]["0"], 4)
        spans = list(map(Q, (3, 1, 2, 1)))
        self.assertTrue(any(feasible(intervals, spans, p, Q(1), Q(2), Q(10, 3), Q(2, 3))
                            for p in range(5)))
        self.assertFalse(any(feasible(intervals, spans, p, Q(1), Q(2), Q(10, 3), Q(2, 3), "rate")
                             for p in range(5)))
