"""Generic authored vector motion; no anatomy templates or inferred physical behavior."""
import math
from PIL import Image, ImageDraw, ImageColor

VERSION="0.1.0"

def number(x):
    return type(x) in (int,float) and math.isfinite(x)

def color(x):
    if not isinstance(x,str) or len(x) not in (7,9) or not x.startswith("#"):
        raise ValueError("color vectorial debe ser #RRGGBB o #RRGGBBAA")
    return ImageColor.getcolor(x,"RGBA")

def validate(spec,size,n):
    w,h=size
    if min(w,h)<16 or not isinstance(spec,dict) or set(spec)!={"formas"}:
        raise ValueError("especificación vectorial inválida")
    shapes=spec["formas"]
    if not isinstance(shapes,list) or not 1<=len(shapes)<=48: raise ValueError("se requieren 1–48 formas")
    ids=set()
    for shape in shapes:
        if not isinstance(shape,dict) or set(shape)!={"id","cerrada","grosor","claves"}: raise ValueError("forma vectorial incompleta")
        ident=shape["id"]; stroke=shape["grosor"]; keys=shape["claves"]
        if not isinstance(ident,str) or not ident.strip() or ident in ids: raise ValueError("id de forma inválido")
        ids.add(ident)
        if type(shape["cerrada"]) is not bool or not number(stroke) or not 0<=stroke<=min(w,h)*.08: raise ValueError("trazo vectorial inválido")
        if not isinstance(keys,list) or not 1<=len(keys)<=32: raise ValueError("claves vectoriales inválidas")
        count=None; last=-1
        for key in keys:
            if set(key)!={"frame","puntos","relleno","trazo","opacidad"} or type(key["frame"]) is not int or not last<key["frame"]<n:
                raise ValueError("clave vectorial inválida")
            last=key["frame"]; points=key["puntos"]
            if not isinstance(points,list) or not 4<=len(points)<=97 or (len(points)-1)%3: raise ValueError("ruta requiere inicio y segmentos cúbicos")
            if count is not None and count!=len(points): raise ValueError("topología de ruta no coincide")
            count=len(points)
            pad=stroke/2+2
            for p in points:
                if not isinstance(p,list) or len(p)!=2 or not all(number(v) for v in p) or not pad<=p[0]<=w-pad or not pad<=p[1]<=h-pad:
                    raise ValueError("control vectorial fuera de margen")
            if shape["cerrada"] and points[0]!=points[-1]: raise ValueError("ruta cerrada requiere cierre explícito")
            if not shape["cerrada"] and color(key["relleno"])[3]: raise ValueError("ruta abierta no admite relleno")
            color(key["relleno"]); color(key["trazo"])
            if not number(key["opacidad"]) or not 0<=key["opacidad"]<=1: raise ValueError("opacidad inválida")
        if keys[0]["frame"]!=0: raise ValueError("forma sin estado inicial")
    return True

def state(shape,f):
    keys=shape["claves"]; a=keys[-1]; b=a; t=0
    for x,y in zip(keys,keys[1:]):
        if f<=y["frame"]:
            a,b=x,y; t=max(0,(f-x["frame"])/(y["frame"]-x["frame"])); t=t*t*(3-2*t); break
    def mix(x,y): return x+(y-x)*t
    points=[tuple(mix(x,y) for x,y in zip(p,q)) for p,q in zip(a["puntos"],b["puntos"])]
    def paint(k):
        rgba=tuple(round(mix(x,y)) for x,y in zip(color(a[k]),color(b[k])))
        return rgba[:3]+(round(rgba[3]*mix(a["opacidad"],b["opacidad"])),)
    return points,paint("relleno"),paint("trazo")

def curve(points):
    out=[points[0]]
    for i in range(0,len(points)-1,3):
        a,b,c,d=points[i:i+4]
        steps=max(12,min(128,math.ceil((math.dist(a,b)+math.dist(b,c)+math.dist(c,d))/4)))
        for j in range(1,steps+1):
            t=j/steps; u=1-t
            out.append(tuple(u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k] for k in (0,1)))
    return out

def render(spec,size,f):
    w,h=size; S=2; im=Image.new("RGBA",(w*S,h*S))
    for shape in spec["formas"]:
        points,fill,stroke=state(shape,f)
        path=[(round(x*S),round(y*S)) for x,y in curve(points)]
        # Composite fill and stroke separately so translucent strokes do not erase fill.
        if fill[3] and shape["cerrada"]:
            tile=Image.new("RGBA",im.size); ImageDraw.Draw(tile).polygon(path,fill=fill); im.alpha_composite(tile)
        if stroke[3] and shape["grosor"]:
            tile=Image.new("RGBA",im.size); draw=ImageDraw.Draw(tile)
            width=max(1,round(shape["grosor"]*S)); radius=width/2
            draw.line(path,fill=stroke,width=width,joint="curve")
            for x,y in (path[0],path[-1]): draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=stroke)
            im.alpha_composite(tile)
    return im.resize(size,Image.Resampling.LANCZOS)

def last_frame(spec):
    return max(s["claves"][-1]["frame"] for s in spec["formas"])

def sample_frames(spec):
    result={0}
    for s in spec["formas"]:
        keys=s["claves"]
        for a,b in zip(keys,keys[1:]): result.update((b["frame"],(a["frame"]+b["frame"])//2))
    return sorted(result)

if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec",type=Path); parser.add_argument("preview",type=Path)
    parser.add_argument("--width",type=int,required=True); parser.add_argument("--height",type=int,required=True); parser.add_argument("--frames",type=int,required=True)
    z=parser.parse_args(); spec=json.loads(z.spec.read_text(encoding="utf8")); size=(z.width,z.height)
    validate(spec,size,z.frames)
    render(spec,size,0).save(z.preview)
