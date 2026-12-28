"""T2 authored Bernoulli channels and scalar proof boundaries;no source cohort."""
from decimal import Decimal, localcontext
from fractions import Fraction as F
from math import comb
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import record
import kernel
import audit

def Dlo(a, b):
    total = F(0)
    root = record.arithmetic().root
    for x, y in zip(a, b):
        ar, br = root(x), root(y)
        gap = max(F(0), ar[0]-br[1], br[0]-ar[1])
        total += gap*gap
    return total

def binary_risk(a, b, E, N):
    with localcontext() as ctx:
        ctx.prec = 90
        def law(u):
            q = (-Decimal(E)*Decimal(u.numerator)/Decimal(u.denominator)/N).exp()
            return [Decimal(comb(N, k))*(1-q)**k*q**(N-k) for k in range(N+1)]
        first, second = [law(x) for x in a], [law(x) for x in b]
        import itertools
        value = Decimal(0)
        for indices in itertools.product(range(N+1), repeat=len(a)):
            p, q = Decimal(1), Decimal(1)
            for i, k in enumerate(indices):
                p *= first[i][k]
                q *= second[i][k]
            value += min(p, q)/2
        return F(value)

class GateAffinityControls(unittest.TestCase):
    def fixture(self):
        p = Path(__file__).resolve().parents[2]/'protocol.json'
        return record.load(p)

    def test_target_logboxes_verified_without_logseries(self):
        for a in [F(1, 100), F(1, 20), F(1, 10)]:
            audit.log_interval(a, kernel.target_constant(a))

    def test_logboxes_contain_decimal(self):
        with localcontext() as ctx:
            ctx.prec = 90
            for a in [F(1, 100), F(1, 20), F(1, 10)]:
                actual = F(2*(Decimal(a.denominator)/Decimal(2*a.numerator)).ln())
                lo, hi = kernel.target_constant(a)
                self.assertLessEqual(lo, actual)
                self.assertGreaterEqual(hi, actual)

    def test_zero_contraction_limit(self):
        self.assertEqual(kernel.contraction(F(0)), [F(1), F(1)])

    def test_contraction_encloses_decimal(self):
        with localcontext() as ctx:
            ctx.prec = 100
            for z in [F(1, 10**20), F(1, 100), F(1), F(2), F(10), F(200)]:
                x = Decimal(z.numerator)/Decimal(z.denominator)
                value = F(x/(x.exp()-1))
                lo, hi = kernel.contraction(z)
                self.assertLessEqual(lo, value)
                self.assertGreaterEqual(hi, value)

    def test_independent_h_interval_contained(self):
        for z in [F(1, 10**20), F(1, 2), F(2), F(1000)]:
            audit.check_h(z, kernel.contraction(z))

    def test_exact_linear_lower_preserves_tiny_z(self):
        z = F(1, 10**100)
        lo, hi = kernel.contraction(z)
        self.assertGreaterEqual(lo, 1-z/2)
        self.assertLessEqual(lo, hi)

    def test_one_pixel_binomial_bayes_below_bound(self):
        a, b = [F(1, 2)], [F(1)]
        for n in [1, 2, 5, 10]:
            bound = kernel.risk(2, Dlo(a, b), F(1), n)['affinity_risk_upper']
            self.assertLessEqual(binary_risk(a, b, 2, n), bound)

    def test_two_pixel_tensor_product_bayes_below_bound(self):
        a, b = [F(1, 5), F(4, 5)], [F(2, 5), F(3, 5)]
        for n in [1, 2, 4]:
            bound = kernel.risk(5, Dlo(a, b), F(4, 5), n)['affinity_risk_upper']
            self.assertLessEqual(binary_risk(a, b, 5, n), bound)

    def test_zero_distance_has_half_risk_upper(self):
        self.assertEqual(kernel.risk(100, F(0), F(1), 100)['affinity_risk_upper'], F(1, 2))

    def test_zero_exposure_has_half_risk_upper(self):
        self.assertEqual(kernel.risk(0, F(1), F(1), 10)['affinity_risk_upper'], F(1, 2))

    def test_identical_background_pixels_do_not_change_bound(self):
        a, b = [F(1, 5)], [F(4, 5)]
        before = kernel.risk(100, Dlo(a, b), F(4, 5), 100)
        a += [F(4, 5)]*100
        b += [F(4, 5)]*100
        self.assertEqual(kernel.risk(100, Dlo(a, b), F(4, 5), 100), before)

    def test_theorem_resource_endpoints_checked(self):
        c = kernel.threshold(100, F(1, 10), F(4, 5), F(1, 10))
        audit.threshold(record.pack(c), F(10), F(80), F(1, 10), kernel.target_constant(F(1, 10)))
        self.assertGreater(c['upper_gate'], c['lower_gate'])

    def test_tiny_positive_margin_terminates_with_finite_seed(self):
        a = F(1, 10)
        q = kernel.target_constant(a)[1]+F(1, 10**100)
        c = kernel.threshold(1, q, F(1), a)
        self.assertIsNotNone(c['upper_gate'])
        audit.threshold(record.pack(c), q, F(1), a, kernel.target_constant(a))

    def test_no_raw_margin_is_typed(self):
        self.assertEqual(kernel.threshold(1, F(1), F(1), F(1, 10))['status'], 'NO_CERTIFIED_STRICT_RAW_AFFINITY_MARGIN')

    def test_sufficient_count_decreases_with_stronger_distance(self):
        a = kernel.threshold(100, F(1, 10), F(1), F(1, 10))
        b = kernel.threshold(100, F(1, 5), F(1), F(1, 10))
        self.assertLessEqual(b['upper_gate'], a['upper_gate'])

    def test_forged_log_constant_refused(self):
        with self.assertRaises(AssertionError):
            audit.log_interval(F(1, 10), [F(1), F(1)])

    def test_overstated_contraction_refused(self):
        with self.assertRaises(AssertionError):
            audit.check_h(F(2), [F(1), F(1)])

    def test_forged_resource_upper_refused(self):
        a = F(1, 10)
        c = record.pack(kernel.threshold(100, F(1, 10), F(1), a))
        c['upper_gate'] = 1
        with self.assertRaises(AssertionError):
            audit.threshold(c, F(10), F(100), a, kernel.target_constant(a))

    def test_invalid_gate_refused(self):
        with self.assertRaises(AssertionError):
            kernel.risk(1, F(1), F(1), 0)

    def test_negative_distance_refused(self):
        with self.assertRaises(AssertionError):
            kernel.risk(1, F(-1), F(1), 1)

    def test_intensity_cap_above_one_refused(self):
        with self.assertRaises(AssertionError):
            kernel.risk(1, F(1), F(2), 1)

    def test_separated_maximum_equals_integer_pixel_scan(self):
        A = 1 << 80
        row = {'axis_bits': 80, 'definition': {'contrast': '64'},
               'axes': {'x': [[j*A//32, j*A//32+A//64] for j in range(32)], 'y': [[A//4, A//2]]*32}}
        self.assertEqual(kernel.maximum(row), audit.maximum(row))

    def test_matched_old_exclusion_preserved(self):
        old = {'alpha': '1/10', 'upper_risk_bound': '1/2', 'exclusion_reasons': ['RAW_INFORMATION_AT_FIXED_EXPOSURE']}
        status, bound = kernel.decision(old, F(1, 2))
        self.assertEqual(status, 'TARGET_IMPOSSIBLE')

    def test_contradictory_parent_certificate_refused(self):
        old = {'alpha': '1/10', 'upper_risk_bound': '1/2', 'exclusion_reasons': ['RAW_INFORMATION_AT_FIXED_EXPOSURE']}
        with self.assertRaises(AssertionError):
            kernel.decision(old, F(1, 100))

if __name__ == '__main__':
    unittest.main()
