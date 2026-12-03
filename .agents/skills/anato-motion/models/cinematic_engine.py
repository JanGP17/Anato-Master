"""Continuous camera and registered qualitative anatomy in a shared 3D world."""
import math
import numpy as np
from motion_engine import sample,ease
from anatomy_engine import PIVOT

VERSION='0.8.0-dev'
MODEL_SCALE=.20

def lerp(a,b,s):return np.asarray(a,float)*(1-s)+np.asarray(b,float)*s

def rotation_x(degrees):
    a=math.radians(degrees);c,s=math.cos(a),math.sin(a)
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])

def registration(hip,knee,ankle):
    """Align model pivot with knee; align axes to the two sagittal segments."""
    h,k,a=map(lambda v:np.asarray(v,float),(hip,knee,ankle));up=h-k;down=k-a
    if not all(v.shape==(3,) and np.isfinite(v).all() for v in (h,k,a)) or min(np.linalg.norm(up),np.linalg.norm(down))<1e-8 or max(abs(up[0]),abs(down[0]))>1e-6:
        raise ValueError('Expected nondegenerate sagittal segments')
    axis=lambda v:math.degrees(math.atan2(-v[1],v[2]))
    femur=axis(up); bend=axis(down)-femur
    if not -1e-6<=bend<=120:raise ValueError('Unsupported flexion')
    r=rotation_x(femur);offset=k-MODEL_SCALE*r@PIVOT
    matrix=np.eye(4);matrix[:3,:3]=MODEL_SCALE*r;matrix[:3,3]=offset
    return matrix,bend

def state(t,seconds=6):
    if not math.isfinite(t) or not math.isfinite(seconds) or seconds<=0 or not 0<=t<=seconds:raise ValueError('Invalid time')
    u=t/seconds
    pose=sample('knee_discomfort',seconds,seconds*min(.50,u*1.65))
    hip,knee,ankle=map(np.array,pose['legs'][1]);shift=np.array([0,pose['root_y'],0]);hip+=shift;knee+=shift;ankle+=shift
    matrix,bend=registration(hip,knee,ankle)
    approach=ease((u-.25)/.27);focus=ease((u-.48)/.25); reveal=ease((u-.46)/.18)
    demo=ease((u-.68)/.14);returning=ease((u-.85)/.15)
    angle=bend*(1-demo)+25*demo+28*returning
    target=lerp((0,.1,2.20),knee,approach)+np.array([0.,0.,-.045*focus])
    # Orbit around the same knee; no cut, no pixel-space morph.
    az=math.radians(22+34*focus);dist=12-7*approach
    pos=target+np.array([dist*math.sin(az),-dist*math.cos(az),1.65*(1-approach)+.45*approach])
    scale=2.65*(1-approach)+.98*approach-.10*focus
    return dict(pose=pose,knee=knee,matrix=matrix,angle=angle,initial_angle=bend,reveal=reveal,deep=.85*ease((u-.62)/.17),target=target,position=pos,scale=scale,phase='context' if u<.29 else 'focus' if u<.48 else 'reveal' if u<.69 else 'mechanism')
