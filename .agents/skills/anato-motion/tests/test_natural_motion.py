import sys,unittest,math,os,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'models'),str(ROOT/'scripts')]
import character
from natural_motion import sample_motion,expression,ease5,secondary
class NaturalTests(unittest.TestCase):
    def test_gait(self):
        for action in ('walk','limp'):
            last=None
            for i in range(241):
                p=sample_motion(action,10,i/24)
                for side,(hip,k,ank) in p['legs'].items():
                    self.assertAlmostEqual(math.dist(hip,k),.69);self.assertAlmostEqual(math.dist(k,ank),.69);self.assertGreaterEqual(ank[2],.02-1e-9)
                    sh,el,wr=p['arms'][side];self.assertAlmostEqual(math.dist(sh,el),math.hypot(.18,.53));self.assertAlmostEqual(math.dist(el,wr),math.hypot(.055,.49))
                    v=p['phase'][side]
                    if last and v['stance'] and last[side]['stance'] and v['phase']>=last[side]['phase']:self.assertAlmostEqual(v['world_y'],last[side]['world_y'])
                last=p['phase']
    def test_easing(self):
        self.assertEqual(ease5(0),0);self.assertEqual(ease5(1),1)
        self.assertLess(ease5(.001),1e-7);self.assertLess(1-ease5(.999),1e-7)
        for t in (0,2,4):self.assertEqual(sample_motion('point',4,t),sample_motion('point',4,t))
    def test_blinks_real_time(self):
        for sec in (2,4,8):
            self.assertLess(expression('neutral',sec,.82)['aperture'],.05)
            self.assertGreater(expression('neutral',sec,.50)['aperture'],.95)
        self.assertLess(expression('pain',4,2)['mouth_corner'],0)
    def test_opt_in(self):
        self.assertEqual(character.config({})['motion_style'],'classic')
        self.assertEqual(character.config({'motion_style':'natural'})['motion_style'],'natural')
        for style,action in [('bad','walk'),('natural','sit')]:
            with self.assertRaises(ValueError):character.config(dict(motion_style=style,action=action,camera='full'))
    def test_secondary(self):
        self.assertEqual(secondary(1,'walk'),secondary(1,'walk'));self.assertNotEqual(secondary(1,'walk'),secondary(2,'walk'))
@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class NaturalRender(unittest.TestCase):
    def test_frame(self):
        import numpy as np
        spec=dict(detail='tailored',size=480,seconds=2,camera='full',action='walk')
        a=character.create(spec);b=character.create(dict(spec,motion_style='natural'))
        try:
            x=a.frame(.82);y=b.frame(.82)
            self.assertEqual(x.shape,y.shape);self.assertGreater(np.count_nonzero(x!=y),1000);self.assertEqual(y[:,:,3].min(),0);self.assertGreater(y[:,:,3].max(),250)
        finally:a.close();b.close()
