"""Reusable kinematic action tracks, foot contacts and native-rig IK."""
import math
import numpy as np
import full_human_rig as rig
from rig_engine import ease5, solve_chain
from asset_engine import swing
FPS=24; DURATION=10.; FLOOR=.024
# Each action is an independently sampled interval in the reference composition.
ACTIONS=(('caminar',0.,3.5),('girar',3.5,4.5),('saludar',4.5,5.7),('sentarse',5.7,7.0),('reposo sentado',7.,8.0),('levantarse',8.,9.3),('reposo',9.3,10.))
ORIGIN=np.array([-.90,-.32,FLOOR]); END=ORIGIN+np.array([1.12,0,0]); SEAT_CENTER=(float(END[0]),.19,.42); SEAT_TOP=.455

def phase(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid action time')
    return next((n for n,a,b in ACTIONS if a<=t<b),ACTIONS[-1][0])
def progress(t,a,b):return ease5((t-a)/(b-a))
def yaw(angle):return rig.rotation([0,0,1],angle)
def foot_targets(asset,t):
    """Fixed world stance anchors; alternating swing trajectories; pivot in two steps."""
    phase(t);h=asset['head'];ix=asset['ix'];feet={s:h[ix['foot.'+s]] for s in 'LR'};angles={s:math.pi/2 for s in 'LR'};W=yaw(math.pi/2)
    p={s:ORIGIN+W@v for s,v in feet.items()};offset={s:0. for s in 'LR'};swinging=None
    for k,(s,length) in enumerate(zip('LRLRL',(.28,.56,.56,.56,.28))):
        a,b=k*.7,(k+1)*.7;u=np.clip((t-a)/(b-a),0,1);offset[s]+=length*ease5(u)
        if 0<u<1:p[s][2]+=.085*math.sin(math.pi*u)**2;swinging=s
    for s in 'LR':p[s][0]+=offset[s]
    root=ORIGIN+np.array([sum(offset.values())/2,0,0]);angle=math.pi/2
    if t>=3.5:
        root=END.copy();angle=math.pi/2*(1-progress(t,3.5,4.5))
        for s,a,b in [('L',3.5,4.),('R',4.,4.5)]:
            u=float(np.clip((t-a)/(b-a),0,1));q=ease5(u);p[s]=(1-q)*(END+W@feet[s])+q*(END+feet[s]);p[s][2]+=.06*math.sin(math.pi*u)**2;angles[s]=math.pi/2*(1-q)
            if 0<u<1:swinging=s
    sit=progress(t,5.7,7.)*(1-progress(t,8.,9.3));root+=np.array([0,.43*sit,-.325*sit]);root[2]-=.035*(1-sit)
    if t<3.5:root[2]-=.018*math.sin(math.pi*t/.7)**2
    return dict(feet=p,angles=angles,root=root,yaw=angle,sit=sit,swing=swinging,action=phase(t))

def transforms(asset,t):
    c=foot_targets(asset,t);h=asset['head'];ix=asset['ix'];W=yaw(c['yaw']);n=len(h);R=np.repeat(W[None],n,axis=0);d=np.repeat(c['root'][None],n,axis=0);drive={};local={};res={};sit=c['sit'];walk=math.sin(2*math.pi*t/1.4)*progress(t,0,.25)*(1-progress(t,3.15,3.5));wave=progress(t,4.5,5.0)*(1-progress(t,5.2,5.7))
    for s,sign in [('L',1),('R',-1)]:
        A,B,C=[ix[k+'.'+s] for k in ('upperleg01','lowerleg01','foot')];a,b,f=h[[A,B,C]];hip=W@a+c['root'];goal=c['feet'][s];sol=solve_chain(hip,goal,W@np.array([0,-1.,0]),np.linalg.norm(b-a),np.linalg.norm(f-b));_,mid,end=sol['points'];res[s]=sol['residual'];U=swing(W@(b-a),mid-hip)@W;L=swing(W@(f-b),end-mid)@W
        drive.update({A:U,ix['upperleg02.'+s]:U,B:L,ix['lowerleg02.'+s]:L,C:yaw(c['angles'][s])})
        # Relaxed arms, reciprocal swing, one hand raised in greeting, hands forward while sitting.
        A,B,C=[ix[k+'.'+s] for k in ('upperarm01','lowerarm01','wrist')];a,b,f=h[[A,B,C]];goal=np.array([sign*.235,-.055+sign*.12*walk,.91]);goal=(1-sit)*goal+sit*np.array([sign*.20,-.40,1.00]);w=wave if s=='L' else 0.;goal=(1-w)*goal+w*np.array([.44,-.23,1.43+.016*math.sin(15*t)])
        points=solve_chain(a,goal,np.array([sign*.7,.85,-.05]),np.linalg.norm(b-a),np.linalg.norm(f-b))['points'];_,mid,end=points;U=swing(b-a,mid-a);L=swing(f-b,end-mid)
        # Arm rotations are relative to the world torso yaw.
        drive.update({A:W@U,ix['upperarm02.'+s]:W@U,B:W@L,ix['lowerarm02.'+s]:W@L,C:W@L@rig.rotation([0,1,0],w*.18*math.sin(15*t))})
    for i,name in enumerate(asset['names']):
        p=asset['parent'][i]
        if p<0:continue
        pivot=R[p]@h[i]+d[p];G=drive.get(i,R[p]@local.get(name,np.eye(3)));R[i]=G;d[i]=pivot-G@h[i]
    c['residual']=res;return R,d,c
