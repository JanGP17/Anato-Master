import importlib.util,json,os,sys,unittest
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'))
import interaction
from interaction_engine import choreography,body_world,body_local,PATIENT_ORIGIN,CLINICIAN_ORIGIN,CLINICIAN_YAW

class InteractionTest(unittest.TestCase):
    def test_arm_lengths_and_target(self):
        distances=[]
        for t in np.linspace(0,3,73):
            p,c,m=choreography(3,t);s,e,w=map(np.asarray,c['arms'][-1])
            self.assertAlmostEqual(np.linalg.norm(e-s),.60,places=6)
            self.assertAlmostEqual(np.linalg.norm(w-e),.57,places=6)
            self.assertTrue(np.allclose(body_local(body_world(w,c,CLINICIAN_ORIGIN,CLINICIAN_YAW),c,CLINICIAN_ORIGIN,CLINICIAN_YAW),w))
            distances.append(np.linalg.norm(m['target']-m['wrist_world']))
        self.assertLess(distances[36],.65);self.assertGreater(distances[0],distances[36]+.5);self.assertAlmostEqual(distances[0],distances[-1])
    def test_profiles(self):
        raw=json.loads((BASE/'profiles/interaction_clinic.json').read_text());p,c=interaction.validate(raw);self.assertNotEqual(p['id'],c['id'])
        for bad in [dict(raw,seconds=0),dict(raw,clinician=raw['patient']),dict(raw,patient={'id':'p','action':'walk'})]:
            with self.assertRaises(ValueError):interaction.validate(bad)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK render')
class SharedWorldTest(unittest.TestCase):
    def test_independent_models_shared_world(self):
        raw=json.loads((BASE/'profiles/interaction_clinic.json').read_text());p,c,e,f=interaction.create(raw,320,180)
        try:
            self.assertIs(p.renderer,c.renderer);self.assertIs(p.window,c.window);self.assertIsNot(p.root,c.root)
            self.assertTrue(p.renderer.HasViewProp(p.root));self.assertTrue(p.renderer.HasViewProp(c.root));self.assertTrue(p.renderer.HasViewProp(e['floor']))
            before=f(0);after=f(1.5);self.assertEqual(before.shape,(180,320,3));self.assertGreater(np.mean(np.abs(before.astype(float)-after.astype(float))),.5)
        finally:c.close();p.close()
