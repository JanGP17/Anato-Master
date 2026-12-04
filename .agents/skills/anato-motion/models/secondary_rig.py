"""Optional secondary joint prototype on the existing nine-group asset.
Uses geometric masks, not the original full MakeHuman weights.
"""
import math
import numpy as np
import asset_engine as ae
import composition_engine as motion

DURATION=8.

def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)

def rot(axis,angle):
    x,y,z=np.eye(3)[axis];K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+math.sin(angle)*K+(1-math.cos(angle))*(K@K)

def controls(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
    q=smooth(t/.65)*smooth((8-t)/.65);p=2*math.pi*t/4
    return dict(twist=q*.16*math.sin(p),lean=q*.065*math.sin(p+.4),
                nod=q*.17*math.sin(p*2-.4),look=q*.26*math.sin(p+.6),
                wrist=q*.29*math.sin(p*2+.7),ankle=q*.08*math.sin(p))

def blend_rotate(v,pivot,R,mask):
    return v+mask[:,None]*((v-pivot)@R.T+pivot-v)

def deform(asset,t,enabled=True):
    c=controls(t);source=6+t/2
    if not enabled:return ae.deform(asset,source)
    R,d,W,root=ae.transforms(asset,source);v=asset['vertices'];w=asset['weights'];rest=asset['rest'];out=np.zeros_like(v)
    z=v[:,2];h=np.ptp(z);lo=z.min();nz=(z-lo)/h
    chest=np.array([0.,0.,lo+.62*h])+d[0]
    torso=rot(2,c['twist'])@rot(0,c['lean'])
    neck=np.array([0.,0.,lo+.855*h])+d[0]
    head=rot(2,c['look'])@rot(0,c['nod'])
    for i in range(9):
        part=v@R[i].T+d[i]
        if i==0:
            part=blend_rotate(part,neck,head,smooth((nz-.80)/.10))
            part=blend_rotate(part,chest,torso,smooth((nz-.53)/.23))
        elif i<=4:
            if i in (2,4):
                a,b=rest[i-1];direction=(b-a)/np.linalg.norm(b-a);along=(v-a)@direction/np.linalg.norm(b-a)
                wrist=R[i]@b+d[i];side=-1 if i==2 else 1
                part=blend_rotate(part,wrist,rot(1,side*c['wrist']),smooth((along-.78)/.35))
            part=blend_rotate(part,chest,torso,np.ones(len(v)))
        elif i in (6,8):
            a,b=rest[i-1];ankle=R[i]@b+d[i]
            part=blend_rotate(part,ankle,rot(0,c['ankle']*(1 if i==6 else -1)),1-smooth((nz-.02)/.07))
        out+=w[:,i,None]*part
    return out@W.T+root
