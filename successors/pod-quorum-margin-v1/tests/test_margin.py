from collections import Counter
import unittest

from audit_margin import independent_fit, mask_extremes
from margin import classify, site_bounds, supported_radius, train


class MarginTests(unittest.TestCase):
    def test_mask_extrema_equal_order_statistics(self):
        signals = (12, 3, 10, 10, 1)
        counts = Counter()
        for k in range(1, 6):
            for missing in range(4):
                self.assertEqual(site_bounds(signals, k, missing), mask_extremes(signals, k, missing, counts))

    def test_fit_respects_inclusive_negative_and_strict_positive(self):
        sites = [(False, (5, 2)), (True, (22, 16))]
        a = train(sites, 0)
        self.assertEqual(a, independent_fit(sites, 0))
        self.assertEqual((a["radius_ticks"], a["threshold_ticks"]), (5, 10))
        self.assertEqual(classify(sites[0][1], 10, 5), "negative")
        self.assertEqual(classify(sites[1][1], 10, 5), "refer")
        self.assertEqual(classify(sites[1][1], 10, 6), "unresolved")

    def test_threshold_floor_can_set_the_margin(self):
        sites = [(False, (5, 2)), (True, (22, 16))]
        a = train(sites, 13)
        self.assertEqual(a, independent_fit(sites, 13))
        self.assertEqual((a["radius_ticks"], a["threshold_ticks"]), (2, 13))

    def test_unknown_readings_can_make_negative_impossible(self):
        bounds = site_bounds([0] * 10, 2, 2)
        self.assertIsNone(bounds[0])
        self.assertEqual(classify(bounds, 2000, 0), "unresolved")
        self.assertIsNone(supported_radius(bounds, 2000, False))

    def test_overlap_stays_unattainable(self):
        sites = [(False, (16, 5)), (True, (30, 16))]
        self.assertEqual(train(sites, 0), independent_fit(sites, 0))
        self.assertEqual(train(sites, 0)["status"], "unattainable")


if __name__ == "__main__":
    unittest.main()
