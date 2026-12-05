import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import pbr_material_engine as m,room_scene_engine as room
class MaterialsTests(unittest.TestCase):
 def test_parameters(self):
  self.assertTrue(set(room.MATERIALS)<=set(m.MATERIALS));self.assertTrue(all(0<=metal<=1 and 0<rough<=1 for metal,rough in m.MATERIALS.values()));self.assertEqual(m.MATERIALS['skin'][0],0);self.assertGreater(m.MATERIALS['shirt'][1],m.MATERIALS['eye'][1])
 def test_texture(self):
  for k in ('wood','wood2','rug','wall','accent'):
   a=m.texture(k);self.assertEqual(a.shape,(256,256,3));self.assertEqual(a.dtype,np.uint8);self.assertGreater(a.std(),1);np.testing.assert_array_equal(a,m.texture(k))
  with self.assertRaises(ValueError):m.texture('invalid')
 def test_environment(self):
  a=m.environment();self.assertEqual(a.shape,(64,128,3));self.assertTrue(np.isfinite(a).all() and (a>=0).all() and (a<=1).all());self.assertGreater(a.max()-a.min(),.3)
 def test_detail(self):
  v=np.random.default_rng(0).uniform(0,1,(100,3));c=np.full((100,3),128,np.uint8);a=m.vertex_detail(v,c,'skin');self.assertEqual(a.dtype,np.uint8);self.assertGreater(a.std(),0);np.testing.assert_array_equal(c,128)
