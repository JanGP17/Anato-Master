import importlib.util,json,os,sys,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'models')]
import environment_studio as studio
from environment_detail import rounded_points,rounded_mesh

class StudioEnvironmentTest(unittest.TestCase):
    def test_bevel_dimensions(self):
        p,f=rounded_points((1.2,2.5,.3),.1)
        np.testing.assert_allclose(p.min(0),[-.6,-1.25,-.15]);np.testing.assert_allclose(p.max(0),[.6,1.25,.15])
        q=np.clip(p,[-.5,-1.15,-.05],[.5,1.15,.05]);np.testing.assert_allclose(np.linalg.norm(p-q,axis=1),.1)
        self.assertTrue(all(len(set(face))==4 for face in f))
    def test_invalid_geometry(self):
        for d,r in [((1,2,3),.6),((1,0,2),.1),((1,2,float('nan')),.1),((1,2,3),0)]:
            with self.assertRaises(ValueError):rounded_points(d,r)
    def test_profiles_and_guard(self):
        for kind in ('clinic','home','court'):
            raw=json.loads((ROOT/'profiles'/f'studio_{kind}.json').read_text());self.assertEqual(studio.validate(raw)[::2],(kind,'studio'))
        raw=json.loads((ROOT/'profiles/studio_clinic.json').read_text());raw['style']='bad'
        with self.assertRaises(ValueError):studio.validate(raw)
        raw['style']='studio';raw['character'].update(action='walk',motion_style='natural')
        with self.assertRaises(ValueError):studio.validate(raw)
    def test_no_overwrite(self):
        raw=json.loads((ROOT/'profiles/studio_clinic.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError):studio.render(raw,d)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class StudioVTK(unittest.TestCase):
    def test_mesh_closed(self):
        import vtk
        mesh=rounded_mesh((1.2,2.5,.3),.1);edges=vtk.vtkFeatureEdges();edges.SetInputData(mesh);edges.BoundaryEdgesOn();edges.NonManifoldEdgesOn();edges.FeatureEdgesOff();edges.ManifoldEdgesOff();edges.Update();self.assertEqual(edges.GetOutput().GetNumberOfCells(),0)
    def test_three_worlds(self):
        for kind,obj in [('clinic','window_recess'),('home','throw_pillow0'),('court','pole_padding')]:
            raw=json.loads((ROOT/'profiles'/f'studio_{kind}.json').read_text());a,actors,frame=studio.create(raw,320,180)
            try:
                self.assertTrue(a.renderer.HasViewProp(actors[obj]));self.assertAlmostEqual(actors['floor'].GetBounds()[5],-.23,places=5)
                if kind=='court':self.assertAlmostEqual(actors['court_arc'].GetBounds()[4],actors['court_arc'].GetBounds()[5],places=5)
                x=frame(0);y=frame(1);self.assertEqual(x.shape,(180,320,3));self.assertGreater(np.mean(np.abs(x.astype(float)-y.astype(float))),.1)
            finally:a.close()
