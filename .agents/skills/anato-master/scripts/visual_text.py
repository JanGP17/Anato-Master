"""Control de separadores en textos declarados para pantalla; no analiza píxeles."""
import argparse
import json
import re
from pathlib import Path

# No sustituir listas al principio de línea, unidades N·m ni abreviaturas.
SEPARATOR = re.compile(r"(?<=\S)(?:[ \t]*•[ \t]*|[ \t]+·[ \t]*|[ \t]*·[ \t]+)(?=\S)")

def normalize(text):
    if not isinstance(text, str):
        raise ValueError("El texto debe ser una cadena")
    return SEPARATOR.sub(" - ", text)

def audit(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Se requiere inventario no vacío de textos visibles")
    findings = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("escena"), str) or not row["escena"].strip():
            raise ValueError(f"Escena inválida en fila {i}")
        text = row.get("texto")
        corrected = normalize(text)
        if corrected != text:
            findings.append({"fila": i, "escena": row["escena"], "original": text, "propuesta": corrected})
    return findings

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventario", type=Path)
    args = parser.parse_args()
    try:
        rows = json.loads(args.inventario.read_text(encoding="utf-8"))
        findings = audit(rows)
        print(json.dumps({"estado": "CORREGIR" if findings else "SIN_SEPARADORES_DETECTADOS",
                          "filas": len(rows), "hallazgos": findings,
                          "limite": "Solo inventario declarado; inspeccionar textos incrustados y gráficos."},
                         ensure_ascii=False, indent=2))
        return 1 if findings else 0
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Inventario inválido: {exc}\n")

if __name__ == "__main__":
    raise SystemExit(main())
