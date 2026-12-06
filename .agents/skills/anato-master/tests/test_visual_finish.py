import sys
import unittest
from pathlib import Path
from PIL import Image
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import studio as s
import visual_text as v

class VisualFinish(unittest.TestCase):
    def test_editorial_phrases(self):
        for text in ("Reconstrucción con IA","CASO NO REAL","Imagen generada mediante inteligencia artificial","Caso clínico simulado","Esquema del nervio facial","Imagen creada para fines educativos"):
            with self.subTest(text=text):
                self.assertEqual(v.editorial_status(text)[0],"BLOQUEANTE")

    def test_direct_and_scientific_text(self):
        for text in ("Nervio facial","Caso clínico","Posible lesión del nervio","N·m","Reconstrucción del ligamento cruzado","Reconstrucción multiplanar"):
            self.assertIsNone(v.editorial_status(text))

    def test_necessary_notice_requires_review(self):
        self.assertEqual(v.editorial_status("Caso clínico hipotético","Necesario para no atribuirlo a un paciente real")[0],"REVISION_MANUAL")

    def test_connector_antialias_and_anchor(self):
        layer=dict(tipo="conector",puntos=[[30,35],[110,75],[210,75]],grosor=6,ancla_extremo="inicio")
        im=Image.new("RGBA",(260,140))
        s.draw_connector(im,layer,1)
        alpha=np.asarray(im.getchannel("A"))
        self.assertEqual(alpha[35,30],255)
        self.assertTrue(np.any((alpha>0)&(alpha<255)))
        self.assertGreater(alpha[35-6,30],0)
        self.assertGreater(alpha[35-6,30],alpha[75-6,210])

    def test_connector_progressive_trace(self):
        layer=dict(tipo="conector",puntos=[[20,50],[120,50],[220,50]],grosor=6,marcador="ninguno")
        im=Image.new("RGBA",(260,100))
        s.draw_connector(im,layer,.5)
        self.assertEqual(im.getpixel((80,50))[3],255)
        self.assertEqual(im.getpixel((190,50))[3],0)

    def test_route_arrow(self):
        layer=dict(tipo="conector",puntos=[[20,50],[220,50]],grosor=6,marcador="flecha")
        im=Image.new("RGBA",(260,100))
        s.draw_connector(im,layer,1)
        self.assertGreater(im.getpixel((200,57))[3],0)
        self.assertEqual(im.getpixel((30,63))[3],0)

    def test_soft_focus_nonopaque(self):
        tile=s.prep(Path("."),dict(tipo="foco",rect=[0,0,120,100],color="#00CCFFFF"))
        a=np.asarray(tile.getchannel("A"))
        self.assertEqual(a[0,0],0)
        self.assertLessEqual(a.max(),96)
        self.assertGreater(a[50,60],a[50,8])
        self.assertGreater(len(np.unique(a)),10)

    def test_invalid_styles_rejected(self):
        for bad in (dict(marcador="decorativo"),dict(grosor=0),dict(ancla_extremo="otra")):
            l=dict(id="L",tipo="conector",puntos=[[20,50],[220,50]],**bad)
            with self.assertRaises(ValueError): s.inspect_layout({"capas":[l]},24)

    def test_zoom_validation(self):
        l=dict(id="F",tipo="foco",rect=[50,50,100,100],entrada="scale",zoom_inicio=2)
        with self.assertRaises(ValueError): s.inspect_layout({"capas":[l]},24)

if __name__=="__main__": unittest.main()
