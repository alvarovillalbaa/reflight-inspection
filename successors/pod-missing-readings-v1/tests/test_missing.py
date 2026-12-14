from itertools import product
import unittest

from missing import bit, calibrate, state, summarize


class MissingTests(unittest.TestCase):
    def test_rule_is_exact_across_hidden_votes(self):
        for missing in range(4):
            for observed in range(11 - missing):
                for quorum in (2, 3, 4):
                    possible = {observed + sum(values) >= quorum for values in product((0, 1), repeat=missing)}
                    expected = "indeterminate" if len(possible) == 2 else "positive" if True in possible else "negative"
                    self.assertEqual(state(observed, missing, quorum), expected)

    def test_strict_boundary_includes_ties_without_false_calls(self):
        self.assertEqual(calibrate([201, 203, 203], 1, 200), 203)
        self.assertEqual(calibrate([201, 203, 204], 1, 200), 203)

    def test_calibration_floor_and_bad_allowance(self):
        self.assertEqual(calibrate([191, 198], 0, 200), 200)
        with self.assertRaises(ValueError):
            calibrate([201], 1, 200)

    def test_fixed_mask_and_per_site_extrema_serve_different_questions(self):
        masks = [{"site_bits": {"flag": format(a, "x")}} for a in (bit(1), bit(2))]
        counts = summarize(masks, {"all": bit(1) | bit(2)})["all"]["flag"]
        self.assertEqual(counts["fixed_mask_maximum"], 1)
        self.assertEqual(counts["ever_sites"], 2)
        self.assertEqual(counts["always_sites"], 0)


if __name__ == "__main__":
    unittest.main()
