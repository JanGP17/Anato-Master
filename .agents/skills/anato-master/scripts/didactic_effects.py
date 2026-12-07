"""Secondary didactic effects on explicitly authored routes and states, not physiology."""
import math
from PIL import Image, ImageDraw, ImageColor, ImageFilter

VERSION="0.1.0"

def validate_flow(spec,length,entry=0,exit=0):
    if not isinstance(spec,dict) or set(spec)!={"transito_frames","intervalo_frames","cantidad"}:
        raise ValueError("flujo requiere tránsito, intervalo y cantidad")
    t,i,n=(spec[k] for k in ("transito_frames","intervalo_frames","cantidad"))
    if any(type(x) is not int for x in (t,i,n)) or t<4 or i<2 or not 1<=n<=24:
        raise ValueError("parámetros de flujo inválidos")
    if (n-1)*i+t>length-exit or entry>length-exit:
        raise ValueError("flujo no cabe en el intervalo de apoyo")
    if math.ceil(t/i)>8: raise ValueError("densidad excesiva de partículas")

def path_at(points,progress):
    lengths=[math.dist(x,y) for x,y in zip(points,points[1:])]
    total=sum(lengths); remaining=total*max(0,min(1,progress))
    if total<=0: raise ValueError("ruta degenerada")
    for (x,y),(u,v),le in zip(points,points[1:],lengths):
        if le and remaining<=le:
            q=remaining/le; return x+(u-x)*q,y+(v-y)*q
        remaining-=le
    return tuple(points[-1])

def particles(spec,local,points):
    t,i,n=(spec[k] for k in ("transito_frames","intervalo_frames","cantidad"))
    result=[]
    for j in range(n):
        age=local-j*i
        if not 0<=age<t: continue
        q=age/(t-1); fade=min(1,age/2,(t-1-age)/2)
        if fade<=0: continue
        result.append((*path_at(points,q),fade))
    return result

def draw_flow(im,layer,local,opacity=1):
    g=layer.get("grosor",6)
    color=ImageColor.getcolor(layer.get("color","#65E1F7"),"RGBA")
    outline=ImageColor.getcolor(layer.get("color_contorno","#142436"),"RGBA")
    for x,y,fade in particles(layer["flujo"],local,layer["puntos"]):
        pad=3*g+5; x0=max(0,math.floor(x)-pad); y0=max(0,math.floor(y)-pad)
        x1=min(im.width,math.ceil(x)+pad+1); y1=min(im.height,math.ceil(y)+pad+1)
        if x1<=x0 or y1<=y0: continue
        S=3; X,Y=round((x-x0)*S),round((y-y0)*S); r=g*S
        tile=Image.new("RGBA",((x1-x0)*S,(y1-y0)*S)); d=ImageDraw.Draw(tile)
        d.ellipse((X-2*r,Y-2*r,X+2*r,Y+2*r),fill=color[:3]+(min(96,color[3]),))
        tile=tile.filter(ImageFilter.GaussianBlur(r*.65))
        d=ImageDraw.Draw(tile)
        d.ellipse((X-r,Y-r,X+r,Y+r),fill=outline)
        q=max(1,round(.65*r))
        d.ellipse((X-q,Y-q,X+q,Y+q),fill=color)
        tile=tile.resize((x1-x0,y1-y0),Image.Resampling.LANCZOS)
        tile.putalpha(tile.getchannel("A").point(lambda a:round(a*fade*opacity)))
        im.alpha_composite(tile,(x0,y0))

def validate_visibility(keys,length):
    if not isinstance(keys,list) or not 2<=len(keys)<=32: raise ValueError("estado requiere 2–32 claves")
    last=-1
    for k in keys:
        if not isinstance(k,dict) or set(k)!={"frame","opacidad"}: raise ValueError("clave de estado inválida")
        f,v=k["frame"],k["opacidad"]
        if type(f) is not int or not last<f<length or type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1:
            raise ValueError("estado fuera de intervalo o rango")
        last=f
    if keys[0]["frame"]!=0: raise ValueError("estado debe empezar en frame 0")
    if not any(k["opacidad"]>0 for k in keys): raise ValueError("estado completamente invisible")

def visibility(keys,local):
    if local<=0: return keys[0]["opacidad"]
    for a,b in zip(keys,keys[1:]):
        if local<=b["frame"]:
            t=(local-a["frame"])/(b["frame"]-a["frame"]); t=t*t*(3-2*t)
            return a["opacidad"]+(b["opacidad"]-a["opacidad"])*t
    return keys[-1]["opacidad"]
