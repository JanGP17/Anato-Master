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

if __name__=="__main__": unittest.main()
