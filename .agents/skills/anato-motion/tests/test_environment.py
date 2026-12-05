import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import room_scene_engine as e
class SceneTests(unittest.TestCase):
    def test_room(self):
        items=e.room();self.assertTrue(e.validate(items));self.assertGreater(len(items),60);self.assertEqual(len(items),len(set(x['name'] for x in items)))
        bad=dict(items[0]);bad['size']=(-1,2,3)
        with self.assertRaises(ValueError):e.validate([bad])
    def test_props(self):
        m={x['name']:x for x in e.room()};t=m['console_top'];top=t['center'][2]+t['size'][2]/2
        self.assertAlmostEqual(m['book_0']['center'][2]-m['book_0']['size'][2]/2,top,delta=.01)
        for x in m.values():
            if x['name'].startswith('console_leg'):self.assertAlmostEqual(x['center'][2]-x['size'][2]/2,0,delta=.001)
    def test_camera(self):
        prev=None
        for t in np.linspace(0,12,289):
            p,f,a=e.camera(float(t));self.assertTrue(np.isfinite(np.r_[p,f,a]).all());self.assertGreater(np.linalg.norm(p-f),2);self.assertTrue(30<a<45)
            if prev is not None:self.assertLess(np.linalg.norm(p-prev),.07)
            prev=p
        for t in (-1,13,float('nan')):
            with self.assertRaises(ValueError):e.camera(t)
    def test_materials(self):
        self.assertTrue(all(len(v)==3 and all(0<=x<=1 for x in v) for v in e.MATERIALS.values()))
        self.assertEqual(e.room(),e.room())
