"""T2 authored exact probability,moment and certificate controls;no source matrix."""
from fractions import Fraction as Q
from math import comb
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import kernel
import audit

def row(x=None,y=None,c='120'):
    return {'axis_bits':3,'definition':{'contrast':c},'axes':{'x':x or [[1,2],[3,4]],'y':y or [[0,1],[2,3],[4,5]]}}
def need(n=3):return {'status':'CERTIFICATE_THRESHOLD','first_not_excluded':n,'last_excluded':n-1}

class Controls(unittest.TestCase):
    def test_factorial_indicator(self):
        for n in range(40):self.assertLessEqual(int(n>=2),Q(n*(n-1),2))
    def test_quarter_factor(self):self.assertEqual(kernel.collision(2,5,3),Q(3,5))
    def test_exposure_square(self):self.assertEqual(kernel.collision(6,7,2),9*kernel.collision(2,7,2))
    def test_inverse_gates(self):self.assertEqual(kernel.collision(3,8,2),kernel.collision(3,2,2)/4)
    def test_zero_exposure(self):self.assertEqual(kernel.collision(0,7,2),0)
    def test_negative_exposure(self):
        with self.assertRaises(ValueError):kernel.collision(-1,1,2)
    def test_gate_domain(self):
        for n in [0,-1,Q(1,2),True]:
            with self.assertRaises(ValueError):kernel.collision(1,n,2)
    def test_raw_impossibility(self):self.assertEqual(kernel.decision(['1/5','1/4'],1,'1/10',100,need(1))['exclusion_reasons'],['RAW_INFORMATION_AT_FIXED_EXPOSURE'])
    def test_gate_impossibility(self):self.assertEqual(kernel.decision(['0','1/20'],1,'1/10',2,need())['exclusion_reasons'],['BINARY_GATE_COUNT_AT_ANY_EXPOSURE'])
    def test_both_reasons(self):self.assertEqual(len(kernel.decision(['1/5','1/4'],1,'1/10',1,need())['exclusion_reasons']),2)
    def test_upper_equality(self):self.assertEqual(kernel.decision(['0','1/20'],Q(1,10),'1/10',2,need(1))['status'],'UNIFORM_SPLIT_CLASSIFIER_EXISTS')
    def test_unresolved(self):self.assertEqual(kernel.decision(['0','1/20'],1,'1/10',3,need())['status'],'UNRESOLVED')
    def test_threshold_adjacent(self):
        c=kernel.sufficient(['0','1/20'],Q(21,100),'1/10');self.assertEqual(c['gate_count'],5);self.assertLessEqual(Q(c['bound_at_count']),Q(1,10));self.assertGreater(Q(c['bound_at_previous']),Q(1,10))
    def test_no_margin(self):self.assertEqual(kernel.sufficient(['0','1/10'],1,'1/10')['status'],'NO_STRICT_RAW_MARGIN')
    def test_raw_upper_above(self):self.assertIsNone(kernel.sufficient(['0','1/5'],1,'1/10')['gate_count'])
    def test_risk_domain(self):
        with self.assertRaises(ValueError):kernel.sufficient(['1/4','1/5'],1,'1/10')
    def test_target_domain(self):
        for a in ['0','1/2','1']:
            with self.assertRaises(ValueError):kernel.sufficient(['0','1/4'],1,a)
    def test_constant_background(self):
        m=kernel.moments(row(c='0'));self.assertTrue(Q(m['sum_u'][0])<=6*Q(240,255)<=Q(m['sum_u'][1]));self.assertTrue(Q(m['sum_u_squared'][0])<=6*Q(240,255)**2<=Q(m['sum_u_squared'][1]))
    def test_independent_pixel_moments(self):self.assertEqual(kernel.moments(row()),audit.pixel_moments(row()))
    def test_axis_domain(self):
        with self.assertRaises(ValueError):kernel.moments(row(x=[[2,1]]))
    def test_nonpositive_intensity(self):
        with self.assertRaises(ValueError):kernel.moments(row(x=[[8,8]],y=[[8,8]],c='240'))
    def test_conservation_and_uniform_bound(self):
        E=Q(3,2);N=7;self.assertEqual(sum([E/N]*N),E);schedule=[Q(0),E/3,2*E/3];self.assertGreaterEqual(sum(t*t for t in schedule),E*E/len(schedule))
    def test_OR_refinement(self):
        q=Q(1,2);self.assertEqual(q*q,Q(1,4));self.assertEqual(1-q*q,1-(1-(1-q))**2)
    def test_exact_two_gate_experiment(self):
        def risk(n,z0,z1):return sum(min(Q(comb(n,k))*(1-z0)**k*z0**(n-k),Q(comb(n,k))*(1-z1)**k*z1**(n-k)) for k in range(n+1))/2
        self.assertEqual(risk(1,Q(1,4),Q(1,16)),Q(13,32));self.assertEqual(risk(2,Q(1,2),Q(1,4)),Q(11,32));self.assertLess(Q(11,32),Q(13,32))

if __name__=='__main__':unittest.main()
