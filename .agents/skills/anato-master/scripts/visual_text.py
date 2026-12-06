"""Control de separadores en textos declarados para pantalla; no analiza píxeles."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

# No sustituir listas al principio de línea, unidades N·m ni abreviaturas.
SEPARATOR = re.compile(r"(?<=\S)(?:[ \t]*•[ \t]*|[ \t]+·[ \t]*|[ \t]*·[ \t]+)(?=\S)")

def normalize(text):
    if not isinstance(text, str):
        raise ValueError("El texto debe ser una cadena")
    return SEPARATOR.sub(" - ", text)

# Only editorial/process phrasing, not scientific uncertainty or clinical terminology.
EDITORIAL = (
    r"\b(?:reconstruccion|imagen|ilustracion|representacion|modelo)\s+(?:generad[ao]|cread[ao]|realizad[ao]|reconstruid[ao])\s+(?:con|por|mediante)\s+(?:ia|inteligencia artificial)\b",
    r"\b(?:reconstruccion|imagen|ilustracion|representacion|modelo)\s+(?:con|por|mediante)\s+(?:ia|inteligencia artificial)\b",
    r"\bcaso(?:\s+clinico)?\s+(?:no real|inventado|ficticio|simulado|hipotetico)\b",
    r"\b(?:imagen|ilustracion|representacion)\s+(?:generada|creada|realizada)\s+para\s+fines\s+(?:educativos|didacticos|ilustrativos)\b",
    r"\b(?:esquema|bosquejo|representacion)\s+(?:de|del)\b",
)
def editorial_findings(text):
    if not isinstance(text,str): raise ValueError("El texto debe ser una cadena")
    plain=" ".join("".join(c for c in unicodedata.normalize("NFD",text.casefold()) if unicodedata.category(c)!="Mn").split())
    return [m.group(0) for pattern in EDITORIAL for m in re.finditer(pattern,plain)]

def editorial_status(text, reason=None):
    hits=editorial_findings(text)
    if not hits: return None
    # Explicit, nonempty justification triggers manual review, not automatic approval.
    return ("REVISION_MANUAL" if isinstance(reason,str) and reason.strip() else "BLOQUEANTE",hits)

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
        review=editorial_status(text,row.get("justificacion_aviso"))
        if review:
            status,hits=review
            findings.append({"fila":i,"escena":row["escena"],"original":text,"codigo":"AM-TEXT-03","estado":status,"coincidencias":hits,"propuesta":"Revisar necesidad; preferir término anatómico directo. Conservar avisos necesarios."})
    return findings

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventario", type=Path)
    args = parser.parse_args()
    try:
        rows = json.loads(args.inventario.read_text(encoding="utf-8"))
        findings = audit(rows)
        print(json.dumps({"estado": "CORREGIR" if findings else "SIN_HALLAZGOS_TEXTUALES",
                          "filas": len(rows), "hallazgos": findings,
                          "limite": "Solo inventario declarado; inspeccionar textos incrustados y gráficos."},
                         ensure_ascii=False, indent=2))
        return 1 if findings else 0
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Inventario inválido: {exc}\n")

if __name__ == "__main__":
    raise SystemExit(main())
