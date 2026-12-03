import importlib.util,os,sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'models'))
import character
import visual_engine as ve

class VisualTest(unittest.TestCase):
    def test_optional_detail(self):
        self.assertEqual(character.config({})['detail'],'classic')
        self.assertEqual(character.config({'detail':'refined'})['detail'],'refined')
        with self.assertRaises(ValueError):character.config({'detail':'other'})
    def test_digit_lengths_and_nails(self):
        for side in (-1,1):
            baseline=ve.digit_paths(side,.3,0)
            self.assertEqual(len(baseline),5)
            for flex,lift,point in ((.2,1,0),(.7,0,0),(.4,.8,1)):
                paths=ve.digit_paths(side,flex,lift,point)
                for (a,_),(b,r) in zip(baseline,paths):
                    np.testing.assert_allclose(np.linalg.norm(np.diff(a,axis=0),axis=1),np.linalg.norm(np.diff(b,axis=0),axis=1),atol=1e-8)
                    m=ve.nail_pose(b,r[-1]);np.testing.assert_allclose(m[:3,:3].T@m[:3,:3],np.eye(3),atol=1e-7)
                    self.assertAlmostEqual(np.linalg.det(m[:3,:3]),1)
    def test_volume_bounds(self):
        for side in (-1,1):
            for f,l,p in ((.2,1,0),(.7,0,0),(.4,0,1)):
                d=ve.hand_field(side,ve.digit_paths(side,f,l,p));self.assertTrue(np.isfinite(d).all());self.assertLess(d.min(),0)
                for axis in range(3):
                    for i in (0,-1):self.assertGreater(np.take(d,i,axis=axis).min(),0)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class VisualVTKTest(unittest.TestCase):
    def test_connected_closed_surface(self):
        import vtk
        for side in (-1,1):
            for f,l,p in ((.3,1,0),(.6,0,0),(.4,0,1)):
                m=ve.hand_mesh(side,ve.digit_paths(side,f,l,p));self.assertGreater(m.GetNumberOfPoints(),1000)
                con=vtk.vtkPolyDataConnectivityFilter();con.SetInputData(m);con.SetExtractionModeToAllRegions();con.Update();self.assertEqual(con.GetNumberOfExtractedRegions(),1)
                edge=vtk.vtkFeatureEdges();edge.SetInputData(m);edge.BoundaryEdgesOn();edge.NonManifoldEdgesOn();edge.FeatureEdgesOff();edge.ManifoldEdgesOff();edge.Update();self.assertEqual(edge.GetOutput().GetNumberOfCells(),0)
    def test_refined_render(self):
        a=character.create({'size':480,'detail':'refined','seconds':3});b=character.create({'size':480,'seconds':3})
        try:
            f=a.frame(1.4);g=b.frame(1.4);self.assertEqual(f.shape,(480,480,4));self.assertGreater(np.mean(np.abs(f.astype(float)-g.astype(float))),.3)
            self.assertEqual(len(a.fused_hands),2);self.assertTrue(all(not h.GetMapper().GetScalarVisibility() for h in a.fused_hands));self.assertEqual(f[:,:,3].min(),0);self.assertGreater(f[:,:,3].max(),250)
            np.testing.assert_array_equal(f,a.frame(1.4))
        finally:a.close();b.close()
