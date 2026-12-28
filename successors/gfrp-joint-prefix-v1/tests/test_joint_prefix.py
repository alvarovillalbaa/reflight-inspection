from fractions import Fraction as Q
import unittest

from run_joint_prefix import decode_card, envelope


class JointPrefixTests(unittest.TestCase):
    def test_catalogue_covers_each_compatible_interval(self):
        self.assertEqual(envelope([(Q(2),Q(8)),(Q(1),Q(7)),(Q(4),Q(12))]),(Q(1),Q(12)))
        with self.assertRaisesRegex(ValueError, "remain compatible"):
            envelope([])

    def test_empty_support_requires_explicit_refusal(self):
        self.assertIsNone(decode_card({"status":"empty_shift_domain"},Q(1),Q(2),2,3,{0,2}))

    def test_future_conflict_is_refused(self):
        card={"status":"incompatible_fronts","shift_interval_mm":["-5","5"],
              "conflict":{"earlier":0,"later":3,"lower_probe":0,"upper_probe":0,"excess_mm":"1/2"}}
        with self.assertRaisesRegex(ValueError, "observed frames"):
            decode_card(card,Q(5),Q(0),2,3,{0,1,2})

    def test_witness_uses_single_shift_with_drift(self):
        card={"status":"bounded","shift_interval_mm":["-5","1"],"area_interval_mm2":["1/3","2"],
              "lower_initial_shift_mm":"0","upper_initial_shift_mm":"1"}
        self.assertEqual(decode_card(card,Q(5),Q(2),2,3,{0,1,2}),(Q(1,3),Q(2)))
        card["upper_initial_shift_mm"]="2"
        with self.assertRaisesRegex(ValueError, "shift support"):
            decode_card(card,Q(5),Q(2),2,3,{0,1,2})
