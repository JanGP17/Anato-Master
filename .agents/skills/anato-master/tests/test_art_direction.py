import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import art_direction as art

class ArtDirectionTests(unittest.TestCase):
    def setUp(self):
        self.profile=dict(paleta=dict(texto=["#FFFFFF"],contorno=["#20242B"],acento=["#65E1F7"],superficie=["#152536"]),tipografia=["originales/font.ttf"],jerarquia=dict(titulo=[60,90],termino=[48,70],secundario=[36,55],credito=[36,48]))
        self.scene=dict(id="B")
        self.label=dict(id="T",tipo="texto",texto="Aorta",fuente="originales/font.ttf",tamano=52,jerarquia_visual="termino",color="#FFFFFF",color_contorno="#20242B")

    def codes(self,*layers,fps=24,canvas=(1920,1080)):
        return {r["codigo"] for r in art.inspect(self.profile,self.scene,dict(capas=list(layers)),canvas,fps)}

    def test_identity_correct_in_horizontal_and_portrait(self):
        self.assertFalse(self.codes(self.label))
        self.assertFalse(self.codes(self.label,canvas=(1080,2400)))

    def test_palette_and_font(self):
        self.label.update(color="#CC2020",fuente="originales/otra.ttf")
        self.assertEqual(self.codes(self.label),{"PALETA_ARTISTICA","TIPOGRAFIA_ARTISTICA"})

    def test_semantic_exception_still_reviewed(self):
        self.label.update(color="#CC2020",justificacion_color="Diferenciar una categoría clínica")
        rows=art.inspect(self.profile,self.scene,dict(capas=[self.label]),(1920,1080),24)
        self.assertEqual(rows[0]["codigo"],"PALETA_ARTISTICA")
        self.assertIn("Diferenciar",rows[0]["detalle"])

    def test_hierarchy_and_unknown_role(self):
        self.label["tamano"]=28
        self.assertEqual(self.codes(self.label),{"JERARQUIA_TAMANO"})
        del self.label["jerarquia_visual"]
        self.assertEqual(self.codes(self.label),{"JERARQUIA_SIN_ROL"})

    def test_preserve_anatomy_and_compare_cadence(self):
        image=dict(id="A",tipo="imagen",color="#CC2020")
        self.assertFalse(self.codes(image))
        focus=dict(id="F",tipo="foco",rol="apoyo_didactico",color="#65E1F760",entrada_frames=4)
        self.assertFalse(self.codes(focus,fps=24))
        self.assertEqual(self.codes(focus,fps=60),{"TRANSICION_ABRUPTA"})

    def test_invalid_profile(self):
        self.profile["jerarquia"]["titulo"]=[20,30]
        with self.assertRaises(ValueError): art.validate(self.profile)

    def test_no_profile_does_not_invent_identity(self):
        self.assertEqual(art.inspect(None,self.scene,dict(capas=[self.label]),(1920,1080),24),[])

if __name__=="__main__": unittest.main()
