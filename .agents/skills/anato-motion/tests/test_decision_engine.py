import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import decision_engine as e,full_human_rig as rig
class DecisionTests(unittest.TestCase):
 def test_counterfactual(self):
  a,b=e.demo('success'),e.demo('failure');self.assertEqual(a.situation,b.situation);self.assertEqual(a.result['action'],'assist');self.assertEqual(b.result['action'],'verify');self.assertGreater(a.result['trust'],b.result['trust'])
 def test_causal_memory(self):
  a=e.decide(e.Situation());b=e.decide(e.Situation(),[e.Outcome(1,True)]);self.assertEqual(a,b);self.assertEqual(a['memory_count'],0)
  with self.assertRaises(ValueError):e.decide(e.Situation(urgency=2))
 def test_deadline_and_availability(self):
  self.assertEqual(e.decide(e.Situation(deadline=1.05))['action'],'delegate');self.assertEqual(e.decide(e.Situation(deadline=1.05,partner_available=False))['action'],'wait')
 def test_pose(self):
  a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'));h=a['head']
  for case in ('success','failure'):
   scene=e.demo(case);prev=None
   for t in np.linspace(0,3,73):
    R,d,c=scene.transforms(a,float(t));j=np.einsum('bij,bj->bi',R,h)+d;self.assertTrue(np.isfinite(j).all());self.assertLess(max(c['residual'].values()),1e-6)
    for s in 'LR':np.testing.assert_allclose(j[a['ix']['foot.'+s]],h[a['ix']['foot.'+s]],atol=1e-9)
    if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.15)
    prev=j
