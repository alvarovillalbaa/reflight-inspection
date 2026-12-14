from itertools import permutations
import unittest

from audit_order import optimum
from panel import sequential


class OrderTest(unittest.TestCase):
    def test_shortest_path_matches_all_permutations(self):
        masks = (0b0000, 0b0001, 0b0110, 0b1100, 0b0101, 0b0011, 0b1111)
        for k in range(1, 5):
            def reads(order):
                total = sum(sequential([bool(m & (1 << i)) for i in order], k)[1] for m in masks)
                return total, order
            count, order = min(map(reads, permutations(range(4))))
            self.assertEqual(optimum(masks, 4, k), (list(order), count))

    def test_ties_use_published_order(self):
        self.assertEqual(optimum((0, 3), 2, 2), ([0, 1], 3))
