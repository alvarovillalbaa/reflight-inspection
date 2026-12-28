"""Small analytic controls before complete photon outcomes."""
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import kernel
import audit


class PhotonControls(unittest.TestCase):
    def test_square_roots(self):
        for x in [0,F(1,4),1,2,F(240,255)]:
            for fn in [kernel.root,audit.sqrt_bounds]:
                lo,hi=fn(x);self.assertLessEqual(lo*lo,x);self.assertGreaterEqual(hi*hi,x)

    def test_negative_root(self):
        for fn in [kernel.root,audit.sqrt_bounds]:
            with self.assertRaises(ValueError):fn(-1)

    def test_exact_root(self):
        self.assertEqual(kernel.root(F(1,4)),(F(1,2),F(1,2)))

    def test_equal_exact_pixel(self):
        self.assertEqual(kernel.distance([(F(1),F(1))],[(F(1),F(1))]),(0,0))

    def test_single_pixel_distance(self):
        for fn in [kernel.distance,audit.distance]:
            lo,hi=fn([(F(1),F(1))],[(F(1,4),F(1,4))]);self.assertLessEqual(lo,F(1,4));self.assertGreaterEqual(hi,F(1,4))

    def test_interval_overlap(self):
        self.assertEqual(kernel.distance([(F(1,4),F(1))],[(F(1,2),F(3,4))])[0],0)

    def test_order_symmetry(self):
        a=[(F(1,4),F(1,3))];b=[(F(3,4),F(1))]
        for fn in [kernel.distance,audit.distance]:self.assertEqual(fn(a,b),fn(b,a))

    def test_independent_distance_refines(self):
        a=[(F(1,4),F(1,3))];b=[(F(3,4),F(1))]
        self.assertTrue(audit.contained(audit.distance(a,b),kernel.distance(a,b)))

    def test_exp_zero(self):
        for fn in [kernel.expminus,audit.exp_bound]:self.assertEqual(fn(0),(1,1))

    def test_exp_control(self):
        # e lies strictly between 2 and 3.
        for fn in [kernel.expminus,audit.exp_bound]:
            lo,hi=fn(1);self.assertGreater(lo,F(1,3));self.assertLess(hi,F(1,2))

    def test_exp_refinement(self):
        for x in [F(1,100),F(1,8),1,10,127,128,159,160,10000]:self.assertTrue(audit.contained(audit.exp_bound(x),kernel.expminus(x)))

    def test_exp_negative(self):
        for fn in [kernel.expminus,audit.exp_bound]:
            with self.assertRaises(ValueError):fn(-1)

    def test_exp_product(self):
        lo,hi=kernel.expminus(2);a,b=kernel.expminus(1)
        self.assertLessEqual(lo,b*b);self.assertGreaterEqual(hi,a*a)

    def test_identical_channel_risk(self):
        self.assertEqual(kernel.bounds((F(0),F(0)),100)[1],['1/2','1/2'])

    def test_zero_exposure(self):
        self.assertEqual(kernel.bounds((F(1),F(1)),0)[1],['1/2','1/2'])

    def test_risk_domain(self):
        for d in [F(0),F(1,100),F(1),F(100)]:
            _,r=kernel.bounds((d,d),100);self.assertTrue(0<=F(r[0])<=F(r[1])<=F(1,2))

    def test_lower_risk_refinement(self):
        d=(F(1,100),F(1,99));self.assertTrue(audit.contained(audit.risk(d,100)[1],kernel.bounds(d,100)[1]))

    def test_impossible_strict(self):self.assertEqual(kernel.decision(['1/10','1/5'],'1/10'),'UNRESOLVED')
    def test_impossible(self):self.assertEqual(kernel.decision(['1/5','1/4'],'1/10'),'TARGET_IMPOSSIBLE')
    def test_existence_closed(self):self.assertEqual(kernel.decision(['0','1/10'],'1/10'),'IDEAL_COUNT_CLASSIFIER_EXISTS')
    def test_unresolved(self):self.assertEqual(kernel.decision(['0','1/5'],'1/10'),'UNRESOLVED')
    def test_invalid_risk(self):
        with self.assertRaises(ValueError):kernel.decision(['0','1'],'1/10')

    def test_full_background(self):
        row={'axis_bits':80,'axes':{'x':[[0,0]],'y':[[0,0]]},'definition':{'contrast':'240'}}
        self.assertEqual(kernel.gray(row),[(F(240,255),F(240,255))])

    def test_dark_deficit_is_not_photons(self):
        row={'axis_bits':80,'axes':{'x':[[1<<79,1<<79]],'y':[[1<<79,1<<79]]},'definition':{'contrast':'240'}}
        self.assertEqual(kernel.gray(row),[(F(180,255),F(180,255))])


if __name__=='__main__':unittest.main()
