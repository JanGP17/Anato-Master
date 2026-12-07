import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import didactic_deform as df
import studio as st

def fixture():
    zero=[[0,0] for _ in range(25)]
    move=[[0,0] for _ in range(25)]
    for y in range(1,4):
        for x in range(1,4):
            move[y*5+x]=[12*(2-x),10*(y-2)]
    return dict(rejilla=[5,5],claves=[dict(frame=0,desplazamientos=zero),dict(frame=12,desplazamientos=move),dict(frame=24,desplazamientos=zero)])

class DeformTests(unittest.TestCase):
    def setUp(self):
        self.spec=fixture()
        self.tile=Image.new("RGBA",(200,200))
        ImageDraw.Draw(self.tile).ellipse((30,70,170,130),fill="#DE908A")

    def test_identity_and_interpolation(self):
        df.validate(self.spec,self.tile.size,25)
        self.assertEqual(df.render(self.tile,self.spec,0).tobytes(),self.tile.tobytes())
        np.testing.assert_allclose(df.displacement(self.spec,6),np.asarray(self.spec["claves"][1]["desplazamientos"])*.5)
        self.assertEqual(df.render(self.tile,self.spec,24).tobytes(),self.tile.tobytes())

    def test_shorter_and_wider_shape(self):
        df.validate(self.spec,self.tile.size,25)
        out=df.render(self.tile,self.spec,12)
        x,y,X,Y=out.getchannel("A").getbbox()
        a,b,A,B=self.tile.getchannel("A").getbbox()
        self.assertLess(X-x,A-a)
        self.assertGreater(Y-y,B-b)
        self.assertEqual(out.getpixel((0,0))[3],0)
        self.assertGreater(out.getpixel((100,100))[3],240)
        for f in range(25): df.render(self.tile,self.spec,f)

    def test_fixed_border(self):
        self.spec["claves"][1]["desplazamientos"][0]=[1,0]
        with self.assertRaisesRegex(ValueError,"borde"): df.validate(self.spec,self.tile.size,25)

    def test_fold_rejected(self):
        self.spec["claves"][1]["desplazamientos"][12]=[75,0]
        with self.assertRaisesRegex(ValueError,"pliega|colapsa"): df.validate(self.spec,self.tile.size,25)

    def test_invalid_key_count(self):
        self.spec["claves"][1]["desplazamientos"].pop()
        with self.assertRaisesRegex(ValueError,"cantidad"): df.validate(self.spec,self.tile.size,25)

    def test_cache_tracks_mesh(self):
        bg=Image.new("RGBA",(320,320),"black")
        layer=dict(id="S",tipo="imagen",rect=[40,40,200,200],rol="apoyo_didactico",deformacion=self.spec,inicio=0,fin=25,entrada="none")
        cache=st.FrameReuse([(layer,self.tile)],25,bg,(320,320))
        self.assertNotEqual(cache.render(0),cache.render(6))
        self.assertNotEqual(cache.render(6),cache.render(12))
        self.assertEqual(cache.render(0),cache.render(24))
        for f in (6,12,18):
            self.assertEqual(cache.render(f),st.frame(bg,[(layer,self.tile)],25,f).tobytes())

    def test_secondary_required(self):
        layer=dict(id="S",tipo="imagen",archivo="fixture.png",rect=[100,100,200,200],deformacion=self.spec)
        with self.assertRaisesRegex(ValueError,"secundaria"): st.inspect_layout(dict(capas=[layer]),25)

if __name__=="__main__": unittest.main()
