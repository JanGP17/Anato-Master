import unittest,sys,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import dialogue_engine as e, full_human_rig as rig, appearance_engine as app
class DialogueTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'));cls.turns=e.load(os.environ.get('ANATO_DIALOGUE_DATA','.'))
 def test_turns(self):
  self.assertLess(self.turns[0]['end'],self.turns[1]['start']);self.assertLess(self.turns[1]['end'],e.DURATION)
  for t in np.linspace(0,8,193):
   a=e.active(self.turns,t)
   for i in range(2):
    if i!=a:np.testing.assert_array_equal(self.turns[i]['timeline'].sample(t)[0],0)
 def test_poses(self):
  a=self.a;prev=None
  for t in np.linspace(0,8,97):
   joints=[]
   for i in range(2):
    R,d=e.pose(a,self.turns,float(t),i);np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-8);joints.append(np.einsum('bij,bj->bi',R,a['head'])+d)
   j=np.stack(joints);self.assertTrue(np.isfinite(j).all())
   if prev is not None:self.assertLess(np.linalg.norm(j-prev,axis=2).max(),.12)
   prev=j
 def test_separation(self):
  for t in np.linspace(0,8,49):
   v=[app.deform(self.a,self.a['vertices'],*e.pose(self.a,self.turns,float(t),i)) for i in range(2)]
   self.assertGreater(v[1][:,0].min()-v[0][:,0].max(),.05)
 def test_gaze(self):
  for t in (1,2,4.4,6.6):
   for i in range(2):
    R,d=e.pose(self.a,self.turns,t,i);k=self.a['ix']['eye.L'];p=R[k]@self.a['head'][k]+d[k];g=rig.unit(e.CENTERS[1-i]+[0,-.07,1.56]-p);self.assertGreater(g@(R[k]@[0,-1,0]),.88)
