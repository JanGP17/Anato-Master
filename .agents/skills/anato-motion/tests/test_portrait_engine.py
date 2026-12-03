import importlib.util, os, sys, unittest, math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'models'));sys.path.insert(0,str(ROOT/'scripts'))
import portrait_engine as pe
import character

class PortraitTest(unittest.TestCase):
    def test_opt_in(self):
        self.assertEqual(character.config({})['detail'],'classic')
        self.assertEqual(character.config({'detail':'refined'})['detail'],'refined')
        self.assertEqual(character.config({'detail':'portrait'})['detail'],'portrait')
    def test_face_continuity(self):
        for u in np.linspace(0,1,31):
            np.testing.assert_allclose(pe.face_point(u,0),pe.face_point(u,2*math.pi),atol=1e-8)
            for a in np.linspace(0,2*math.pi,17):self.assertTrue(np.isfinite(pe.face_point(u,a)).all())
        for scale in pe.HEAD_SCALE:self.assertTrue(.8<scale<1)
    def test_lid_closure(self):
        for side in (-1,1):
            for x in np.linspace(-.118,.118,17):
                np.testing.assert_allclose(pe.lid_point(side,x,1,0),pe.lid_point(side,x,-1,0))
                self.assertGreaterEqual(pe.lid_point(side,x,1,1)[2],pe.lid_point(side,x,-1,1)[2])

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class PortraitVTKTest(unittest.TestCase):
    def test_hair_closed(self):
        import vtk
        m=pe.hair_mesh();self.assertGreater(m.GetNumberOfPoints(),1000)
        con=vtk.vtkPolyDataConnectivityFilter();con.SetInputData(m);con.SetExtractionModeToAllRegions();con.Update();self.assertEqual(con.GetNumberOfExtractedRegions(),1)
        edge=vtk.vtkFeatureEdges();edge.SetInputData(m);edge.BoundaryEdgesOn();edge.NonManifoldEdgesOn();edge.FeatureEdgesOff();edge.ManifoldEdgesOff();edge.Update();self.assertEqual(edge.GetOutput().GetNumberOfCells(),0)
    def test_render_and_scale(self):
        c=character.create({'detail':'portrait','size':480,'seconds':3});r=character.create({'detail':'refined','size':480,'seconds':3})
        try:
            f=c.frame(1.5);g=r.frame(1.5)
            np.testing.assert_allclose(c.head.GetScale(),pe.HEAD_SCALE)
            np.testing.assert_allclose(r.head.GetScale(),(1,1,1))
            self.assertEqual(f.shape,(480,480,4));self.assertEqual(f[:,:,3].min(),0);self.assertGreater(f[:,:,3].max(),250)
            self.assertGreater(np.mean(np.abs(f.astype(float)-g.astype(float))),1)
            np.testing.assert_array_equal(f,c.frame(1.5))
        finally:c.close();r.close()
