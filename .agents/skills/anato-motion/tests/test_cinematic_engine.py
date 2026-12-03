import importlib.util,os,sys,unittest
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'))
import cinematic
import cinematic_engine as ce
import anatomy_engine as ae

class CinematicTest(unittest.TestCase):
    def test_registration(self):
        for t in np.linspace(0,6,49):
            s=ce.state(float(t));m=s['matrix'];p=s['pose'];h,k,a=map(np.array,p['legs'][1]);shift=np.array([0,p['root_y'],0]);h+=shift;k+=shift;a+=shift
            self.assertTrue(np.allclose(m@np.r_[ae.PIVOT,1],np.r_[k,1]))
            up=m[:3,:3]@np.array([0,0,1.]);down=m[:3,:3]@ce.rotation_x(s['initial_angle'])@np.array([0,0,-1.])
            self.assertTrue(np.allclose(up/np.linalg.norm(up),(h-k)/np.linalg.norm(h-k)))
            self.assertTrue(np.allclose(down/np.linalg.norm(down),(a-k)/np.linalg.norm(a-k)))
    def test_timeline(self):
        states=[ce.state(float(t)) for t in np.linspace(0,6,145)]
        self.assertEqual(states[0]['reveal'],0);self.assertEqual(states[-1]['reveal'],1)
        self.assertTrue(all(a['reveal']<=b['reveal'] and a['scale']>=b['scale'] for a,b in zip(states,states[1:])))
        self.assertTrue(all(np.isfinite(s['position']).all() and s['scale']>0 for s in states))
        self.assertEqual(set(s['phase'] for s in states),{'context','focus','reveal','mechanism'})
        self.assertTrue(all(s['angle']==s['initial_angle'] for s in states if s['reveal']<1))
    def test_invalid(self):
        for raw in ({'seconds':4,'character':{}},{'seconds':6,'character':{'action':'walk'}},{'seconds':6,'character':{},'approved':True}):
            with self.assertRaises(ValueError):cinematic.validate(raw)
        for t in (-1,7,float('nan')):
            with self.assertRaises(ValueError):ce.state(t)
        with self.assertRaises(ValueError):ce.registration((0,0,0),(0,0,0),(0,0,-1))

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class CinematicRenderTest(unittest.TestCase):
    def test_shared_world_and_reveal(self):
        p,g,f=cinematic.create({'seconds':6,'character':{'id':'test'}},480,270)
        try:
            a=f(0,False);self.assertFalse(g.GetVisibility());b=f(3.4,False);self.assertTrue(g.GetVisibility());c=f(5.9,False)
            self.assertEqual(a.shape,(270,480,3));self.assertGreater(np.mean(np.abs(a.astype(float)-c.astype(float))),10)
            self.assertGreater(np.mean(np.abs(b.astype(float)-c.astype(float))),3)
            d=f(0,False);self.assertTrue(np.array_equal(a,d))
        finally:p.close()
