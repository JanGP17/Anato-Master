import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import scene_reflow as sr
import studio as st

def spec(dx=-40,dy=0,group="A"):
    return dict(grupo=group,motivo="Liberar espacio",claves=[dict(frame=0,dx=0,dy=0),dict(frame=12,dx=dx,dy=dy)])

class ReflowTests(unittest.TestCase):
    def setUp(self):
        self.size=(320,240)
        self.main=dict(id="M",tipo="imagen",archivo="a.png",rect=[80,60,120,100],entrada="none",redistribucion=spec())
        self.line=dict(id="C",tipo="conector",puntos=[[120,100],[230,70]],grosor=2,redistribucion=spec())
        self.label=dict(id="T",tipo="texto",rect=[220,50,70,40],redistribucion=spec())
        self.layers=[self.main,self.line,self.label]

    def validate(self,layers=None):
        return sr.validate(dict(capas=layers or self.layers),24,self.size,st.interval,st.seg_cross)

    def test_shift_preserves_geometry(self):
        self.assertTrue(self.validate())
        self.assertEqual(sr.offset(self.main,6),(-20,0))
        self.assertEqual(sr.shifted(self.main,12)["rect"],[40,60,120,100])
        self.assertEqual(sr.shifted(self.line,12)["puntos"],[[80,100],[190,70]])
        self.assertEqual(self.main["rect"],[80,60,120,100])

    def test_reservation_horizontal_and_portrait(self):
        p=sr.propose_shift([self.main],[180,60,100,100],self.size,margin=10)
        self.assertEqual(p["desplazamiento"],[-30,0])
        layer=dict(id="A",tipo="imagen",rect=[80,180,100,120])
        p=sr.propose_shift([layer],[80,270,100,150],(240,480),margin=10)
        self.assertEqual(p["desplazamiento"],[0,-40])

    def test_no_space_does_not_shrink(self):
        layer=dict(id="A",tipo="imagen",rect=[0,0,320,240])
        self.assertEqual(sr.propose_shift([layer],[150,60,100,100],self.size)["estado"],"SIN_ESPACIO")

    def test_group_inconsistent_and_outside(self):
        self.label["redistribucion"]=spec(-30)
        with self.assertRaisesRegex(ValueError,"incompatibles"): self.validate()
        for l in self.layers: l["redistribucion"]=spec(-100)
        with self.assertRaisesRegex(ValueError,"recorta"): self.validate()

    def test_attached_effect_must_move_with_target(self):
        effect=dict(id="F",tipo="foco",rect=[100,100,30,30],rol="apoyo_didactico",objetivo_principal="M")
        with self.assertRaisesRegex(ValueError,"objetivo"): self.validate(self.layers+[effect])
        separate=dict(id="S",tipo="imagen",rect=[245,140,60,60],rol="apoyo_didactico",objetivo_principal="M")
        self.assertTrue(self.validate(self.layers+[separate]))

    def test_dynamic_connector_conflict(self):
        stationary=dict(id="X",tipo="conector",puntos=[[90,60],[90,120]],grosor=2)
        with self.assertRaisesRegex(ValueError,"cruza"): self.validate(self.layers+[stationary])

    def test_render_and_cache(self):
        bg=Image.new("RGBA",self.size,"black")
        tile=Image.new("RGBA",(120,100),"white")
        cache=st.FrameReuse([(self.main,tile)],24,bg,self.size)
        first=cache.render(0); final=cache.render(12)
        self.assertNotEqual(first,final)
        self.assertEqual(final,st.frame(bg,[(self.main,tile)],24,12).tobytes())
        self.assertEqual(final,cache.render(13))
        im=Image.frombytes("RGB",self.size,final)
        self.assertEqual(im.getpixel((41,65)),(255,255,255))
        self.assertEqual(im.getpixel((195,65)),(0,0,0))

if __name__=="__main__": unittest.main()
