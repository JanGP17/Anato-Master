import importlib.util, os, sys, unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'models'),str(ROOT/'scripts')]
import character
from material_engine import category, MATERIALS, PATTERNS

class MaterialTests(unittest.TestCase):
    def test_opt_in(self):
        self.assertEqual(character.config({})['material'],'original')
        self.assertEqual(character.config({'material':'studio'})['material'],'studio')
        with self.assertRaises(ValueError): character.config({'material':'unknown'})
    def test_categories(self):
        pal={k:(i/10,.3,.5) for i,k in enumerate(('skin','hair','jacket','pants','shirt','cuffs'))}
        for k in pal: self.assertIn(category(pal[k],pal),MATERIALS)
        self.assertIsNone(category((1,1,1),pal));self.assertEqual(set(MATERIALS),set(PATTERNS))

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class MaterialVTKTests(unittest.TestCase):
    def test_render_changes_color_not_geometry(self):
        cfg=dict(detail='tailored',size=480,seconds=2,camera='waist',action='explain')
        a=character.create(cfg);b=character.create(dict(cfg,material='studio'))
        try:
            x=a.frame(1);y=b.frame(1)
            self.assertEqual(x.shape,y.shape);np.testing.assert_array_equal(x[:,:,3],y[:,:,3])
            mask=x[:,:,3]>250
            self.assertGreater(np.mean(np.abs(x[mask,:3].astype(float)-y[mask,:3].astype(float))),1)
            np.testing.assert_array_equal(y,b.frame(1))
        finally:a.close();b.close()
