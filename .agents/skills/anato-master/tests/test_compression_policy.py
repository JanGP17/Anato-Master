import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import studio as s


class CompressionPolicy(unittest.TestCase):
    def test_no_size_hint(self):
        self.assertEqual(s.compression_passes(None,180,192000),
                         [("CRF",17),("CRF",14),("CRF",11)])

    def test_size_hint_is_first_attempt_only(self):
        modes=s.compression_passes(75,180,192000)
        self.assertEqual(modes[0][0],"BITRATE_REFERENCIA")
        self.assertEqual(modes[1:],s.compression_passes(None,180,192000))

    def test_insufficient_size_hint_does_not_block(self):
        self.assertEqual(s.compression_passes(1,180,192000),
                         s.compression_passes(None,180,192000))

    def test_invalid_size_hint(self):
        for mb in (0,-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError): s.compression_passes(mb,180,192000)

    def test_bad_frame_not_hidden_by_good_average(self):
        scene=[dict(id="A",inicio=0,fin=100)]
        metrics,ok=s.compression_score([1.]*99+[.89],scene)
        self.assertGreater(metrics[0]["medio"],.96)
        self.assertFalse(ok)

    def test_weak_scene_not_hidden_by_other_scenes(self):
        scenes=[dict(id="A",inicio=0,fin=100),dict(id="B",inicio=100,fin=102)]
        self.assertFalse(s.compression_score([1.]*100+[.94,.95],scenes)[1])

    def test_all_scenes_meet_thresholds(self):
        self.assertTrue(s.compression_score([.98,.99,.97],
            [dict(id="A",inicio=0,fin=2),dict(id="B",inicio=2,fin=3)])[1])

    def test_missing_or_overlapping_coverage(self):
        for scenes in ([dict(id="A",inicio=0,fin=2)],
                       [dict(id="A",inicio=0,fin=2),dict(id="B",inicio=1,fin=3)]):
            with self.assertRaises(ValueError): s.compression_score([1.]*3,scenes)


if __name__=="__main__": unittest.main()
