import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import personality_engine as p,full_human_rig as rig
class PersonalityTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'))
 def test_common_stimulus(self):
  for k,profile in p.PROFILES.items():
   self.assertEqual(p.sample(p.STIMULUS+profile.delay,k)['response'],0)
   self.assertAlmostEqual(p.sample(p.STIMULUS+profile.delay+profile.rise,k)['response'],1)
   self.assertEqual(p.sample(2,k)['response'],0)
  with self.assertRaises(ValueError):p.sample(0,'unknown')
  with self.assertRaises(ValueError):p.sample(-1,'calm')
 def test_distinct_styles(self):
  a=self.a;i=a['ix']['wrist.L'];h=a['head'];peaks=[]
  for k,profile in p.PROFILES.items():
   R,d,c=p.transforms(a,p.STIMULUS+profile.delay+profile.rise,k);peaks.append((R[i]@h[i]+d[i])[2])
  self.assertGreater(peaks[1]-peaks[0],.20);self.assertGreater(peaks[3]-peaks[2],.20);self.assertEqual(len(set(round(x,3) for x in peaks)),4)
 def test_continuity_and_anchors(self):
  a=self.a;h=a['head'];ix=a['ix']
  for k in p.PROFILES:
   prev=None
   for t in np.linspace(0,2,49):
    R,d,c=p.transforms(a,float(t),k);j=np.einsum('bij,bj->bi',R,h)+d;self.assertTrue(np.isfinite(j).all());self.assertLess(max(c['residual'].values()),1e-6);np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-8)
    for s in 'LR':np.testing.assert_allclose(j[ix['foot.'+s]],h[ix['foot.'+s]],atol=1e-9)
    if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.22)
    prev=j
 def test_determinism(self):
  for k in p.PROFILES:
   R,d,_=p.transforms(self.a,.93,k);B,e,_=p.transforms(self.a,.93,k);np.testing.assert_array_equal(R,B);np.testing.assert_array_equal(d,e)
