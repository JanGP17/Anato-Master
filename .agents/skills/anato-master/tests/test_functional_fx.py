import sys, unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import functional_fx as fx
import studio as s

class FunctionalFX(unittest.TestCase):
    def flow(self):
        return dict(id='flow',tipo='flujo',puntos=[[100,100],[200,100],[200,200]],radio=5,velocidad_px_s=240,separacion_px=40)
    def shape(self):
        return dict(id='shape',tipo='imagen',archivo='fixture.png',rect=[600,300,100,100],esquematico=True,deformacion=dict(inicio=2,fin=10,amplitud_px=10),entrada_frames=3)
    def test_flow_distance_direction(self):
        l=self.flow(); fx.validate(l,1920,1080,0,16,0)
        self.assertEqual(next(fx.particles(l,1,0,24))[:2],(110,100))
        self.assertEqual(next(fx.particles({**l,'sentido':-1},1,0,24))[:2],(200,190))
        self.assertEqual(fx.phase(l,1,0,24),fx.phase(l,5,0,24))
        self.assertEqual(next(fx.particles(l,0,0,24))[2],0)
    def test_flow_invalid(self):
        for change in (dict(puntos=[[10,10],[10,10]]),dict(radio=99),dict(sentido=True),dict(velocidad_px_s=float('nan')),dict(puntos=[[0,0],[20,20]])):
            with self.assertRaises(ValueError): fx.validate({**self.flow(),**change},1920,1080,0,16,0)
    def test_deform_preserves_original_and_endpoints(self):
        l=self.shape(); spec=l['deformacion']; fx.validate(l,1920,1080,0,16,3)
        im=Image.new('RGBA',(100,100)); ImageDraw.Draw(im).rectangle((40,0,60,99),fill='#FFA040')
        before=im.tobytes(); mid=fx.deform(im,spec,6)
        self.assertEqual(mid.getpixel((50,0)),im.getpixel((50,0))); self.assertEqual(mid.getpixel((50,99)),im.getpixel((50,99)))
        self.assertEqual(mid.getpixel((65,50)),(255,160,64,255)); self.assertEqual(im.getpixel((65,50))[3],0)
        self.assertIs(fx.deform(im,spec,10),im); self.assertEqual(im.tobytes(),before)
    def test_deform_guard(self):
        l=self.shape(); spec=l['deformacion']
        with self.assertRaises(ValueError): fx.check_tile(Image.new('RGBA',(100,100),'red'),spec)
        with self.assertRaises(ValueError): fx.validate({**l,'esquematico':False},1920,1080,0,16,3)
        c=dict(id='line',tipo='conector',puntos=[[600,300],[500,200]])
        errors,_=s.inspect_layout({'capas':[l,c]},16); self.assertTrue(any('deformacion incompatible' in x for x in errors))
    def test_flow_cache(self):
        l=self.flow(); bg=Image.new('RGBA',(s.W,s.H),'#142535'); ls=[(l,None)]
        self.assertFalse(s.inspect_layout({'capas':[l]},16)[0]); r=s.FrameReuse(ls,16,bg)
        data=[]
        for f in range(16):
            frame=r.render(f); self.assertEqual(frame,s.frame(bg,ls,16,f).tobytes()); data.append(frame)
        self.assertNotEqual(data[1],data[2]); self.assertEqual(data[1],data[5]); self.assertEqual(r.calculated+r.reused,16)
    def test_deform_cache(self):
        l=self.shape(); im=Image.new('RGBA',(100,100)); ImageDraw.Draw(im).rectangle((40,0,60,99),fill='#FFA040')
        bg=Image.new('RGBA',(s.W,s.H),'#142535'); ls=[(l,im)]; r=s.FrameReuse(ls,16,bg); data=[]
        for f in range(16):
            frame=r.render(f); self.assertEqual(frame,s.frame(bg,ls,16,f).tobytes()); data.append(frame)
        self.assertNotEqual(data[2],data[6]); self.assertEqual(data[10],data[15]); self.assertGreater(r.reused,0)

if __name__=='__main__': unittest.main()
