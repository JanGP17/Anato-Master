import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import anato as a
import quality_gate as q


class QualityGateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.scene = dict(id="S", inicio=0, fin=24, composicion="capas.json")
        self.cue = dict(escena="S", tipo="narrado", metodo="ESCUCHA", texto="Flexión")
        self.layers = [dict(id="L", tipo="texto", texto="Flexión")]
        self.resources = []

    def evaluate(self, warnings=(), error=None, alpha=255):
        for name, data in zip(a.MANIFESTS, [{}, self.resources, [self.scene], [self.cue] if self.cue else []]):
            a.dump(self.root / name, data)
        tile = Image.new("RGBA", (10, 10), (255, 255, 255, alpha))
        with patch.object(q.studio, "layout_data", return_value=({}, {"capas": self.layers}, 24, set(), "fixture", warnings), side_effect=error), patch.object(q.studio, "prep", return_value=tile):
            return q.evaluate(self.root)

    def test_scientific_notation_preserved(self):
        self.layers[0]["texto"] = "N·m; 30°"
        r = self.evaluate()
        self.assertEqual(r["estado"], "SIN_BLOQUEOS_AUTOMATICOS")
        self.assertEqual(r["bloqueantes"], 0)

    def test_decorative_separator_blocked(self):
        self.layers[0]["texto"] = "Flexión • extensión"
        r = self.evaluate()
        self.assertEqual(r["estado"], "BLOQUEADO")
        self.assertEqual(r["hallazgos"][0]["codigo"], "AM-TEXT-02")
        self.assertEqual(r["hallazgos"][0]["capa"], "L")
        self.assertEqual(self.layers[0]["texto"], "Flexión • extensión")

    def test_editorial_text_blocks_render(self):
        self.layers[0]["texto"]="Reconstrucción con IA"
        r=self.evaluate()
        self.assertEqual(r["estado"],"BLOQUEADO")
        self.assertEqual(r["hallazgos"][0]["codigo"],"AM-TEXT-03")

    def test_justified_notice_requires_review(self):
        self.layers[0].update(texto="Caso clínico hipotético",justificacion_aviso="Evitar atribuirlo a paciente real")
        r=self.evaluate()
        self.assertEqual(r["bloqueantes"],0)
        self.assertEqual(r["revision_manual"],1)

    def test_empty_tile_blocked(self):
        self.assertEqual(self.evaluate(alpha=0)["hallazgos"][0]["codigo"], "CAPA_INVISIBLE")

    def test_invalid_layout_blocked(self):
        r = self.evaluate(error=ValueError("cruce de conectores"))
        self.assertEqual(r["hallazgos"][0]["codigo"], "COMPOSICION_INVALIDA")
        self.assertEqual(r["estado"], "BLOQUEADO")

    def test_warning_not_certified(self):
        r = self.evaluate(warnings=["texto pequeño"])
        self.assertEqual(r["revision_manual"], 1)
        self.assertEqual(r["hallazgos"][0]["estado"], "REVISION_MANUAL")
        self.assertEqual(r["bloqueantes"], 0)

    def test_estimated_cue_blocked(self):
        self.cue["metodo"] = "ESTIMADA"
        self.assertEqual(self.evaluate()["hallazgos"][0]["codigo"], "SYNC_DECLARADA")

    def test_missing_cues_blocked(self):
        self.cue = None
        self.assertEqual(self.evaluate()["hallazgos"][0]["codigo"], "CUES_AUSENTES")

    def test_flat_clip_requires_manual_review(self):
        self.scene.pop("composicion")
        r = self.evaluate()
        self.assertEqual(r["hallazgos"][0]["codigo"], "CLIP_APLANADO")
        self.assertEqual(r["revision_manual"], 1)

    def test_empty_explicit_mask_blocked(self):
        Image.new("L", (10, 10), 0).save(self.root / "mask.png")
        self.resources = [{"id": "R", "mascara": "mask.png"}]
        self.assertEqual(self.evaluate()["hallazgos"][0]["codigo"], "MASCARA_VACIA")

    def test_transparent_crop_blocked_even_if_lupa_border_exists(self):
        Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(self.root / "empty.png")
        self.layers = [dict(id="L", tipo="lupa", archivo="empty.png", crop=[0, 0, 10, 10])]
        self.assertEqual(self.evaluate()["hallazgos"][0]["codigo"], "RECURSO_INVISIBLE")


if __name__ == "__main__":
    unittest.main()
