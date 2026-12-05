import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import facial_engine as face
import full_human_rig as rig
import appearance_engine as app
@unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'requires pinned source data')
class FaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=rig.load(os.environ['ANATO_MAKEHUMAN_DATA'])
    def test_tracks(self):
        for t in np.linspace(0,12,1201):
            c=face.controls(float(t));self.assertTrue(all(0<=c[k]<=1 for k in ('smile','concern','surprise','focus','jaw','blink')))
        for p,_,_ in face.BLINKS:self.assertAlmostEqual(face.controls(p)['blink'],1.)
        for t in (0,12):self.assertTrue(all(v==0 for v in face.controls(t).values()))
    def test_preserve_body_and_neutral(self):
        a=self.a;mask=a['vertices'][:,2]<1.30
        for t in np.linspace(0,12,25):
            x=face.deform(a,float(t));y=rig.deform(a,float(t));np.testing.assert_allclose(x[mask],y[mask],atol=1e-10)
        for t in (0,12):np.testing.assert_allclose(face.deform(a,t),rig.deform(a,t),atol=1e-10)
    def test_expression_and_continuity(self):
        a=self.a;prev=None
        for t in np.linspace(0,12,289):
            x=face.deform(a,float(t));self.assertTrue(np.isfinite(x).all())
            if prev is not None:self.assertLess(np.linalg.norm(x-prev,axis=1).max(),.08)
            prev=x
        for t in (.85,3,5.4,7.5,9.5):self.assertGreater(np.linalg.norm(face.deform(a,t)-rig.deform(a,t),axis=1).max(),.001)
    def test_rotations_material(self):
        a=self.a
        for t in (.85,3,5.4,7.5,9.5):
            R,d=face.transforms(a,t);np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-9);self.assertTrue(np.isfinite(d).all())
        original=app.build(a)['layers'][0]['colors'];new=face.oral_material(a,original);self.assertEqual(new.dtype,np.uint8);self.assertTrue(np.any(new!=original));np.testing.assert_array_equal(new[a['vertices'][:,2]<1.40],original[a['vertices'][:,2]<1.40])
