import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_aggregate import adaptive, delays_for, least_wait, profiles


class AggregateDelayTests(unittest.TestCase):
    def test_integer_threshold_and_equality_at_deadline(self):
        good = [False,False,False,True]
        lines = profiles(((10,15),),good,0,None)[3]
        self.assertEqual(lines,[(1,1,0,0,2)])
        self.assertEqual(least_wait(lines,4),4)
        self.assertEqual(least_wait(lines,0),0)

    def test_loss_spends_on_largest_miss_cost(self):
        good = [False]*7+[True]
        lines = profiles(((0,3,7),),good,1,1)[7]
        self.assertEqual(lines,[(0,0,0,1,0)])
        self.assertIsNone(least_wait(lines,999))
        any_one = [False]+[True]*7
        lines = profiles(((0,3,7),),any_one,1,2)[7]
        self.assertEqual(lines,[(2,6,0,1,6)])

    def test_discrete_worlds_preserve_only_observable_cutoffs(self):
        self.assertEqual(list(delays_for((0,4),0,4,1)),[(0,0),(0,1)])
        self.assertEqual(list(delays_for((0,4),0,5,1)),[(0,0),(0,1),(5,0)])
        good = [False,True,True,True]
        self.assertEqual(adaptive(((0,4),),good,0,1,4,0,1,1,True)["attempts"],1)


if __name__=="__main__":
    unittest.main()
