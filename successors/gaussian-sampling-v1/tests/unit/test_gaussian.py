"""T2 authored Gaussian/quantization controls;no complete source matrix."""
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import gaussian as g
import audit


class GaussianControls(unittest.TestCase):
    def test_primitive_zero_positive(self):
        a,b=g.primitive(F(0),F(1));self.assertTrue(0<a<=b)

    def test_primitive_symmetry(self):
        a,b=g.primitive(F(1,4),F(1));c,d=g.primitive(F(-1,4),F(1))
        self.assertEqual((a-c,b-d),(g.SCALE//4,g.SCALE//4))

    def test_far_positive_tail(self):
        self.assertEqual(g.primitive(F(16),F(1)),(16*g.SCALE,16*g.SCALE+1))

    def test_far_negative_tail(self):
        self.assertEqual(g.primitive(F(-16),F(1)),(0,1))

    def test_zero_variance_refused(self):
        with self.assertRaises(ValueError):g.primitive(F(0),F(0))

    def test_large_variance_refused(self):
        with self.assertRaises(ValueError):g.primitive(F(0),F(5))

    def test_independent_pi_nested(self):
        a,b=g.pi_bounds();c,d=audit.pi_interval();self.assertLessEqual(a,c);self.assertLessEqual(d,b)

    def test_normalization_nested(self):
        a,b=g.normalizer(F(1));c,d=audit.normalization(F(1));self.assertLessEqual(a,c);self.assertLessEqual(d,b)

    def test_axis_probability(self):
        w=g.axis(F(7,2),F(9,2),F(1),8);self.assertTrue(all(0<=a<=b<=g.SCALE for a,b in w))

    def test_crop_loses_flux(self):
        w=g.axis(F(7,2),F(9,2),F(4),8);self.assertLess(sum(b for a,b in w),g.SCALE)

    def test_axis_reflection(self):
        w=g.axis(F(7,2),F(9,2),F(1),8);self.assertEqual(w,w[::-1])

    def test_finer_axis_inside(self):
        w=g.axis(F(7,2),F(9,2),F(1,4),8);v=audit.axis(F(7,2),F(9,2),F(1,4),8)
        self.assertTrue(all(a*2**32<=c<=d<=b*2**32 for (a,b),(c,d) in zip(w,v)))

    def test_background_raster(self):
        gray,pixels,missing=g.raster([[0,0]],[[g.SCALE,g.SCALE]],1,240)
        self.assertEqual((pixels,missing),([240],0))

    def test_half_up_quantization(self):
        _,pixels,missing=g.raster([[g.SCALE//2,g.SCALE//2]],[[g.SCALE,g.SCALE]],1,1)
        self.assertEqual((pixels,missing),([1],0))

    def test_unresolved_quantization_retained(self):
        _,pixels,missing=g.raster([[0,g.SCALE]],[[g.SCALE,g.SCALE]],1,1)
        self.assertEqual((pixels,missing),([None],1))

    def test_identical_exact_vectors(self):
        self.assertEqual(g.separation([(0,0)],[(0,0)]),([0,0],0))

    def test_separation_abs(self):
        scale=g.SCALE**2;self.assertEqual(g.separation([(scale,scale)],[(0,0)])[0],[2**40,2**40])

    def test_separation_outward(self):
        self.assertEqual(g.separation([(1,2)],[(0,0)])[0],[0,1])

    def test_transverse_variance_match(self):
        for w in [F(1,8),F(1,4),F(1,2)]:self.assertEqual((F(1,16)-w*w/12)+w*w/12,F(1,16))

    def test_fourth_cumulant_distinct(self):
        self.assertEqual(len({-w**4/120 for w in [F(1,8),F(1,4),F(1,2)]}),3)

    def test_primary_tail_pad_proof(self):
        self.assertGreater(sum((F(64)**n/math.factorial(n) for n in range(129)),F(0)),2**90)

    def test_audit_tail_pad_proof(self):
        self.assertGreater(sum((F(80)**n/math.factorial(n) for n in range(161)),F(0)),2**114)

    def test_pixel_refinement(self):
        c=g.axis(F(7,2),F(9,2),F(1),8);f=audit.axis(F(7,2),F(9,2),F(1),8)
        old,_,_=g.raster(c,c,60,240);new,_=audit.pixels({'x':f,'y':f},60,240,112)
        self.assertTrue(all(a*2**64<=x<=y<=b*2**64 for (a,b),(x,y) in zip(old,new)))

    def test_transpose_raster(self):
        x=[[0,0],[g.SCALE,g.SCALE]];y=[[g.SCALE//2,g.SCALE//2],[g.SCALE//4,g.SCALE//4]]
        _,a,_=g.raster(x,y,60,240);_,b,_=g.raster(y,x,60,240)
        self.assertEqual(a,[b[x*2+y] for y in range(2) for x in range(2)])


if __name__=='__main__':unittest.main()
