import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import action_planner as p,full_human_rig as rig
class PlannerTests(unittest.TestCase):
 def test_search(self):
  self.assertEqual([a.name for a in p.plan()],['take','place_primary','retreat'])
  self.assertEqual([a.name for a in p.plan(p.State('held'),['primary'])],['place_alternate','retreat'])
  self.assertIsNone(p.plan(p.State('held'),['primary','alternate']))
  with self.assertRaises(ValueError):p.plan(blocked=['unknown'])
 def test_replan_and_completion(self):
  x=p.Scene();self.assertEqual(x.replans,[(1.75,('place_primary','retreat'),('place_alternate','retreat'))]);self.assertTrue(x.final.finished);self.assertEqual(x.final.location,'alternate');self.assertEqual(p.Scene(()).final.location,'primary')
  y=p.Scene(('primary','alternate'));self.assertFalse(y.final.finished);self.assertEqual(y.final.location,'held');self.assertTrue(y.sample(6)['attached'])
 def test_object_track(self):
  x=p.Scene();np.testing.assert_allclose(x.sample(1.5)['center'],p.POSITIONS['source']);np.testing.assert_allclose(x.sample(6)['center'],p.POSITIONS['alternate']);self.assertTrue(x.sample(2.75)['attached']);self.assertFalse(x.sample(4)['attached']);self.assertTrue(x.sample(6)['complete']);self.assertGreater(x.sample(2.75)['center'][2],p.TABLE_Z+.12)
 def test_native_contact(self):
  a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'));h=a['head']
  for blocked in ((),('primary',),('primary','alternate')):
   x=p.Scene(blocked);prev=None
   for t in np.linspace(0,6,145):
    R,d,s=x.transforms(a,float(t));j=np.einsum('bij,bj->bi',R,h)+d;self.assertTrue(np.isfinite(j).all());self.assertLess(s['ik_error'],1e-6)
    if s['attached']:self.assertLess(s['contact_error'],1e-6)
    if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.12)
    for k in ('foot.L','foot.R'):np.testing.assert_allclose(j[a['ix'][k]],h[a['ix'][k]],atol=1e-9)
    prev=j
