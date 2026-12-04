"""Renderer-independent motion sequence with explicit world-space foot anchors."""
import math
import numpy as np
import rig_engine as rig

DURATION=10
TURN=math.radians(55)
STEPS=((.4,1.1,1,(.32,-.36)),(1.1,1.8,-1,(-.32,-.72)),(1.8,2.5,1,(.32,-1.08)),(2.5,3.2,-1,(-.32,-1.44)),(3.2,3.9,1,(.32,-1.44)))


def rotation(yaw):
    c,s=math.cos(yaw),math.sin(yaw)
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])


def progress(t,a,b):
    return rig.ease5((t-a)/(b-a))


def sample(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid composition time')
    center=np.array([0.,-1.44,0.]);rot=rotation(TURN)
    turn_steps=tuple((a,b,side,tuple((center+rot@np.array([side*.32,0.,0.]))[:2])) for a,b,side in ((4.3,5.,1),(5.,5.7,-1)))
    feet={side:np.array([side*.32,0.,.02]) for side in rig.SIDES};stance={s:True for s in rig.SIDES}
    swing={s:0. for s in rig.SIDES}
    for a,b,side,xy in STEPS+turn_steps:
        if t<=a:continue
        q=progress(t,a,b);target=np.r_[xy,.02];feet[side]=(1-q)*feet[side]+q*target
        if t<b:
            feet[side][2]+=.13*math.sin(math.pi*q)**2;stance[side]=False;swing[side]=math.sin(math.pi*q)**2
    yaw=TURN*progress(t,4.3,5.7);R=rotation(yaw)
    root=(feet[-1]+feet[1])*.5;root[2]=0.
    # Root follows support midpoint, not a dynamic balance model.
    drop=.095+.01*sum(swing.values());legs={};arms={};residual={}
    gesture=rig.sample(float(np.clip(t-6,0,4)*1.5))
    weight=progress(t,5.7,6.2)
    for side in rig.SIDES:
        ankle=R.T@(feet[side]-root)
        leg=rig.solve_chain((side*.32,0.,1.34-drop),ankle,(0,-1,0),rig.THIGH,rig.SHIN)
        arm_swing=.16*(swing[-side]-swing[side])
        wrist=np.array([side*.85,-.12+arm_swing,1.88])*(1-weight)+gesture['arms'][side][2]*weight
        arm=rig.solve_chain((side*.57,.015,2.83),wrist,(side,.25,-.8),rig.UPPER_ARM,rig.FOREARM)
        legs[side]=leg['points'];arms[side]=arm['points'];residual[side]=(arm['residual'],leg['residual'])
    phase='walk' if t<3.9 else 'pause' if t<4.3 else 'turn' if t<5.7 else 'gesture' if t<9.8 else 'rest'
    return dict(root_y=0.,drop=drop,lean=0.,head_pitch=1.5*math.sin(t*2),discomfort=0.,pointing=0.,legs=legs,arms=arms,phase={},seated=0.,effort=0.,surprise=0.,world_root=root,yaw=yaw,world_feet=feet,stance=stance,residual=residual,action=phase)
