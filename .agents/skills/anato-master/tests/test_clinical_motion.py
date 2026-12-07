import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import clinical_motion as cm

def track(a,b=None):
    return [dict(frame=0,posicion=a),dict(frame=23,posicion=b or a)]

class ClinicalMotionTests(unittest.TestCase):
    def setUp(self):
        self.spec=dict(trayectorias={"hip":track([0,0,.7],[0,.1,.88]),"foot":track([0,.2,.08]),"pole":track([0,1,.4])},
          cadenas=[dict(id="knee",origen="hip",objetivo="foot",polo="pole",longitudes=[.44,.44])],
          contactos=[dict(trayectoria="foot",inicio=0,fin=24,posicion=[0,.2,.08],tolerancia=0)])
    def test_joint_lengths_for_arbitrary_pose(self):
        r=cm.evaluate(self.spec,24)
        for pose in r["poses"]:
            self.assertAlmostEqual(np.linalg.norm(np.array(pose["hip"])-pose["knee"]),.44)
            self.assertAlmostEqual(np.linalg.norm(np.array(pose["foot"])-pose["knee"]),.44)
        self.assertEqual(r["error_contacto_max_m"],0)
    def test_pole_selects_bend(self):
        a=cm.solve_chain([0,0,0],[0,0,1],[1,0,0],.6,.6)
        b=cm.solve_chain([0,0,0],[0,0,1],[-1,0,0],.6,.6)
        self.assertGreater(a[0],0)
        self.assertAlmostEqual(a[0],-b[0])
    def test_unreachable_pose(self):
        self.spec["trayectorias"]["hip"][1]["posicion"]=[0,0,2]
        with self.assertRaisesRegex(ValueError,"alcance"): cm.evaluate(self.spec,24)
    def test_sliding_contact_rejected(self):
        self.spec["trayectorias"]["foot"][1]["posicion"]=[0,.25,.08]
        with self.assertRaisesRegex(ValueError,"desliza"): cm.evaluate(self.spec,24)
    def test_angle_bounds_are_authored(self):
        self.spec["limites_angulares"]=[dict(cadena="knee",minimo=0,maximo=60,fuente="fixture")]
        with self.assertRaisesRegex(ValueError,"ángulo"): cm.evaluate(self.spec,24)
    def test_degenerate_pole(self):
        with self.assertRaisesRegex(ValueError,"degenerada"): cm.solve_chain([0,0,0],[0,0,1],[0,0,2],.6,.6)

if __name__=="__main__": unittest.main()
