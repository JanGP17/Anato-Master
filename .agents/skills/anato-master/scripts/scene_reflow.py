"""Local composition reflow. Translation only; no inferred anatomical anchors."""
import math
import copy
import scene_camera as sc

VERSION="0.1.0"

def offset(layer,f):
    spec=layer.get("redistribucion")
    if spec is None: return (0,0)
    keys=spec["claves"]
    for a,b in zip(keys,keys[1:]):
        if f<=b["frame"]:
            t=max(0,(f-a["frame"])/(b["frame"]-a["frame"])); t=t*t*(3-2*t)
            return tuple(round(a[k]+(b[k]-a[k])*t) for k in ("dx","dy"))
    return keys[-1]["dx"],keys[-1]["dy"]

def shifted(layer,f):
    dx,dy=offset(layer,f)
    if dx==dy==0: return layer
    out=dict(layer)
    if "rect" in out:
        x,y,w,h=out["rect"]; out["rect"]=[x+dx,y+dy,w,h]
    if "puntos" in out: out["puntos"]=[[x+dx,y+dy] for x,y in out["puntos"]]
    if "origen" in out:
        x,y=out["origen"]; out["origen"]=[x+dx,y+dy]
    return out

def box_shift(box,dx,dy):
    x,y,X,Y=box; return x+dx,y+dy,X+dx,Y+dy

def intersects(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])

def union(boxes):
    if not boxes: raise ValueError("grupo sin geometría")
    return min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)

def bounds(layer,size):
    # Unlike the camera's clipped diagnostic region, retain the complete stroke margin.
    if layer["tipo"]=="conector":
        p=layer["puntos"]; pad=5*layer.get("grosor",6)+12
        return min(x for x,y in p)-pad,min(y for x,y in p)-pad,max(x for x,y in p)+pad+1,max(y for x,y in p)+pad+1
    return sc.bounds(layer,size)

def propose_shift(layers,reservation,size,margin=24):
    """Suggest minimum Manhattan translation to clear an explicit new panel.
    Does not modify layers or choose an anatomical resource.
    """
    w,h=size
    x,y,W,H=reservation
    if any(type(k) is not int for k in reservation) or min(x,y)<0 or min(W,H)<=0 or x+W>w or y+H>h: raise ValueError("reserva fuera del lienzo")
    group=union([bounds(l,size) for l in layers])
    target=(max(0,x-margin),max(0,y-margin),min(w,x+W+margin),min(h,y+H+margin))
    a,b,A,B=group
    choices=[(0,0),(target[0]-A,0),(target[2]-a,0),(0,target[1]-B),(0,target[3]-b)]
    viable=[]
    for dx,dy in choices:
        u,v,U,V=box_shift(group,dx,dy)
        if min(u,v)<0 or U>w or V>h or intersects((u,v,U,V),target): continue
        viable.append((abs(dx)+abs(dy),0 if (dy==0 if w>=h else dx==0) else 1,dx,dy))
    if not viable: return dict(estado="SIN_ESPACIO",desplazamiento=None,nota="Recomponer manualmente sin reducir anatomía por defecto.")
    _,_,dx,dy=min(viable)
    return dict(estado="PROPUESTA",desplazamiento=[dx,dy],nota="Revisar otras capas, trayectoria, narración y encuadre antes de aplicar.")

