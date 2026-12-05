import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import acting_engine as e,full_human_rig as r
class ActingTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.a=r.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'))
 def test_presets_and_intensity(self):
  for t,key in [(1.2,'joy'),(3,'surprise'),(4.6,'concern'),(6.3,'doubt')]:
   c=e.sample(t);self.assertEqual(c['beat'],key)
   for k,v in zip(e.CHANNELS,e.PRESETS[key][0]):self.assertAlmostEqual(c[k],v)
   for k,v in zip(e.CHANNELS,e.PRESETS['neutral'][0]):self.assertAlmostEqual(e.sample(t,0)[k],v)
  for t,i in [(-1,1),(9,1),(0,2),(0,float('nan'))]:
   with self.assertRaises(ValueError):e.sample(t,i)
 def test_continuous_rig_and_ik(self):
  prev=None;a=self.a;h=a['head']
  for t in np.linspace(0,8,193):
   R,d,c=e.transforms(a,float(t));j=np.einsum('bij,bj->bi',R,h)+d;self.assertTrue(np.isfinite(j).all());self.assertLess(max(c['residual'].values()),1e-6);np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-8)
   if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.12)
   prev=j
 def test_separate_face_body(self):
  a=self.a;ix=a['ix'];h=a['head'];R,d,c=e.transforms(a,3);B,b,_=e.transforms(a,3,0)
  self.assertGreater(np.linalg.norm(R[ix['jaw']]-B[ix['jaw']]),.05);self.assertGreater(np.linalg.norm(R[ix['eye.L']]-B[ix['eye.L']]),.05)
  for s in 'LR':
   i=ix['foot.'+s];np.testing.assert_allclose(R[i]@h[i]+d[i],B[i]@h[i]+b[i],atol=1e-10)
   i=ix['wrist.'+s];self.assertGreater(np.linalg.norm(R[i]@h[i]+d[i]-B[i]@h[i]-b[i]),.20)
 def test_blinks_and_determinism(self):
  for p in e.BLINKS:self.assertAlmostEqual(e.sample(p)['blink'],1)
  for t in (0,8):self.assertEqual(e.sample(t)['beat'],'neutral')
  a,b,_=e.transforms(self.a,6.3);c,d,_=e.transforms(self.a,6.3);np.testing.assert_array_equal(a,c);np.testing.assert_array_equal(b,d)
