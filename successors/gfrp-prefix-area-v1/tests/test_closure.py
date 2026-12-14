from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from closure import close, forward


class AreaClosureTests(unittest.TestCase):
    def test_forward_chain_strengthens_the_same_direct_pair(self):
        pairs = {(0,1):(Q(2),Q(5)), (1,2):(Q(3),Q(5)), (0,2):(Q(1),Q(20))}
        self.assertEqual(forward(3,pairs), 5)
        self.assertEqual(close(3,pairs), ((Q(5), Q(10)), (0,1,2), (2,1,0)))

    def test_reverse_edge_can_strengthen_the_lower_bound(self):
        pairs = {(0,1):(Q(0),Q(20)), (1,2):(Q(-10),Q(1)), (0,2):(Q(10),Q(12)),
                 (2,3):(Q(-5),Q(20)), (0,3):(Q(0),Q(20)), (1,3):(Q(5),Q(15))}
        self.assertEqual(forward(4,pairs), 5)
        self.assertEqual(close(4,pairs)[0][0], 14)
        self.assertEqual(close(3,pairs)[0][0], 10)

    def test_prefix_excludes_every_later_image(self):
        pairs = {(0,1):(Q(-1),Q(5)), (0,2):(Q(5),Q(6)), (1,2):(Q(0),Q(1))}
        self.assertEqual(close(2,pairs)[0], (Q(-1),Q(5)))
        self.assertEqual(close(3,pairs)[0][0], 5)

    def test_positive_cycle_fails(self):
        pairs = {(0,1):(Q(3),Q(5)), (1,2):(Q(3),Q(5)), (0,2):(Q(0),Q(1))}
        with self.assertRaisesRegex(ValueError, "positive cycle"):
            close(3,pairs)
