"""Pre-render checks for declared Master scenes; no semantic certification."""
import argparse
import json
import sys
from pathlib import Path

import anato as a
import studio
import visual_text
from PIL import Image

VERSION = "0.10.0"
REPORT = "output/quality_gate.json"


def evaluate(root):
    project, resources, scenes, cues = [a.load(root / f) for f in a.MANIFESTS]
    findings = []
    support_reports=[]; continuity_reports=[]; reflow_reports=[]; layouts={}
    def add(code, status, detail, scene=None, layer=None):
        findings.append(dict(codigo=code, estado=status, escena=scene,
                             capa=layer, detalle=detail))
    by_scene = {s["id"]: s for s in scenes}
    for c in cues:
        if c.get("tipo") == "narrado" and c.get("metodo") not in ("ESCUCHA", "ALINEACION_REVISADA"):
            add("SYNC_DECLARADA", "BLOQUEANTE", "Cue narrado sin escucha declarada: " + str(c.get("texto")), c.get("escena"))
    for s in scenes:
        sid = s["id"]
        if not any(c.get("escena") == sid for c in cues):
            add("CUES_AUSENTES", "BLOQUEANTE", "Escena sin cues registrados", sid)
        if not s.get("composicion"):
            add("CLIP_APLANADO", "REVISION_MANUAL", "Sin capas inspeccionables: revisar clip, textos, anclas y movimiento mediante QA", sid)
            continue
        try:
            _, layout, n, _, _, warnings = studio.layout_data(root, s)
            layouts[sid]=layout
            if "reserva_composicion" in layout:
                import scene_reflow as sr
                reflow_reports.append(dict(escena=sid,**sr.reservation(layout,a.project_canvas(project))))
            for warning in warnings:
                # Existing heuristics are not objective failures in all identities.
                add("GEOMETRIA_ADVERTENCIA", "REVISION_MANUAL", warning, sid)
            import didactic_direction as dd
            load=dd.support_load(layout["capas"],n,a.project_fps(project),studio.interval,a.project_canvas(project))
            support_reports.append(dict(escena=sid,**load))
            for warning in load["hallazgos"]:
                add(warning["codigo"],"REVISION_MANUAL",warning["detalle"],sid)
            prepared=[]
            for layer in layout["capas"]:
                lid = layer["id"]
                t = layer["tipo"]
                if t in ("texto", "tarjeta"):
                    raw = layer["texto"]
                    corrected = visual_text.normalize(raw)
                    if raw != corrected:
                        add("AM-TEXT-02", "BLOQUEANTE", "Separador decorativo; propuesta: " + corrected, sid, lid)
                    editorial = visual_text.editorial_status(raw,layer.get("justificacion_aviso"))
                    if editorial:
                        status,hits=editorial
                        add("AM-TEXT-03",status,"Texto editorial: "+", ".join(hits)+"; revisar necesidad y conservar avisos obligatorios",sid,lid)
                if layer.get("rol")=="apoyo_didactico":
                    import preproduce as pre
                    fragment=pre.words(layer["fragmento_narrado"])
                    script=pre.words(pre.clean(a.path(root,project["guion"]).read_text(encoding="utf-8-sig")))
                    if not fragment or not any(script[i:i+len(fragment)]==fragment for i in range(len(script)-len(fragment)+1)):
                        add("APOYO_SIN_FRAGMENTO","BLOQUEANTE","El fragmento del apoyo no coincide con el guion definitivo",sid,lid)
                # Render the individual tile to catch overflow and empty visual layers before encoding.
                tile = studio.prep(root, layer)
                prepared.append((layer,tile))
                if "vector_animado" in layer:
                    import vector_motion as vm
                    spec=layer["vector_animado"]
                    if any(vm.render(spec,tile.size,f).getchannel("A").getextrema()[1]==0 for f in vm.sample_frames(spec)):
                        raise ValueError("estado vectorial completamente invisible; declarar intervalo o salida explícita")
                    add("VECTOR_REVISION_DINAMICA","REVISION_MANUAL","Revisar significado, forma, continuidad, superposición y anclas de geometría vectorial original",sid,lid)
                if "deformacion" in layer:
                    import didactic_deform as df
                    start,end,_=studio.interval(layer,n)
                    df.validate(layer["deformacion"],tile.size,end-start)
                    for key in layer["deformacion"]["claves"]:
                        if df.render(tile,layer["deformacion"],key["frame"]).getchannel("A").getextrema()[1]==0:
                            raise ValueError("estado de deformación invisible")
                if t in ("imagen", "lupa", "texto", "tarjeta") and tile.getchannel("A").getextrema()[1] == 0:
                    add("CAPA_INVISIBLE", "BLOQUEANTE", "Capa completamente transparente", sid, lid)
                if t in ("imagen", "lupa"):
                    with Image.open(a.path(root, layer["archivo"])) as im:
                        if t == "lupa":
                            x, y, w, h = layer["crop"]
                            im = im.crop((x, y, x+w, y+h))
                        if im.convert("RGBA").getchannel("A").getextrema()[1] == 0:
                            add("RECURSO_INVISIBLE", "BLOQUEANTE", "Imagen o recorte completamente transparente", sid, lid)
            import didactic_motion as dm
            dm.check_scene_bounds(prepared,n,studio.interval)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            add("COMPOSICION_INVALIDA", "BLOQUEANTE", str(exc), sid)
    import scene_continuity as continuity
    for index,s in enumerate(scenes):
        current=layouts.get(s["id"])
        if current is None: continue
        previous_scene=scenes[index-1] if index else None
        previous=layouts.get(previous_scene["id"]) if previous_scene else None
        try:
            report=continuity.boundary(root,previous_scene,previous,s,current,a.project_canvas(project),studio)
            continuity_reports.append(report)
            if report["estado"]=="SIN_CONTRATO" and report["candidatos"]:
                add("CONTINUIDAD_POR_REVISAR","REVISION_MANUAL","Recurso compartido entre escenas: revisar continuidad o justificar nuevo encuadre",s["id"])
        except (ValueError,KeyError,TypeError,OSError) as exc:
            add("CONTINUIDAD_INVALIDA","BLOQUEANTE",str(exc),s["id"])
    for r in resources:
        if not r.get("mascara"):
            continue
        try:
            with Image.open(a.path(root, r["mascara"])) as im:
                mask = im.convert("RGBA").getchannel("A") if ("A" in im.getbands() or "transparency" in im.info) else im.convert("L")
                if mask.getextrema()[1] == 0:
                    add("MASCARA_VACIA", "BLOQUEANTE", "Máscara explícita totalmente vacía: " + r["id"])
        except (ValueError, KeyError, TypeError, OSError) as exc:
            add("MASCARA_INVALIDA", "BLOQUEANTE", str(exc))
    blockers = sum(f["estado"] == "BLOQUEANTE" for f in findings)
    review = len(findings) - blockers
    return dict(version=VERSION, estado="BLOQUEADO" if blockers else "SIN_BLOQUEOS_AUTOMATICOS",
                bloqueantes=blockers, revision_manual=review, hallazgos=findings,apoyos=support_reports,continuidad=continuity_reports,redistribucion=reflow_reports,
                limite="No certifica anatomía, anclas, contraste real, persistencia, movimiento, textos incrustados ni escucha. QA integral sigue siendo obligatoria.")


def run(root):
    a.guard_open(root)
    result = evaluate(root)
    a.dump(root / REPORT, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["bloqueantes"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto", type=Path)
    args = parser.parse_args()
    try:
        return run(args.proyecto.resolve())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("BLOQUEADO:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
