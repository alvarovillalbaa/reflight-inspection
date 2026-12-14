from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from review import folds, threshold, zero_upper95


class ReviewTests(unittest.TestCase):
    def test_threshold_respects_censor_and_sample_resolution(self):
        values = (Q(100), Q(190), Q(203), Q(220))
        self.assertEqual(threshold(values, Q("1/100"), Q(200))["threshold"], 220)
        accepted = threshold(values, Q("1/4"), Q(200))
        self.assertEqual((accepted["threshold"], accepted["calibration_calls"]), (203, 1))
        self.assertEqual(threshold([Q(99)] * 30, Q("1/100"), Q(200))["threshold"], 200)

    def test_repeated_code_keeps_one_fold_across_labels(self):
        noise = SimpleNamespace(index=43, code="AB", flawed=False)
        flawed = SimpleNamespace(index=1, code="AB", flawed=True)
        self.assertEqual(folds([flawed, noise]), {"AB": 2})

    def test_event_unit_bound_has_exact_bracket(self):
        site = zero_upper95(40)
        call = zero_upper95(400)
        self.assertGreater(site[0], call[1])
        for n, (lo, hi) in ((40, site), (400, call)):
            self.assertGreater(20 * (1 - lo)**n, 1)
            self.assertLessEqual(20 * (1 - hi)**n, 1)
            self.assertEqual(hi - lo, Q(1, 10**9))


if __name__ == "__main__":
    unittest.main()
