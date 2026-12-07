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

    def test_context_crosses_scene_boundaries(self):
        text="Al subir escaleras cambia su postura."
        n=len(an.WORD.findall(text))
        rows=an.scan(text,0,[i*12 for i in range(n+1)],0,n*12,24,"ESTIMADA","B","Una persona presenta molestias.")
        self.assertEqual(rows[0]["prioridad"],"ALTA_CANDIDATA")
        self.assertIn("ACCION_EN_CONTEXTO_HUMANO",rows[0]["senales"])
        self.assertEqual(rows[0]["palabra_fin"],n)

    def test_context_neighbors_include_different_scenes(self):
        first=self.scan("Una persona presenta molestias.")
        second=self.scan("Esto modifica su postura.")
        second[0].update(id="B:1",escena="B")
        report=an.report([dict(necesidades_animacion=first),dict(necesidades_animacion=second)])
        self.assertEqual(report["fragmentos"][0]["contexto_siguiente"][0]["escena"],"B")
        self.assertEqual(report["fragmentos"][1]["contexto_anterior"][0]["escena"],"A")
        self.assertIn("REFERENCIA_AL_CONTEXTO",report["fragmentos"][1]["senales"])

    def test_conditional_and_negated_statement_not_forced(self):
        rows=self.scan("Si se bloquea el paso, la señal no se transmite.")
        self.assertIn("CONDICION_O_CONTRASTE",rows[0]["senales"])
        self.assertIn("NEGACION_O_INHIBICION",rows[0]["senales"])
        self.assertEqual(rows[0]["estado"],"DECISION_SEMANTICA_PENDIENTE")

    def test_priority_review_across_different_cuts(self):
        rows=self.scan("Una persona sube escaleras. Esto cambia su postura.")
        scenes=[dict(id="X",direccion_animacion=dict(necesidades=[
            dict(fragmento="Una persona",nivel="ESTATICA",razon="Introducción"),
            dict(fragmento="sube escaleras. Esto cambia su postura.",nivel="COMPLEMENTARIA",razon="Revisar representación")]))]
        audited=an.review_decisions(rows,scenes)
        self.assertEqual(audited[0]["estado"],"RECONSIDERAR_PRIORIDAD")
        self.assertEqual(len(audited[0]["decisiones"]),2)
        scenes[0]["direccion_animacion"]["necesidades"][1]["nivel"]="IMPRESCINDIBLE"
        self.assertEqual(an.review_decisions(rows,scenes)[0]["estado"],"DECISION_REGISTRADA")

    def test_incomplete_scan_rejected(self):
        rows=self.scan("El tejido cambia. La región está delimitada.")
        script,scene=self.fixture()
        with self.assertRaisesRegex(ValueError,"no cubre"): an.review_decisions(rows[:1],[scene])

    def test_decimal_and_punctuation_word_coverage(self):
        text="La distancia es 2.5 mm; ¿qué cambia? Nada."
        rows=self.scan(text)
        self.assertEqual(rows[-1]["palabra_fin"],len(an.WORD.findall(text)))
        self.assertTrue(all(a["palabra_fin"]==b["palabra_inicio"] for a,b in zip(rows,rows[1:])))

if __name__=="__main__": unittest.main()
