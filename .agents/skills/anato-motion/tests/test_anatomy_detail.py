import importlib.util,os,sys,unittest
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'))
import anatomy_studio as studio
import anatomy_detail as d
import anatomy_engine as base

class DetailTest(unittest.TestCase):
    def test_profile(self):
        self.assertEqual(studio.validate(dict(model='knee',seconds=4,detail='studio'))['detail'],'studio')
        for p in [dict(model='knee',seconds=4,detail='unknown'),dict(model='ankle',seconds=4,detail='studio')]:
            with self.assertRaises(ValueError):studio.validate(p)
    def test_attachment_motion(self):
        for name in d.COLLATERAL:
            for u in np.linspace(0,1,9):
                a,b=d.footprint(name,0,u)
                for angle in range(46):
                    c,e=d.footprint(name,angle,u)
                    np.testing.assert_allclose(a,c);np.testing.assert_allclose(e,base.tibial_transform(b,angle))
        self.assertGreater(np.linalg.norm(d.footprint('mcl',0,0)[1]-d.footprint('mcl',0,1)[1]),np.linalg.norm(d.footprint('lcl',0,0)[1]-d.footprint('lcl',0,1)[1]))
    def test_preserve_classic(self):
        self.assertEqual(len(base.STRUCTURES),10);self.assertEqual(len(d.STRUCTURES),13)
        self.assertEqual(d.STRUCTURES[:10],base.STRUCTURES)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class DetailVTKTest(unittest.TestCase):
    def test_meniscus_closed(self):
        import vtk
        for a,b in [(1.1,5.2),(-2.5,2.5)]:
            p=d.meniscus((0,0),.48,.61,a,b);edge=vtk.vtkFeatureEdges();edge.SetInputData(p);edge.BoundaryEdgesOn();edge.NonManifoldEdgesOn();edge.FeatureEdgesOff();edge.ManifoldEdgesOff();edge.Update();self.assertEqual(edge.GetOutput().GetNumberOfCells(),0)
            conn=vtk.vtkPolyDataConnectivityFilter();conn.SetInputData(p);conn.SetExtractionModeToAllRegions();conn.Update();self.assertEqual(conn.GetNumberOfExtractedRegions(),1)
    def test_render_and_reveal(self):
        w,actors,bundles,f=studio.create(dict(model='knee',seconds=4,detail='studio'),640,360)
        try:
            self.assertEqual(set(actors)|set(bundles),set(d.STRUCTURES));a=f(0,False);b=f(2,False)
            self.assertEqual(a.shape,(360,640,3));self.assertGreater(np.mean(np.abs(a.astype(float)-b.astype(float))),1)
            self.assertEqual(actors['distal_quadriceps'].GetProperty().GetOpacity(),0)
            for name in d.COLLATERAL:
                for u,strand in bundles[name]:
                    aa,bb=d.footprint(name,base.sample(2,4)['angle'],u);np.testing.assert_allclose(strand[1].GetPoint(0),aa,atol=1e-6);np.testing.assert_allclose(strand[1].GetPoint(15),bb,atol=1e-6)
        finally:w.Finalize()
