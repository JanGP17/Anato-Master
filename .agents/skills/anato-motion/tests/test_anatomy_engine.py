import importlib.util,os,sys,unittest
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'))
import anatomy
import anatomy_engine as ae

class AnatomyTest(unittest.TestCase):
    def test_timeline(self):
        states=[ae.sample(t,5) for t in np.linspace(0,5,121)]
        self.assertEqual(states[0]['angle'],0);self.assertEqual(states[-1]['angle'],0)
        self.assertAlmostEqual(max(s['angle'] for s in states),45)
        self.assertTrue(all(0<=s['reveal']<=1 for s in states))
        for t in [-.1,5.1,float('nan')]:
            with self.assertRaises(ValueError):ae.sample(t,5)
    def test_rigid_and_anchored(self):
        p=np.array([[-.4,-.3,-.2],[.4,.3,-1.8]])
        for a in range(46):
            q=ae.tibial_transform(p,a)
            self.assertAlmostEqual(np.linalg.norm(q[0]-q[1]),np.linalg.norm(p[0]-p[1]),places=9)
            self.assertTrue(np.allclose(ae.tibial_transform(ae.PIVOT,a),ae.PIVOT))
            for k in ae.ATTACHMENTS:
                x,y=ae.endpoints(k,a)
                self.assertTrue(np.allclose(y,ae.tibial_transform(ae.ATTACHMENTS[k][1],a)))
                expected=np.asarray(ae.ATTACHMENTS[k][0])+ (ae.patellar_shift(a) if k=='patellar_ligament' else 0)
                self.assertTrue(np.allclose(x,expected))
    def test_profile(self):
        self.assertEqual(anatomy.validate({'model':'knee','seconds':5})['seconds'],5)
        for raw in ({'model':'ankle','seconds':5},{'model':'knee','seconds':0},{'model':'knee','seconds':4.5},{'model':'knee','seconds':5,'clinical_validated':True}):
            with self.assertRaises(ValueError):anatomy.validate(raw)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class AnatomyRenderTest(unittest.TestCase):
    def test_independent_geometry_and_motion(self):
        win,actors,bundles,frame=anatomy.create({'model':'knee','seconds':5},640,360)
        try:
            self.assertEqual(set(actors)|set(bundles),set(ae.STRUCTURES))
            self.assertIsNot(actors['femur'],actors['tibia'])
            a=frame(0,False);b=frame(2.9,False)
            self.assertEqual(a.shape,(360,640,3));self.assertGreater(np.mean(np.abs(a.astype(float)-b.astype(float))),1)
            self.assertLess(actors['femur'].GetProperty().GetOpacity(),1)
            self.assertEqual(actors['tibia'].GetProperty().GetOpacity(),1)
        finally:win.Finalize()
