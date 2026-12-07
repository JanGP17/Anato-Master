"""Rigid 2D motion of an explicitly authored resource, not anatomical simulation."""
import math
from PIL import Image

VERSION="0.2.0"

def validate(spec,w,h,length):
    if not isinstance(spec,dict): raise ValueError("movimiento debe ser un objeto")
    pivot=spec.get("pivote"); keys=spec.get("claves")
    if not isinstance(pivot,list) or len(pivot)!=2 or any(type(x) is not int for x in pivot) or not 0<=pivot[0]<w or not 0<=pivot[1]<h:
        raise ValueError("pivote local fuera de recurso")
    if not isinstance(keys,list) or not 2<=len(keys)<=32: raise ValueError("movimiento requiere 2–32 claves")
    last=-1
    for k in keys:
        if not isinstance(k,dict) or set(k)!={"frame","angulo","dx","dy","escala"}: raise ValueError("clave incompleta")
        f=k["frame"]
        if type(f) is not int or not last<f<length: raise ValueError("frames de movimiento no crecientes o fuera de intervalo")
        last=f
        if any(type(k[x]) not in (int,float) or not math.isfinite(k[x]) for x in ("angulo","dx","dy","escala")): raise ValueError("clave no finita")
        if not -180<=k["angulo"]<=180 or abs(k["dx"])>w or abs(k["dy"])>h or not .25<=k["escala"]<=2: raise ValueError("clave fuera de rango")
    if keys[0]["frame"]!=0: raise ValueError("primera clave debe empezar en frame 0")

def pose(spec,local):
    keys=spec["claves"]
    if local<=keys[0]["frame"]: return tuple(keys[0][x] for x in ("angulo","dx","dy","escala"))
    for a,b in zip(keys,keys[1:]):
        if local<=b["frame"]:
            t=(local-a["frame"])/(b["frame"]-a["frame"]); t=t*t*(3-2*t)
            return tuple(a[x]+(b[x]-a[x])*t for x in ("angulo","dx","dy","escala"))
    return tuple(keys[-1][x] for x in ("angulo","dx","dy","escala"))

def matrix(spec,local):
    angle,dx,dy,z=pose(spec,local); px,py=spec["pivote"]
    # Positive angle rotates counterclockwise on screen, same convention as Pillow.
    c=math.cos(math.radians(angle)); s=math.sin(math.radians(angle))
    return (z*c,z*s,px+dx-z*c*px-z*s*py,-z*s,z*c,py+dy+z*s*px-z*c*py)

def check_bounds(tile,spec,length):
    w,h=tile.size; validate(spec,w,h,length)
    bbox=tile.getchannel("A").getbbox()
    if not bbox: raise ValueError("recurso móvil transparente")
    x,y,X,Y=bbox
    # Inspect all rendered poses, not just endpoints; bbox conservatively includes all visible pixels.
    for f in range(length):
        a,b,c,d,e,g=matrix(spec,f)
        for u,v in ((x,y),(x,Y),(X,y),(X,Y)):
            U,V=a*u+b*v+c,d*u+e*v+g
            if not -1e-6<=U<=w+1e-6 or not -1e-6<=V<=h+1e-6:
                raise ValueError(f"movimiento recorta recurso en frame {f}; ampliar espacio reservado o reducir desplazamiento")

def render(tile,spec,local):
    return render_matrix(tile,matrix(spec,local))

def render_matrix(tile,transform):
    a,b,c,d,e,f=transform
    det=a*e-b*d
    inv=(e/det,-b/det,(b*f-e*c)/det,-d/det,a/det,(d*c-a*f)/det)
    return tile.transform(tile.size,Image.Transform.AFFINE,inv,resample=Image.Resampling.BICUBIC,fillcolor=(0,0,0,0))

def apply(matrix,point):
    a,b,c,d,e,f=matrix; x,y=point
    return a*x+b*y+c,d*x+e*y+f

