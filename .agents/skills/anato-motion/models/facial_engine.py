"""Native facial bones, procedural expressions and gaze, independent of speech."""
import math
import numpy as np
import full_human_rig as rig
from rig_engine import ease5
DURATION=12.
CHANNELS=('smile','concern','surprise','focus','jaw','gaze_x','gaze_z')
# Channels: expressive strength [0,1]; gaze angles in radians.
KEYS=((0,(0,0,0,0,0,0,0)),(1.2,(0,0,0,.1,0,-.17,.06)),(2.5,(.85,0,0,0,.15,.08,0)),(3.5,(.85,0,0,0,.15,.08,0)),(4.8,(0,.8,0,.25,.03,-.20,-.09)),(5.8,(0,.8,0,.25,.03,-.20,-.09)),(7.0,(0,0,.85,0,.8,.13,.12)),(7.8,(0,0,.85,0,.8,.13,.12)),(9.1,(0,.12,0,.85,.04,.18,-.12)),(10.1,(0,.12,0,.85,.04,.18,-.12)),(12,(0,0,0,0,0,0,0)))
BLINKS=((.85,.10,.16),(3.9,.085,.145),(6.32,.09,.16),(8.42,.09,.16),(10.65,.09,.15))
def controls(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid expression time')
    for (a,x),(b,y) in zip(KEYS,KEYS[1:]):
        if t<=b:
            q=float(np.clip(ease5((t-a)/(b-a)),0,1));vals=(1-q)*np.array(x)+q*np.array(y);break
    c=dict(zip(CHANNELS,vals));c['blink']=max(ease5((t-(p-close))/close)*ease5(((p+op)-t)/op) for p,close,op in BLINKS);c["blink"]=float(np.clip(c["blink"],0,1));return c

def transforms(asset,t,enabled=True):
    baseR,based=rig.transforms(asset,t);c=controls(t)
    if not enabled:return baseR,based
    h=asset['head']; R=baseR.copy();d=based.copy(); local={};shift={}
    def add(n,axis,angle):local[n]=rig.rotation(axis,angle)
    smile,concern,surprise,focus,jaw,gx,gz=(c[k] for k in CHANNELS);blink=c['blink']
    add('jaw',[1,0,0],.14*jaw)
    for s,sign in [('L',1),('R',-1)]:
        # Eye actors and their original weighted vertices share the same local rotation.
        local['eye.'+s]=rig.rotation([0,0,1],float(gx))@rig.rotation([1,0,0],float(gz))
        add('orbicularis03.'+s,[1,0,0],.58*blink+.075*smile+.10*focus-.12*surprise)
        add('orbicularis04.'+s,[1,0,0],-.22*blink-.055*smile+.035*surprise)
        shift['oculi01.'+s]=np.array([-sign*(.003*concern+.002*focus),0,.009*surprise+.004*concern-.004*focus])
        shift['levator05.'+s]=np.array([sign*.005*smile,0,.009*smile-.003*concern])
        shift['risorius03.'+s]=np.array([sign*(.010*smile-.002*surprise),.001*smile,.006*smile-.003*concern])
        shift['oris03.'+s]=np.array([sign*.004*smile,-.001*surprise,.003*smile])
        shift['oris07.'+s]=np.array([sign*.002*smile,0,-.002*surprise-.002*concern])
    # Recompose each descendant from the original relative transform; do not disturb torso/limbs.
    for i,n in enumerate(asset['names']):
        p=asset['parent'][i]
        if p<0:continue
        if n not in local and n not in shift and np.array_equal(R[p],baseR[p]) and np.array_equal(d[p],based[p]):continue
        rel=baseR[p].T@baseR[i]; pivot=R[p]@h[i]+d[p]+R[p]@shift.get(n,np.zeros(3));R[i]=R[p]@rel@local.get(n,np.eye(3));d[i]=pivot-R[i]@h[i]
    return R,d

def deform(asset,t,enabled=True):
    R,d=transforms(asset,t,enabled);v=asset['vertices'];out=np.zeros_like(v)
    for i,(ids,w) in enumerate(asset['sparse']):
        if len(ids):out[ids]+=w[:,None]*(v[ids]@R[i].T+d[i])
    return out

def oral_material(asset,colors):
    """Tint the recessed oral surface, without inventing teeth or tongue geometry."""
    v=asset['vertices'];x,y,z=v.T
    # The mouth opening on the pinned hm08 rest mesh is around z=1.48 m.
    # Restrict the tint to the recessed central lip/oral region.
    def smooth(u):
        u=np.clip(u,0,1);return u*u*(3-2*u)
    recessed=smooth((y-(-.154+.28*abs(x)))/.005)
    mask=recessed*smooth((.026-abs(x))/.009)*smooth((z-1.465)/.007)*smooth((1.497-z)/.007)
    return np.clip(colors.astype(float)*(1-mask[:,None])+np.array([47,19,23])*mask[:,None],0,255).astype(np.uint8)
