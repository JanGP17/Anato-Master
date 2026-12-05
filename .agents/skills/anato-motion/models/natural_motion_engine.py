"""Opt-in procedural gait refinement on the v0.41 native hierarchy.
World-space sole pivots and two-link IK; not a biomechanical dynamics solver.
"""
import math
import numpy as np
import action_library as base
import full_human_rig as rig
from rig_engine import ease5, solve_chain
from asset_engine import swing
DURATION=base.DURATION

def env(t,a,b,r=.25):return ease5((t-a)/r)*ease5((b-t)/r)
def sole(asset,s):
    h=asset['head'];ix=asset['ix'];v=asset['vertices'];ankle=h[ix['foot.'+s]]
    # Sole envelope of the native foot; use its lowest/front/back support vertices.
    q=v[(np.abs(v[:,0]-ankle[0])<.12)&(v[:,2]<.045)]
    heel=q[q[:,1]>np.quantile(q[:,1],.85)];toe=q[q[:,1]<np.quantile(q[:,1],.15)]
    return np.array([ankle[0],heel[:,1].mean(),q[:,2].min()]),np.array([ankle[0],toe[:,1].mean(),q[:,2].min()])

def controls(asset,t):
    c=base.foot_targets(asset,t);h=asset['head'];ix=asset['ix'];W=base.yaw(c['yaw']);g=env(t,0,3.5,.35);cycle=2*math.pi*t/1.4;sit=c['sit']
    # Continuous pelvis travel: move through stance rather than stop at every step.
    if t<3.5:
        u=t/3.5;r=.10
        # Integral of smoothstep velocity ramp, normalized to unit travel.
        def F(x):return x**3-.5*x**4
        if u<r:travel=r*F(u/r)/(1-r)
        elif u>1-r:travel=1-r*F((1-u)/r)/(1-r)
        else:travel=(u-r/2)/(1-r)
        c['root'][0]=base.ORIGIN[0]+1.12*travel
    c['root']+=W@np.array([.024*g*math.sin(cycle),-.012*g,-.014*g])
    rest=env(t,9.3,10.,.18);c['root']+=np.array([.005*rest*math.sin(7*t),0,-.003*rest*(1+math.sin(6*t))])
    c['pelvis_yaw']=.10*g*math.sin(cycle);c['pelvis_roll']=.045*g*math.cos(cycle)
    c['torso_yaw']=-.21*g*math.sin(cycle);c['lean']=.065*g+.24*env(t,5.35,7.0,.42)+.28*env(t,7.75,9.35,.48)
    c['breath']=.009*math.sin(2*math.pi*t/3.4);c['gait']=g;c['cycle']=cycle;c['roll']={};c['foot_R']={};c['support']={}
    for s in 'LR':
        ankle=h[ix['foot.'+s]];heel,toe=sole(asset,s);a=base.yaw(c['angles'][s]);angle=0.;pivot=heel
        for k,side in enumerate('LRLRL'):
            if side!=s:continue
            start,end=k*.7,(k+1)*.7
            # Toe-off at beginning of swing; heel-first approach and gradual foot-flat.
            if start<=t<start+.22:angle+=.20*env(t,start,start+.22,.09);pivot=toe
            if end-.18<=t<end+.16:angle-=.14*env(t,end-.18,end+.16,.12);pivot=heel
        G=a@rig.rotation([1,0,0],angle);p=c['feet'][s];anchor=p+a@(pivot-ankle);c['feet'][s]=anchor-G@(pivot-ankle);c['foot_R'][s]=G;c['roll'][s]=angle;c['support'][s]=anchor
    return c

def transforms(asset,t,enabled=True):
    if not enabled:return base.transforms(asset,t)
    c=controls(asset,t);h=asset['head'];ix=asset['ix'];W=base.yaw(c['yaw']);n=len(h);R=np.repeat(W[None],n,axis=0);d=np.repeat(c['root'][None],n,axis=0);drive={};res={};local={}
    P=rig.rotation([0,0,1],c['pelvis_yaw'])@rig.rotation([0,1,0],c['pelvis_roll'])
    for s in 'LR':local['pelvis.'+s]=P
    for name,f in [('spine05',.20),('spine04',.25),('spine03',.25),('spine02',.20),('spine01',.10)]:
        local[name]=rig.rotation([0,0,1],c['torso_yaw']*f)@rig.rotation([1,0,0],-(c['lean']+c['breath'])*f)
    local['head']=rig.rotation([0,0,1],-.45*c['torso_yaw'])@rig.rotation([1,0,0],.50*c['lean'])
    sit=c['sit'];walk=math.sin(c['cycle']+.35)*c['gait'];wave=base.progress(t,4.5,5.0)*(1-base.progress(t,5.2,5.7))
    for s,sign in [('L',1),('R',-1)]:
        local['clavicle.'+s]=rig.rotation([0,1,0],sign*.04*walk)
        for f in range(1,6):
            a=h[ix['finger2-1.'+s]];b=h[ix['finger5-1.'+s]];w=h[ix['wrist.'+s]];normal=-rig.unit(np.cross(rig.unit((a+b)/2-w),b-a))*sign
            for j,ratio in [(1,.7),(2,1.),(3,.75)]:
                name=f'finger{f}-{j}.{s}';k=ix[name];axis=np.cross(asset['tail'][k]-h[k],normal)
                if np.linalg.norm(axis)>1e-8:local[name]=rig.rotation(axis,.18*ratio*(1-(wave if s=='L' else 0)))
    # Topological pass solves chains after their actual parent has been updated.
    for i,name in enumerate(asset['names']):
        p=asset['parent'][i]
        if p<0:continue
        pivot=R[p]@h[i]+d[p];Q=R[p]
        if name.startswith(('upperleg01.','upperarm01.')):
            s=name[-1];sign=1 if s=='L' else -1;leg=name.startswith('upperleg');up,lo,end=('upperleg','lowerleg','foot') if leg else ('upperarm','lowerarm','wrist');A=i;B=ix[lo+'01.'+s];C=ix[end+'.'+s];a,b,f=h[[A,B,C]]
            if leg:goal=c['feet'][s];pole=W@np.array([0,-1.,0])
            else:
                target=np.array([sign*.224,-.065+sign*.15*walk,.91]);target=(1-sit)*target+sit*np.array([sign*.20,-.40,1.00]);w=wave if s=='L' else 0.;target=(1-w)*target+w*np.array([.44,-.23,1.43+.016*math.sin(15*t)]);goal=W@target+c['root'];pole=W@np.array([sign*.7,.85,-.05])
            sol=solve_chain(pivot,goal,pole,np.linalg.norm(b-a),np.linalg.norm(f-b));_,mid,tip=sol['points'];U=swing(Q@(b-a),mid-pivot)@Q;L=swing(Q@(f-b),tip-mid)@Q
            drive.update({A:U,ix[up+'02.'+s]:U,B:L,ix[lo+'02.'+s]:L,C:c['foot_R'][s] if leg else L@rig.rotation([0,1,0],w*.18*math.sin(15*t))})
            if leg:res[s]=sol['residual']
        G=drive.get(i,Q@local.get(name,np.eye(3)));R[i]=G;d[i]=pivot-G@h[i]
    c['residual']=res;return R,d,c
