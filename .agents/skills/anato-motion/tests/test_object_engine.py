import os,sys,json,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import object_engine as obj, speech_engine as speech, full_human_rig as rig
class ObjectTests(unittest.TestCase):
    def test_timeline(self):
        for t in np.linspace(0,12,289):
            s=obj.state(float(t));self.assertGreaterEqual(s['center'][2]-obj.HEIGHT/2,obj.TABLE_Z-1e-10)
            if not s['attached']:np.testing.assert_array_equal(s['center'],obj.REST)
        for t in (0,12):self.assertEqual(obj.state(t)['grip'],0)
        for t in (-1,13,float('nan')):
            with self.assertRaises(ValueError):obj.state(t)
    @unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'source required')
    def test_anchor_and_rotations(self):
        a=rig.load(os.environ['ANATO_MAKEHUMAN_DATA']);timeline=speech.Timeline(json.loads(Path(os.environ['ANATO_INTERACTION_TIMING']).read_text()));h=a['head'];ix=a['ix'];w,anchor,_,_=obj.palm(a)
        for t in np.linspace(2.2,9.8,153):
            R,d,s=obj.transforms(a,float(t),timeline);self.assertLess(s['residual'],1e-8);np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-9)
            for n,m in (('upperarm01.L','lowerarm01.L'),('lowerarm01.L','wrist.L')):
                i,j=ix[n],ix[m];self.assertAlmostEqual(np.linalg.norm(R[i]@h[i]+d[i]-R[j]@h[j]-d[j]),np.linalg.norm(h[i]-h[j]),places=8)
    @unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'source required')
    def test_continuity(self):
        a=rig.load(os.environ['ANATO_MAKEHUMAN_DATA']);timeline=speech.Timeline(json.loads(Path(os.environ['ANATO_INTERACTION_TIMING']).read_text()));prev=None
        for t in np.linspace(0,12,289):
            R,d,s=obj.transforms(a,float(t),timeline);v=np.einsum('bij,bj->bi',R,a['head'])+d;self.assertTrue(np.isfinite(v).all())
            if prev is not None:self.assertLess(np.linalg.norm(v-prev,axis=1).max(),.05)
            prev=v
    @unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'source required')
    def test_gaze_and_rest(self):
        a=rig.load(os.environ['ANATO_MAKEHUMAN_DATA']);timeline=speech.Timeline(json.loads(Path(os.environ['ANATO_INTERACTION_TIMING']).read_text()));i=a['ix']['eye.L'];R,d,s=obj.transforms(a,2.,timeline);B,e=speech.transforms(a,2.,timeline);target=rig.unit(s['center']-(R[i]@a['head'][i]+d[i]));self.assertGreater(target@(R[i]@[0,-1,0]),target@(B[i]@[0,-1,0]));
        for t in (0,12):
            R,d,s=obj.transforms(a,t,timeline);B,e=speech.transforms(a,t,timeline);np.testing.assert_allclose(R,B,atol=1e-8);np.testing.assert_allclose(d,e,atol=1e-8)
