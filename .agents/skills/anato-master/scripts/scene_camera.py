"""Bounded 2D virtual camera. Not a 3D camera or physical simulation."""
import math
from PIL import Image

VERSION="0.2.0"

def pose(spec,f):
    if spec is None: return (1,0,0)
    keys=spec["claves"]
    for a,b in zip(keys,keys[1:]):
        if f<=b["frame"]:
            t=max(0,(f-a["frame"])/(b["frame"]-a["frame"])); t=t*t*(3-2*t)
            return tuple(a[k]+(b[k]-a[k])*t for k in ("zoom","dx","dy"))
    return tuple(keys[-1][k] for k in ("zoom","dx","dy"))

def plane_pose(spec,f,plane="contenido"):
    p=pose(spec,f)
    if spec is None or "profundidad" not in spec or plane=="contenido": return p
    k=spec["profundidad"][plane]
    return (1+(p[0]-1)*k,p[1]*k,p[2]*k)

def layer_plane(layer):
    return "ambiental" if layer.get("rol")=="ambiental" else "contenido"

def forward(p,size,x,y):
    z,dx,dy=p; w,h=size
    return (x-w/2)*z+w/2+dx,(y-h/2)*z+h/2+dy

def region(box,p,size):
    x,y,X,Y=box
    u,v=forward(p,size,x,y); U,V=forward(p,size,X,Y)
    return (math.floor(u),math.floor(v),math.ceil(U),math.ceil(V))

def bounds(layer,size):
    w,h=size
    if layer["tipo"]=="conector":
        pts=layer["puntos"]; pad=5*layer.get("grosor",6)+12
        return max(0,min(p[0] for p in pts)-pad),max(0,min(p[1] for p in pts)-pad),min(w,max(p[0] for p in pts)+pad+1),min(h,max(p[1] for p in pts)+pad+1)
    x,y,W,H=layer["rect"]
    return x,y,x+W,y+H

def validate(spec,layers,n,size,interval):
    if not isinstance(spec,dict) or set(spec) not in ({"claves","motivo"},{"claves","motivo","profundidad"}) or not isinstance(spec["motivo"],str) or not spec["motivo"].strip(): raise ValueError("cámara requiere motivo y claves")
    keys=spec["claves"]; w,h=size
    depth=spec.get("profundidad")
    if "profundidad" in spec:
        if not isinstance(depth,dict) or set(depth)!={"fondo","ambiental"} or any(type(v) not in (int,float) or not math.isfinite(v) for v in depth.values()) or not 0<=depth["fondo"]<=depth["ambiental"]<=1:
            raise ValueError("profundidad requiere factores ordenados entre 0 y 1")
    seen_content=False
    for l in layers:
        if layer_plane(l)=="ambiental":
            if depth is None or seen_content or l["tipo"]!="imagen" or any(k in l for k in ("movimiento","articulacion","deformacion","objetivo_principal")):
                raise ValueError("plano ambiental solo admite imágenes decorativas antes del contenido y sin anclajes")
            if any(x.get("objetivo_principal")==l["id"] for x in layers): raise ValueError("plano ambiental no puede ser objetivo anatómico")
        else: seen_content=True
    if not isinstance(keys,list) or not 2<=len(keys)<=16: raise ValueError("cámara requiere 2–16 claves")
    last=-1
    for k in keys:
        if not isinstance(k,dict) or set(k)!={"frame","zoom","dx","dy"}: raise ValueError("clave de cámara inválida")
        f=k["frame"]; z=k["zoom"]; dx=k["dx"]; dy=k["dy"]
        if type(f) is not int or not last<f<n: raise ValueError("frame de cámara inválido")
        last=f
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (z,dx,dy)) or not 1<=z<=1.2: raise ValueError("zoom de cámara fuera de rango")
        if abs(dx)>(z-1)*w/2+1e-7 or abs(dy)>(z-1)*h/2+1e-7: raise ValueError("cámara expone borde del fondo")
    if keys[0]["frame"]!=0: raise ValueError("cámara debe empezar en frame 0")
    protected=[]
    for l in layers:
        if l.get("entrada","fade") in ("scale","slide") and l.get("entrada_frames",0):
            raise ValueError("cámara inicial requiere entradas fade/none; adaptar movimiento de capa")
        a,b,_=interval(l,n); protected.append((l["id"],a,b,bounds(l,size),layer_plane(l)))
    for f in range(n):
        for ident,a,b,box,plane in protected:
            if not a<=f<b: continue
            u,v,U,V=region(box,plane_pose(spec,f,plane),size)
            if u<0 or v<0 or U>w or V>h: raise ValueError(f"cámara recorta capa {ident} en frame {f}")

def render(im,p):
    z,dx,dy=p
    if p==(1,0,0): return im
    w,h=im.size
    return im.transform(im.size,Image.Transform.AFFINE,(1/z,0,w/2-(w/2+dx)/z,0,1/z,h/2-(h/2+dy)/z),resample=Image.Resampling.BICUBIC)
