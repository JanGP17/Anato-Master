import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import rig_engine as rig

class RigTests(unittest.TestCase):
    def test_reachable_and_unreachable(self):
        for target in ((.4,-.4,-.3),(3,0,0),(0,0,0),(0,-1,0)):
            s=rig.solve_chain((0,0,0),target,(0,-1,0),.56,.5);a,b,c=s['points']
            self.assertAlmostEqual(np.linalg.norm(b-a),.56);self.assertAlmostEqual(np.linalg.norm(c-b),.5)
            self.assertAlmostEqual(s['residual'],np.linalg.norm(c-target))
        self.assertLess(rig.solve_chain((0,0,0),(.4,-.4,-.3),(0,-1,0),.56,.5)['residual'],1e-8)
    def test_motion_lengths_and_foot_anchors(self):
        for t in np.linspace(0,6,145):
            s=rig.sample(float(t))
            for side in rig.SIDES:
                a,b,c=s['arms'][side];self.assertAlmostEqual(np.linalg.norm(b-a),rig.UPPER_ARM);self.assertAlmostEqual(np.linalg.norm(c-b),rig.FOREARM)
                a,b,c=s['legs'][side];self.assertAlmostEqual(np.linalg.norm(b-a),rig.THIGH);self.assertAlmostEqual(np.linalg.norm(c-b),rig.SHIN)
                np.testing.assert_allclose(c+[0,s['root_y'],0],[side*.32,0,.02],atol=1e-9)
                self.assertLess(max(s['residual'][side]),1e-8)
    def test_transition_and_validation(self):
        for keys in (rig.LEFT,rig.RIGHT):
            for t,v in keys[1:-1]:
                np.testing.assert_allclose(rig.track(keys,t),v)
                self.assertLess(np.linalg.norm(rig.track(keys,t+1e-3)-rig.track(keys,t-1e-3)),1e-6)
        for t in (-1,7,float('nan')):
            with self.assertRaises(ValueError):rig.sample(t)
        with self.assertRaises(ValueError):rig.solve_chain((0,0,0),(0,0,1),(0,1,0),0,.5)
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_renderer(self):
        sys.path.insert(0,str(ROOT/'scripts'));import production_rig as prod
        person,frame=prod.create(480)
        try:
            for t in (0,1.4,2.4,3.5,6):
                im=frame(t);self.assertEqual(im.shape,(480,480,4));self.assertLess(im[:,:,3].min(),5);self.assertGreater(im[:,:,3].max(),250)
        finally:person.close()
