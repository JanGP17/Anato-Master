import sys,unittest,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import secondary_rig as sr
import asset_engine as ae
class SecondaryTests(unittest.TestCase):
    def test_controls(self):
        self.assertTrue(all(v==0 for v in sr.controls(0).values()));self.assertTrue(all(v==0 for v in sr.controls(8).values()))
        with self.assertRaises(ValueError):sr.controls(float('nan'))
    def test_rotation(self):
        for a in range(3):
            r=sr.rot(a,.4);np.testing.assert_allclose(r@r.T,np.eye(3),atol=1e-12);self.assertAlmostEqual(np.linalg.det(r),1.)
    @unittest.skipUnless(os.getenv('ANATO_HUMAN_ASSET'),'real asset required')
    def test_real_mesh(self):
        p=Path(os.environ['ANATO_HUMAN_ASSET']);a=ae.load(p/'mesh.npz',p/'asset.json');original=a['vertices'].copy()
        for t in (0,8):np.testing.assert_allclose(sr.deform(a,t),sr.deform(a,t,False),atol=1e-12)
        prev=None;peak=0.
        for t in np.linspace(0,8,193):
            x=sr.deform(a,float(t));self.assertTrue(np.isfinite(x).all());peak=max(peak,np.linalg.norm(x-sr.deform(a,float(t),False),axis=1).max())
            if prev is not None:self.assertLess(np.linalg.norm(x-prev,axis=1).max(),.05)
            prev=x
        self.assertGreater(peak,.02);np.testing.assert_array_equal(original,a['vertices'])
