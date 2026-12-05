import sys,os,json,unittest,tempfile,wave
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import speech_engine as s
import full_human_rig as rig
class SpeechTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();p=Path(cls.temp.name);cls.meta=s.synthesize(s.TEXT,p/'speech.wav',p/'events.json');cls.path=p;cls.timeline=s.Timeline(cls.meta)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_audio_events(self):
        with wave.open(str(self.path/'speech.wav')) as w:self.assertAlmostEqual(w.getnframes()/w.getframerate(),self.meta['duration']);self.assertGreater(w.getnframes(),0)
        self.assertGreater(len(self.meta['events']),80);self.assertEqual(sorted(e['t'] for e in self.meta['events']),[e['t'] for e in self.meta['events']])
    def test_visemes(self):
        t=self.timeline;self.assertEqual(len(set(t.labels)),12);self.assertEqual(t.sample(0)[1],'REST');self.assertEqual(t.sample(12)[1],'REST')
        for i,k in enumerate(t.labels):
            a,b=t.boundaries[i:i+2]
            if b>a:np.testing.assert_allclose(t.sample((a+b)/2+t.lead)[0],s.VISEMES[k],atol=1e-7)
        for x in np.linspace(0,12,1201):self.assertTrue(np.all((t.sample(x)[0]>=0)&(t.sample(x)[0]<=1)))
    @unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'requires source')
    def test_body_preservation_and_oral(self):
        a=rig.load(os.environ['ANATO_MAKEHUMAN_DATA']);oral=s.oral_meshes(os.environ['ANATO_MAKEHUMAN_DATA'],a);self.assertEqual(len(oral),3)
        mask=a['vertices'][:,2]<1.30
        for t in np.linspace(0,12,49):
            R,d=s.transforms(a,float(t),self.timeline);B,e=s.transforms(a,float(t),self.timeline,False)
            np.testing.assert_allclose(R@R.transpose(0,2,1),np.broadcast_to(np.eye(3),R.shape),atol=1e-9)
            def vtx(r,d):
                out=np.zeros_like(a['vertices'])
                for i,(ids,w) in enumerate(a['sparse']):out[ids]+=w[:,None]*(a['vertices'][ids]@r[i].T+d[i])
                return out
            np.testing.assert_allclose(vtx(R,d)[mask],vtx(B,e)[mask],atol=1e-10)
            for m in oral:self.assertTrue(np.isfinite(s.deform_oral(m,R,d)).all())
    def test_bad_timing(self):
        with self.assertRaises(ValueError):s.Timeline(dict(duration=1,events=[dict(t=.6,phoneme='a'),dict(t=.1,phoneme='b')]))
