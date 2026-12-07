"""Structured review records; verify provenance and coverage, never attest human perception."""
import argparse
import json
import sys
from pathlib import Path

import anato as a

VERSION = "0.1.0"
REVIEW = "revision_evidencias.json"
REPORT = "output/evidence_review.json"
DIAGNOSTICS = ("output/quality_gate.json", "output/visual_quality.json",
               "output/frame_quality.json", "output/audio_quality.json")
TOLERANCE_FRAMES = 3  # 125 ms at 24 fps

def tolerance(project):
    return a.project_fps(project)*125//1000


def diagnostic_paths(project):
    if project.get('produccion_animacion')=='trazable-v1':
        return DIAGNOSTICS+('output/contraste_contextual.json','output/produccion_animaciones.json','output/produccion_animaciones_render.json')
    return DIAGNOSTICS


def context(root):
    master = a.sha(a.path(root, "output/candidato.mp4"))
    render = a.load(root / "output/render.json")
    if render["candidate_sha256"] != master:
        raise ValueError("candidato distinto del render registrado")
    p, resources, scenes, cues = [a.load(root / f) for f in a.MANIFESTS]
    qa = a.load(root / "qa.json")
    if qa.get("candidate_sha256") != master or qa.get("input_sha256") != render["input_sha256"]:
        raise ValueError("QA obsoleta")
    diagnostics = {rel: a.sha(a.path(root, rel)) for rel in diagnostic_paths(p)}
    return master, render["input_sha256"], p, scenes, cues, qa, diagnostics


def prepare(root):
    a.guard_open(root)
    if (root / REVIEW).exists():
        raise ValueError("revisión existente; no sobrescribir")
    master, inputs, p, scenes, cues, qa, diagnostics = context(root)
    bounds = {s["id"]: [s["inicio"], s["fin"]] for s in scenes}
    data = dict(version=VERSION, candidate_sha256=master, input_sha256=inputs,
                controles=[dict(id=i, escena=sid, intervalo=bounds[sid] if sid else [0,p["total_frames"]],
                                estado="PENDIENTE", evidencia_sha256={})
                           for i,sid in a.expected_checks(scenes)],
                cues=[dict(cue=i, escena=c["escena"], texto=c["texto"], estado="PENDIENTE",
                           voz_frame=None, rotulo_frame=None, responsable="", observacion="", evidencia_sha256={})
                      for i,c in enumerate(cues) if c["tipo"]=="narrado"],
                diagnosticos=[dict(archivo=rel,sha256=h,estado="PENDIENTE",responsable="",observacion="")
                              for rel,h in diagnostics.items()])
    a.dump(root / REVIEW,data)
    return data


def evidence_map(root, mapping, expected=None):
    if not isinstance(mapping,dict) or not mapping:
        raise ValueError("faltan evidencias específicas con hash")
    if expected is not None and set(mapping)!=set(expected):
        raise ValueError("evidencias no coinciden con QA del control")
    forbidden = set(DIAGNOSTICS)|{'output/contraste_contextual.json','output/produccion_animaciones.json','output/produccion_animaciones_render.json'}|{REVIEW,REPORT,"qa.json","output/auditoria.json","output/render.json"}
    for rel,h in mapping.items():
        file=a.path(root,rel)
        if file in {(root/x).resolve() for x in forbidden}:
            raise ValueError("informe automático o revisión circular no es evidencia específica")
        if a.sha(file)!=h:
            raise ValueError("evidencia alterada: "+rel)


def indexed(rows, key):
    if not isinstance(rows,list):
        raise ValueError("lista de revisiones inválida")
    result={}
    for row in rows:
        k=key(row)
        if k in result:
            raise ValueError("revisión duplicada: "+str(k))
        result[k]=row
    return result


