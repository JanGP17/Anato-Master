import importlib.util,json,os,sys,unittest
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'))
import environment

class EnvironmentTest(unittest.TestCase):
    def test_presets(self):
        for preset in environment.PRESETS:
            raw=json.loads((BASE/'profiles'/f'environment_{preset}.json').read_text())
            self.assertEqual(environment.validate(raw)[0],preset)
        for raw in ({'environment':'fake','character':{}},{'environment':'clinic','character':{'camera':'waist'}},{'environment':'court','character':{'camera':'full','action':'sit'}}):
            with self.assertRaises(ValueError):environment.validate(raw)
    def test_no_overwrite(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            raw=json.loads((BASE/'profiles/environment_clinic.json').read_text())
            with self.assertRaises(FileExistsError):environment.render(raw,d)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class EnvironmentRenderTest(unittest.TestCase):
    def test_same_world_render(self):
        import numpy as np
        for preset,obj in [('clinic','exam_cushion'),('home','sofa_base'),('court','rim')]:
            raw=json.loads((BASE/'profiles'/f'environment_{preset}.json').read_text());scene,actors,frame=environment.create(raw,320,180)
            try:
                self.assertIn(obj,actors); self.assertTrue(scene.renderer.HasViewProp(actors[obj])); self.assertAlmostEqual(actors['floor'].GetBounds()[5],-.23,places=5)
                a=frame(0); b=frame(raw['character']['seconds']/2)
                self.assertEqual(a.shape,(180,320,3));self.assertGreater(float(np.mean(np.abs(a.astype(float)-b.astype(float)))),.1)
            finally:scene.close()
