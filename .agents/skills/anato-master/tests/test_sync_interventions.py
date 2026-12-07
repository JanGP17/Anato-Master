import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import sync_interventions as si
from syncav import occurrence

class InterventionTests(unittest.TestCase):
    def setUp(self):
        self.scene=dict(id="B",inicio=24,fin=144)
        self.marks=[("cambio",2.,2.3),("de",2.4,2.5),("forma",2.6,3.)]
        self.layer=dict(id="M",tipo="imagen",inicio=12,fin=112,entrada_frames=12,
                        deformacion=dict(claves=[dict(frame=0),dict(frame=12)]),
                        redistribucion=dict(claves=[dict(frame=0),dict(frame=24)]))
        self.layout=dict(capas=[self.layer],camara=dict(claves=[dict(frame=0),dict(frame=24)]))
        self.item=dict(escena="B",evento="deformacion",capa="M",clave=1,frase="cambio de forma",referencia="inicio")
    def evaluate(self,items=None,sounds=None):
        return si.evaluate([self.scene],{"B":self.layout},self.marks,items if items is not None else [self.item],sounds or {},24,occurrence)
    def test_relative_mesh_key_exact(self):
        rows,errors=self.evaluate()
        self.assertEqual(rows[0]["frame_real"],48)
        self.assertEqual(rows[0]["desfase_ms"],0)
        self.assertFalse(errors)
    def test_desfase_blocks(self):
        self.layer["deformacion"]["claves"][1]["frame"]=24
        rows,errors=self.evaluate()
        self.assertEqual(rows[0]["desfase_ms"],500)
        self.assertTrue(errors)
    def test_scene_keys_not_layer_relative(self):
        items=[dict(self.item,evento="redistribucion"),dict(escena="B",evento="camara",clave=1,frase="cambio de forma",referencia="inicio")]
        self.assertFalse(self.evaluate(items)[1])
    def test_sound_event_checked(self):
        event=dict(escena="B",evento="sonido",cue=4,frase="cambio de forma",referencia="inicio")
        self.assertFalse(self.evaluate([event],{4:48})[1])
        self.assertTrue(self.evaluate([event],{4:60})[1])
        with self.assertRaises(ValueError): self.evaluate([event])
    def test_offset_requires_reason_and_quantizes(self):
        self.item["offset_ms"]=500
        with self.assertRaises(ValueError): self.evaluate()
        self.item["motivo"]="Mostrar estado al terminar la explicación"
        self.layer["deformacion"]["claves"][1]["frame"]=24
        self.assertFalse(self.evaluate()[1])
    def test_flow_end_and_ambiguous_occurrence(self):
        self.layer.update(marcador="flujo",flujo=dict(cantidad=2,intervalo_frames=4,transito_frames=10))
        self.item.update(evento="flujo_fin")
        self.item.pop("clave")
        self.assertEqual(si.event_frame(self.scene,self.layout,self.item,{}),48)
        self.marks+= [("cambio",4.,4.2),("de",4.3,4.4),("forma",4.5,4.8)]
        with self.assertRaises(ValueError): self.evaluate()
        self.item["ocurrencia"]=1
        self.assertFalse(self.evaluate()[1])
if __name__=="__main__": unittest.main()
