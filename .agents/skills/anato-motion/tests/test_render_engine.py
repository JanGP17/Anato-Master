import importlib.util,os,sys,unittest
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'))
import render_quality as rq
import render_engine as re

class PresetTests(unittest.TestCase):
    def test_presets(self):
        self.assertEqual(re.preset('studio')['size'],(1920,1080))
        self.assertTrue(re.preset('studio')['fxaa'])
        self.assertEqual(re.preset('preview')['size'],(960,540))
        p=re.preset('studio');p['crf']=99;self.assertEqual(re.preset('studio')['crf'],15)
        for val in ('unknown',None,[] ):
            with self.assertRaises(ValueError):re.preset(val)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class RenderQualityTests(unittest.TestCase):
    def test_native_fhd_and_reveal(self):
        p,g,f=rq.create({'seconds':6,'character':{'id':'test'}},'studio')
        try:
            a=f(0,False);self.assertEqual(a.shape,(1080,1920,3));self.assertFalse(g.GetVisibility())
            b=f(3.3,False);self.assertTrue(g.GetVisibility());c=f(5.9,False)
            self.assertGreater(np.mean(np.abs(a.astype(float)-c.astype(float))),10)
            self.assertGreater(np.mean(np.abs(b.astype(float)-c.astype(float))),3)
            self.assertTrue(p.renderer.GetUseFXAA());self.assertEqual(p.window.GetMultiSamples(),0)
            self.assertTrue(np.array_equal(a,f(0,False)))
        finally:p.close()
