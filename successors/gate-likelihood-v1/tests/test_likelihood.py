from decimal import Decimal as D
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from directed import Arithmetic, PI
from likelihood import risk, tail_point
from likelihood_source import HERE, UNRESOLVED, groups, record, source


class LikelihoodTests(unittest.TestCase):
    def setUp(self):
        self.p = record.load(HERE/'protocol.json')

    def test_pi_bracket_against_machin_identity(self):
        def atan(inverse):
            n = 127
            partial = sum(Q((-1)**j,(2*j+1)*inverse**(2*j+1)) for j in range(n+1))
            return partial,partial+Q(1,(2*n+3)*inverse**(2*n+3))
        a,b = atan(5)
        c,d = atan(239)
        self.assertLess(Q(PI[0]),16*a-4*d)
        self.assertLess(16*b-4*c,Q(PI[1]))

    def test_normal_tail_and_directed_arithmetic(self):
        math = Arithmetic(72)
        low,high = tail_point(math,D(1),127)
        self.assertGreater(low,D('0.15865525393145705'))
        self.assertLess(high,D('0.15865525393145706'))
        self.assertEqual(math.quotient((D(-8),D(-6)),(D(2),D(4))),(D(-4),D('-1.5')))

    def test_poisson_bernoulli_and_saturated_fixtures(self):
        pair = {((998,998,1000),(1000,1000,1000)):1}
        raw = risk(self.p,pair,10**6,None)[1]
        fine = risk(self.p,pair,10**6,None,audit=True)[1]
        self.assertLessEqual(raw[0],fine[0])
        self.assertGreaterEqual(raw[1],fine[1])
        self.assertGreater(raw[0],157*10**9)
        self.assertLess(raw[1],160*10**9)
        self.assertEqual(risk(self.p,pair,10**6,10**18)[0],'normal_bound')
        method,(lo,hi) = risk(self.p,pair,10**8,10**6)
        self.assertEqual(method,'all_clicks')
        self.assertGreater(lo,499*10**9)
        self.assertEqual(hi,5*10**11)

    def test_real_source_admission_and_pixel_bounds(self):
        pairs,images,roles = source(self.p)
        k = next(r[1] for r in roles if r[-1]==UNRESOLVED)
        a,b = (groups(pairs[k],images,self.p['pixels_per_image'],independent) for independent in (False,True))
        self.assertEqual(a,b)
        self.assertEqual(sum(a.values()),1024)
        self.assertEqual(len(roles),41472)
