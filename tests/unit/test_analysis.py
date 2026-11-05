"""T2 matching and clustered uncertainty fixtures; no physical observations."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from analyze import estimate, match


class AnalysisTests(unittest.TestCase):
    def test_one_prediction_cannot_detect_two_defects(self):
        regions = [{"box_px": [0, 0, 10, 1]}]
        labels = [{"box_px": [0, 0, 5, 1]}, {"box_px": [5, 0, 10, 1]}]
        predicted, detected = match(regions, labels)
        self.assertEqual(len(predicted), 1)
        self.assertEqual(len(detected), 1)

    def test_duplicate_prediction_is_not_another_detection(self):
        regions = [{"box_px": [0, 0, 10, 1]}] * 2
        predicted, detected = match(regions, [{"box_px": [0, 0, 10, 1]}])
        self.assertEqual(len(predicted), 1)
        self.assertEqual(len(detected), 1)

    def test_repeated_cases_do_not_become_independent_campaigns(self):
        rows = [{"campaign": "a", "tp": 1, "sig": 1}] * 20 + [{"campaign": "b", "tp": 0, "sig": 1}] * 20
        result = estimate(rows, "tp", "sig")
        self.assertEqual(result["campaigns"], 2)
        self.assertEqual(result["denominator"], 40)
        self.assertEqual(result["interval"], [0, 1])

    def test_no_significant_cases_is_not_perfect_sensitivity(self):
        result = estimate([{"campaign": "a", "tp": 0, "sig": 0}], "tp", "sig")
        self.assertIsNone(result["value"])
        self.assertIsNone(result["interval"])
