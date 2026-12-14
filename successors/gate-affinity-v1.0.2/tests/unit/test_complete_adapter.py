"""T2 inherited26controls and full frozen record-API admission."""
import ast
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import record
earlier = record.module('_gate_integer_controls', record.ADAPTER/'tests/unit/test_input_correction.py')
GateAffinityControls = earlier.GateAffinityControls
InputCorrectionControls = earlier.InputCorrectionControls

class CompleteAdapterControl(unittest.TestCase):
    def test_every_frozen_record_attribute_is_supplied(self):
        needed = {n.attr for name in ['kernel.py', 'study.py', 'audit.py']
                  for n in ast.walk(ast.parse((record.ORIGINAL/name).read_text()))
                  if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'record'}
        self.assertTrue(needed)
        self.assertEqual([n for n in sorted(needed) if not hasattr(record, n)], [])

if __name__ == '__main__':
    unittest.main()
