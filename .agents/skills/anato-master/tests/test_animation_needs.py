import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import animation_needs as an
import animation_design as ad

class AnimationNeedsTests(unittest.TestCase):
    def scan(self,text):
        words=an.WORD.findall(text)
        return an.scan(text,0,[i*12 for i in range(len(words)+1)],0,len(words)*12,24,"ESTIMADA","A")
    def test_action_context_across_sentence(self):
        rows=self.scan("Una persona presenta dolor. Al subir escaleras cambia su postura.")
        self.assertEqual(rows[1]["prioridad"],"ALTA_CANDIDATA")
        self.assertIn("ACCION_EN_CONTEXTO_HUMANO",rows[1]["senales"])
    def test_process_not_known_animation_template(self):
        rows=self.scan("A medida que cicatriza, se reduce el espacio.")
        self.assertEqual(rows[0]["prioridad"],"ALTA_CANDIDATA")
    def test_static_and_unmatched_review(self):
        rows=self.scan("El húmero es un hueso largo. La epífisis distal.")
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r["estado"]=="DECISION_SEMANTICA_PENDIENTE" for r in rows))
        self.assertEqual(rows[0]["prioridad"],"ANALISIS_ABIERTO")
    def test_negation_is_not_positive_instruction(self):
        rows=self.scan("La señal no se transmite porque se bloquea el conducto.")
        self.assertIn("NEGACION_O_INHIBICION",rows[0]["senales"])
    def fixture(self):
        script="El tejido cambia. La región está delimitada."
        item=dict(inicio=0,fin=24,accion="Mostrar la evolución del tejido",resultado="Comprender el cambio",recursos=["R"],verificacion="Revisar secuencia")
        needs=[dict(fragmento="El tejido cambia.",inicio=0,fin=24,nivel="IMPRESCINDIBLE",razon="Evolución",intervenciones=[0]),dict(fragmento="La región está delimitada.",inicio=24,fin=48,nivel="ESTATICA",razon="Vista fija suficiente",intervenciones=[])]
        scene=dict(id="A",inicio=0,fin=48,recursos=["R"],direccion_animacion=dict(fragmento=script,objetivo="Cambio y localización",decision="ANIMAR",justificacion="Movimiento significativo",intervenciones=[item],necesidades=needs))
        return script,scene
    def test_essential_job(self):
        script,s=self.fixture()
        jobs=ad.verify_coverage([s],script,(320,240))
        self.assertEqual(len(jobs),1)
        self.assertEqual((jobs[0]["inicio"],jobs[0]["fin"]),(0,24))
        s["direccion_animacion"]["necesidades"][0]["intervenciones"]=[]
        with self.assertRaisesRegex(ValueError,"imprescindible"): ad.verify_coverage([s],script,(320,240))
    def test_missing_fragment_rejected(self):
        script,s=self.fixture(); s["direccion_animacion"]["necesidades"].pop()
        with self.assertRaisesRegex(ValueError,"omite"): ad.verify_coverage([s],script,(320,240))
    def test_full_script_coverage(self):
        script,s=self.fixture()
        with self.assertRaisesRegex(ValueError,"guion completo"): ad.verify_coverage([s],script+" Otra frase.",(320,240))
    def test_actual_samples_detect_static_or_changed(self):
        script,s=self.fixture(); jobs=ad.verify_coverage([s],script,(320,240))
        def static(candidate,indices,canvas):
            for i in indices: yield i,np.zeros((240,320,3),dtype=np.uint8)
        def changing(candidate,indices,canvas):
            for i in indices:
                im=np.zeros((240,320,3),dtype=np.uint8); im[20:80,i:i+80]=255
                yield i,im
        self.assertEqual(ad.probe_moments(jobs,static,None,(320,240))[0]["estado"],"SIN_CAMBIO_MEDIBLE_REVISAR")
        self.assertEqual(ad.probe_moments(jobs,changing,None,(320,240))[0]["estado"],"CAMBIO_VISUAL_OBSERVADO")

if __name__=="__main__": unittest.main()
