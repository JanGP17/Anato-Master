import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import dissection_engine as de
from anatomy_engine import PIVOT

class DissectionTests(unittest.TestCase):
    def test_timeline_and_registration(self):
        for t in np.linspace(0,16,385):
            s=de.state(float(t));self.assertTrue(all(0<=v<=1 for v in s['layer_opacity'].values()))
            self.assertTrue(.65<=s['window']<=1)
            np.testing.assert_allclose((s['matrix']@np.r_[PIVOT,1])[:3],s['knee'],atol=1e-8)
        for t in (0,16):
            s=de.state(t);self.assertFalse(any(s['layer_opacity'].values()));self.assertTrue(all(np.allclose(v,0) for v in s['offsets'].values()))
    def test_separation_and_depths(self):
        s=de.state(9);self.assertGreater(s['layer_opacity']['bone'],.9);self.assertGreater(s['layer_opacity']['connective'],.4)
        self.assertGreater(s['offsets']['skin'][0],s['offsets']['subcutaneous'][0]);self.assertGreater(s['offsets']['subcutaneous'][0],s['offsets']['fascia'][0])
        self.assertAlmostEqual(de.state(9,{'bone':.4})['layer_opacity']['bone'],.4)
        for t in (-1,17,float('nan')):
            with self.assertRaises(ValueError):de.state(t)
        with self.assertRaises(ValueError):de.state(9,{'unknown':.5})
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_dynamic_window(self):
        import vtk
        src=vtk.vtkSphereSource();src.SetCenter(.32,0,.70);src.SetRadius(.32);src.SetThetaResolution(64);src.SetPhiResolution(64);src.Update()
        areas=[]
        for a in (.65,1):
            outside,inside=de.split_mesh(src.GetOutput(),np.array([.32,0,.70]),a)
            self.assertGreater(outside.GetNumberOfCells(),0);self.assertGreater(inside.GetNumberOfCells(),0)
            tri=vtk.vtkTriangleFilter();tri.SetInputData(inside);tri.Update();mass=vtk.vtkMassProperties();mass.SetInputConnection(tri.GetOutputPort());areas.append(mass.GetSurfaceArea())
            shell=de.tissue_shell(de.prepare_patch(inside),'skin');self.assertGreater(shell.GetNumberOfCells(),0)
        self.assertGreater(areas[1],areas[0])
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_render(self):
        sys.path.insert(0,str(ROOT/'scripts'));import production_dissection as prod
        person,frame=prod.create(640,360)
        try:
            for t in (0,3,5,7,9,11,13,16):
                im=frame(t);self.assertEqual(im.shape,(360,640,3));self.assertGreater(im.std(),1)
        finally:person.close()
