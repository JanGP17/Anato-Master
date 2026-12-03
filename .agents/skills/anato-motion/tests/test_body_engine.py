import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'models'),str(ROOT/'scripts')]
from body_engine import jacket_field,pants_field,sleeve_path,shoe_point,jacket_mesh,pants_mesh
from motion_engine import sample,ACTIONS
import character

class BodyTests(unittest.TestCase):
    def test_opt_in(self):
        self.assertEqual(character.config({})['detail'],'classic')
        self.assertEqual(character.config({'detail':'portrait'})['detail'],'portrait')
        self.assertEqual(character.config({'detail':'tailored'})['detail'],'tailored')
    def test_lattice_bounds(self):
        for action in ACTIONS:
            for t in (.0,1.,2.):
                state=sample(action,2,t)
                for f in (jacket_field(state['arms']),pants_field(state['legs'])):
                    self.assertTrue(np.isfinite(f).all());self.assertLess(f.min(),0)
                    for ax in range(3):
                        for i in (0,-1):self.assertGreater(np.take(f,i,axis=ax).min(),0)
    def test_footwear(self):
        for u in np.linspace(0,1,20):
            for sole in (False,True):np.testing.assert_allclose(shoe_point(u,0,sole),shoe_point(u,2*np.pi,sole),atol=1e-8)
        self.assertLess(shoe_point(1,0,True)[2],shoe_point(1,0,False)[2])

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class BodyVTKTests(unittest.TestCase):
    def test_closed_connected(self):
        import vtk
        for action in ('walk','sit_stand','point','balance_recovery'):
            s=sample(action,2,1)
            for m in (jacket_mesh(s['arms']),pants_mesh(s['legs'])):
                con=vtk.vtkPolyDataConnectivityFilter();con.SetInputData(m);con.SetExtractionModeToAllRegions();con.Update();self.assertEqual(con.GetNumberOfExtractedRegions(),1)
                e=vtk.vtkFeatureEdges();e.SetInputData(m);e.BoundaryEdgesOn();e.NonManifoldEdgesOn();e.FeatureEdgesOff();e.ManifoldEdgesOff();e.Update();self.assertEqual(e.GetOutput().GetNumberOfCells(),0)
    def test_render(self):
        c=character.create({'detail':'tailored','size':480,'seconds':2,'camera':'full','action':'walk'})
        try:
            a=c.frame(.5);b=c.frame(1.)
            self.assertEqual(a.shape,(480,480,4));self.assertEqual(a[:,:,3].min(),0);self.assertGreater(a[:,:,3].max(),250)
            self.assertGreater(np.mean(np.abs(a.astype(float)-b.astype(float))),.1)
            self.assertEqual(len(c.garment_meshes),2)
        finally:c.close()