def validate_chain(layers,n,interval):
    byid={l["id"]:l for l in layers}
    for l in layers:
        if "articulacion" not in l: continue
        link=l["articulacion"]
        if not isinstance(link,dict) or set(link)!={"padre","ancla_padre"}: raise ValueError("articulación inválida")
        parent=byid.get(link["padre"])
        if not parent or parent is l or any("movimiento" not in x or x.get("rol")!="apoyo_didactico" for x in (l,parent)):
            raise ValueError("articulación requiere dos piezas móviles de apoyo")
        if l.get("objetivo_principal")!=parent.get("objetivo_principal") or interval(l,n)!=interval(parent,n) or l.get("salida_frames",0)!=parent.get("salida_frames",0) or l.get("entrada","fade")!=parent.get("entrada","fade"):
            raise ValueError("piezas articuladas requieren objetivo, intervalo y transiciones comunes")
        anchor=link["ancla_padre"]; _,_,w,h=parent["rect"]
        if not isinstance(anchor,list) or len(anchor)!=2 or any(type(x) is not int for x in anchor) or not 0<=anchor[0]<w or not 0<=anchor[1]<h: raise ValueError("ancla del padre fuera de recurso")
        for x in (l,parent):
            if any(k["escala"]!=1 for k in x["movimiento"]["claves"]): raise ValueError("cadena rígida no admite escala")
        if any(k["dx"] or k["dy"] for k in l["movimiento"]["claves"]): raise ValueError("hijo articulado no admite traslación independiente")
        seen={l["id"]}; current=parent
        while True:
            if current["id"] in seen: raise ValueError("ciclo de articulaciones")
            seen.add(current["id"])
            if "articulacion" not in current: break
            current=byid.get(current["articulacion"].get("padre"))
            if not current: raise ValueError("padre articulado ausente")
    return byid

def scene_matrices(layers,n,f,interval):
    """Local tile transforms, with world-space child pivots locked to parent anchors."""
    byid={l["id"]:l for l in layers}; result={}
    def solve(l):
        ident=l["id"]
        if ident in result: return result[ident]
        start,_,_=interval(l,n); local=f-start
        spec=l["movimiento"]; own=matrix(spec,local)
        if "articulacion" not in l:
            result[ident]=own; return own
        parent=byid[l["articulacion"]["padre"]]; pm=solve(parent)
        px,py=apply(pm,l["articulacion"]["ancla_padre"])
        px+=parent["rect"][0]-l["rect"][0]; py+=parent["rect"][1]-l["rect"][1]
        a,b,_,d,e,_=pm; A,B,_,D,E,_=own
        c1,c2,c3,c4=a*A+b*D,a*B+b*E,d*A+e*D,d*B+e*E
        x,y=spec["pivote"]
        result[ident]=(c1,c2,px-c1*x-c2*y,c3,c4,py-c3*x-c4*y)
        return result[ident]
    for l in layers:
        start,end,_=interval(l,n)
        if "movimiento" in l and start<=f<end: solve(l)
    return result

def check_scene_bounds(prepared,n,interval):
    layers=[l for l,_ in prepared]; validate_chain(layers,n,interval)
    moving=[(l,t) for l,t in prepared if "movimiento" in l]
    if not moving: return
    boxes={}
    for l,t in moving:
        start,end,_=interval(l,n); validate(l["movimiento"],*t.size,end-start)
        bbox=t.getchannel("A").getbbox()
        if not bbox: raise ValueError("recurso móvil transparente")
        boxes[l["id"]]=bbox
    start=min(interval(l,n)[0] for l,_ in moving); end=max(interval(l,n)[1] for l,_ in moving)
    for f in range(start,end):
        matrices=scene_matrices(layers,n,f,interval)
        for l,t in moving:
            m=matrices.get(l["id"])
            if m is None: continue
            x,y,X,Y=boxes[l["id"]]; w,h=t.size
            for point in ((x,y),(x,Y),(X,y),(X,Y)):
                u,v=apply(m,point)
                if not -1e-6<=u<=w+1e-6 or not -1e-6<=v<=h+1e-6:
                    raise ValueError(f"{l['id']}: movimiento recorta recurso en frame {f}")
