"""Deterministic 2D layer effects; no inference of anatomical motion."""
import math
import re
from PIL import Image, ImageColor, ImageFilter


def number(x, lo, hi):
    return type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi


def pose(spec, f):
    if spec is None:
        return (0, 0, 0, 1)
    k = max(0, min(1, (f-spec['inicio'])/(spec['fin']-spec['inicio'])))
    k = k*k*(3-2*k)
    return tuple(a+(b-a)*k for a,b in zip(spec['desde'], spec['hasta']))


def matrix(spec, f, x, y):
    dx,dy,angle,z = pose(spec,f)
    px,py = spec['pivote']
    q = math.radians(angle)
    c,s = z*math.cos(q),z*math.sin(q)
    return c,s,x+px+dx-c*px+s*py,y+py+dy-s*px-c*py


def bounds(spec, f, x, y, w, h):
    c,s,tx,ty = matrix(spec,f,x,y)
    pts = [(c*u-s*v+tx,s*u+c*v+ty) for u,v in ((0,0),(w,0),(0,h),(w,h))]
    return (math.floor(min(p[0] for p in pts)),math.floor(min(p[1] for p in pts)),
            math.ceil(max(p[0] for p in pts)),math.ceil(max(p[1] for p in pts)))


def validate(layer, n, W, H, s, e, d):
    m,p,h = (layer.get(k) for k in ('movimiento','pulso_focal','sombra'))
    kind = layer['tipo']
    if m is not None:
        if kind != 'imagen' or not isinstance(m,dict) or set(m) != {'inicio','fin','desde','hasta','pivote'}:
            raise ValueError('movimiento requiere imagen, inicio, fin, desde, hasta y pivote')
        a,b = m['inicio'],m['fin']
        if type(a) is not int or type(b) is not int or not s+max(d-1,0) <= a < b < e:
            raise ValueError('movimiento debe iniciar tras entrada y terminar dentro de capa')
        if m['desde'] != [0,0,0,1]:
            raise ValueError('movimiento desde debe ser pose neutra')
        for v in (m['desde'],m['hasta']):
            if not isinstance(v,list) or len(v)!=4 or not all(number(k,lo,hi) for k,(lo,hi) in zip(v,((-W,W),(-H,H),(-90,90),(.5,1.5)))):
                raise ValueError('pose requiere dx, dy, rotacion y escala validos')
        x,y,w,hh = layer['rect']; pivot=m['pivote']
        if not isinstance(pivot,list) or len(pivot)!=2 or not number(pivot[0],0,w) or not number(pivot[1],0,hh):
            raise ValueError('pivote fuera del rectangulo de capa')
        # Evaluate every rendered pose, not just endpoints. Bound runtime of malformed scenes.
        if b-a>1440:
            raise ValueError('movimiento maximo 1440 frames')
        for f in range(a,b+1):
            X,Y,U,V=bounds(m,f,x,y,w,hh)
            if min(X,Y)<0 or U>W or V>H:
                raise ValueError(f'movimiento recorta capa en frame {f}')
    if p is not None:
        if kind!='foco' or not isinstance(p,dict) or set(p)!={'periodo_frames','opacidad_min'}:
            raise ValueError('pulso_focal solo admite foco, periodo_frames y opacidad_min')
        if type(p['periodo_frames']) is not int or not 12<=p['periodo_frames']<=240 or not number(p['opacidad_min'],.15,1):
            raise ValueError('pulso focal invalido')
    if h is not None:
        if kind not in ('imagen','lupa') or not isinstance(h,dict) or set(h)!={'dx','dy','blur','opacidad','color'}:
            raise ValueError('sombra solo admite imagen/lupa y parametros completos')
        if any(type(h[k]) is not int or not lo<=h[k]<=hi for k,lo,hi in [('dx',-60,60),('dy',-60,60),('blur',1,32)]) or not number(h['opacidad'],0,.8) or not isinstance(h['color'],str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',h['color']):
            raise ValueError('sombra invalida')


def pulse(spec, f, start):
    if spec is None:
        return 1.0
    k=(1+math.cos(2*math.pi*((f-start)%spec['periodo_frames'])/spec['periodo_frames']))/2
    return spec['opacidad_min']+(1-spec['opacidad_min'])*k


def state(layer, f, start, end):
    if not start<=f<end:
        return None
    return (pose(layer.get('movimiento'),f),pulse(layer.get('pulso_focal'),f,start))


def transform(tile, spec, f, x, y):
    if pose(spec,f)==(0,0,0,1):
        return tile,x,y
    c,s,tx,ty=matrix(spec,f,x,y)
    X,Y,U,V=bounds(spec,f,x,y,*tile.size)
    det=c*c+s*s
    # Inverse affine map from the output tile to original tile coordinates.
    coeff=(c/det,s/det,(c*(X-tx)+s*(Y-ty))/det,
           -s/det,c/det,(-s*(X-tx)+c*(Y-ty))/det)
    return tile.transform((U-X,V-Y),Image.Transform.AFFINE,coeff,Image.Resampling.BICUBIC),X,Y


def composite(im, tile, layer, f, start, x, y):
    spec=layer.get('movimiento')
    if spec is not None and f>=spec['inicio']:
        tile,x,y=transform(tile,spec,f,x,y)
    k=pulse(layer.get('pulso_focal'),f,start)
    if k!=1:
        tile=tile.copy(); tile.putalpha(tile.getchannel('A').point(lambda v: round(v*k)))
    h=layer.get('sombra')
    if h is not None and h['opacidad']:
        pad=3*h['blur']; w,hh=tile.size
        mask=Image.new('L',(w+2*pad,hh+2*pad)); mask.paste(tile.getchannel('A'),(pad,pad))
        mask=mask.filter(ImageFilter.GaussianBlur(h['blur'])).point(lambda v: round(v*h['opacidad']))
        shadow=Image.new('RGBA',mask.size,ImageColor.getrgb(h['color'])+(0,)); shadow.putalpha(mask)
        im.alpha_composite(shadow,(x-pad+h['dx'],y-pad+h['dy']))
    im.alpha_composite(tile,(x,y))
