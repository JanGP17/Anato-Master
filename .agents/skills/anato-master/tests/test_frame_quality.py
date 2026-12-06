import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import frame_quality as q


class FrameQualityTests(unittest.TestCase):
    def test_samples_include_endpoints_and_settled_entry(self):
        scene=dict(inicio=100,fin=124)
        l=dict(tipo="texto",inicio=3,fin=24,entrada_frames=4)
        self.assertEqual(q.sample_indices(scene,[l]),[0,6,11,23])

    def test_samples_bounded_and_unique(self):
        layers=[dict(tipo="conector",inicio=i,fin=100) for i in range(30)]
        indices=q.sample_indices(dict(inicio=0,fin=100),layers)
        self.assertEqual(indices,sorted(set(indices)))
        self.assertLessEqual(len(indices),11)
        self.assertIn(99,indices)

    def test_single_frame_scene(self):
        self.assertEqual(q.sample_indices(dict(inicio=10,fin=11),[]),[0])

    def test_visible_core_and_contrast(self):
        frame=np.zeros((30,30,3),dtype=np.uint8)
        mask=np.zeros((20,20),dtype=bool); mask[8:12,8:12]=True
        frame[13:17,13:17]=255
        match,ratio=q.measure_core(frame,5,5,mask,(255,255,255))
        self.assertEqual(match,1)
        self.assertAlmostEqual(ratio,21)

    def test_covered_core(self):
        frame=np.zeros((30,30,3),dtype=np.uint8)
        mask=np.zeros((20,20),dtype=bool); mask[8:12,8:12]=True
        match,ratio=q.measure_core(frame,5,5,mask,(255,255,255))
        self.assertEqual(match,0)
        self.assertAlmostEqual(ratio,1)

    def test_crop_outside_frame_rejected(self):
        with self.assertRaises(ValueError):
            q.measure_core(np.zeros((5,5,3),dtype=np.uint8),4,4,np.ones((3,3),dtype=bool),(0,0,0))

    @unittest.skipUnless(shutil.which("ffmpeg"),"requires FFmpeg")
    def test_actual_decoded_indices(self):
        with tempfile.TemporaryDirectory() as d:
            clip=Path(d)/"fixture.mp4"
            a.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=1920x1080:r=24",
                   "-frames:v","8","-c:v","libx264","-threads","2","-pix_fmt","yuv420p",clip])
            samples=list(q.decoded_frames(clip,[0,3,7]))
            self.assertEqual([i for i,_ in samples],[0,3,7])
            self.assertEqual(samples[0][1].shape,(1080,1920,3))
            self.assertFalse(np.array_equal(samples[0][1],samples[2][1]))

    @unittest.skipUnless(shutil.which("ffmpeg"),"requires FFmpeg")
    def test_missing_frame_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            clip=Path(d)/"fixture.mp4"
            a.run(["ffmpeg","-v","error","-f","lavfi","-i","color=s=1920x1080:r=24",
                   "-frames:v","1","-c:v","libx264","-threads","2","-pix_fmt","yuv420p",clip])
            with self.assertRaises(ValueError):
                list(q.decoded_frames(clip,[0,2]))


if __name__=="__main__":
    unittest.main()
