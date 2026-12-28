from fractions import Fraction as Q
from itertools import product
import unittest

from audit_rate import has_valley
from margins import ordered_margin, permissible_bow
from run_rate import retained_masks


class RateTests(unittest.TestCase):
    def test_rate_and_amount_respond_differently_to_missing_interval(self):
        box = [(Q(x), Q(x)) for x in (0, 10, 8, 0)]
        times = list(map(Q, range(4)))
        reduced = [box[i] for i in (0, 1, 3)]
        self.assertEqual(ordered_margin(box, times, Q(1), Q(0)), 8)
        self.assertEqual(ordered_margin(reduced, times[:3], Q(1), Q(0)), 10)
        self.assertEqual(ordered_margin(reduced, [Q(0), Q(1), Q(3)], Q(1), Q(0)), 5)

    def test_every_small_box_passes_independent_sharpness(self):
        options = [(Q(lo),Q(hi)) for lo in range(3) for hi in range(lo,3)]
        times = list(map(Q, (0, 1, 3, 4)))
        for box in product(options, repeat=4):
            r = ordered_margin(box, times, Q(1), Q(0))
            self.assertTrue(has_valley(box, times, Q(0), r))
            if r:
                self.assertFalse(has_valley(box, times, Q(0), r, just_below=True))

    def test_exact_inclusive_positive_rate_limit(self):
        box = [(Q(x),Q(x)) for x in (0, 10, 0)]
        times = list(map(Q, (0, 1, 3)))
        limit = permissible_bow(box, times, Q(1), Q(2))
        self.assertEqual(limit, 3)
        self.assertEqual(ordered_margin(box, times, Q(1), limit), 2)
        self.assertIsNone(permissible_bow(box, times, Q(1), Q(6)))

    def test_include_zero_through_loss_cap(self):
        self.assertEqual(set(retained_masks(0b1111,2)), {15,14,13,11,7,12,10,9,6,5,3})


if __name__ == "__main__":
    unittest.main()
