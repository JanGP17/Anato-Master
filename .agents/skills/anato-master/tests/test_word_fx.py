import sys, unittest
from pathlib import Path
from PIL import Image, ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import word_fx as w
import studio as s

FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')

class WordFX(unittest.TestCase):
    def layer(self):
        return dict(id='label',tipo='texto',texto='Nervio facial',fuente='fixture.ttf',rect=[400,400,800,120],tamano=52,contorno=2,inicio=2,entrada='none',palabras_animadas=dict(frames=[2,8],entrada_frames=3,color_activo='#65DAFF'))
    def test_validation(self):
        l=self.layer(); w.validate(l,2,16)
        for change in (dict(frames=[2]),dict(frames=[3,8]),dict(frames=[8,2]),dict(frames=[2,15]),dict(frames=[2,True]),dict(entrada_frames=0),dict(color_activo='red')):
            with self.assertRaises(ValueError): w.validate({**l,'palabras_animadas':{**l['palabras_animadas'],**change}},2,16)
        with self.assertRaises(ValueError): w.validate({**l,'texto':'Nervio\nfacial'},2,16)
    def test_external_frames(self):
        marks=[('nervio',1.0,1.2),('facial',1.25,1.5),('nervio',2,2.2),('facial',2.25,2.5)]
        scene=dict(inicio=24,fin=72)
        self.assertEqual(w.external_frames(marks,['nervio','facial'],scene,48,60,24),[24,30])
        with self.assertRaises(ValueError): w.external_frames(marks,['nervio','facial'],scene,49,60,24)
    @unittest.skipUnless(FONT.exists(),'requires local test font')
    def test_persistence_and_fixed_layout(self):
        l=self.layer(); p=w.prepare(l,ImageFont.truetype(str(FONT),52)); spec=l['palabras_animadas']
        before=w.render(p,spec,1); early=w.render(p,spec,4); later=w.render(p,spec,10)
        self.assertIsNone(before.getbbox()); self.assertLess(early.getbbox()[2],later.getbbox()[2])
        self.assertEqual(early.getbbox()[:2],later.getbbox()[:2]); self.assertEqual(later.tobytes(),w.render(p,spec,15).tobytes())
        self.assertNotEqual(early.tobytes(),w.render(p,spec,2).tobytes())
    @unittest.skipUnless(FONT.exists(),'requires local test font')
    def test_overflow(self):
        l=self.layer(); l['rect'][2]=50
        with self.assertRaises(ValueError): w.prepare(l,ImageFont.truetype(str(FONT),52))
    @unittest.skipUnless(FONT.exists(),'requires local test font')
    def test_cache_and_guard(self):
        l=self.layer(); self.assertFalse(s.inspect_layout({'capas':[l]},16)[0]); p=w.prepare(l,ImageFont.truetype(str(FONT),52)); bg=Image.new('RGBA',(s.W,s.H),'#102030'); ls=[(l,p)]
        r=s.FrameReuse(ls,16,bg); data=[]
        for f in range(16):
            actual=r.render(f); self.assertEqual(actual,s.frame(bg,ls,16,f).tobytes()); data.append(actual)
        self.assertNotEqual(data[7],data[8]); self.assertEqual(data[10],data[15]); self.assertGreater(r.reused,0)

if __name__=='__main__': unittest.main()
