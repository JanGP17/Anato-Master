import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import cinematic_post_engine as c
class CinematicTests(unittest.TestCase):
    def test_shots(self):
        for t in np.linspace(0,6,145):
            s=c.shot(float(t));self.assertTrue(np.isfinite(s['position']).all());self.assertGreater(s['focus'],0);self.assertEqual(s['index'],min(int(t//2),2))
        for t in (-1,7,float('nan')):
            with self.assertRaises(ValueError):c.shot(t)
    def test_depth(self):
        d=c.linear_depth(np.array([0,.5,1]),.1,10);np.testing.assert_allclose(d[[0,2]],[.1,10],rtol=1e-5);self.assertTrue(np.all(np.diff(d)>0))
    def test_defocus(self):
        rng=np.random.default_rng(1);rgb=rng.integers(0,256,(96,192,3),dtype=np.uint8);d=np.full((96,192),5.,np.float32);d[:,:96]=2.;out=c.defocus(rgb,d,2,1.3);np.testing.assert_array_equal(out[:,:96],rgb[:,:96]);self.assertLess(out[:,100:].std(),rgb[:,100:].std());np.testing.assert_array_equal(c.defocus(rgb,d,2,0),rgb)
    def test_grade_and_cuts(self):
        a=np.full((16,16,3),50,np.uint8);b=np.full_like(a,200);g=c.grade(a);self.assertEqual(g.dtype,np.uint8);self.assertFalse(np.array_equal(g,a));blend=c.TemporalBlend(.10);np.testing.assert_array_equal(blend.apply(a,0),a);self.assertTrue((blend.apply(b,0)<b).all());np.testing.assert_array_equal(blend.apply(a,1),a)
