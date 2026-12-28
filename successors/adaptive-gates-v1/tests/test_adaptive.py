from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bounds import bounds, concave_upper
from check_bounds import exp_lower


class AdaptiveTests(unittest.TestCase):
    def test_envelope_with_directed_exponential_check(self):
        r,C = Q(159,100),Q(65,100)
        self.assertEqual(concave_upper(Q(0),r,C,24,96),0)
        self.assertEqual(concave_upper(Q(100),r,C,24,96),C)
        for z in (Q(1,10**22),Q(1,10),Q(7,5)):
            u = concave_upper(z,r,C,24,96)
            self.assertGreaterEqual((exp_lower(z)-1)*u,z*z)

    def test_joint_budget_is_stricter_at_saturation(self):
        p = {'cutoff_upper_bits':96,'positive_exponential_terms':24}
        a,low = bounds(10**6,100,Q(1,10**5),Q(3,4),Q(159,100),Q(65,100),p)
        b,many = bounds(10**6,10**9,Q(1,10**5),Q(3,4),Q(159,100),Q(65,100),p)
        self.assertEqual(a,Q(65,100))
        self.assertLess(b,a)
        self.assertLess(low,Q(1,100))
        self.assertLess(many,Q(10))
        self.assertGreater(many,low)

    def test_adaptive_path_affinity_with_early_stop(self):
        roots_p = {(): (Q(3,5),Q(4,5)), (0,):(Q(1),Q(0)), (1,):(Q(5,13),Q(12,13))}
        roots_q = {(): (Q(4,5),Q(3,5)), (0,):(Q(1),Q(0)), (1,):(Q(12,13),Q(5,13))}
        geometric = {h:[a*b for a,b in zip(roots_p[h],roots_q[h],strict=True)] for h in roots_p}
        affinity = {h:sum(v) for h,v in geometric.items()}
        paths = list(product(range(2),repeat=2))
        direct = sum(roots_p[()][a]*roots_p[(a,)][b]*roots_q[()][a]*roots_q[(a,)][b] for a,b in paths)
        tilted = {(a,b):geometric[()][a]/affinity[()]*geometric[(a,)][b]/affinity[(a,)] for a,b in paths}
        self.assertEqual(sum(tilted.values()),1)
        self.assertEqual(direct,sum(tilted[a,b]*affinity[()]*affinity[(a,)] for a,b in paths))
        self.assertGreaterEqual(direct,affinity[()]*min(affinity[(0,)],affinity[(1,)]))
