import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import surface_engine as se
from anatomy_engine import PIVOT

class SurfaceTests(unittest.TestCase):
    def test_timeline(self):
        for t in np.linspace(0,14,337):
            s=se.state(float(t));self.assertAlmostEqual(sum(s['layer_opacity'].values()),s['reveal'])
            np.testing.assert_allclose((s['matrix']@np.r_[PIVOT,1])[:3],s['knee'],atol=1e-8)
        for i,t in enumerate((3.1,4,5.5,6.8,8.1,9.5)):
            self.assertAlmostEqual(se.layer_opacity(t,1)[se.LAYERS[i]],1)
        self.assertFalse(any(se.state(14,{'fascia':1})['layer_opacity'].values()))
    def test_depths_and_validation(self):
        d=list(se.DEPTHS.values());self.assertTrue(all(a<b for a,b in d));self.assertTrue(all(a[1]<b[0] for a,b in zip(d,d[1:])))
        for t in (-1,15,float('nan')):
            with self.assertRaises(ValueError):se.depth(t)
        with self.assertRaises(ValueError):se.layer_opacity(4,1,{'fascia':1.2})
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_shell_topology(self):
        import vtk
        from vtk.util.numpy_support import vtk_to_numpy
        import local_reveal
        source=vtk.vtkSphereSource();source.SetCenter(.32,0,.70);source.SetRadius(.32);source.SetThetaResolution(48);source.SetPhiResolution(48);source.Update()
        _,patch=local_reveal.split_mesh(source.GetOutput(),np.array([.32,0,.70]));before=vtk_to_numpy(patch.GetPoints().GetData()).copy();prepared=se.prepare_patch(patch)
        for name in se.DEPTHS:
            p=se.tissue_shell(prepared,name);self.assertGreater(p.GetNumberOfCells(),0)
            edges=vtk.vtkFeatureEdges();edges.SetInputData(p);edges.BoundaryEdgesOn();edges.NonManifoldEdgesOn();edges.FeatureEdgesOff();edges.ManifoldEdgesOff();edges.Update();self.assertEqual(edges.GetOutput().GetNumberOfCells(),0)
            mass=vtk.vtkMassProperties();mass.SetInputData(p);self.assertGreater(mass.GetVolume(),0)
        np.testing.assert_array_equal(vtk_to_numpy(patch.GetPoints().GetData()),before)
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_render(self):
        sys.path.insert(0,str(ROOT/'scripts'));import production_surface_reveal as prod
        person,frame=prod.create(640,360)
        try:
            for t in (0,3.1,4,5.5,6.8,8.1,9.5,14):
                im=frame(t);self.assertEqual(im.shape,(360,640,3));self.assertGreater(im.std(),1)
        finally:person.close()
