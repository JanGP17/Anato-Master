"""Check declared continuity at the exact scene boundary; no automatic anatomical inference."""
import hashlib
from PIL import Image
import scene_camera as sc

VERSION="0.1.0"

def candidates(previous,current):
    if not previous or not current: return []
    result=[]
    for old in previous["capas"]:
        if old.get("tipo") not in ("imagen","lupa") or old.get("rol") in ("ambiental","apoyo_didactico"): continue
        for new in current["capas"]:
            if new.get("tipo")==old["tipo"] and new.get("recurso") and new.get("recurso")==old.get("recurso") and new.get("archivo")==old.get("archivo") and new.get("crop")==old.get("crop"):
                result.append(dict(anterior=old["id"],actual=new["id"],recurso=new["recurso"]))
    return result

def validate_pairs(contract,previous_id,previous,current):
    if not isinstance(contract,dict) or set(contract)!={"desde","motivo","conservar"} or contract["desde"]!=previous_id or not isinstance(contract["motivo"],str) or not contract["motivo"].strip():
        raise ValueError("continuidad requiere escena anterior inmediata y motivo")
    pairs=contract["conservar"]
    if not isinstance(pairs,list) or not pairs: raise ValueError("continuidad sin capas")
    old={l["id"]:l for l in previous["capas"]}; new={l["id"]:l for l in current["capas"]}
    used_old=set(); used_new=set()
    for pair in pairs:
        if not isinstance(pair,dict) or set(pair)!={"anterior","actual"}: raise ValueError("par de continuidad inválido")
        x,y=pair["anterior"],pair["actual"]
        if x not in old or y not in new or x in used_old or y in used_new: raise ValueError("capas de continuidad ausentes o duplicadas")
        a,b=old[x],new[y]
        if a["tipo"]!=b["tipo"] or sc.layer_plane(a)!=sc.layer_plane(b): raise ValueError("continuidad cambia tipo o plano")
        for k in ("archivo","recurso","crop","texto","fuente"):
            if a.get(k)!=b.get(k): raise ValueError("continuidad cambia identidad de recurso o texto")
        used_old.add(x); used_new.add(y)
    for byid,used in ((old,used_old),(new,used_new)):
        for ident in used:
            l=byid[ident]
            if l.get("articulacion") and l["articulacion"]["padre"] not in used: raise ValueError("continuidad omite padre articulado")
            if l.get("rol")=="apoyo_didactico" and l.get("objetivo_principal") not in used: raise ValueError("continuidad omite objetivo principal")
    return used_old,used_new

def boundary(root,previous_scene,previous,current_scene,current,canvas,studio):
    contract=current.get("continuidad")
    matches=candidates(previous,current)
    report=dict(desde=previous_scene["id"] if previous_scene else None,hasta=current_scene["id"],candidatos=matches,
                estado="SIN_CONTRATO",pares=[],nota="La coincidencia de fuente no prueba continuidad semántica.")
    if contract is None:
        return report
    if previous_scene is None or previous is None or previous_scene["fin"]!=current_scene["inicio"]:
        raise ValueError("continuidad requiere dos escenas nativas contiguas")
    before,after=validate_pairs(contract,previous_scene["id"],previous,current)
    a_n=previous_scene["fin"]-previous_scene["inicio"]; b_n=current_scene["fin"]-current_scene["inicio"]
    def render(layout,selected,n,f):
        layers=[]
        for l in layout["capas"]:
            if l["id"] not in selected: continue
            s,e,_=studio.interval(l,n)
            if not s<=f<e: raise ValueError("capa conservada no activa en el límite")
            layers.append((l,studio.prep(root,l)))
        return studio.frame(Image.new("RGBA",canvas),layers,n,f,camera=layout.get("camara"),preserve_alpha=True)
    # Compare each pair separately when independent, and the selected stack as a whole.
    # Hierarchical pieces require their parent; check that stack rather than an incomplete chain.
    for pair in contract["conservar"]:
        x,y=pair["anterior"],pair["actual"]
        a=next(l for l in previous["capas"] if l["id"]==x); b=next(l for l in current["capas"] if l["id"]==y)
        if a.get("articulacion") or b.get("articulacion"): continue
        left=render(previous,{x},a_n,a_n-1); right=render(current,{y},b_n,0)
        if left.getchannel("A").getbbox() is None or right.getchannel("A").getbbox() is None or left.tobytes()!=right.tobytes():
            raise ValueError(f"salto de continuidad en {x} / {y}: revisar pose, visibilidad y encuadre")
    left=render(previous,before,a_n,a_n-1); right=render(current,after,b_n,0)
    if left.getchannel("A").getbbox() is None or left.tobytes()!=right.tobytes():
        raise ValueError("salto en composición de capas conservadas")
    report.update(estado="LIMITE_CAPAS_IDENTICO",pares=contract["conservar"],sha256_rgba=hashlib.sha256(left.tobytes()).hexdigest(),
                  nota="Igualdad de capas aisladas antes de codificar; revisar fondo, nuevas capas, oclusiones, ritmo y MP4.")
    return report
