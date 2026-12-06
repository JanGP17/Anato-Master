import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import audio_quality as q


class AudioQualityTests(unittest.TestCase):
    def test_rms_and_peak(self):
        m=q.metrics(np.full(q.RATE,.1,dtype=np.float32))
        self.assertAlmostEqual(m["rms_dbfs"],-20,places=2)
        self.assertAlmostEqual(m["pico_dbfs"],-20,places=2)
        self.assertEqual(m["silencios"],[])

    def test_silence_intervals(self):
        x=np.concatenate([np.full(q.RATE,.1),np.zeros(q.RATE),np.full(q.RATE,.1)])
        self.assertEqual(q.quiet_intervals(x),[[1.,2.]])

    def test_short_pause_not_reported(self):
        x=np.concatenate([np.ones(q.RATE),np.zeros(q.RATE//5),np.ones(q.RATE)])
        self.assertEqual(q.quiet_intervals(x),[])

    def test_near_saturation(self):
        self.assertEqual(q.metrics(np.ones(q.RATE))["fraccion_cerca_saturacion"],1)

    def test_quiet_signal_unmeasurable(self):
        x=np.zeros(q.RATE*2)
        self.assertEqual(q.lag_probe(x,x),[])

    def test_periodic_signal_ambiguous(self):
        t=np.arange(q.RATE*3)/q.RATE
        x=.2*np.sin(2*np.pi*200*t)
        self.assertTrue(all(not r["medible"] for r in q.lag_probe(x,x)))

    def test_known_delay(self):
        x=np.random.default_rng(7).normal(0,.1,q.RATE*3)
        shift=q.RATE*15//100
        y=np.concatenate([np.zeros(shift),x[:-shift]])
        rows=q.lag_probe(x,y)
        self.assertTrue(rows)
        self.assertTrue(all(r["medible"] and r["desfase_ms"]==150 for r in rows))

    def test_same_signal(self):
        x=np.random.default_rng(8).normal(0,.1,q.RATE*3)
        rows=q.lag_probe(x,x)
        self.assertTrue(rows)
        self.assertTrue(all(r["medible"] and r["desfase_ms"]==0 for r in rows))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
    def test_actual_aac_decode(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"audio.m4a"
            a.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=2",
                   "-c:a","aac",path])
            x=q.decode_pcm(path)
            self.assertLess(abs(len(x)-2*q.RATE),q.RATE//10)
            self.assertGreater(q.metrics(x)["rms_dbfs"],-50)


if __name__=="__main__":
    unittest.main()
