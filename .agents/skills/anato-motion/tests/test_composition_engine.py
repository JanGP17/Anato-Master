import os,sys,unittest,importlib.util
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import composition_engine as ce
import rig_engine as rig

class CompositionTests(unittest.TestCase):
    def test_reachable_and_lengths(self):
        for t in np.linspace(0,10,241):
            s=ce.sample(float(t));R=ce.rotation(s['yaw'])
            for side in rig.SIDES:
                a,b,c=s['legs'][side];self.assertAlmostEqual(np.linalg.norm(b-a),rig.THIGH);self.assertAlmostEqual(np.linalg.norm(c-b),rig.SHIN)
                np.testing.assert_allclose(R@c+s['world_root'],s['world_feet'][side],atol=1e-8)
                self.assertLess(max(s['residual'][side]),1e-8)
    def test_stance_and_continuity(self):
        prev=ce.sample(0)
        for t in np.linspace(0,10,1001)[1:]:
            s=ce.sample(float(t));self.assertTrue(any(s['stance'].values()))
            for side in rig.SIDES:
                if prev['stance'][side] and s['stance'][side]:np.testing.assert_allclose(prev['world_feet'][side],s['world_feet'][side],atol=1e-9)
                self.assertLess(np.linalg.norm(s['world_feet'][side]-prev['world_feet'][side]),.03)
            prev=s
    def test_sequence(self):
        self.assertEqual([ce.sample(t)['action'] for t in (1,4,5,7,10)],['walk','pause','turn','gesture','rest'])
        np.testing.assert_allclose(ce.sample(10)['world_root'],[0,-1.44,0],atol=1e-8)
        self.assertAlmostEqual(ce.sample(10)['yaw'],ce.TURN)
        for t in (-1,11,float('nan')):
            with self.assertRaises(ValueError):ce.sample(t)
    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_renderer(self):
        sys.path.insert(0,str(ROOT/'scripts'));import production_composition as prod
        person,frame=prod.create(480)
        try:
            for t in (0,1,4,5,7,10):
                im=frame(t);self.assertEqual(im.shape,(480,480,4));self.assertLess(im[:,:,3].min(),5);self.assertGreater(im[:,:,3].max(),250)
        finally:person.close()
