"""Deterministic translational sphere physics; no spin, general mesh or articulated contacts."""
import numpy as np
HZ=240; DURATION=10.; GRAVITY=np.array([0.,0.,-9.81]); R=np.array([.13,.13,.11]); MASS=np.array([1.,1.,.7]); RESTITUTION=.48; FRICTION=.32
# Static AABB (center, half extents): table and stop block.
BOXES=((np.array([0.,0.,.74]),np.array([.88,.53,.05])),(np.array([.70,0.,.88]),np.array([.07,.25,.09])))
P0=np.array([[-.65,0,1.72],[.05,0,1.72],[-1.12,.30,2.12]])
V0=np.array([[1.8,0,0],[0.,0,0],[-.12,-.08,0]])

def contact(p,v,n,depth):
    p+=n*max(depth,0.)
    vn=float(v@n)
    if vn<0:
        j=-(1+(RESTITUTION if vn<-.35 else 0))*vn
        v+=j*n
        tangent=v-(v@n)*n; speed=np.linalg.norm(tangent)
        if speed>1e-12:v-=tangent*min(1.,FRICTION*j/speed)

def box_contact(p,v,r,c,h):
    closest=np.clip(p,c-h,c+h);delta=p-closest;dist=np.linalg.norm(delta)
    if dist>=r:return False
    if dist>1e-10:n=delta/dist;depth=r-dist
    else:
        d=h-abs(p-c);axis=int(np.argmin(d));n=np.zeros(3);n[axis]=1 if p[axis]>=c[axis] else -1;depth=r+d[axis]
    contact(p,v,n,depth);return True

def pair(p,v,i,j):
    delta=p[j]-p[i];dist=np.linalg.norm(delta);depth=R[i]+R[j]-dist
    if depth<=0:return False
    n=delta/dist if dist>1e-10 else np.array([1.,0,0]);a,b=1/MASS[i],1/MASS[j];p[i]-=n*depth*a/(a+b);p[j]+=n*depth*b/(a+b)
    rel=v[j]-v[i];vn=float(rel@n)
    if vn<0:
        impulse=-(1+(RESTITUTION if vn<-.35 else 0))*vn/(a+b);v[i]-=impulse*a*n;v[j]+=impulse*b*n
        tang=rel-vn*n;speed=np.linalg.norm(tang)
        if speed>1e-12:
            f=min(speed/(a+b),FRICTION*impulse)*tang/speed;v[i]+=a*f;v[j]-=b*f
    return True

def simulate(enabled=True):
    p=P0.copy();v=V0.copy();n=int(DURATION*HZ)+1;positions=np.empty((n,len(R),3));velocities=np.empty_like(positions);events=np.zeros((n,3),int)
    positions[0]=p;velocities[0]=v;dt=1/HZ
    for k in range(1,n):
        v+=GRAVITY*dt;p+=v*dt
        if enabled:
            for _ in range(5):
                for i,r in enumerate(R):
                    if p[i,2]<r:contact(p[i],v[i],np.array([0.,0.,1.]),r-p[i,2]);events[k,0]+=1
                    for c,h in BOXES:events[k,1]+=box_contact(p[i],v[i],r,c,h)
                for i in range(len(R)):
                    for j in range(i+1,len(R)):events[k,2]+=pair(p,v,i,j)
        positions[k]=p;velocities[k]=v
    return positions,velocities,events

def sample(positions,t):
    if not np.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
    x=t*HZ;k=min(int(x),len(positions)-2);q=x-k;return positions[k]*(1-q)+positions[k+1]*q
