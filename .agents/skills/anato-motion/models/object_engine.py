"""Scripted rigid object interaction with world-space hand IK and grasp attachment.
No general collision/contact physics; grasp is a calibrated kinematic approximation.
"""
import math
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
import full_human_rig as rig
import speech_engine as speech
from rig_engine import ease5, solve_chain
from asset_engine import swing
DURATION=12.; TABLE_Z=1.01; RADIUS=.025; HEIGHT=.11
REST=np.array([.29,-.245,TABLE_Z+HEIGHT/2]); SHOW=np.array([.33,-.255,1.27])

def q(t,a,b):return float(np.clip(ease5((t-a)/(b-a)),0,1))

def state(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid scene time')
    reach=q(t,.35,2.2)*(1-q(t,9.8,11.6)); grip=q(t,2.2,2.8)*(1-q(t,9.2,9.8))
    lift=q(t,2.8,4.4)*(1-q(t,7.1,9.2)); center=REST+(SHOW-REST)*lift
    phase='Alcanzar' if t<2.2 else 'Cerrar la mano' if t<2.8 else 'Levantar' if t<4.4 else 'Mostrar' if t<7.1 else 'Devolver' if t<9.2 else 'Soltar' if t<9.8 else 'Reposo'
    return dict(reach=reach,grip=grip,center=center,attached=2.8<=t<=9.2,phase=phase)

def palm(asset):
    h=asset['head'];i=asset['ix'];w=h[i['wrist.L']];a=h[i['finger2-1.L']];b=h[i['finger5-1.L']];mid=(a+b)/2
    f=rig.unit(mid-w);ac=rig.unit((b-a)-f*np.dot(b-a,f));n=-rig.unit(np.cross(f,ac)); basis=np.column_stack((f,ac,-n))
    target=np.column_stack(([0,-1,0],[0,0,-1],[1,0,0])); orientation=target@basis.T
    anchor=mid+.010*f+.025*n
    return w,anchor,orientation,n

def mix(a,b,q):
    return Slerp([0,1],Rotation.from_matrix(np.stack([a,b])))([q]).as_matrix()[0]

def transforms(asset,t,timeline):
    s=state(t);baseR,based=speech.transforms(asset,t,timeline);R=baseR.copy();d=based.copy();h=asset['head'];ix=asset['ix'];w,anchor,orientation,n=palm(asset)
    A,B,C=(ix[k] for k in ('upperarm01.L','lowerarm01.L','wrist.L'));a,b,c=h[[A,B,C]];shoulder=R[A]@a+d[A];natural=R[C]@c+d[C];desired=s['center']-orientation@(anchor-w)
    target=(1-s['reach'])*natural+s['reach']*desired;old_elbow=R[B]@b+d[B];pole=old_elbow-shoulder
    # Avoid an unstable bend plane at extension; elbow remains to the outside.
    pole=(1-s['reach'])*pole+s['reach']*np.array([.25,.10,-.45])
    points=solve_chain(shoulder,target,pole,np.linalg.norm(b-a),np.linalg.norm(c-b))['points'];_,elbow,end=points
    upper=swing(baseR[A]@(b-a),elbow-shoulder)@baseR[A];lower=swing(baseR[B]@(c-b),end-elbow)@baseR[B]
    wrist=mix(baseR[C],orientation,s['reach']);driven={A:upper,ix['upperarm02.L']:upper,B:lower,ix['lowerarm02.L']:lower,C:wrist}
    changed=set()
    for i,name in enumerate(asset['names']):
        p=asset['parent'][i]
        if i!=A and p not in changed:continue
        changed.add(i);pivot=R[p]@h[i]+d[p]
        G=driven.get(i)
        if G is None:
            rel=baseR[p].T@baseR[i]
            if name.startswith('finger') and name.endswith('.L'):
                f,j=map(int,name[6:-2].split('-'));direction=rig.unit(asset['tail'][i]-h[i]);axis=np.cross(direction,n)
                # Native curl axes from the palm plane; individual phalanges.
                if np.linalg.norm(axis)>1e-8:
                    curl=(.36 if f==1 else .83)*[.85,1,.78][j-1]*s['grip'];grasp=rig.rotation(axis,curl);rel=mix(rel,grasp,s['reach'])
            G=R[p]@rel
        R[i]=G;d[i]=pivot-G@h[i]
    # Shift eye gaze briefly toward the object during acquisition and return.
    gaze=q(t,.35,1.5)*(1-q(t,3.3,4.5)) + q(t,7.15,8.3)*(1-q(t,9.5,10.3))
    for suffix in ('L','R'):
        i=ix['eye.'+suffix];pivot=R[i]@h[i]+d[i];forward=R[i]@np.array([0.,-1.,0.]);goal=rig.unit(s['center']-pivot)
        angle=math.acos(float(np.clip(forward@goal,-1,1)));weight=min(1,.28/max(angle,1e-8))*gaze
        G=mix(R[i],swing(forward,goal)@R[i],weight);R[i]=G;d[i]=pivot-G@h[i]
    contact=R[C]@anchor+d[C];s['hand_anchor']=contact;s['residual']=float(np.linalg.norm(contact-s['center']));s['actual_wrist']=R[C]@c+d[C]
    return R,d,s
