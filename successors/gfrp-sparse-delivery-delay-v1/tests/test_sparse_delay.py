from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_sparse_delay import Observation, Planner, WorldSet, latency
from audit_sparse_delay import Feasibility


class SparseTests(unittest.TestCase):
    def test_one_slow_success_can_require_an_extra_attempt(self):
        calendars = [(0,5,10)]
        worlds = WorldSet(1,3,0,1)
        obs = Observation(worlds,latency.availability(calendars,20))
        good = tuple(i.bit_count()>=2 for i in range(8))
        eventual,_ = worlds.terminal([7],good)
        deadline,_ = worlds.terminal([0],good)
        self.assertEqual(Planner(obs,eventual).minimum(),2)
        model = Planner(obs,deadline)
        self.assertEqual(model.minimum(),3)
        Feasibility(calendars,worlds.worlds,20,good).inspect_policy(model.policy([0]),20,3)

    def test_return_at_the_decision_is_observable(self):
        calendars = [(0,5,10)]
        worlds = WorldSet(1,3,1,1)
        exactly = Observation(worlds,latency.availability(calendars,5))
        late = Observation(worlds,latency.availability(calendars,6))
        self.assertEqual(len(exactly.split(1,1)),2)
        self.assertEqual(len(late.split(1,1)),3)
