from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_coherent import direct_curves, mask_table
from coherent import evaluate, flip_events


class CoherentTest(unittest.TestCase):
    def test_strict_inequality_changes_at_different_integer_edges(self):
        self.assertEqual(flip_events([9, 10, 11], 10, 1), [2, 1, None])
        self.assertEqual(flip_events([9, 10, 11], 10, -1), [None, None, 1])

    def test_one_shared_fault_cannot_choose_a_different_channel_at_each_site(self):
        rows = [((5, 2, 4), 5), ((2, 5, 4), 5)]
        curves = evaluate(rows, 2, 1, 1, 1)
        self.assertEqual(curves["lost_correct_guarantee"], [[0, 0, 0], [1, 1, 2], [2, 2, 2]])
        self.assertEqual(curves["wrong_possible"], [[0, 0, 0]])

    def test_distinguishes_possible_and_guaranteed_false_negative(self):
        rows = [((7, 5, 3, 1), 2)]
        curves = evaluate(rows, 2, 1, -1, 3)
        self.assertEqual(curves["lost_correct_guarantee"][1], [1, 1, 1])
        self.assertEqual(curves["wrong_possible"][1], [3, 1, 1])
        self.assertEqual(curves["wrong_guaranteed"][1], [5, 1, 1])
        self.assertEqual(mask_table(4, 1, 2, True, Counter())[1], (True, True, False))

    def test_independent_literal_comparison_across_signs_and_group_sizes(self):
        for sign, rows in ((1, [((0, 1, 2, 3), 3), ((3, 1, 2, 3), 3)]),
                           (-1, [((9, 5, 4, 7), 3), ((7, 9, 6, 2), 3)])):
            independent = direct_curves(rows, 2, 1, sign, [1, 2, 4], Counter())
            for p, exact in independent.items():
                self.assertEqual(evaluate(rows, 2, 1, sign, p), exact)


if __name__ == "__main__":
    unittest.main()
