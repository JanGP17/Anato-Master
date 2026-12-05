import sys,unittest,tempfile,copy,wave
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import scene_orchestrator as o
TEXT='En una sala, Alex de azul dice: «Hola». Luis de verde responde: «Sí». Cámara cinematográfica.'
class OrchestrationTests(unittest.TestCase):
    def test_parser(self):
        p=o.parse(TEXT);self.assertEqual(p['turns'][0]['text'],'Hola');self.assertEqual(p['actors'][1]['profile'],'verde')
        with self.assertRaises(ValueError):o.parse('Un dragón vuela')
    def test_validation(self):
        for k,v in [('fps',60),('environment','playa'),('camera','inexistente')]:
            p=o.parse(TEXT);p[k]=v
            with self.assertRaises(ValueError):o.validate(p)
        p=o.parse(TEXT);p['actors'][1]['id']='Alex'
        with self.assertRaises(ValueError):o.validate(p)
    def test_audio_clock(self):
        with tempfile.TemporaryDirectory() as d:
            c=o.compile_scene(o.parse(TEXT),d);a,b=c['turns'];self.assertLess(a['end'],b['start']);self.assertLess(b['end'],c['duration']);self.assertEqual(c['frames'],round(c['duration']*24))
            with wave.open(str(Path(d)/'scene.wav')) as w:self.assertAlmostEqual(w.getnframes()/w.getframerate(),c['duration'],delta=1/w.getframerate())
            turns=o.runtime(c)
            for t in np.linspace(0,c['duration'],73):
                for i in range(2):
                    if i!=o.active(turns,t):np.testing.assert_array_equal(turns[i]['timeline'].sample(t)[0],0)
    def test_camera(self):
        with tempfile.TemporaryDirectory() as d:
            c=o.compile_scene(o.parse(TEXT),d);prev=None
            for t in np.linspace(0,c['duration'],193):
                p,f,a,n=o.camera(c,float(t));self.assertTrue(np.isfinite(np.r_[p,f,a]).all());self.assertGreater(np.linalg.norm(p-f),2)
                if prev is not None:self.assertLess(np.linalg.norm(p-prev),.1)
                prev=p
            c['plan']['camera']='fija';np.testing.assert_array_equal(o.camera(c,0)[0],o.camera(c,c['duration'])[0])
