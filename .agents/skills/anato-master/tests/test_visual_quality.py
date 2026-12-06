import sys
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import visual_quality as v


class VisualQualityTests(unittest.TestCase):
    def setUp(self):
        self.scene = dict(id="S", inicio=24, fin=48)
        self.label = dict(id="L", tipo="texto", texto="Flexión", rect=[10, 10, 100, 50],
                          tamano=52, color="#FFFFFF", color_contorno="#000000",
                          inicio=3, fin=24, entrada_frames=4)
        self.cue = dict(escena="S", tipo="narrado", texto="flexión", frame=27, fin=48)

    def codes(self, bg=None):
        return {r["codigo"] for r in v.inspect_scene(self.scene, {"capas":[self.label]}, [self.cue], bg)}

    def test_screen_fit_preserves_aspect(self):
        self.assertEqual(v.screen_fit((1920,1080),(360,800))["video"],[360,202.5])
        self.assertEqual(v.screen_fit((1080,2400),(360,800))["video"],[360,800])
        self.assertEqual(v.screen_fit((1080,1920),(360,800))["video"],[360,640])

    def test_small_portrait_text_and_edge_warning(self):
        self.label.update(rect=[0,10,500,80],tamano=24)
        rows,flags=v.screen_review(self.scene,{"capas":[self.label]},(1080,1920))
        self.assertLess(rows[0]["tamano_proyectado_px"],12)
        self.assertEqual({f["codigo"] for f in flags},{"TEXTO_PANTALLA_PEQUENA","MARGEN_VERTICAL"})

    def test_all_screen_projections(self):
        self.label.update(rect=[60,210,500,90],tamano=54)
        rows,flags=v.screen_review(self.scene,{"capas":[self.label]},(1080,2400))
        projected={tuple(p["pantalla"]):p for p in rows[0]["proyecciones"]}
        self.assertEqual(len(projected),len(v.VIEWPORTS))
        self.assertFalse(projected[(320,568)]["requiere_revision"])
        self.assertTrue(projected[(640,360)]["requiere_revision"])
        self.assertEqual(projected[(360,800)]["tamano_proyectado_px"],18)
        self.assertFalse(flags)

    def test_contrast_endpoints(self):
        self.assertAlmostEqual(v.palette_ratio("#000000", "#FFFFFF"), 21)
        self.assertAlmostEqual(v.palette_ratio("#FFFFFF", "#FFFFFF"), 1)

    def test_translucent_palette_not_certified(self):
        self.assertIsNone(v.palette_ratio("#FFFFFF80", "#000000"))

    def test_dark_static_background(self):
        self.assertEqual(self.codes(Image.new("RGB", (1920,1080), "black")), set())

    def test_light_static_background_flag(self):
        self.assertIn("CONTRASTE_FONDO_BASE", self.codes(Image.new("RGB", (1920,1080), "white")))

    def test_same_fill_and_outline(self):
        self.label["color_contorno"] = "#FFFFFF"
        self.assertIn("CONTRASTE_CONTORNO", self.codes())

    def test_small_label_and_no_entry(self):
        self.label.update(tamano=24, entrada_frames=0)
        self.assertEqual(self.codes(), {"TAMANO_TEXTO", "ENTRADA_ROTULO"})

    def test_nonpersistent_label(self):
        self.label["fin"] = 20
        self.assertIn("PERSISTENCIA_ROTULO", self.codes())

    def test_late_label(self):
        self.label["inicio"] = 5
        self.assertIn("PERSISTENCIA_ROTULO", self.codes())

    def test_unmatched_cue_is_manual(self):
        self.cue["texto"] = "Otra estructura"
        rows = v.inspect_scene(self.scene, {"capas":[self.label]}, [self.cue])
        self.assertEqual(rows[0]["codigo"], "ROTULO_NO_VINCULADO")
        self.assertEqual(rows[0]["estado"], "REVISION_MANUAL")

    def test_opaque_card_low_contrast(self):
        self.label.update(tipo="tarjeta", fondo="#FFFFFF")
        self.assertIn("CONTRASTE_TARJETA", self.codes())


if __name__ == "__main__":
    unittest.main()