def verify(root):
    master, inputs, p, scenes, cues, qa, diagnostics = context(root)
    data=a.load(a.path(root,REVIEW))
    if data.get("version")!=VERSION or data.get("candidate_sha256")!=master or data.get("input_sha256")!=inputs:
        raise ValueError("revisión de evidencias corresponde a otra versión")
    expected=a.expected_checks(scenes)
    qrows=indexed(qa["checks"],lambda x:(x["id"],x["escena"]))
    reviews=indexed(data["controles"],lambda x:(x["id"],x["escena"]))
    if set(expected)!=set(qrows) or set(expected)!=set(reviews):
        raise ValueError("cobertura de controles incompleta")
    by={s["id"]:s for s in scenes}
    seen=set()
    for key, spec in expected.items():
        q,row=qrows[key],reviews[key]
        sid=key[1]
        bounds=[by[sid]["inicio"],by[sid]["fin"]] if sid is not None else [0,p["total_frames"]]
        if row.get("intervalo")!=bounds or row.get("estado")!="REVISADO":
            raise ValueError("control pendiente o intervalo incorrecto: "+str(key))
        if q.get("estado") not in ("CONFORME","NO_APLICA") or (q["estado"]=="NO_APLICA" and not spec["na_permitido"]):
            raise ValueError("QA no conforme: "+str(key))
        if not all(a.nonempty(q.get(k)) for k in ("responsable","metodo","observacion")):
            raise ValueError("QA sin responsable, método u observación: "+str(key))
        # Sharing evidence is legitimate; identical generic notes in the same scope are not.
        note=(sid," ".join(q["observacion"].casefold().split()))
        if note in seen:
            raise ValueError("observación genérica repetida en el mismo ámbito: "+str(key))
        seen.add(note)
        if q["estado"]=="CONFORME" or q.get("evidencia"):
            evidence_map(root,row.get("evidencia_sha256"),q.get("evidencia",[]))
        elif row.get("evidencia_sha256")!={}:
            raise ValueError("NO_APLICA con registro de evidencia inconsistente")
    limit=tolerance(p)
    narrated={i:c for i,c in enumerate(cues) if c["tipo"]=="narrado"}
    listened=indexed(data["cues"],lambda x:x["cue"])
    if set(narrated)!=set(listened):
        raise ValueError("cobertura de cues narrados incompleta")
    for i,c in narrated.items():
        row=listened[i]; s=by[c["escena"]]
        if (row.get("escena"),row.get("texto"),row.get("estado"))!=(c["escena"],c["texto"],"ESCUCHADO"):
            raise ValueError("cue sin escucha declarada específica: "+str(i))
        if not all(a.nonempty(row.get(k)) for k in ("responsable","observacion")):
            raise ValueError("cue sin responsable u observación: "+str(i))
        voice,label=row.get("voz_frame"),row.get("rotulo_frame")
        if any(type(f) is not int or not s["inicio"]<=f<s["fin"] for f in (voice,label)):
            raise ValueError("marcas observadas fuera de escena: "+str(i))
        if abs(voice-c["frame"])>limit or abs(voice-label)>limit:
            raise ValueError("desfase declarado excede tolerancia de revisión: "+str(i))
        evidence_map(root,row.get("evidencia_sha256"))
    reviewed=indexed(data["diagnosticos"],lambda x:x["archivo"])
    if set(reviewed)!=set(diagnostics):
        raise ValueError("cobertura de informes incompleta")
    for rel,h in diagnostics.items():
        row=reviewed[rel]
        if row.get("sha256")!=h or row.get("estado")!="REVISADO" or not all(a.nonempty(row.get(k)) for k in ("responsable","observacion")):
            raise ValueError("informe sin revisión específica o modificado: "+rel)
    return dict(version=VERSION,estado="REGISTROS_COMPLETOS",candidate_sha256=master,
                revision_sha256=a.sha(a.path(root,REVIEW)),controles=len(reviews),cues=len(listened),
                diagnosticos=len(reviewed),tolerancia_frames=limit,fps=a.project_fps(p),tolerancia_ms=125,
                limite="Verifica registros, hashes, cobertura y marcas declaradas; no prueba que se escuchó, ni certifica fonemas, anatomía, derechos o veracidad de observaciones.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto",type=Path)
    parser.add_argument("accion",choices=["prepare","verify"])
    args=parser.parse_args()
    try:
        root=args.proyecto.resolve()
        a.guard_open(root)
        if args.accion=="prepare":
            prepare(root)
        else:
            result=verify(root)
            a.dump(root/REPORT,result)
            print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (ValueError,KeyError,TypeError,OSError) as exc:
        print("BLOQUEADO:",exc,file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
