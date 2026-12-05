import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import action_library as a, full_human_rig as r
class ActionTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.asset=r.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'))
 def test_sequence(self):
  self.assertEqual([a.phase(t) for t in (1,4,5,6,7.5,8.5,9.9)],['caminar','girar','saludar','sentarse','reposo sentado','levantarse','reposo'])
  for t in (-1,11,float('nan')):
   with self.assertRaises(ValueError):a.phase(t)
 def test_planted_feet_and_ik(self):
  asset=self.asset;h=asset['head'];ix=asset['ix'];previous=None
  for t in np.linspace(0,10,241):
   R,d,c=a.transforms(asset,float(t));self.assertLess(max(c['residual'].values()),1e-6)
   for s in 'LR':
    i=ix['foot.'+s];np.testing.assert_allclose(R[i]@h[i]+d[i],c['feet'][s],atol=1e-8)
    if previous is not None and c['swing']!=s and previous['swing']!=s:np.testing.assert_allclose(c['feet'][s],previous['feet'][s],atol=.001)
   previous=c
 def test_rig_continuity(self):
  asset=self.asset;h=asset['head'];prev=None
  for t in np.linspace(0,10,241):
   R,d,c=a.transforms(asset,float(t));j=np.einsum('bij,bj->bi',R,h)+d;np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-8)
   if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=1).max(),.15)
   prev=j
 def test_sit_stand(self):
  x=self.asset;p=a.foot_targets(x,4.5);q=a.foot_targets(x,7.5);z=a.foot_targets(x,10)
  self.assertEqual(q['sit'],1);self.assertLess(q['root'][2],p['root'][2]-.28);self.assertGreater(q['root'][1],p['root'][1]+.4);np.testing.assert_allclose(p['root'],z['root']);
  for s in 'LR':np.testing.assert_allclose(q['feet'][s],z['feet'][s]);np.testing.assert_allclose(p['feet'][s],z['feet'][s])
