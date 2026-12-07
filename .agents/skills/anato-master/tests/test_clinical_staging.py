import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import clinical_staging as cs

class ClinicalStaging(unittest.TestCase):
    def test_landscape_and_portrait_fit(self):
        pts=cs.bounds_points([-1,-.5,0],[1,.5,1.9])
        for aspect in (16/9,9/16,1):
            fit=cs.orthographic_fit(pts,[-.6,-1,-.2],aspect,.12)
            self.assertLessEqual(max(fit["extent"]),.76+1e-8)
            self.assertAlmostEqual(fit["width"]/fit["height"],aspect)
    def test_full_action_expands_framing(self):
        first=cs.bounds_points([-.2,-.2,0],[.2,.2,1])
        last=cs.bounds_points([-.2,-.2,0],[.2,.2,1.9])
        a=cs.orthographic_fit(first,[0,-1,0],16/9)
        b=cs.orthographic_fit(first+last,[0,-1,0],16/9)
        self.assertGreater(b["height"],a["height"])
    def test_invalid_framing(self):
        for pts,direction in (([],[0,-1,0]),([[0,0,0]],[0,0,1])):
            with self.assertRaises(ValueError):cs.orthographic_fit(pts,direction,16/9)
    def test_moving_contact_and_slip(self):
        poses=[{"wrist":[.2,t,1],"cup":[.3,t,1]} for t in (.1,.2,.4)]
        spec=dict(origen="wrist",objetivo="cup",offset=[-.1,0,0],inicio=0,fin=3,tolerancia=.001)
        self.assertLess(cs.review_contacts(poses,[spec])[0]["error_max_m"],1e-8)
        poses[2]["cup"][1]+=.03
        with self.assertRaisesRegex(ValueError,"separación"):cs.review_contacts(poses,[spec])
    def test_plane_clearance(self):
        spec=dict(trayectoria="cup",normal=[0,0,1],distancia=1.0,radio=.08,inicio=0,fin=2,tolerancia=.001)
        poses=[{"cup":[0,0,1.08]},{"cup":[0,0,1.3]}]
        self.assertAlmostEqual(cs.review_planes(poses,[spec])[0]["holgura_minima_m"],0)
        poses[0]["cup"][2]=1.05
        with self.assertRaisesRegex(ValueError,"penetración"):cs.review_planes(poses,[spec])
    def test_bounding_corners(self):
        pts=cs.bounds_points([0,0,0],[1,2,3])
        self.assertEqual(len({tuple(x) for x in pts}),8)
        with self.assertRaises(ValueError):cs.bounds_points([1,0,0],[0,1,1])
if __name__=="__main__":unittest.main()
