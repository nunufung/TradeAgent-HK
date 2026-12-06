import unittest
import numpy as np
import pandas as pd
from rl_policy_challenger import panel, observations, outcome, choose, test

class ChallengerTest(unittest.TestCase):
    def setUp(self):
        self.days=pd.bdate_range('2025-01-01',periods=108)
        self.raw=pd.DataFrame([(day.strftime('%Y-%m-%d'), t, 100+i*.1+j, 100+i*.14+j)
                       for i,day in enumerate(self.days) for j,t in enumerate(('A','B'))],
                       columns=['date','tic','open','close'])

    def test_lagged_features(self):
        ws=panel(self.raw)
        row=observations(ws)[0]
        after=ws.copy()
        after.loc[row[0]:, 'close'] *= 9
        after.loc[self.days[22], 'open'] *= 2
        changed=observations(after)[0]
        self.assertEqual(row[1],changed[1])
        np.testing.assert_array_equal(row[2],changed[2])
        self.assertFalse(np.array_equal(row[3],changed[3]))

    def test_switch_charges_both_sides(self):
        row=observations(panel(self.raw))[0]
        factor,sides=outcome(row,1,2,.002)
        self.assertEqual(sides,2)
        self.assertAlmostEqual(factor,(1+row[3][1])*.998**2)
        self.assertEqual(outcome(row,0,0,.002),(1,0))
        self.assertEqual(choose({},row,1),0)

    def test_alignment_fail_closed(self):
        with self.assertRaisesRegex(ValueError,'aligned'):
            panel(self.raw.iloc[1:])

    def test_disjoint_rolling_coverage_and_cash(self):
        w=panel(self.raw); result=test(w,train=32,fold=12)
        fs=result['folds']
        for a,b in zip(fs,fs[1:]):
            self.assertLess(a['last'],b['first'])
        self.assertEqual(fs[0]['first'],self.days[54].date().isoformat())
        self.assertEqual(result['metrics']['cash']['net_return'],0)
        self.assertEqual(result['metrics']['cash']['sessions'],len(fs)*12)

if __name__=='__main__':
    unittest.main()
