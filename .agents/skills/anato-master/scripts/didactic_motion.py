"""Rigid 2D motion of an explicitly authored resource, not anatomical simulation."""
import math
from PIL import Image

VERSION="0.1.0"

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
    a,b,c,d,e,f=matrix(spec,local)
    det=a*e-b*d
    inv=(e/det,-b/det,(b*f-e*c)/det,-d/det,a/det,(d*c-a*f)/det)
    return tile.transform(tile.size,Image.Transform.AFFINE,inv,resample=Image.Resampling.BICUBIC,fillcolor=(0,0,0,0))
