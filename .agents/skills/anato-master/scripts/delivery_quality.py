"""Independent compressed-copy diagnostics and explicit scene review."""
import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
import anato as a
import frame_quality as f
import studio

VERSION="0.2.0"
REPORT="output/delivery_quality.json"
REVIEW="revision_compresion.json"
COPY="output/entrega_comprimida.mp4"
MASTER="output/candidato.mp4"


def ssim_values(raw,n):
    values=[float(x) for x in re.findall(r"All:([0-9.]+)",raw)]
    if len(values)!=n or any(not math.isfinite(v) or not 0<=v<=1 for v in values):
        raise ValueError("SSIM incompleto o inválido")
    return values


def difference(master,copy):
    if master.shape!=copy.shape or not master.size:
        raise ValueError("regiones no comparables")
    d=np.abs(master.astype(np.int16)-copy.astype(np.int16))
    return dict(mae=round(float(d.mean()),3),fraccion_error_32=round(float(np.mean(np.max(d,axis=-1)>32)),5))


def scene_plan(root,scenes):
    plan={}
    for s in scenes:
        layout=a.load(a.path(root,s["composicion"])) if s.get("composicion") else {"capas":[]}
        layers=layout["capas"]; camera=layout.get("camara")
        for j in f.sample_indices(s,layers,camera):
            index=s["inicio"]+j
            if index in plan: raise ValueError("escenas solapadas")
            plan[index]=(s,j,layers,camera)
    return plan


def evaluate(root):
    p=a.load(root/"proyecto.json"); fps=a.project_fps(p); canvas=a.project_canvas(p); n=p["total_frames"]
    master=a.path(root,MASTER); copy=a.path(root,COPY)
    mh,ch=a.sha(master),a.sha(copy)
    cr=a.load(root/"output/compresion.json")
    if cr.get("master_sha256")!=mh or cr.get("entrega_sha256")!=ch or cr.get("fps",a.FPS)!=fps or tuple(cr.get("canvas",(a.W,a.H)))!=canvas:
        raise ValueError("registro de compresión obsoleto")
    a.video_ok(master,n,True,fps,canvas); a.video_ok(copy,n,True,fps,canvas); a.decode(copy)
    if a.audio_hash(master)!=a.audio_hash(copy):
        raise ValueError("pista AAC alterada")
    for path in (master,copy):
        if abs(a.audio_duration(path)-n/fps)>1/fps+.05:
            raise ValueError("duración acústica incompatible")
    # Recalculate SSIM rather than trusting compression's prior log.
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(master),"-i",str(copy),
                        "-lavfi","[0:v][1:v]ssim=stats_file=ssim.log","-an","-f","null","-"],
                       cwd=tmp,check=True,capture_output=True)
        vals=ssim_values((Path(tmp)/"ssim.log").read_text(),n)
    scenes=a.load(root/"escenas.json"); plan=scene_plan(root,scenes)
    if not plan: raise ValueError("sin muestras")
    rows=[]; findings=[]
    for s in scenes:
        v=vals[s["inicio"]:s["fin"]]
        if not v: raise ValueError("escena sin SSIM")
        if min(v)<.90 or float(np.mean(v))<.96:
            findings.append(dict(escena=s["id"],codigo="SSIM_BAJO",detalle="Revisar pérdida visual; aumentar tamaño o usar máster"))
    indices=sorted(plan)
    left=f.decoded_frames(master,indices,canvas); right=f.decoded_frames(copy,indices,canvas)
    try:
        for (i,x),(j,y) in zip(left,right,strict=True):
            if i!=j: raise ValueError("muestras desalineadas")
            s,local,layers,camera=plan[i]; row=dict(escena=s["id"],frame=i,global_rgb=difference(x,y),regiones=[])
            for l in layers:
                if l["tipo"] not in ("texto","tarjeta","imagen","lupa","conector","foco"): continue
                begin,end,_=studio.interval(l,s["fin"]-s["inicio"])
                if not begin<=local<end: continue
                import scene_reflow as sr
                l=sr.shifted(l,local)
                if l["tipo"]=="conector":
                    pts=l["puntos"]; pad=5*l.get("grosor",6)+12
                    x0=max(0,min(t[0] for t in pts)-pad); y0=max(0,min(t[1] for t in pts)-pad)
                    x1=min(canvas[0],max(t[0] for t in pts)+pad+1); y1=min(canvas[1],max(t[1] for t in pts)+pad+1)
                else:
                    x0,y0,w,h=studio.rect(l["rect"],canvas); x1=x0+w; y1=y0+h
                if camera:
                    import scene_camera as sc
                    x0,y0,x1,y1=sc.region((x0,y0,x1,y1),sc.plane_pose(camera,local,sc.layer_plane(l)),canvas)
                    x0,y0=max(0,x0),max(0,y0); x1,y1=min(canvas[0],x1),min(canvas[1],y1)
                metric=difference(x[y0:y1,x0:x1],y[y0:y1,x0:x1])
                row["regiones"].append(dict(capa=l["id"],**metric))
                if metric["mae"]>8 or metric["fraccion_error_32"]>.08:
                    findings.append(dict(escena=s["id"],frame=i,capa=l["id"],codigo="DIFERENCIA_LOCAL",detalle="Inspeccionar región y legibilidad"))
            rows.append(row)
    finally:
        left.close(); right.close()
    if len(rows)!=len(indices) or a.sha(master)!=mh or a.sha(copy)!=ch:
        raise ValueError("muestras incompletas o archivos modificados")
    return dict(version=VERSION,estado="REVISION_VISUAL_REQUERIDA",master_sha256=mh,copy_sha256=ch,
                fps=fps,canvas=list(canvas),frames=n,audio_identico=True,ssim_medio=round(float(np.mean(vals)),6),
                ssim_minimo=min(vals),ssim_por_escena=[dict(escena=s["id"],medio=round(float(np.mean(vals[s["inicio"]:s["fin"]])),6),minimo=min(vals[s["inicio"]:s["fin"]])) for s in scenes],
                muestras=rows,hallazgos=findings,objetivo_mb=cr["objetivo_mb"],size_mb=round(copy.stat().st_size/1e6,3),
                limite="SSIM y diferencias RGB son heurísticas; regiones declaradas y muestras no certifican nitidez, anatomía ni percepción. Inspección audiovisual completa obligatoria.")


