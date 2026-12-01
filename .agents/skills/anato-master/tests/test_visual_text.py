import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from visual_text import normalize, audit

class VisualText(unittest.TestCase):
    def test_bullet(self):
        self.assertEqual(normalize("Fascículo • flexión"), "Fascículo - flexión")
    def test_middle_dot(self):
        self.assertEqual(normalize("Anterolateral · flexión"), "Anterolateral - flexión")
    def test_no_spaces_bullet(self):
        self.assertEqual(normalize("LCA•LCP"), "LCA - LCP")
    def test_one_space(self):
        self.assertEqual(normalize("LCA· LCP"), "LCA - LCP")
    def test_scientific(self):
        self.assertEqual(normalize("N·m; 30°; LCA ↔ LCP"), "N·m; 30°; LCA ↔ LCP")
    def test_list_marker(self):
        self.assertEqual(normalize("• Flexión\n• Extensión"), "• Flexión\n• Extensión")
    def test_report(self):
        rows = [{"escena": "B01", "texto": "A • B"}, {"escena": "B02", "texto": "A - B"}]
        self.assertEqual(audit(rows), [{"fila": 0, "escena": "B01", "original": "A • B", "propuesta": "A - B"}])
        self.assertEqual(rows[0]["texto"], "A • B")
    def test_invalid(self):
        for rows in ([], {}, [{"escena": "", "texto": "A"}], [{"escena": "B01", "texto": 1}]):
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    audit(rows)

if __name__ == "__main__":
    unittest.main()
