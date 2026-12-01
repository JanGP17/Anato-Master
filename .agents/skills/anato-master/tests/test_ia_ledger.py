import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ia_ledger import audit

def attempt(result="aceptado", **kw):
    return {"prompt_version":"v1", "metodo":"sintetico", "resultado":result, "aprendizaje":"fixture", "revision":"fixture", **kw}

def resource(kind="imagen", attempts=None, selected=1):
    return {"id":"R1", "cliente":"fixture", "tipo":kind, "intentos":attempts if attempts is not None else [attempt()], "seleccionado":selected}

class IALedger(unittest.TestCase):
    def test_first(self):
        r = audit([resource()])
        self.assertEqual(r["tasa_primer_intento"],1)
        self.assertIsNone(r["segundos_medidos"])
    def test_retry(self):
        r = audit([resource(attempts=[attempt("rechazado", segundos=3),attempt(segundos=5)], selected=2)])
        self.assertEqual((r["intentos"],r["tasa_primer_intento"],r["segundos_medidos"]),(2,0,8))
    def test_rejected(self):
        with self.assertRaises(ValueError): audit([resource(attempts=[attempt("rechazado")])])
    def test_animation(self):
        with self.assertRaises(ValueError): audit([resource("animacion")])
        self.assertEqual(audit([resource("animacion",[attempt(revision_movimiento="fixture")])])["recursos_seleccionados"],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): audit([resource(),resource()])
    def test_time(self):
        for value in (-1, True, float("inf"), "5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit([resource(attempts=[attempt(segundos=value)])])
    def test_pending(self):
        self.assertEqual(audit([resource(attempts=[attempt("pendiente")],selected=None)])["recursos_seleccionados"],0)
    def test_invalid(self):
        for data in ([],{},[resource(selected=True)],[resource(attempts=[])]):
            with self.subTest(data=data), self.assertRaises(ValueError): audit(data)

if __name__ == "__main__":
    unittest.main()
