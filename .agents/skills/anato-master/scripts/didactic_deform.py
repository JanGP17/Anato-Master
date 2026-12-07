"""Bounded 2D mesh interpolation; never a physical tissue simulation."""
import math
import numpy as np
import cv2
from PIL import Image

VERSION="0.1.0"

def mesh(size,grid):
    w,h=size; cols,rows=grid
    return np.array([(x*(w-1)/(cols-1),y*(h-1)/(rows-1)) for y in range(rows) for x in range(cols)],dtype=np.float64)

def triangles(grid):
    cols,rows=grid
    for y in range(rows-1):
        for x in range(cols-1):
            i=y*cols+x
            yield (i,i+1,i+cols+1)
            yield (i,i+cols+1,i+cols)

def cross(a,b,c):
    u=b-a; v=c-a
    return float(u[0]*v[1]-u[1]*v[0])

def validate(spec,size,length):
    if not isinstance(spec,dict) or set(spec)!={"rejilla","claves"}: raise ValueError("deformación requiere rejilla y claves")
    grid=spec["rejilla"]; keys=spec["claves"]; w,h=size
    if not isinstance(grid,list) or len(grid)!=2 or any(type(v) is not int or not 3<=v<=7 for v in grid): raise ValueError("rejilla admite 3–7 nodos por eje")
    cols,rows=grid; count=cols*rows
    if min(size)<2*max(grid): raise ValueError("recurso demasiado pequeño para rejilla")
    if not isinstance(keys,list) or not 2<=len(keys)<=16: raise ValueError("deformación requiere 2–16 claves")
    base=mesh(size,grid); last=-1
    for key in keys:
        if not isinstance(key,dict) or set(key)!={"frame","desplazamientos"}: raise ValueError("clave de deformación inválida")
        f=key["frame"]; points=key["desplazamientos"]
        if type(f) is not int or not last<f<length: raise ValueError("frame de deformación fuera de intervalo")
        last=f
        if not isinstance(points,list) or len(points)!=count: raise ValueError("cantidad de nodos incorrecta")
        for i,p in enumerate(points):
            if not isinstance(p,list) or len(p)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p): raise ValueError("desplazamiento inválido")
            x,y=i%cols,i//cols
            if (x in (0,cols-1) or y in (0,rows-1)) and p!=[0,0]: raise ValueError("borde de rejilla debe permanecer fijo")
            if abs(p[0])>.45*w or abs(p[1])>.45*h: raise ValueError("desplazamiento excesivo")
    if keys[0]["frame"]!=0: raise ValueError("primera clave debe iniciar en frame 0")
    # With fixed boundary, positive oriented triangles prevent local folding.
    # The signed area is quadratic in interpolation parameter; test extrema
    # continuously between keyframes, not just integer samples.
    for left,right in zip(keys,keys[1:]):
        p=base+np.asarray(left["desplazamientos"]); q=base+np.asarray(right["desplazamientos"])
        for ids in triangles(grid):
            ids=list(ids); a,b,c=p[ids]; A,B,C=q[ids]
            threshold=.15*cross(*base[ids])
            f0=cross(a,b,c); f1=cross(A,B,C); mid=cross((a+A)/2,(b+B)/2,(c+C)/2)
            qa=2*(f1+f0-2*mid); qb=f1-f0-qa
            vals=[f0,f1]
            if abs(qa)>1e-10:
                t=-qb/(2*qa)
                if 0<t<1: vals.append(qa*t*t+qb*t+f0)
            if min(vals)<threshold: raise ValueError("deformación pliega o colapsa triángulo entre claves")
        if np.any(p[:,0]<0) or np.any(p[:,0]>w-1) or np.any(p[:,1]<0) or np.any(p[:,1]>h-1) or np.any(q[:,0]<0) or np.any(q[:,0]>w-1) or np.any(q[:,1]<0) or np.any(q[:,1]>h-1): raise ValueError("nodo fuera del recurso")

def displacement(spec,local):
    keys=spec["claves"]
    for a,b in zip(keys,keys[1:]):
        if local<=b["frame"]:
            t=max(0,(local-a["frame"])/(b["frame"]-a["frame"])); t=t*t*(3-2*t)
            return np.asarray(a["desplazamientos"],dtype=np.float64)*(1-t)+np.asarray(b["desplazamientos"],dtype=np.float64)*t
    return np.asarray(keys[-1]["desplazamientos"],dtype=np.float64)

def render(tile,spec,local):
    w,h=tile.size; grid=spec["rejilla"]; src=mesh(tile.size,grid)
    delta=displacement(spec,local)
    if not np.any(delta): return tile
    dest=src+delta
    mx=np.full((h,w),-1,dtype=np.float32); my=mx.copy()
    for ids in triangles(grid):
        ids=list(ids); a,b,c=dest[ids]; A,B,C=src[ids]
        lo=np.maximum(0,np.floor(np.min([a,b,c],axis=0)).astype(int))
        hi=np.minimum([w-1,h-1],np.ceil(np.max([a,b,c],axis=0)).astype(int))
        x0,y0=lo; x1,y1=hi
        if x1<x0 or y1<y0: continue
        yy,xx=np.ogrid[y0:y1+1,x0:x1+1]
        u=b-a; v=c-a; det=u[0]*v[1]-u[1]*v[0]
        beta=((xx-a[0])*v[1]-(yy-a[1])*v[0])/det
        gamma=(u[0]*(yy-a[1])-u[1]*(xx-a[0]))/det
        mask=(beta>=-1e-7)&(gamma>=-1e-7)&(beta+gamma<=1+1e-7)
        sx=A[0]+beta*(B[0]-A[0])+gamma*(C[0]-A[0])
        sy=A[1]+beta*(B[1]-A[1])+gamma*(C[1]-A[1])
        mx[y0:y1+1,x0:x1+1][mask]=sx[mask]
        my[y0:y1+1,x0:x1+1][mask]=sy[mask]
    if np.any(mx<-.001) or np.any(my<-.001): raise ValueError("malla deja píxeles sin correspondencia")
    # Interpolate premultiplied color to avoid dark edges around alpha.
    rgba=np.asarray(tile.convert("RGBA"),dtype=np.float32)/255
    rgba[:,:,:3]*=rgba[:,:,3:4]
    out=cv2.remap(rgba,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    out[:,:,:3]=np.divide(out[:,:,:3],out[:,:,3:4],out=np.zeros_like(out[:,:,:3]),where=out[:,:,3:4]>1e-6)
    return Image.fromarray(np.uint8(np.rint(np.clip(out,0,1)*255)))
