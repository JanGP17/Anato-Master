"""Production traceability for essential interventions, not a semantic generator."""
import argparse,sys,subprocess
from pathlib import Path
import anato as a
import animation_design as ad
import preproduce as pre
import studio as st

VERSION="0.1.0"
REPORT="output/produccion_animaciones.json"
FINAL="output/produccion_animaciones_render.json"

def change_keys(keys,lo,hi,base=0):
    for x,y in zip(keys,keys[1:]):
        if max(lo,base+x["frame"])<min(hi,base+y["frame"]+1) and {k:v for k,v in x.items() if k!="frame"}!={k:v for k,v in y.items() if k!="frame"}:
            return True
    return False

def dynamic(layer,n,lo,hi):
    s,e,d=st.interval(layer,n)
    lo=max(lo,s);hi=min(hi,e)
    if hi-lo<2:return False
    if layer.get("marcador")=="flujo":
        spec=layer["flujo"]; end=s+(spec["cantidad"]-1)*spec["intervalo_frames"]+spec["transito_frames"]
        if max(lo,s)<min(hi,end):return True
    if layer.get("marcador")=="pulso" and d>1 and lo<s+d:return True
    for key in ("movimiento","deformacion","redistribucion","estado_opacidad"):
        if key in layer:
            value=layer[key]; keys=value if isinstance(value,list) else value["claves"]
            if change_keys(keys,lo,hi,0 if key=="redistribucion" else s):return True
    if "vector_animado" in layer:
        if any(change_keys(x["claves"],lo,hi,s) for x in layer["vector_animado"]["formas"]):return True
    # A title fade or decorative entrance is not sufficient evidence of an explanatory action.
    return False

def evaluate(root):
    p,resources,scenes,cues=[a.load(root/f) for f in a.MANIFESTS]
    strict=p.get("produccion_animacion")=="trazable-v1"
    if p.get("protocolo_animacion")!="abierto-v2":raise ValueError("se requiere protocolo abierto-v2")
    if p.get("produccion_animacion") not in (None,"trazable-v1"):raise ValueError("protocolo de realización desconocido")
    script=pre.clean(a.path(root,p["guion"]).read_text(encoding="utf-8-sig"))
    jobs=ad.verify_coverage(scenes,script,a.project_canvas(p))
    inventory={r["id"]:r for r in resources}; by={s["id"]:s for s in scenes}
    rows=[]; bindings={}
    for s in scenes:
        entries=s.get("realizaciones",[])
        if not isinstance(entries,list):raise ValueError("realizaciones inválidas")
        for b in entries:
            if not isinstance(b,dict) or set(b) not in ({"intervencion","capas"},{"intervencion","clip","procedencia"}):
                raise ValueError("realización inválida")
            i=b["intervencion"]; count=len(s["direccion_animacion"]["intervenciones"])
            if type(i) is not int or not 0<=i<count or (s["id"],i) in bindings:raise ValueError("realización duplicada o fuera de alcance")
            bindings[s["id"],i]=b
    for job in jobs:
        s=by[job["escena"]]; i=job["intervencion"]; item=s["direccion_animacion"]["intervenciones"][i]; b=bindings.get((s["id"],i))
        lo=job["inicio"]-s["inicio"];hi=job["fin"]-s["inicio"];n=s["fin"]-s["inicio"]
        row=dict(job,recursos=item["recursos"],estado="PENDIENTE_REALIZACION",archivos={},capas=[],motivo="")
        try:
            if not b:raise ValueError("vincular intervención a capas dinámicas o clip producido")
            if "capas" in b:
                if not s.get("composicion"):raise ValueError("falta composición nativa")
                layout=a.load(a.path(root,s["composicion"])); layers={l["id"]:l for l in layout["capas"]}
                ids=b["capas"]
                if not isinstance(ids,list) or not ids or not all(isinstance(x,str) for x in ids) or len(set(ids))!=len(ids) or not set(ids)<=set(layers):raise ValueError("capas de realización inexistentes o duplicadas")
                selected=[layers[x] for x in ids]; refs=set()
                for l in selected:
                    if l.get("recurso"):refs.add(l["recurso"])
                    target=layers.get(l.get("objetivo_principal"))
                    if target and target.get("recurso"):refs.add(target["recurso"])
                if not set(item["recursos"])<=refs:raise ValueError("recursos de intervención no vinculados a las capas")
                if not any(dynamic(l,n,lo,hi) for l in selected):raise ValueError("no hay cambio explicativo declarado en la ventana; entrada decorativa no basta")
                row["capas"]=ids
                paths={s["composicion"]}|{inventory[x]["archivo"] for x in item["recursos"]}
                row["archivos"]={rel:a.sha(a.path(root,rel)) for rel in sorted(paths)}
            else:
                if s.get("composicion") or b["clip"]!=s.get("clip"):raise ValueError("clip debe ser la salida aplanada de la escena")
                if b["procedencia"] not in s.get("dependencias",[]):raise ValueError("procedencia del clip debe ser dependencia de escena")
                if not any(inventory[x]["archivo"]==b["clip"] for x in item["recursos"]):raise ValueError("clip no inventariado en intervención")
                a.video_ok(a.path(root,b["clip"]),n,True,a.project_fps(p),a.project_canvas(p))
                row["archivos"]={rel:a.sha(a.path(root,rel)) for rel in (b["clip"],b["procedencia"])}
            row["estado"]="REALIZACION_LOCALIZADA_REVISION_MANUAL"
        except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as ex:row["motivo"]=str(ex)
        rows.append(row)
    missing=sum(r["estado"]=="PENDIENTE_REALIZACION" for r in rows)
    return dict(version=VERSION,estricto=strict,estado="BLOQUEADO" if strict and missing else "REVISION_REQUERIDA",pendientes=missing,momentos=rows,
       limite="Verifica trazabilidad de archivos y cambios declarados, no pertinencia, anatomía, actuación ni fidelidad al guion.")

