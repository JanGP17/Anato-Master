import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import functional_tissue as ft
import fiber_engine as fe

class FiberTests(unittest.TestCase):
    def test_shared_angle_and_fixed_feet(self):
        for t in np.linspace(0,6,121):
            s=ft.state(t);p=fe.person_state(t)
            for side,(h,k,a) in p['legs'].items():
                h,k,a=map(np.asarray,(h,k,a));u=h-k;v=a-k
                self.assertAlmostEqual(np.linalg.norm(u),.69);self.assertAlmostEqual(np.linalg.norm(v),.69)
                np.testing.assert_allclose(a,(side*.32,0,.02))
                bend=180-np.degrees(np.arccos(np.clip(u@v/.69**2,-1,1)))
                self.assertAlmostEqual(bend,s['angle'],places=5)
    def test_tendon_surface_tracks(self):
        for t in (0,1,3,5,6):
            s=ft.state(t)
            for name in ('quadriceps_tendon','patellar_ligament'):
                paths=fe.tendon_paths(name,s);rings=ft.tendon_rings(name,s,n=28,m=20)
                self.assertEqual(len(paths),7)
                for p in paths:
                    self.assertTrue(np.isfinite(p).all());np.testing.assert_allclose(np.linalg.norm(p[:,None,:]-rings,axis=-1).min(axis=1),.014,atol=1e-7)
    def test_determinism(self):
        self.assertEqual(fe.person_state(2),fe.person_state(2))

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class FiberMesh(unittest.TestCase):
    def test_surface_projection_and_deformation(self):
        import vtk,anatomy_detail
        r=vtk.vtkRenderer();actors,_,_=anatomy_detail.build(r);mesh=actors['distal_quadriceps'].GetMapper().GetInput();paths=fe.fibre_paths(mesh)
        self.assertGreaterEqual(len(paths),12)
        dist=vtk.vtkImplicitPolyDataDistance();dist.SetInput(mesh)
        for p in paths:
            self.assertLess(max(abs(dist.EvaluateFunction(v)) for v in p),.009)
        a,updates=fe.attach_paths(r,paths)
        for fn,p in zip(updates,paths):fn(ft.deform(p,1))
        self.assertTrue(all(x.GetMapper().GetInput().GetNumberOfPoints()>0 for x in a))
