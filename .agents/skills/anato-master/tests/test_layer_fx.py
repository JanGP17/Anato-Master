import sys, unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import layer_fx as fx

class LayerFX(unittest.TestCase):
    def fixture(self):
        return dict(tipo='imagen',rect=[500,300,300,400],movimiento=dict(inicio=5,fin=20,desde=[0,0,0,1],hasta=[20,30,40,1],pivote=[150,40]))
    def test_pivot(self):
        l=self.fixture(); m=l['movimiento']; fx.validate(l,24,1920,1080,0,24,5)
        c,s,tx,ty=fx.matrix(m,20,500,300); u,v=m['pivote']
        self.assertAlmostEqual(c*u-s*v+tx,670); self.assertAlmostEqual(s*u+c*v+ty,370)
    def test_transform_and_hold(self):
        l=self.fixture(); m=l['movimiento']; im=Image.new('RGBA',(300,400),'red')
        self.assertIs(fx.transform(im,m,5,500,300)[0],im)
        out,x,y=fx.transform(im,m,20,500,300)
        self.assertNotEqual(out.size,im.size); self.assertEqual(fx.pose(m,20),fx.pose(m,23))
        self.assertEqual(im.getpixel((0,0)),(255,0,0,255))
    def test_pulse_and_shadow(self):
        bg=Image.new('RGBA',(120,120),'white'); im=Image.new('RGBA',(40,40)); ImageDraw.Draw(im).rectangle((10,10,29,29),fill='red')
        l=dict(tipo='foco',pulso_focal=dict(periodo_frames=24,opacidad_min=.25))
        fx.validate(l,48,120,120,0,48,0)
        fx.composite(bg,im,l,12,0,30,30); self.assertEqual(bg.getpixel((50,50)),(255,191,191,255))
        l=dict(tipo='imagen',sombra=dict(dx=10,dy=8,blur=3,opacidad=.8,color='#000000'))
        fx.validate(l,48,120,120,0,48,0)
        bg=Image.new('RGBA',(120,120),'white'); fx.composite(bg,im,l,0,0,30,30)
        self.assertEqual(bg.getpixel((50,50)),(255,0,0,255)); self.assertLess(bg.getpixel((67,58))[0],255)
    def test_invalid_motion(self):
        for change in (dict(pivote=[-1,0]),dict(hasta=[-1800,0,0,1]),dict(inicio=1),dict(fin=24),dict(desde=[1,0,0,1])):
            l=self.fixture(); l['movimiento'].update(change)
            with self.assertRaises(ValueError): fx.validate(l,24,1920,1080,0,24,5)
    def test_invalid_other(self):
        with self.assertRaises(ValueError): fx.validate(dict(tipo='texto',pulso_focal=dict(periodo_frames=24,opacidad_min=.5)),24,1920,1080,0,24,0)
        with self.assertRaises(ValueError): fx.validate(dict(tipo='imagen',sombra=dict(dx=0,dy=0,blur=99,opacidad=.5,color='#000000')),24,1920,1080,0,24,0)

if __name__=='__main__': unittest.main()
