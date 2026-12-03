import unittest,sys,os,importlib.util
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import tissue_refinement as t
class Refine(unittest.TestCase):
    def test_anchors(self):
        for name in t.NAMES:
            for angle in (0,12,30,45):
                a,b,_=t.curve(name,angle);r=t.rings(name,angle)
                np.testing.assert_allclose(r[0].mean(0),a,atol=1e-8);np.testing.assert_allclose(r[-1].mean(0),b,atol=1e-8);self.assertTrue(np.isfinite(r).all())
    def test_reveal(self):
        a=[t.visibility(q) for q in np.linspace(0,1,101)];self.assertEqual(a[0],dict(environment=1,body=1,anatomy=0));self.assertEqual(a[-1],dict(environment=0,body=0,anatomy=1));self.assertTrue(all(x['environment']>=y['environment'] and x['body']>=y['body'] and x['anatomy']<=y['anatomy'] for x,y in zip(a,a[1:])))
    def test_color(self):
        self.assertEqual(t.highlight((.6,.2,.1),False),(.6,.2,.1));self.assertLess(t.highlight((.6,.2,.1),True)[1],.4)
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_closed(self):
        import vtk
        r=vtk.vtkRenderer()
        for name in t.NAMES:
            a,update=t.build(r,name)
            for angle in (0,25,45):
                update(angle);f=vtk.vtkFeatureEdges();f.SetInputData(a.GetMapper().GetInput());f.BoundaryEdgesOn();f.NonManifoldEdgesOn();f.FeatureEdgesOff();f.ManifoldEdgesOff();f.Update();self.assertEqual(f.GetOutput().GetNumberOfCells(),0)
