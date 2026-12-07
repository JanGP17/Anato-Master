import sys,tempfile,unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import vector_motion as vm
import studio as st
import frame_quality as fq

def spec():
    def k(f,y):
        return dict(frame=f,puntos=[[20,40],[60,y],[100,y],[140,40]],relleno="#00000000",trazo="#92DDEB",opacidad=1)
    return dict(formas=[dict(id="curve",cerrada=False,grosor=6,claves=[k(0,40),k(12,120)])])

class VectorMotion(unittest.TestCase):
    def test_arbitrary_cubic_shape_changes(self):
        s=spec(); self.assertTrue(vm.validate(s,(160,160),24))
        a,b=vm.render(s,(160,160),0),vm.render(s,(160,160),12)
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertEqual(b.tobytes(),vm.render(s,(160,160),23).tobytes())
        self.assertEqual(a.getpixel((80,40))[3],255)
        self.assertEqual(b.getpixel((80,40))[3],0)
    def test_reject_changed_topology(self):
        s=spec(); s["formas"][0]["claves"][1]["puntos"] += [[140,40],[140,40],[140,40]]
        with self.assertRaisesRegex(ValueError,"topología"): vm.validate(s,(160,160),24)
    def test_reject_clipped_control(self):
        s=spec(); s["formas"][0]["claves"][1]["puntos"][1]=[0,40]
        with self.assertRaisesRegex(ValueError,"margen"): vm.validate(s,(160,160),24)
    def test_reject_open_fill_and_bad_time(self):
        s=spec(); s["formas"][0]["claves"][0]["relleno"]="#FFFFFF"
        with self.assertRaisesRegex(ValueError,"abierta"): vm.validate(s,(160,160),24)
        s=spec(); s["formas"][0]["claves"][1]["frame"]=24
        with self.assertRaisesRegex(ValueError,"clave"): vm.validate(s,(160,160),24)
    def test_native_composition_and_cache(self):
        s=spec(); bg=Image.new("RGBA",(320,240),"black")
        l=dict(id="V",tipo="imagen",archivo="preview.png",rect=[60,40,160,160],entrada="none",persistente=True,vector_animado=s)
        self.assertFalse(st.inspect_layout(dict(capas=[l]),24,bg.size)[0])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            vm.render(s,(160,160),0).save(root/"preview.png")
            tile=st.prep(root,l); cache=st.FrameReuse([(l,tile)],24,bg,bg.size)
            self.assertNotEqual(cache.render(0),cache.render(12))
            self.assertEqual(cache.render(12),cache.render(13))
            Image.new("RGBA",(160,160),"white").save(root/"preview.png")
            with self.assertRaisesRegex(ValueError,"no coincide"): st.prep(root,l)
        self.assertIn(6,fq.sample_indices(dict(inicio=0,fin=24),[l]))
        self.assertIn(12,fq.sample_indices(dict(inicio=0,fin=24),[l]))
    def test_color_and_opacity_interpolate(self):
        s=spec(); k=s["formas"][0]["claves"][1]; k["opacidad"]=0
        self.assertEqual(vm.state(s["formas"][0],6)[2][3],128)
        self.assertEqual(vm.render(s,(160,160),12).getchannel("A").getextrema()[1],0)
if __name__=="__main__": unittest.main()
