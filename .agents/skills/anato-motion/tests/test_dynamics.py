import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import dynamics_engine as dyn, full_human_rig as rig, appearance_engine as app
class DynamicsTests(unittest.TestCase):
    def test_spring(self):
        u=np.r_[np.zeros(24),np.ones(96)*.008,np.zeros(480)];a=dyn.damped(u);np.testing.assert_array_equal(a,dyn.damped(u));self.assertLessEqual(abs(a).max(),.02);self.assertLess(abs(a[-1]),1e-6)
        with self.assertRaises(ValueError):dyn.damped([0,float('nan')])
    @classmethod
    def setUpClass(cls):
        cls.a=rig.load(os.environ.get('ANATO_MAKEHUMAN_DATA','upstream'));cls.look=app.build(cls.a);cls.d=dyn.Dynamics(cls.a,cls.look)
    def test_contacts(self):
        a=self.a;h=a['head'];ix=a['ix']
        for t in np.linspace(0,12,289):
            R,d=self.d.pose(float(t));B,e=self.d.pose(float(t),False)
            for s in 'LR':
                A,C,F=[ix[k+'.'+s] for k in ('upperleg01','lowerleg01','foot')];np.testing.assert_allclose(R[F]@h[F]+d[F],B[F]@h[F]+e[F],atol=1e-8);np.testing.assert_allclose(R[F],B[F],atol=1e-8)
                self.assertAlmostEqual(np.linalg.norm(R[A]@h[A]+d[A]-R[C]@h[C]-d[C]),np.linalg.norm(h[A]-h[C]),places=8)
                self.assertAlmostEqual(np.linalg.norm(R[C]@h[C]+d[C]-R[F]@h[F]-d[F]),np.linalg.norm(h[C]-h[F]),places=8)
    def test_layers(self):
        for layer in self.look['layers']:
            v=layer['rest'];before=v.copy()
            for t in (0,1.8,4.5,5.7,8.4,12):
                x=self.d.layer(layer['name'],v,t);self.assertTrue(np.isfinite(x).all());self.assertLess(np.linalg.norm(x-v,axis=1).max(),.045)
                if t in (0,12):np.testing.assert_allclose(x,v,atol=1e-12)
            np.testing.assert_array_equal(v,before)
        for name in ('shirt','hair'):
            l=next(x for x in self.look['layers'] if x['name']==name);self.assertGreater(max(np.linalg.norm(self.d.layer(name,l['rest'],t)-l['rest'],axis=1).max() for t in np.linspace(0,12,49)),.001)
    def test_continuity(self):
        a=self.a;prev=None
        for t in np.linspace(0,12,289):
            R,d=self.d.pose(float(t));v=np.einsum('bij,bj->bi',R,a['head'])+d
            if prev is not None:self.assertLess(np.linalg.norm(v-prev,axis=1).max(),.06)
            prev=v
        for t in (0,12):
            R,d=self.d.pose(t);B,e=self.d.pose(t,False);np.testing.assert_allclose(R,B,atol=1e-8);np.testing.assert_allclose(d,e,atol=1e-8)
