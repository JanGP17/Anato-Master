"""Explicit 2D schematic flow and bounded deformation; not a physiological model."""
import math
import re
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageColor


def finite(x, lo, hi):
    return type(x) in (int,float) and math.isfinite(x) and lo <= x <= hi


def validate(layer,W,H,s,e,d):
    if layer['tipo']=='flujo':
        p=layer.get('puntos'); r=layer.get('radio',6)
        if type(r) is not int or not 2<=r<=20 or not isinstance(p,list) or not 2<=len(p)<=128:
            raise ValueError('flujo: ruta o radio invalido')
        if any(not isinstance(q,list) or len(q)!=2 or any(type(v) is not int for v in q) or not (r+1<=q[0]<W-r-1 and r+1<=q[1]<H-r-1) for q in p):
            raise ValueError('flujo: punto fuera del margen de seguridad')
        if any(a==b for a,b in zip(p,p[1:])):
            raise ValueError('flujo: ruta degenerada')
        if not finite(layer.get('velocidad_px_s',180),10,1200) or not finite(layer.get('separacion_px',90),24,400):
            raise ValueError('flujo: velocidad o separacion invalida')
        if sum(math.dist(a,b) for a,b in zip(p,p[1:])) / layer.get('separacion_px',90) > 512:
            raise ValueError('flujo: demasiadas particulas')
        if layer.get('sentido',1) not in (-1,1) or type(layer.get('sentido',1)) is not int:
            raise ValueError('flujo: sentido debe ser 1 o -1')
        if not isinstance(layer.get('color','#53DDFF'),str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',layer.get('color','#53DDFF')):
            raise ValueError('flujo: color invalido')
    m=layer.get('deformacion')
    if m is None: return
    if layer['tipo']!='imagen' or layer.get('esquematico') is not True or not isinstance(m,dict) or set(m)!={'inicio','fin','amplitud_px'}:
        raise ValueError('deformacion solo admite imagen esquematica y parametros explicitos')
    a,b=m['inicio'],m['fin']; A=m['amplitud_px']
    if type(a) is not int or type(b) is not int or not s+max(d-1,0)<=a<b<e or not 2<=b-a<=1440 or type(A) is not int or not 1<=A<=24:
        raise ValueError('deformacion: intervalo o amplitud invalidos')
    if layer.get('movimiento') is not None or layer.get('revelado') is not None:
        raise ValueError('deformacion no admite movimiento/revelado simultaneo')
    if layer['rect'][2]<2*A+4 or layer['rect'][3]<4:
        raise ValueError('deformacion: rectangulo demasiado pequeno')


def check_tile(tile, spec):
    if spec is None: return
    box=tile.getchannel('A').getbbox(); pad=spec['amplitud_px']+2
    if box is None or box[0]<pad or box[2]>tile.width-pad:
        raise ValueError('deformacion: recurso sin margen alfa lateral suficiente')


def amplitude(spec,f):
    if spec is None or not spec['inicio']<f<spec['fin']: return 0.0
    k=(f-spec['inicio'])/(spec['fin']-spec['inicio'])
    return spec['amplitud_px']*math.sin(math.pi*k)**2


def deform(tile,spec,f):
    if spec is None: return tile
    check_tile(tile,spec)
    A=amplitude(spec,f)
    if not A: return tile
    w,h=tile.size
    x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    # Rows translate horizontally, with zero displacement at the upper/lower endpoints.
    x-=A*np.sin(np.pi*y/(h-1))
    a=np.asarray(tile,dtype=np.float32)/255
    a[:,:,:3]*=a[:,:,3:4]
    out=cv2.remap(a,x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    np.divide(out[:,:,:3],out[:,:,3:4],out=out[:,:,:3],where=out[:,:,3:4]>1e-6)
    return Image.fromarray(np.round(np.clip(out,0,1)*255).astype(np.uint8))


def phase(layer,f,start,fps):
    return ((f-start)*layer.get('velocidad_px_s',180)/fps)%layer.get('separacion_px',90)


def particles(layer,f,start,fps):
    pts=layer['puntos'][::layer.get('sentido',1)]
    lengths=[math.dist(a,b) for a,b in zip(pts,pts[1:])]; total=sum(lengths)
    spacing=layer.get('separacion_px',90); r=layer.get('radio',6)
    distance=phase(layer,f,start,fps); fade=max(2*r,min(spacing/2,total/2))
    seg=0; offset=0
    while distance<total:
        while seg<len(lengths)-1 and distance>offset+lengths[seg]:
            offset+=lengths[seg]; seg+=1
        k=(distance-offset)/lengths[seg]; a,b=pts[seg],pts[seg+1]
        yield (a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,min(1,distance/fade,(total-distance)/fade))
        distance+=spacing


def draw(im,layer,f,start,fps,opacity):
    color=ImageColor.getrgb(layer.get('color','#53DDFF')); r=layer.get('radio',6)
    for x,y,k in particles(layer,f,start,fps):
        a=round(255*k*opacity)
        if not a: continue
        tile=Image.new('RGBA',(2*r+3,2*r+3)); d=ImageDraw.Draw(tile)
        d.ellipse((1,1,2*r+1,2*r+1),fill=color+(a,))
        im.alpha_composite(tile,(round(x)-r-1,round(y)-r-1))
