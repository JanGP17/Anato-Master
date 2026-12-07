import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import animation_production as ap

class ProductionBindingTests(unittest.TestCase):
    def test_title_fade_not_explanation(self):
        self.assertFalse(ap.dynamic(dict(tipo="texto",entrada_frames=8),24,0,24))
    def test_native_movement_only_in_relevant_window(self):
        l=dict(tipo="imagen",movimiento=dict(claves=[dict(frame=0,angulo=0),dict(frame=12,angulo=45)]))
        self.assertTrue(ap.dynamic(l,48,0,12))
        self.assertFalse(ap.dynamic(l,48,20,40))
    def test_unchanged_keys_not_motion(self):
        l=dict(tipo="imagen",estado_opacidad=[dict(frame=0,opacidad=1),dict(frame=12,opacidad=1)])
        self.assertFalse(ap.dynamic(l,24,0,24))
    def test_vector_change(self):
        l=dict(tipo="imagen",vector_animado=dict(formas=[dict(claves=[dict(frame=0,puntos=[[0,0]]),dict(frame=12,puntos=[[2,0]])])]))
        self.assertTrue(ap.dynamic(l,24,0,24))
    def test_scene_relative_reflow(self):
        l=dict(tipo="imagen",inicio=12,redistribucion=dict(claves=[dict(frame=0,dx=0),dict(frame=20,dx=30)]))
        self.assertTrue(ap.dynamic(l,48,12,20))
        self.assertFalse(ap.dynamic(l,48,25,45))
    def test_flow_outside_interval(self):
        l=dict(tipo="conector",marcador="flujo",flujo=dict(cantidad=2,intervalo_frames=4,transito_frames=8))
        self.assertTrue(ap.dynamic(l,48,0,12))
        self.assertFalse(ap.dynamic(l,48,20,48))

if __name__=="__main__":unittest.main()