def rendered(root):
    production=evaluate(root)
    if production["estado"]=="BLOQUEADO":raise ValueError("faltan realizaciones imprescindibles")
    frame=a.load(a.path(root,"output/frame_quality.json"))
    master=a.sha(a.path(root,"output/candidato.mp4"))
    if frame["candidate_sha256"]!=master:raise ValueError("muestras de otro máster")
    def key(r):return (r["escena"],r["intervencion"],r["inicio"],r["fin"],r["fragmento"])
    moments={key(x):x for x in frame["momentos_imprescindibles"]}
    if set(moments)!={key(x) for x in production["momentos"]}:raise ValueError("cobertura de fotogramas incompleta")
    for x in production["momentos"]:
        m=moments[key(x)]
        x["muestras"]=m["frames"];x["cambio_visual"]=m["estado"];x["cambio_max"]=m["cambio_max"]
    production.update(candidate_sha256=master,frame_quality_sha256=a.sha(root/"output/frame_quality.json"),
       estado="CANDIDATO_PENDIENTE_REVISION",sin_cambio=sum(x["cambio_visual"]!="CAMBIO_VISUAL_OBSERVADO" for x in production["momentos"]))
    return production

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("proyecto",type=Path);p.add_argument("fase",choices=("prepare","rendered"));args=p.parse_args()
    try:
        root=args.proyecto.resolve();a.guard_open(root)
        data=evaluate(root) if args.fase=="prepare" else rendered(root)
        a.dump(root/(REPORT if args.fase=="prepare" else FINAL),data)
        print(f"{data['estado']}: {len(data['momentos'])} momentos, {data['pendientes']} realizaciones pendientes.")
        return 2 if data["estado"]=="BLOQUEADO" else 0
    except (ValueError,KeyError,TypeError,OSError) as exc:print("BLOQUEADO:",exc,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
