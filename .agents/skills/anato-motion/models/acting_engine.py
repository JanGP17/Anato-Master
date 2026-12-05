"""Deterministic emotional beats on the native rig; illustrative acting, not emotion recognition."""
import math
import numpy as np
import full_human_rig as rig
from asset_engine import swing
from rig_engine import ease5,solve_chain
DURATION=8.; FPS=24
CHANNELS=('smile','concern','surprise','focus','jaw','gx','gz','lean','yaw','tilt','shrug','curl')
PRESETS={
 'neutral':((0,0,0,0,0,0,0,0,0,0,0,.15),(.23,-.065,.93),(.23,-.065,.93)),
 'joy':((.95,0,.15,0,.25,.04,.06,.04,.08,.08,.025,.12),(.38,-.31,1.25),(.32,-.34,1.17)),
 'surprise':((0,.08,.95,0,.85,0,.10,-.14,0,0,.055,.02),(.32,-.38,1.48),(.32,-.38,1.48)),
 'concern':((0,.85,0,.25,.08,-.12,-.13,.13,-.10,-.09,.012,.55),(.14,-.31,1.18),(.28,-.10,1.03)),
 'doubt':((.08,.30,0,.80,.12,.20,-.04,.06,.13,.15,.045,.28),(.31,-.34,1.26),(.19,-.12,1.03)),
}
KEYS=((0,'neutral'),(.85,'joy'),(1.65,'joy'),(2.55,'surprise'),(3.35,'surprise'),(4.20,'concern'),(5.0,'concern'),(5.85,'doubt'),(6.8,'doubt'),(8.,'neutral'))
BLINKS=(.32,1.92,3.63,5.32,7.45)

def sample(t,intensity=1.):
    if not math.isfinite(t) or not 0<=t<=DURATION or not math.isfinite(intensity) or not 0<=intensity<=1:raise ValueError('Invalid acting controls')
    for (a,x),(b,y) in zip(KEYS,KEYS[1:]):
        if t<=b:
            q=float(ease5((t-a)/(b-a)));break
    neutral=PRESETS['neutral'];values=[]
    for n,p,r in zip(neutral,PRESETS[x],PRESETS[y]):values.append(np.array(n)+intensity*((1-q)*np.array(p)+q*np.array(r)-n))
    c=dict(zip(CHANNELS,values[0]));c['left']=values[1];c['right']=values[2]*[-1,1,1]
    c['blink']=max(float(ease5((t-p+.09)/.09)*ease5((p+.15-t)/.15)) for p in BLINKS)
    c['breath']=.009*math.sin(2*math.pi*t/3.2);c['beat']=y if q>=.5 else x
    return c

def transforms(asset,t,intensity=1.):
    return pose_from_controls(asset,t,sample(t,intensity))

def pose_from_controls(asset,t,controls):
    c=dict(controls);h=asset['head'];ix=asset['ix'];n=len(h);R=np.repeat(np.eye(3)[None],n,axis=0);d=np.zeros((n,3));local={};shift={};drive={};res={}
    rot=rig.rotation
    for name,f in [('spine05',.15),('spine04',.20),('spine03',.20),('spine02',.25),('spine01',.20)]:
        local[name]=rot([0,0,1],c['yaw']*f)@rot([1,0,0],-(c['lean']+c['breath'])*f)
    local['head']=rot([0,1,0],c['tilt'])@rot([1,0,0],.33*c['lean'])@rot([0,0,1],.4*c['gx'])
    local['jaw']=rot([1,0,0],.17*c['jaw'])
    for s,sign in [('L',1),('R',-1)]:
        shift['clavicle.'+s]=np.array([0.,0.,c['shrug']])
        local['eye.'+s]=rot([0,0,1],c['gx'])@rot([1,0,0],c['gz'])
        local['orbicularis03.'+s]=rot([1,0,0],.58*c['blink']+.075*c['smile']+.10*c['focus']-.12*c['surprise'])
        local['orbicularis04.'+s]=rot([1,0,0],-.22*c['blink']-.055*c['smile']+.035*c['surprise'])
        shift['oculi01.'+s]=np.array([-sign*(.003*c['concern']+.002*c['focus']),0,.009*c['surprise']+.004*c['concern']-.004*c['focus']])
        shift['levator05.'+s]=np.array([sign*.005*c['smile'],0,.009*c['smile']-.003*c['concern']])
        shift['risorius03.'+s]=np.array([sign*(.010*c['smile']-.002*c['surprise']),.001*c['smile'],.006*c['smile']-.003*c['concern']])
        shift['oris03.'+s]=np.array([sign*.004*c['smile'],-.001*c['surprise'],.003*c['smile']])
        shift['oris07.'+s]=np.array([sign*.002*c['smile'],0,-.002*c['surprise']-.002*c['concern']])
        a=h[ix['finger2-1.'+s]];b=h[ix['finger5-1.'+s]];w=h[ix['wrist.'+s]];normal=-rig.unit(np.cross(rig.unit((a+b)/2-w),b-a))*sign
        for f in range(1,6):
            for j,ratio in [(1,.7),(2,1.),(3,.75)]:
                k=f'finger{f}-{j}.{s}';i=ix[k];axis=np.cross(asset['tail'][i]-h[i],normal)
                if np.linalg.norm(axis)>1e-8:local[k]=rot(axis,c['curl']*ratio)
    for i,name in enumerate(asset['names']):
        p=asset['parent'][i]
        if p<0:continue
        Q=R[p];pivot=Q@(h[i]+shift.get(name,np.zeros(3)))+d[p]
        if name.startswith('upperarm01.'):
            s=name[-1];sign=1 if s=='L' else -1;A=i;B=ix['lowerarm01.'+s];C=ix['wrist.'+s];a,b,f=h[[A,B,C]];goal=c['left' if s=='L' else 'right']+np.array([0,.006*math.sin(t*4+sign),.005*math.sin(t*3+sign)])
            sol=solve_chain(pivot,goal,np.array([sign*.8,.65,-.25]),np.linalg.norm(b-a),np.linalg.norm(f-b));_,mid,tip=sol['points'];U=swing(Q@(b-a),mid-pivot)@Q;L=swing(Q@(f-b),tip-mid)@Q;res[s]=sol['residual'];hand=L@rot([0,1,0],sign*(.12*c['smile']-.10*c['concern']));forward=rig.unit((h[ix['finger2-1.'+s]]+h[ix['finger5-1.'+s]])/2-f);old=hand@forward;weight=.86*c['surprise']+.30*c['smile'];goal_dir=rig.unit(np.array([sign*.25,-.12,.96]));hand=swing(old,rig.unit((1-weight)*old+weight*goal_dir))@hand
            drive.update({A:U,ix['upperarm02.'+s]:U,B:L,ix['lowerarm02.'+s]:L,C:hand})
        G=drive.get(i,Q@local.get(name,np.eye(3)));R[i]=G;d[i]=pivot-G@h[i]
    c['residual']=res;return R,d,c