def validate(layout,n,size,interval,seg_cross):
    layers=layout["capas"]; groups={}; byid={l["id"]:l for l in layers}; w,h=size
    for l in layers:
        spec=l.get("redistribucion")
        if spec is None: continue
        if not isinstance(spec,dict) or set(spec)!={"grupo","motivo","claves"}: raise ValueError("redistribución requiere grupo, motivo y claves")
        name=spec["grupo"]; keys=spec["claves"]
        if not isinstance(name,str) or not name.strip() or not isinstance(spec["motivo"],str) or not spec["motivo"].strip(): raise ValueError("grupo o motivo vacío")
        if l.get("rol")=="ambiental" or l.get("entrada","fade") in ("scale","slide"): raise ValueError("redistribución solo admite contenido con fade/none")
        if not isinstance(keys,list) or not 2<=len(keys)<=16: raise ValueError("redistribución requiere 2–16 claves")
        last=-1
        for k in keys:
            if not isinstance(k,dict) or set(k)!={"frame","dx","dy"} or any(type(v) is not int for v in k.values()): raise ValueError("clave de redistribución inválida")
            if not last<k["frame"]<n or abs(k["dx"])>w or abs(k["dy"])>h: raise ValueError("desplazamiento o frame fuera de rango")
            last=k["frame"]
        if keys[0]["frame"]!=0: raise ValueError("redistribución debe iniciar en frame 0")
        if name in groups and groups[name][0]["redistribucion"]!=spec: raise ValueError("grupo con trayectorias incompatibles")
        groups.setdefault(name,[]).append(l)
    for group,members in groups.items():
        if not any(l["tipo"] in ("imagen","lupa") and l.get("rol")!="apoyo_didactico" for l in members): raise ValueError("grupo sin imagen principal")
    for l in layers:
        linked=[l.get("articulacion",{}).get("padre")]
        if l["tipo"] in ("conector","foco"): linked.append(l.get("objetivo_principal"))
        for ident in linked:
            if ident and ident in byid and l.get("redistribucion")!=byid[ident].get("redistribucion"):
                raise ValueError("redistribución separa objetivo o padre articulado")
    if "reserva_composicion" in layout:
        reservation(layout,size)
    if not groups: return []
    camera=layout.get("camara")
    for f in range(n):
        active=[]
        for l in layers:
            a,b,_=interval(l,n)
            if not a<=f<b: continue
            m=shifted(l,f); active.append(m)
            if "redistribucion" not in l: continue
            box=bounds(m,size)
            u,v,U,V=box
            if min(u,v)<0 or U>w or V>h: raise ValueError(f"redistribución recorta {l['id']} en frame {f}")
            u,v,U,V=sc.region(box,sc.plane_pose(camera,f,sc.layer_plane(l)),size)
            if min(u,v)<0 or U>w or V>h: raise ValueError(f"cámara recorta redistribución de {l['id']} en frame {f}")
        lines=[l for l in active if l["tipo"]=="conector"]
        for i,a in enumerate(lines):
            for b in lines[i+1:]:
                if not (a.get("redistribucion") or b.get("redistribucion")): continue
                if any(seg_cross(x,y,z,t) for x,y in zip(a["puntos"],a["puntos"][1:]) for z,t in zip(b["puntos"],b["puntos"][1:])):
                    raise ValueError(f"redistribución cruza conectores {a['id']} / {b['id']} en frame {f}")
        labels=[l for l in active if l["tipo"] in ("texto","tarjeta")]
        for i,a in enumerate(labels):
            for b in labels[i+1:]:
                if (a.get("redistribucion") or b.get("redistribucion")) and intersects(bounds(a,size),bounds(b,size)):
                    raise ValueError(f"redistribución solapa rótulos {a['id']} / {b['id']} en frame {f}")
    return [f"Grupo {name}: revisar anclajes declarados, solapes de imágenes y pertinencia de la redistribución" for name in groups]

def reservation(layout,size):
    spec=layout["reserva_composicion"]
    if not isinstance(spec,dict) or set(spec)!={"capas","rect"} or not isinstance(spec["capas"],list) or not spec["capas"] or len(set(spec["capas"]))!=len(spec["capas"]):
        raise ValueError("reserva requiere capas únicas y rectángulo")
    byid={l["id"]:l for l in layout["capas"]}
    if any(x not in byid for x in spec["capas"]): raise ValueError("reserva con capa ausente")
    layers=[byid[x] for x in spec["capas"]]
    if not any(l["tipo"] in ("imagen","lupa") and l.get("rol") not in ("ambiental","apoyo_didactico") for l in layers):
        raise ValueError("reserva sin imagen principal")
    if not isinstance(spec["rect"],list) or len(spec["rect"])!=4: raise ValueError("rectángulo de reserva inválido")
    return propose_shift(layers,spec["rect"],size,margin=round(min(size)*.022))
