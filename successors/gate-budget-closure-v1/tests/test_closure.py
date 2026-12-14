from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from closure import HERE, EXISTS, IMPOSSIBLE, UNRESOLVED, exposure_keys, inherited_by_budget, intake, record


class BudgetTests(unittest.TestCase):
    def test_nested_certificates_follow_resource_and_target_order(self):
        rows = [(0,0,300,20,Q(1,20),EXISTS),(1,0,600,40,Q(1,10),UNRESOLVED),
                (2,0,500,50,Q(1,100),IMPOSSIBLE),(3,0,200,40,Q(1,100),UNRESOLVED),
                (4,0,299,90,Q(1,20),UNRESOLVED),(5,1,600,40,Q(1,10),UNRESOLVED)]
        self.assertEqual(inherited_by_budget(rows),{1:(EXISTS,0),3:(IMPOSSIBLE,2)})

    def test_probes_use_only_remaining_pairs_and_strict_shorter_spend(self):
        p = {'probe_gate_exposures':['1/2','1','2']}
        cases = [(0,0,8,8,Q(1,20),EXISTS),(1,0,16,8,Q(1,10),UNRESOLVED),
                 (2,1,8,8,Q(1,20),UNRESOLVED)]
        self.assertEqual(exposure_keys(p,cases,inherited_by_budget(cases)),[(1,4,8)])

    def test_complete_source_admission(self):
        _,pairs,_,rows = intake(record.load(HERE/'protocol.json'))
        self.assertEqual(len(pairs),576)
        self.assertEqual(len(rows),41472)
        self.assertEqual(sum(r[-1]==UNRESOLVED for r in rows),280)
