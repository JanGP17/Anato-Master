import math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
from expression_engine import sample_expression,EXPRESSIONS
from motion_engine import sample
class ExpressionMotionTest(unittest.TestCase):
    def test_sit_and_rise(self):
        self.assertEqual(sample('sit',4,4)['seated'],1)
        self.assertEqual(sample('stand',4,0)['seated'],1)
        self.assertEqual(sample('stand',4,4)['seated'],0)
        self.assertEqual(sample('sit_stand',4,2)['seated'],1)
        self.assertEqual(sample('sit_stand',4,4)['seated'],0)
        for f in range(97):
            p=sample('sit_stand',4,f/24)
            for hip,k,ank in p['legs'].values():
                self.assertAlmostEqual(p['root_y']+ank[1],-.04)
                self.assertAlmostEqual(math.dist(hip,k),.69)
    def test_balance_step(self):
        p=sample('balance_recovery',4,4)
        self.assertAlmostEqual(p['legs'][1][2][1]+p['root_y'],.38)
        self.assertAlmostEqual(p['legs'][-1][2][1]+p['root_y'],0)
        self.assertEqual(p['surprise'],0)
    def test_expressions(self):
        for exp in EXPRESSIONS:
            for i in range(97):
                p=sample_expression(exp,4,i/24)
                self.assertTrue(.035<=p['aperture']<=1.23)
                self.assertTrue(all(math.isfinite(v) for v in p.values()))
        pain=sample_expression('pain',4,2); surprise=sample_expression('surprise',4,2)
        self.assertLess(pain['mouth_corner'],0)
        self.assertGreater(surprise['mouth_open'],pain['mouth_open'])
        self.assertGreater(surprise['aperture'],pain['aperture'])
        self.assertEqual(sample_expression('neutral',4,2,{'effort':1})['effort'],1)
        with self.assertRaises(ValueError):sample_expression('unknown',4,2)
