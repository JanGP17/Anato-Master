import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import animation_design as ad
import didactic_direction as dd

class AnimationDesignTests(unittest.TestCase):
    def setUp(self):
        self.script="El tejido cicatriza de manera progresiva. La persona se incorpora de la silla."
        self.scene=dict(id="A",inicio=0,fin=120,recursos=["R"],direccion_animacion=dict(
            fragmento="El tejido cicatriza de manera progresiva.",
            objetivo="Comprender el cambio tisular",
            decision="ANIMAR",justificacion="Una imagen aislada no explica la evolución",
            intervenciones=[dict(inicio=0,fin=120,accion="Revelar sucesivamente zonas con estados de reparación documentados",resultado="Distinguir los estados",recursos=["R"],verificacion="Revisar secuencia y fuentes")]))
    def test_open_technique(self):
        self.assertEqual(ad.validate(self.scene,self.script)["intervenciones"],1)
    def test_static_choice(self):
        self.scene["direccion_animacion"].update(decision="ESTATICO",intervenciones=[],justificacion="La vista fija permite comparar sin distraer")
        self.assertEqual(ad.validate(self.scene,self.script)["decision"],"ESTATICO")
    def test_fragment_required(self):
        self.scene["direccion_animacion"]["fragmento"]="Una frase que no se narró"
        with self.assertRaisesRegex(ValueError,"guion"): ad.validate(self.scene,self.script)
    def test_no_unregistered_resource_or_overrun(self):
        item=self.scene["direccion_animacion"]["intervenciones"][0]
        item["recursos"]=["OTRO"]
        with self.assertRaisesRegex(ValueError,"inventariados"): ad.validate(self.scene,self.script)
        item["recursos"]=["R"]; item["fin"]=121
        with self.assertRaisesRegex(ValueError,"fuera"): ad.validate(self.scene,self.script)
    def test_clinical_staging(self):
        self.scene["direccion_animacion"]["escenificacion"]=dict(contexto="Persona en una silla",personajes=["Persona adulta"],puesta_en_escena="Apoyo plantar, transferencia de peso y extensión",continuidad="Misma identidad y entorno",limites_clinicos="No añadir síntomas",transicion_anatomica="Enfocar región pertinente")
        self.assertTrue(ad.validate(self.scene,self.script)["escenificacion"])
        del self.scene["direccion_animacion"]["escenificacion"]["continuidad"]
        with self.assertRaisesRegex(ValueError,"incompleta"): ad.validate(self.scene,self.script)
    def test_unmatched_fragment_still_gets_design_review(self):
        report=dd.summarize([dict(escena="A",texto_narrado=self.script,animaciones_didacticas=[])],24)
        self.assertEqual(report["revision_abierta"][0]["estado"],"DISENAR_DESDE_CONTENIDO")
        self.assertEqual(report["oportunidades"],0)

if __name__=="__main__": unittest.main()
