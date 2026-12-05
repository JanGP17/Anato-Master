import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import contextual_behavior_engine as b,full_human_rig as rig
class BehaviorTests(unittest.TestCase):
 def test_priority_and_resume(self):
  x=b.Behavior();self.assertEqual([x.sample(t)['event'] for t in (.5,1.5,2.5,3.6,4.8)],[None,'question','alert','question',None]);self.assertEqual(len(x.transitions),5)
 def test_data_driven(self):
  e=b.Event('new','approval',.3,1.8,2,(.5,-.4,1.4));x=b.Behavior([e]);self.assertEqual(x.sample(1)['event'],'new');self.assertGreater(x.sample(1)['smile'],0);self.assertGreater(x.sample(1)['gx'],0)
  with self.assertRaises(ValueError):b.Behavior([e,e])
  with self.assertRaises(ValueError):x.sample(float('nan'))
 def test_continuity_and_attention(self):
  for profile in b.personality.PROFILES:
   x=b.Behavior(profile=profile);prev=None
   for t in np.linspace(0,6,601):
    v=x.sample(float(t))['vector'];self.assertTrue(np.isfinite(v).all())
    if prev is not None:self.assertLess(np.linalg.norm(v-prev),.12)
    prev=v
   self.assertLess(x.sample(2.2)['gx'],0);self.assertGreater(x.sample(3.3)['gx'],0);self.assertLess(x.sample(4.3)['gx'],0)
 def test_native_rig(self):
  a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'));x=b.Behavior();h=a['head'];prev=None
  for t in np.linspace(0,6,145):
   R,d,c=x.transforms(a,float(t));j=np.einsum('bij,bj->bi',R,h)+d;self.assertTrue(np.isfinite(j).all());self.assertLess(max(c['residual'].values()),1e-6)
   for s in 'LR':np.testing.assert_allclose(j[a['ix']['foot.'+s]],h[a['ix']['foot.'+s]],atol=1e-9)
   if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.15)
   prev=j
