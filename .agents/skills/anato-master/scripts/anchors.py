"""Explicit layer-local anchors and reveal masks; never infer anatomy."""
import math
from PIL import Image, ImageChops, ImageDraw
import layer_fx
import motion


def validate_reveal(layer,s,e,d):
    r=layer.get('revelado')
    if r is None: return
    if layer['tipo']!='imagen' or not isinstance(r,dict) or set(r)!={'inicio','fin','direccion','suavizado_px'}:
        raise ValueError('revelado requiere imagen, inicio, fin, direccion y suavizado_px')
    a,b=r['inicio'],r['fin']; h=r['suavizado_px']
    if type(a) is not int or type(b) is not int or not s+max(0,d-1)<=a<b<e or b-a>1440:
        raise ValueError('intervalo de revelado invalido')
    if r['direccion'] not in ('derecha','izquierda','abajo','arriba') or type(h) is not int or not 0<=h<=120:
        raise ValueError('direccion/suavizado de revelado invalido')


def progress(r,f):
    k=max(0,min(1,(f-r['inicio'])/(r['fin']-r['inicio'])))
    return k*k*(3-2*k)


def reveal(tile,r,f):
    if r is None: return tile
    k=progress(r,f)
    if k==1: return tile
    out=tile.copy(); w,h=tile.size
    if k==0:
        out.putalpha(0); return out
    horizontal=r['direccion'] in ('derecha','izquierda')
    length=w if horizontal else h; feather=r['suavizado_px']; edge=k*(length+feather)
    values=[round(255*max(0,min(1,(edge-i)/max(1,feather)))) for i in range(length)]
    if r['direccion'] in ('izquierda','arriba'): values.reverse()
    mask=Image.new('L',(length,1) if horizontal else (1,length)); mask.putdata(values)
    mask=mask.resize((w,h),Image.Resampling.NEAREST)
    out.putalpha(ImageChops.multiply(tile.getchannel('A'),mask)); return out


def bound_target(connector, by_id, interval, n):
    b=connector.get('ancla_movil')
    if b is None: return None
    if not isinstance(b,dict) or set(b)!={'capa','punto_local'} or not isinstance(b['capa'],str):
        raise ValueError('ancla_movil requiere capa y punto_local')
    target=by_id.get(b['capa'])
    if target is None or target['tipo']!='imagen' or target.get('movimiento') is None:
        raise ValueError('ancla_movil requiere imagen con movimiento declarado')
    x,y,w,h=target['rect']; p=b['punto_local']
    if not isinstance(p,list) or len(p)!=2 or any(type(k) is not int for k in p) or not (0<=p[0]<w and 0<=p[1]<h):
        raise ValueError('punto_local fuera del rectangulo preparado')
    if connector['puntos'][0]!=[x+p[0],y+p[1]]:
        raise ValueError('origen neutro no coincide con punto_local')
    s,e,d=interval(target,n); cs,ce,_=interval(connector,n)
    earliest=max(s+max(d-1,0),(target.get('revelado') or {}).get('fin',s))
    if cs<earliest or ce>e: raise ValueError('conector debe seguir a una imagen visible durante toda su vigencia')
    return target


def position(connector,target,f):
    if target is None: return connector
    u,v=connector['ancla_movil']['punto_local']; x,y,_,_=target['rect']
    c,s,tx,ty=layer_fx.matrix(target['movimiento'],f,x,y)
    return {**connector,'puntos':[[round(c*u-s*v+tx),round(s*u+c*v+ty)],*connector['puntos'][1:]]}


def frames(start,end,targets):
    values={start}
    for target in targets:
        if target is None: continue
        m=target['movimiento']; a,b=m['inicio'],m['fin']
        values.update(range(max(start,a),min(end,b+1)))
    return sorted(values)


def geometry_errors(connectors,layers,n,interval,seg_cross,advanced,W,H):
    """Check sampled paths at each changing frame, and settled overlap start."""
    by_id={l['id']:l for l in layers}; items=[]; errors=[]
    for i,s,e,_ in connectors:
        l=by_id[i]; target=bound_target(l,by_id,interval,n)
        if target is not None and layers.index(target)>=layers.index(l):
            raise ValueError('imagen vinculada debe pintarse antes del conector')
        if target is None:
            for x in layers:
                if x.get('movimiento') is not None:
                    u,v,_=interval(x,n)
                    if max(s,u)<min(e,v): errors.append(f"{x['id']}: movimiento independiente incompatible con conector estatico {i}")
        items.append((l,s,e,target))
    def path(l,target,f):
        q=position(l,target,f); p=q['puntos']
        if any(a==b for a,b in zip(p,p[1:])) or any(not (0<=x<W and 0<=y<H) for x,y in p):
            raise ValueError(f"{l['id']}: ruta degenerada o fuera del lienzo en frame {f}")
        return motion.route(q) if advanced(q) else p
    for j,(l,s,e,target) in enumerate(items):
        for f in frames(s,e,[target]):
            p=path(l,target,f); segments=list(zip(p,p[1:]))
            if any(seg_cross(a,b,c,d) for k,(a,b) in enumerate(segments) for c,d in segments[k+2:]):
                errors.append(f"autocruce: {l['id']} frame {f}"); break
        for q,u,v,other in items[j+1:]:
            a,b=max(s,u),min(e,v)
            if a>=b: continue
            for f in frames(a,b,[target,other]):
                p1=path(l,target,f); p2=path(q,other,f)
                if any(seg_cross(x,y,z,t) for x,y in zip(p1,p1[1:]) for z,t in zip(p2,p2[1:])):
                    errors.append(f"cruce/contacto de conectores simultáneos: {l['id']} / {q['id']} frame {f}"); break
    return errors
