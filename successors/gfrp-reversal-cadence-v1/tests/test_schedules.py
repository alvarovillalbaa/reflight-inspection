from fractions import Fraction as Q
from itertools import combinations_with_replacement, product
import unittest

from audit import valley_threshold
from schedules import as_mask, choices, first_erasing_omission, frontiers, omission_table, prefix_assessment, retained_scores, triples


class CadenceTests(unittest.TestCase):
    def test_triple_matches_valley_for_all_small_boxes(self):
        intervals = [tuple(map(Q, t)) for t in combinations_with_replacement(range(3), 2)]
        coefficient = Q(5, 4)
        for sequence in product(intervals, repeat=4):
            strongest = retained_scores(4, triples(sequence, coefficient))[-1][0]
            self.assertEqual(strongest, valley_threshold(sequence, coefficient))

    def test_omission_can_remove_opening_or_final_image(self):
        intervals = [(Q(i), Q(i)) for i in (0, 4, 4, 0)]
        rows, scores = omission_table(4, triples(intervals, Q(1, 2)), [0, 1, 2])
        self.assertEqual(scores[-1][0], 4)
        self.assertEqual(rows[-1][1]["worst_omitted_ordinals"], (1,))
        self.assertEqual(rows[-1][1]["threshold_mm"], 0)
        self.assertEqual(rows[-1][1]["surviving_triple_ordinals"], None)
        self.assertEqual(first_erasing_omission(scores, 4, Q(4)), ())

    def test_redundant_low_high_low_survives_one_loss(self):
        intervals = [(Q(i), Q(i)) for i in (0, 0, 6, 6, 0, 0)]
        rows, scores = omission_table(6, triples(intervals, Q(1, 2)), [0, 1, 2])
        table = [[item["threshold_mm"] for item in row] for row in rows]
        self.assertEqual(table[-1], [6, 6, 0])
        self.assertEqual(first_erasing_omission(scores, 6, Q(5)), (1, 2))
        plan = choices(frontiers(table, 6, [0, 1, 2]), [Q(5)])["5"]
        self.assertEqual(plan, [as_mask((1, 3, 5)), 63, None])

    def test_prefix_waits_for_retained_final_low(self):
        intervals = [(Q(i), Q(i)) for i in (0, 4, 4, 0)]
        rows, _ = omission_table(4, triples(intervals, Q(1, 2)), [0])
        table = [[r[0]["threshold_mm"]] for r in rows]
        trace = prefix_assessment(table, as_mask((1, 3, 4)), [8, 19, 27, 41], 0, Q(3))
        self.assertEqual(trace["first_certified_cycle"], 41)
        self.assertEqual([r["certifies"] for r in trace["issues"]], [False, False, False, True])
        self.assertEqual(trace["issues"][1]["scheduled_ordinals"], (1,))

    def test_fewer_planned_images_than_omissions_is_uninformative(self):
        rows, _ = omission_table(3, triples([(Q(0), Q(0)), (Q(3), Q(3)), (Q(0), Q(0))], Q(1, 2)), [2])
        self.assertEqual(rows[1], [{"threshold_mm": Q(0), "worst_omitted_ordinals": (1,),
                                   "surviving_triple_ordinals": None}])
