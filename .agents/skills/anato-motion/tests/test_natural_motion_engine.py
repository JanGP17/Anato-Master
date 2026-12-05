import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import natural_motion_engine as n, action_library as b, full_human_rig as r
class NaturalTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.a=r.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'))
 def test_progress(self):
  a=self.a;times=np.linspace(0,3.5,85);p=np.array([n.controls(a,float(t))['root'][0] for t in times]);self.assertTrue((np.diff(p)>=-1e-9).all());self.assertAlmostEqual(p[-1]-p[0],1.12)
  self.assertGreater(min(np.diff(p)[12:-12]),.01)
 def test_ik_and_continuity(self):
  a=self.a;prev=None;h=a['head']
  for t in np.linspace(0,10,241):
   R,d,c=n.transforms(a,float(t));j=np.einsum('bij,bj->bi',R,h)+d;self.assertTrue(np.isfinite(j).all());self.assertLess(max(c['residual'].values()),1e-6)
   np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-8)
   for s in 'LR':np.testing.assert_allclose(j[a['ix']['foot.'+s]],c['feet'][s],atol=1e-8)
   if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.13)
   prev=j
 def test_pivot(self):
  a=self.a;h=a['head'];ix=a['ix'];peak=0
  for t in np.linspace(0,3.65,175):
   c=n.controls(a,float(t));R,d,_=n.transforms(a,float(t))
   for s in 'LR':
    ang=c['roll'][s];peak=max(peak,abs(ang));heel,toe=n.sole(a,s);pivot=toe if ang>0 else heel;i=ix['foot.'+s]
    if abs(ang)>1e-7:np.testing.assert_allclose(R[i]@pivot+d[i],c['support'][s],atol=1e-8)
  self.assertGreater(peak,.10)
 def test_baseline_and_anticipation(self):
  for t in (0,1.5,5.5,7.5,8.1,10):
   R,d,_=n.transforms(self.a,t,False);B,e,_=b.transforms(self.a,t);np.testing.assert_array_equal(R,B);np.testing.assert_array_equal(d,e)
  self.assertGreater(n.controls(self.a,5.6)['lean'],.05);self.assertGreater(n.controls(self.a,8.1)['lean'],.05);self.assertEqual(n.controls(self.a,7.5)['sit'],1)
