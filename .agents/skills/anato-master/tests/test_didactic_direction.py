import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import didactic_direction as dd
import studio as st

class DidacticDirection(unittest.TestCase):
    def propose(self,text,fps=24):
        count=len(dd.WORD.findall(text))
        return dd.opportunities(text,0,[i*fps//2 for i in range(count+1)],0,count*fps//2,fps,"PROPORCIONAL_ESTIMADO")

    def test_static_terms_do_not_force_animation(self):
        self.assertEqual(self.propose("El nervio facial. La arteria femoral."),[])

    def test_prioritized_processes_and_exact_fragments(self):
        rows=self.propose("La sangre fluye hacia la cavidad. Durante la flexión cambia la posición de la articulación.")
        self.assertEqual([r["tipo"] for r in rows],["flujo","movimiento"])
        self.assertTrue(all(r["prioridad"]=="ALTA" for r in rows))
        self.assertEqual(rows[0]["fragmento"],"La sangre fluye hacia la cavidad.")
        self.assertEqual(rows[1]["inicio_propuesto"],72)
        self.assertTrue(all(r["estado"]=="PROPUESTA_NO_APROBADA" for r in rows))

    def test_negation_and_short_mentions_require_review(self):
        self.assertEqual(self.propose("No circula sangre por esta vía.")[0]["prioridad"],"REVISAR")
        self.assertTrue(self.propose("No circula sangre por esta vía.")[0]["negacion_o_inhibicion"])
        self.assertEqual(self.propose("Flexión.")[0]["prioridad"],"REVISAR")

    def test_secondary_role_and_evidence(self):
        main=dict(id="A",tipo="imagen",archivo="fixture.png",rect=[100,100,600,600],entrada_frames=4)
        pulse=dict(id="P",tipo="conector",puntos=[[150,150],[500,500]],marcador="pulso",rol="apoyo_didactico",objetivo_principal="A",motivo_didactico="Mostrar dirección",fragmento_narrado="Fluye hacia abajo",evidencia_didactica="fuente.txt",inicio=4,fin=48,entrada_frames=30,salida_frames=10)
        errs,warnings=st.inspect_layout(dict(capas=[main,pulse]),48)
        self.assertFalse(errs)
        self.assertTrue(any("utilidad didáctica" in w for w in warnings))
        bad=dict(pulse,objetivo_principal="no")
        self.assertTrue(st.inspect_layout(dict(capas=[main,bad]),48)[0])
        bad=dict(pulse,fragmento_narrado="")
        self.assertTrue(st.inspect_layout(dict(capas=[main,bad]),48)[0])

    def test_pulse_moves_without_persistent_line(self):
        layer=dict(tipo="conector",puntos=[[30,60],[230,60]],marcador="pulso",grosor=6,color="#65E1F7")
        first=Image.new("RGBA",(260,120)); second=first.copy()
        st.draw_connector(first,layer,.25)
        st.draw_connector(second,layer,.75)
        self.assertGreater(first.getpixel((80,60))[3],200)
        self.assertEqual(first.getpixel((180,60))[3],0)
        self.assertGreater(second.getpixel((180,60))[3],200)
        self.assertEqual(second.getpixel((80,60))[3],0)
        self.assertEqual(second.getpixel((30,60))[3],0)

class DirectionAgendaTests(unittest.TestCase):
    def row(self,a,b,score=8,priority="ALTA",negated=False):
        return dict(escena="B",fragmento="Proceso",tipo="movimiento",inicio_propuesto=a,fin_propuesto=b,puntuacion=score,prioridad=priority,negacion_o_inhibicion=negated,metodo_temporal="PROPORCIONAL_ESTIMADO")

    def test_global_selection_prefers_combined_value(self):
        rows=[self.row(0,48,8),self.row(0,108,9),self.row(54,108,8)]
        agenda=dd.select_supports(rows,24)
        self.assertEqual(agenda["seleccionados"],2)
        self.assertEqual([r["indice"] for r in agenda["intervalos"] if r["decision"]=="PROPONER_APOYO"],[0,2])
        self.assertEqual([(r["inicio"],r["fin"]) for r in agenda["intervalos"]],[(0,48),(0,108),(54,108)])

    def test_no_forced_quota_or_negated_selection(self):
        rows=[self.row(0,60,9,negated=True),self.row(70,90,9),self.row(100,160,6,"REVISAR")]
        self.assertEqual(dd.select_supports(rows,24)["seleccionados"],0)
        self.assertEqual(dd.select_supports([],24)["intervalos"],[])

    def test_gap_scales_with_fps(self):
        rows=[self.row(0,120),self.row(130,250)]
        self.assertEqual(dd.select_supports(rows,60)["seleccionados"],1)
        self.assertEqual(dd.select_supports(rows,60)["separacion_preventiva_frames"],15)

    def layer(self,id,start,end,group=None,fragment="Proceso"):
        l=dict(id=id,tipo="imagen",rol="apoyo_didactico",objetivo_principal="main",fragmento_narrado=fragment,inicio=start,fin=end)
        if group is not None: l["grupo_didactico"]=group
        return l

    def test_coordinated_group_counts_as_one(self):
        layers=[self.layer("a",0,40,"g"),self.layer("b",10,60,"g")]
        report=dd.support_load(layers,100,24,st.interval,(1920,1080))
        self.assertEqual(len(report["grupos"]),1)
        self.assertEqual(report["ocupacion_frames"],60)
        self.assertFalse(report["hallazgos"])

    def test_independent_overlap_and_continuous_support(self):
        layers=[self.layer("a",0,70),self.layer("b",60,90)]
        report=dd.support_load(layers,100,24,st.interval,(1920,1080))
        self.assertEqual(report["ocupacion_frames"],90)
        self.assertEqual({x["codigo"] for x in report["hallazgos"]},{"APOYOS_COMPITEN","APOYO_CASI_CONTINUO"})

    def test_group_does_not_hide_internal_gaps(self):
        layers=[self.layer("a",0,20,"g"),self.layer("b",70,90,"g"),self.layer("c",30,60)]
        report=dd.support_load(layers,100,24,st.interval,(1080,1920))
        self.assertEqual(report["ocupacion_frames"],70)
        self.assertFalse(report["hallazgos"])

    def test_group_cannot_mix_unrelated_fragments(self):
        layers=[self.layer("a",0,40,"g"),self.layer("b",10,60,"g","Otro proceso")]
        with self.assertRaisesRegex(ValueError,"fragmentos"): dd.support_load(layers,100,24,st.interval,(1080,1920))

if __name__=="__main__": unittest.main()

