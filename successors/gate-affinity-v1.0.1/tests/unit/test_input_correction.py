"""T2 original24controls plus exact-integer serialization regressions."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import record
kernel = record.original('kernel')
audit = record.original('audit')
sys.modules['kernel'] = kernel
sys.modules['audit'] = audit
original = record.module('_gate_original_controls', record.ORIGINAL/'tests/unit/test_gate_affinity.py')
GateAffinityControls = original.GateAffinityControls

class InputCorrectionControls(unittest.TestCase):
    def test_all_gate_literals_have_exact_integer_type(self):
        p = record.load(record.HERE/'protocol.json')
        self.assertTrue(all(type(n) is int for n in p['gate_counts']))
        self.assertEqual(p['gate_counts'], [1, 100, 10**6, 10**12, 10**18, 10**24])

    def test_exponent_notation_is_not_silently_accepted(self):
        with self.assertRaises(AssertionError):
            kernel.risk(1, record.common.F(1), record.common.F(1), float(10**24))

if __name__ == '__main__':
    unittest.main()
