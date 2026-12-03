import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import local_reveal as lr
from anatomy_engine import PIVOT
import functional_tissue as ft
class LocalRevealTests(unittest.TestCase):
    def test_registration_and_angles(self):
        for t in np.linspace(0,6,145):
            s=lr.state(t); np.testing.assert_allclose((s['matrix']@np.r_[PIVOT,1])[:3],s['knee'],atol=1e-8)
            self.assertAlmostEqual(s['angle'],ft.state(t)['angle'],places=6)
            self.assertTrue(0<=s['reveal']<=1)
    def test_timeline(self):
        self.assertEqual(lr.state(0)['reveal'],0);self.assertEqual(lr.state(3)['reveal'],1);self.assertEqual(lr.state(6)['reveal'],0)
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_window(self):
        import vtk
        src=vtk.vtkSphereSource();src.SetCenter(.32,0,.70);src.SetRadius(.32);src.SetThetaResolution(48);src.SetPhiResolution(48);src.Update()
        outside,inside=lr.split_mesh(src.GetOutput(),np.array([.32,0,.70]))
        self.assertGreater(outside.GetNumberOfCells(),0);self.assertGreater(inside.GetNumberOfCells(),0)
        self.assertLess(inside.GetBounds()[3],outside.GetBounds()[3])
