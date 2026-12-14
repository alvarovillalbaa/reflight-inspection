from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from outages import at, best_plans, plan_curve, shortest


class OutageTest(unittest.TestCase):
    def test_largest_gap_is_saved_by_second_blackout(self):
        times = (0, 2, 9, 20, 22)
        self.assertEqual(shortest(times, 31, 15, 1), (20, ((0, 20),)))
        self.assertEqual(shortest(times, 31, 15, 2), (9, ((0, 9), (20, 20))))

    def test_held_frame_between_losses_requires_a_new_interval(self):
        times = (0, 2, 9, 20, 22)
        self.assertIsNone(shortest(times, 31, 5, 1))
        self.assertEqual(shortest(times, 31, 5, 2), (0, ((0, 0), (9, 9))))
        self.assertEqual(shortest(times, 21, 5, 1), (9, ((0, 9),)))

    def test_strict_rate_boundary_is_active_at_equality(self):
        cycles = {"A": (2, 5)}
        onsets = {"A": [Q(0), Q(1), None, None]}
        curve = plan_curve(cycles, onsets, 3, 1)
        self.assertEqual(at(curve, Q(3, 4))[1:4], (3, "A", 3))
        self.assertEqual(at(curve, Q(1))[1:4], (0, "A", 2))

    def test_maximize_duration_then_prefer_earlier_plan(self):
        rows = [[(Q(0), 0)], [(Q(0), 3), (Q(1), 2)], [(Q(0), 3)], [(Q(0), 99)]]
        self.assertEqual(best_plans(rows, 2, 1), [(Q(0), 3, 1), (Q(1), 3, 2)])
