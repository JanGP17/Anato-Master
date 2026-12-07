"""Geometry for clinical staging; independent of anatomy, actions and renderer."""
import math
import numpy as np

VERSION="0.1.0"

def vec(v):
    x=np.asarray(v,dtype=float)
    if x.shape!=(3,) or not np.isfinite(x).all(): raise ValueError("vector 3D inválido")
    return x

def unit(v):
    n=np.linalg.norm(v)
    if n<1e-8: raise ValueError("dirección degenerada")
    return v/n

def orthographic_fit(points,direction,aspect,margin=.10):
    """Fit all protected world-space points over the whole action.
    Blender ortho_scale is horizontal at landscape aspect (vertical at portrait).
    Returns fixed camera target, position, width/height and exact normalized extent.
    """
    p=np.asarray(points,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all(): raise ValueError("envolvente vacía o inválida")
    if not math.isfinite(aspect) or aspect<=0 or not 0<=margin<.4: raise ValueError("lienzo o margen inválido")
    view=unit(vec(direction)); right=unit(np.cross(view,[0,0,1])); up=unit(np.cross(right,view))
    basis=np.stack([right,up,view],axis=1)
    coords=p@basis; lo=coords.min(axis=0); hi=coords.max(axis=0)
    span=hi-lo; mid=(hi+lo)/2
    width=max(span[0],span[1]*aspect,1e-4)/(1-2*margin)
    height=width/aspect; target=basis@mid
    distance=max(2.,span[2]+max(width,height)*1.5)
    return dict(target=target.tolist(),position=(target-view*distance).tolist(),width=float(width),height=float(height),
        ortho_scale=float(max(width,height)),margin=margin,extent=[float(span[0]/width),float(span[1]/height)],points=len(p))

def bounds_points(lo,hi):
    lo=vec(lo); hi=vec(hi)
    if (hi<lo).any(): raise ValueError("envolvente invertida")
    return [[float(x),float(y),float(z)] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]

def review_contacts(poses,contacts):
    """Compare authored moving contacts, not mesh contact or force.
    Each contact binds two tracks plus a fixed world-space offset over a frame interval.
    """
    if not isinstance(poses,list) or not poses or not isinstance(contacts,list): raise ValueError("poses o contactos inválidos")
    reports=[]
    for c in contacts:
        if not isinstance(c,dict) or set(c)!={"origen","objetivo","offset","inicio","fin","tolerancia"}: raise ValueError("contacto móvil inválido")
        start,end=c["inicio"],c["fin"]; tol=c["tolerancia"]
        if type(start) is not int or type(end) is not int or not 0<=start<end<=len(poses): raise ValueError("intervalo de contacto inválido")
        if type(tol) not in (float,int) or not math.isfinite(tol) or not 0<=tol<=.02: raise ValueError("tolerancia inválida")
        off=vec(c["offset"]); errors=[]
        for f in range(start,end):
            row=poses[f]
            if c["origen"] not in row or c["objetivo"] not in row: raise ValueError("trayectoria de contacto ausente")
            error=float(np.linalg.norm(vec(row[c["origen"]])-vec(row[c["objetivo"]])-off)); errors.append(error)
            if error>tol+1e-8: raise ValueError(f"frame {f}: separación del contacto {c['origen']} / {c['objetivo']}")
        reports.append(dict(origen=c["origen"],objetivo=c["objetivo"],inicio=start,fin=end,error_max_m=max(errors)))
    return reports

def review_planes(poses,checks):
    """Authored sphere proxies against half-spaces (floor/table etc.), no collision simulation."""
    results=[]
    for c in checks:
        if not isinstance(c,dict) or set(c)!={"trayectoria","normal","distancia","radio","inicio","fin","tolerancia"}: raise ValueError("plano inválido")
        n=unit(vec(c["normal"])); d,r,t=c["distancia"],c["radio"],c["tolerancia"]; a,b=c["inicio"],c["fin"]
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (d,r,t)) or r<0 or not 0<=t<=.02: raise ValueError("plano: parámetros inválidos")
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(poses): raise ValueError("plano: intervalo inválido")
        gap=min(float(np.dot(n,vec(poses[f][c["trayectoria"]]))-d-r) for f in range(a,b))
        if gap < -t-1e-8: raise ValueError(f"penetración de plano: {c['trayectoria']}")
        results.append(dict(trayectoria=c["trayectoria"],holgura_minima_m=gap,inicio=a,fin=b))
    return results
