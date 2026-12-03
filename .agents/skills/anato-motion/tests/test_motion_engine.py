import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
from motion_engine import ACTIONS, sample, knee

class MotionTests(unittest.TestCase):
    def test_fixed_leg_lengths_and_ground(self):
        for action in ACTIONS:
            for f in range(97):
                p=sample(action,4,f/24)
                for hip,k,ankle in p['legs'].values():
                    self.assertAlmostEqual(math.dist(hip,k),.69,places=6)
                    self.assertAlmostEqual(math.dist(k,ankle),.69,places=6)
                    self.assertGreaterEqual(ankle[2],.02-1e-9)
    def test_stance_anchor_and_asymmetry(self):
        for action in ('walk','limp'):
            previous=None; counts={-1:0,1:0}
            for f in range(240):
                p=sample(action,10,f/24)
                for side,v in p['phase'].items():
                    counts[side]+=v['stance']
                    if previous and v['stance'] and previous[side]['stance'] and v['phase']>=previous[side]['phase']:
                        self.assertAlmostEqual(v['world_y'],previous[side]['world_y'],places=8)
                previous=p['phase']
            if action=='limp':self.assertGreater(counts[-1]-counts[1],20)
    def test_determinism_and_gesture(self):
        for action in ACTIONS:
            self.assertEqual(sample(action,4,1.5),sample(action,4,1.5))
        p=sample('point',4,2);self.assertEqual(p['pointing'],1)
        self.assertGreater(p['arms'][1][2][0],p['arms'][1][1][0])
        self.assertGreater(sample('knee_discomfort',4,2)['lean'],30)
        self.assertEqual(sample('knee_discomfort',4,4)['discomfort'],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):sample('unknown',4,0)
        with self.assertRaises(ValueError):sample('walk',4,5)
        with self.assertRaises(ValueError):knee((0,0,2),(0,0,0))

if __name__=='__main__':unittest.main()