def prepare(root):
    a.guard_open(root)
    if (root/REVIEW).exists(): raise ValueError("revisión de copia existente; conservarla antes de otra compresión")
    report=a.load(a.path(root,REPORT))
    data=dict(master_sha256=report["master_sha256"],copy_sha256=report["copy_sha256"],report_sha256=a.sha(root/REPORT),
              escenas=[dict(escena=s["escena"],estado="PENDIENTE",responsable="",observacion="",evidencia_sha256={}) for s in report["ssim_por_escena"]])
    a.dump(root/REVIEW,data)


def verify(root):
    report=a.load(a.path(root,REPORT)); review=a.load(a.path(root,REVIEW))
    for field,rel in (("master_sha256",MASTER),("copy_sha256",COPY)):
        if report.get(field)!=a.sha(a.path(root,rel)) or review.get(field)!=report[field]: raise ValueError("copia o máster distinto de revisión")
    if review.get("report_sha256")!=a.sha(root/REPORT): raise ValueError("informe de copia modificado")
    expected={s["escena"] for s in report["ssim_por_escena"]}
    rows=review["escenas"]
    if len(rows)!=len(expected) or {s["escena"] for s in rows}!=expected: raise ValueError("revisión por escena incompleta")
    notes=set()
    for s in rows:
        if s.get("estado")!="CONFORME" or not all(a.nonempty(s.get(k)) for k in ("responsable","observacion")):
            raise ValueError("copia pendiente de revisión: "+s["escena"])
        note=" ".join(s["observacion"].casefold().split())
        if note in notes: raise ValueError("observación repetida")
        notes.add(note)
        refs=s.get("evidencia_sha256")
        if not isinstance(refs,dict) or not refs: raise ValueError("evidencia específica ausente")
        for rel,h in refs.items():
            path=a.path(root,rel)
            if path in {(root/x).resolve() for x in (REPORT,REVIEW,"output/compresion.json","output/ssim.log",MASTER,COPY)} or a.sha(path)!=h:
                raise ValueError("evidencia circular o alterada")
    return dict(estado="LISTO_PARA_REVISION_USUARIO",sha256=report["copy_sha256"],revision_sha256=a.sha(root/REVIEW))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto",type=Path); parser.add_argument("accion",choices=["evaluate","prepare","verify"])
    z=parser.parse_args(); root=z.proyecto.resolve()
    try:
        a.guard_open(root)
        if z.accion=="evaluate": a.dump(root/REPORT,evaluate(root))
        elif z.accion=="prepare": prepare(root)
        else: print(json.dumps(verify(root),ensure_ascii=False,indent=2))
        return 0
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as exc:
        print("BLOQUEADO:",exc,file=sys.stderr); return 2


if __name__=="__main__": sys.exit(main())
