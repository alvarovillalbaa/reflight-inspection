from fractions import Fraction as Q
import unittest

from audit import ordered_subsets, tail
from panel import assurance, expected_reads, minimum_sites, outcome, site_score


class PanelTest(unittest.TestCase):
    def test_strict_threshold_and_early_referral(self):
        records = [Q(x) for x in (200, 203, 202, 200)]
        self.assertEqual(site_score(records, 2), Q(202))
        at = outcome(records, Q(202), 2)
        low = outcome(records, Q(200), 2)
        self.assertFalse(at["referred"])
        self.assertEqual(at["reads_in_printed_order"], 4)
        self.assertTrue(low["referred"])
        self.assertEqual(low["reads_in_printed_order"], 3)

    def test_workload_formula_for_every_binary_panel_count(self):
        for count in range(11):
            for k in range(1, 11):
                self.assertEqual(expected_reads(10, count, k), ordered_subsets(10, count, k))

    def test_assurance_and_sample_size(self):
        target, guarantee = Q(1, 100), Q(95, 100)
        self.assertEqual(assurance(30, target, 0), 1 - Q(99, 100)**30)
        self.assertEqual(minimum_sites(target, 0, guarantee), 299)
        for budget, allowed in ((Q(1, 20), 1), (Q(1, 10), 3)):
            self.assertEqual(assurance(30, budget, allowed), tail(30, budget, allowed))
            n = minimum_sites(budget, allowed, guarantee)
            self.assertLess(tail(n - 1, budget, allowed), guarantee)
            self.assertGreaterEqual(tail(n, budget, allowed), guarantee)
