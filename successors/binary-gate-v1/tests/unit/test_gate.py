"""Small analytic counterexamples and exact arithmetic controls,not full cohort."""
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import kernel
import audit


class GateTests(unittest.TestCase):
    def test_constant_root_signs(self):
        c=kernel.constant();audit.check_constant(c)
        a,b=map(F,c['root_bounds'])
        self.assertTrue(F(159,100)<a<b<F(160,100))

    def test_constant_value(self):
        lo,hi=map(F,kernel.constant()['sharp_scalar_constant_bounds'])
        self.assertTrue(F(6476,10000)<lo<hi<F(6477,10000))

    def test_exp_zero(self):
        self.assertEqual(kernel.expplus(0),(F(1),F(1)))

    def test_exp_two_enclosed(self):
        a,b=kernel.expplus(2)
        c,d=audit.exponential(2)
        self.assertTrue(a<=c<d<=b)

    def test_exp_refusal(self):
        for x in [-1,3]:
            with self.assertRaises(ValueError):kernel.expplus(x)

    def test_power_exact(self):
        self.assertEqual(kernel.power(F(1,2),20,128),(F(1,1<<20),)*2)

    def test_power_zero_exponent(self):
        self.assertEqual(kernel.power(F(1,3),0,128),(F(1),F(1)))

    def test_power_saturation_edges(self):
        self.assertEqual(kernel.power(0,100,128),(F(0),F(0)))
        self.assertEqual(kernel.power(1,100,128),(F(1),F(1)))

    def test_power_non_dyadic(self):
        lo,hi=kernel.power(F(2,3),23,128)
        self.assertTrue(lo<=F(2,3)**23<=hi)
        a,b=audit.powered(F(2,3),23)
        self.assertTrue(lo<=a<=b<=hi)

    def test_power_refusal(self):
        for base,k in [(-1,2),(2,2),(F(1,2),-1),(F(1,2),1.5)]:
            with self.assertRaises(ValueError):kernel.power(base,k,128)

    def test_identical_exact_pixels(self):
        self.assertEqual(kernel.theta([(F(1,2),F(1,2))],[(F(1,2),F(1,2))],F(2,3)),0)

    def test_interval_width_retained(self):
        self.assertGreater(kernel.theta([(F(1,2),F(3,4))],[(F(1,2),F(3,4))],F(2,3)),0)

    def test_positive_rate_requirement(self):
        self.assertIsNone(kernel.theta([(F(0),F(1))],[(F(1),F(1))],F(2,3)))

    def test_exact_contribution(self):
        v=kernel.theta([(F(1),F(1))],[(F(2),F(2))],F(1,2))
        self.assertEqual(v,F(1,16))

    def test_separate_ceiling(self):
        c=F(6477,10000)
        a=[(F(1,3),F(2,5))];b=[(F(3,7),F(1,2))]
        self.assertEqual(kernel.theta(a,b,c),audit.contribution_sum([(10,12,30)],[(6,7,14)],c))

    def test_infinite_budget(self):
        self.assertEqual(kernel.threshold(F(1),'1/10')['status'],'INFINITE_NECESSARY_GATES')

    def test_threshold_known(self):
        self.assertEqual(kernel.threshold(F(1,2),'1/10'),{'status':'CERTIFICATE_THRESHOLD','last_excluded':0,'first_not_excluded':1})
        self.assertEqual(kernel.threshold(F(1,2),'1/100')['first_not_excluded'],3)

    def test_search_cap(self):
        self.assertEqual(kernel.threshold(F(999,1000),'1/100',4)['status'],'SEARCH_CAP')

    def test_target_domains(self):
        for k,t in [(0,'1/10'),(1,'0'),(1,'1/2')]:
            with self.assertRaises(ValueError):kernel.compare(F(1,2),k,t)

    def test_risk_endpoints(self):
        self.assertEqual(F(kernel.risk_lower(1)),F(1,2))
        self.assertEqual(F(kernel.risk_lower(0)),0)

    def test_risk_nontrivial(self):
        r=F(kernel.risk_lower(F(3,4)))
        self.assertTrue(F(1,4)-F(1,1<<78)<=r<=F(1,4))

    def test_constant_tamper(self):
        c=kernel.constant().copy();c['sharp_scalar_constant_bounds']=['0','1']
        with self.assertRaises(ValueError):audit.check_constant(c)


if __name__=='__main__':
    unittest.main()
