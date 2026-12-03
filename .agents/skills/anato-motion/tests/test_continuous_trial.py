import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import continuous_trial as c
from anatomy_engine import PIVOT
class ContinuousTrialTest(unittest.TestCase):
    def test_registered_pose_and_range(self):
        for t in np.linspace(0,14,337):
            s=c.state(t,14,5.5)
            self.assertTrue(0<=s['angle']<=45)
            self.assertTrue(np.allclose((s['matrix']@np.r_[PIVOT,1])[:3],s['knee']))
            self.assertTrue(0<=s['reveal']<=1)
    def test_reveal_and_continuity(self):
        seq=[c.state(t,14,5.5) for t in np.linspace(0,14,337)]
        self.assertEqual(seq[0]['reveal'],0);self.assertEqual(seq[-1]['reveal'],1)
        self.assertTrue(all(b['reveal']>=a['reveal'] for a,b in zip(seq,seq[1:])))
        self.assertLess(max(np.linalg.norm(a['position']-b['position']) for a,b in zip(seq,seq[1:])),.2)
    def test_anchor_follows_transform(self):
        for t in (0,5.5,8,14):
            s=c.state(t,14,5.5)
            for name in c.TERMS.values():
                p=c.world_anchor(name,s)
                self.assertTrue(np.isfinite(p).all());self.assertTrue(np.allclose(np.linalg.inv(s['matrix'])@np.r_[p,1],np.r_[c.anchor(name,s['angle']),1]))
if __name__=='__main__':unittest.main()
