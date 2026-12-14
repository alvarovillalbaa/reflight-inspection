from fractions import Fraction as Q
import unittest

from run_continuous import check_parent
from envelopes import Piece, envelope, first_at_most, value
from pivots import all_pivots, convex_curve


class ContinuousTests(unittest.TestCase):
    def test_repeated_oracle_intersections_recover_hidden_convex_piece(self):
        lines = ((Q(8), Q(-3)), (Q(5), Q(-1)), (Q(0), Q(0)))

        def oracle(x):
            a, b = max(lines, key=lambda line: line[0] + x * line[1])
            return a + b * x, a, b

        parts = convex_curve(oracle, Q(6))
        self.assertEqual([p.end for p in parts], [Q(3, 2), Q(5), Q(6)])
        self.assertEqual([p.slope for p in parts], [-3, -1, 0])

    def test_max_and_min_choose_attainers_through_an_exact_crossing(self):
        a = [Piece(Q(0), Q(3), Q(5), Q(-1))]
        b = [Piece(Q(0), Q(3), Q(4), Q(0))]
        for large, keys in ((True, ("a", "b")), (False, ("b", "a"))):
            parts = envelope([("a", a), ("b", b)], largest=large)
            self.assertEqual([p.end for p in parts], [Q(1), Q(3)])
            self.assertEqual(tuple(p.label for p in parts), keys)
            self.assertEqual(value(parts, Q(1)), 4)

    def test_nonuniform_archived_style_example_with_multiple_pieces(self):
        intervals = [tuple(map(Q, pair)) for pair in ((0, 1), (11, 14), (11, 13), (18, 19), (11, 14))]
        times = list(map(Q, (0, 3, 4, 6, 7)))
        curve = envelope(enumerate(all_pivots(intervals, times, Q(1), Q(2), Q(4))))
        self.assertEqual(first_at_most(curve, Q(0)), 4)
        check_parent(curve, {"0": "10/3", "10/3": "2/3", "independent": "0"}, {"0": "4", "10/3": "0"})

    def test_constant_tail_excludes_unreachable_inverse_target(self):
        curve = [Piece(Q(0), Q(1), Q(5), Q(-2))]
        self.assertIsNone(first_at_most(curve, Q(2)))
        self.assertEqual(first_at_most(curve, Q(3)), 1)
        self.assertEqual(value(curve, Q(2)), 3)
