import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import physics_engine as e
class PhysicsTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.p,cls.v,cls.events=e.simulate()
 def test_determinism(self):np.testing.assert_array_equal(self.p,e.simulate()[0]);self.assertTrue(np.isfinite(self.p).all())
 def test_ground_and_box(self):
  self.assertGreaterEqual((self.p[:,:,2]-e.R).min(),-1e-5)
  for c,h in e.BOXES:
   dist=np.linalg.norm(self.p-np.clip(self.p,c-h,c+h),axis=2);self.assertGreaterEqual((dist-e.R).min(),-.002)
  self.assertGreater(self.events[:,0].sum(),0);self.assertGreater(self.events[:,1].sum(),0)
 def test_pairs(self):
  for i in range(len(e.R)):
   for j in range(i+1,len(e.R)):self.assertGreaterEqual(np.linalg.norm(self.p[:,i]-self.p[:,j],axis=1).min(),e.R[i]+e.R[j]-.002)
  self.assertGreater(self.events[:,2].sum(),0)
 def test_ballistic_and_friction(self):
  p,v,_=e.simulate(False);self.assertLess(p[-1,:,2].max(),-100);self.assertLess(np.linalg.norm(self.v[-1],axis=1).max(),.05)
  x=np.zeros(3);v=np.array([1.,0.,-2.]);e.contact(x,v,np.array([0.,0.,1.]),.01);self.assertGreater(v[2],0);self.assertLess(v[0],1)
