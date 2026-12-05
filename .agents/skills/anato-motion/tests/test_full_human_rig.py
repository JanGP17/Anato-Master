import unittest,sys,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig
@unittest.skipUnless((Path(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'))/'default.mhskel').is_file(),'requires pinned CC0 source data')
class FullRigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'))
    def test_source(self):
        a=self.a;self.assertEqual(len(a['names']),163);self.assertEqual(a['source_groups'],139);self.assertEqual(a['vertices'].shape,(13380,3));self.assertEqual(a['faces'].shape,(26756,3));np.testing.assert_allclose(a['weights'].sum(1),1,atol=1e-10)
        self.assertTrue(all(p<i for i,p in enumerate(a['parent'])))
    def test_hierarchy(self):
        a=self.a
        for t in np.linspace(0,12,49):
            R,d=rig.transforms(a,float(t));np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-9);np.testing.assert_allclose(np.linalg.det(R),1,atol=1e-9)
            for i,p in enumerate(a['parent']):
                if p>=0:np.testing.assert_allclose(R[i]@a['head'][i]+d[i],R[p]@a['head'][i]+d[p],atol=1e-9)
    def test_rest_continuity(self):
        a=self.a;prev=None;peak=0
        for t in np.linspace(0,12,289):
            v=rig.deform(a,float(t));self.assertTrue(np.isfinite(v).all())
            if prev is not None:peak=max(peak,np.linalg.norm(v-prev,axis=1).max())
            prev=v
        self.assertLess(peak,.10);np.testing.assert_allclose(rig.deform(a,0),a['vertices'],atol=1e-9);np.testing.assert_allclose(rig.deform(a,12),a['vertices'],atol=1e-9)
    def test_fingers(self):
        a=self.a
        for t in (0,12):np.testing.assert_allclose(rig.deform(a,t),rig.deform(a,t,False),atol=1e-10)
        t=5.5;delta=np.linalg.norm(rig.deform(a,t)-rig.deform(a,t,False),axis=1);self.assertGreater(delta.max(),.015)
        allowed=[i for i,n in enumerate(a['names']) if n.startswith('finger')];mask=a['weights'][:,allowed].sum(1)==0;self.assertLess(delta[mask].max(),1e-9)
