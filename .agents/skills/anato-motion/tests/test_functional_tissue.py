import sys,unittest,importlib.util,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import functional_tissue as ft
import anatomy_engine as base

class FunctionalTests(unittest.TestCase):
    def test_timeline(self):
        self.assertEqual(ft.state(0)['angle'],40);self.assertEqual(ft.state(3)['angle'],0);self.assertEqual(ft.state(6)['angle'],40)
        for t in np.linspace(0,6,145):self.assertTrue(0<=ft.state(t)['angle']<=40)
    def test_deformation(self):
        p=np.array([[0,-.55,3.5],[0,-.55,1.5],[1,-.55,2.]])
        q=ft.deform(p,1);np.testing.assert_allclose(p[0],q[0]);self.assertGreater(q[1,2],p[1,2]);self.assertGreater(q[2,0],p[2,0]);np.testing.assert_allclose(ft.deform(p,0),p)
        jac=ft.deform(np.eye(3),1)-ft.deform(np.zeros((3,3)),1);self.assertAlmostEqual(np.linalg.det(jac),1.)
    def test_anchors(self):
        for t in np.linspace(0,6,21):
            s=ft.state(t)
            for name in ('quadriceps_tendon','patellar_ligament'):
                a,b,_=ft.tendon_endpoints(name,s);r=ft.tendon_rings(name,s);np.testing.assert_allclose(r[0].mean(0),a,atol=1e-10);np.testing.assert_allclose(r[-1].mean(0),b,atol=1e-10)
            np.testing.assert_allclose(ft.tendon_endpoints('patellar_ligament',s)[:2],base.endpoints('patellar_ligament',s['angle']))
    def test_invalid(self):
        for t in (-1,7,float('nan')):
            with self.assertRaises(ValueError):ft.state(t)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class MeshTests(unittest.TestCase):
    def test_closed_dynamic_surface(self):
        import vtk
        r=vtk.vtkRenderer();a,update=ft.attach_tendon(r,'quadriceps_tendon')
        for t in (0,1,3,5,6):
            update(ft.state(t));edges=vtk.vtkFeatureEdges();edges.SetInputData(a.GetMapper().GetInput());edges.BoundaryEdgesOn();edges.NonManifoldEdgesOn();edges.FeatureEdgesOff();edges.ManifoldEdgesOff();edges.Update();self.assertEqual(edges.GetOutput().GetNumberOfCells(),0)
