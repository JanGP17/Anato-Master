"""Valida registro privado de intentos y resume aprendizaje operativo; no genera medios."""
import argparse
import json
import math
from pathlib import Path

TYPES = {"imagen", "animacion"}
RESULTS = {"aceptado", "rechazado", "pendiente"}

def filled(value):
    return isinstance(value, str) and bool(value.strip())

def audit(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Inventario no vacío requerido")
    seen = set()
    total = accepted = first = selected = timed = 0
    seconds = 0.0
    groups = {}
    for row in rows:
        if not isinstance(row, dict) or not all(filled(row.get(k)) for k in ("id", "cliente")) or row.get("tipo") not in TYPES:
            raise ValueError("Recurso inválido")
        key = (row["cliente"], row["id"])
        if key in seen:
            raise ValueError("Recurso duplicado")
        seen.add(key)
        attempts = row.get("intentos")
        if not isinstance(attempts, list) or not attempts:
            raise ValueError("Intentos no vacíos requeridos")
        group = groups.setdefault(row["tipo"], {"recursos": 0, "intentos": 0, "aceptados_primero": 0, "seleccionados": 0})
        group["recursos"] += 1
        for i, item in enumerate(attempts):
            if not isinstance(item, dict) or item.get("resultado") not in RESULTS or not all(filled(item.get(k)) for k in ("prompt_version", "metodo", "aprendizaje")):
                raise ValueError("Intento inválido")
            total += 1
            group["intentos"] += 1
            if item["resultado"] == "aceptado":
                if not filled(item.get("revision")) or (row["tipo"] == "animacion" and not filled(item.get("revision_movimiento"))):
                    raise ValueError("Aceptación sin registro de revisión aplicable")
                accepted += 1
                if i == 0:
                    first += 1
                    group["aceptados_primero"] += 1
            if "segundos" in item:
                s = item["segundos"]
                if isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) or s < 0:
                    raise ValueError("Tiempo medido inválido")
                timed += 1
                seconds += s
        choice = row.get("seleccionado")
        if choice is not None:
            if type(choice) is not int or not 1 <= choice <= len(attempts) or attempts[choice-1]["resultado"] != "aceptado":
                raise ValueError("Selección no aceptada")
            selected += 1
            group["seleccionados"] += 1
    return {"recursos": len(rows), "intentos": total, "intentos_aceptados": accepted,
            "recursos_aceptados_primer_intento": first, "recursos_seleccionados": selected,
            "tasa_primer_intento": first / len(rows), "intentos_con_tiempo": timed,
            "segundos_medidos": seconds if timed else None, "por_tipo": groups,
            "limite": "Registro declarado; no certifica anatomía, archivos, movimiento ni derechos."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("registro", type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(audit(json.loads(args.registro.read_text(encoding="utf-8"))), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        p.exit(2, f"Registro inválido: {exc}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
