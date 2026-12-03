"""Continuous registered qualitative knee demonstration."""
import math
import numpy as np
from motion_engine import ease,knee,sample
from cinematic_engine import registration,lerp
from anatomy_engine import patellar_shift,endpoints,tibial_transform
TERMS={'cuádriceps':'distal_quadriceps','tendón cuadricipital':'quadriceps_tendon','patela':'patella','ligamento patelar':'patellar_ligament','tibia':'tibia'}
def state(t,duration,reveal_end):
    if not 0<=t<=duration or not 0<reveal_end<duration:raise ValueError('timeline')
    e=ease(t/1.5);p=sample('knee_discomfort',6,0)
    p.update(drop=.005+.035*e,root_y=.025*e,lean=11*e,head_pitch=3*e,discomfort=.25*e)
    for side in (-1,1):
        hip=(side*.32,0.,1.34-p['drop']);ank=(side*.32,-p['root_y'],.02)
        p['legs'][side]=(hip,knee(hip,ank),ank)
    h,k,a=[np.array(v)+[0,p['root_y'],0] for v in p['legs'][1]]
    mat,bend=registration(h,k,a)
    if bend>45:raise ValueError('refined knee flexion range exceeded')
    app=ease((t-.7)/max(.5,reveal_end-.9));q=ease((t-(reveal_end-1.45))/1.45)
    move=ease((t-reveal_end)/max(.5,(duration-reveal_end)*.32));ret=ease((t-reveal_end-(duration-reveal_end)*.52)/max(.5,(duration-reveal_end)*.48))
    angle=bend*(1-move)+12*move+27*ret
    target=lerp((0,0,2.15),k,app)+np.array([0,0,.04*app]);az=math.radians(18+13*ease((t-reveal_end)/max(.5,duration-reveal_end)))
    dist=12-7*app;pos=target+[dist*math.sin(az),-dist*math.cos(az),1.2*(1-app)+.30*app]
    return dict(pose=p,knee=k,matrix=mat,angle=float(angle),bend=bend,reveal=q,target=target,position=pos,scale=2.65*(1-app)+.90*app,pose_time=min(t,1.5))
def anchor(name,angle):
    if name=='distal_quadriceps':return np.array([.12,-.80,2.60])
    if name=='quadriceps_tendon':return (np.array([0.,-.65,1.75])+np.array([0.,-1.02,.96])+patellar_shift(angle))/2
    if name=='patella':return np.array([0.,-1.23,.60])+patellar_shift(angle)
    if name=='patellar_ligament':
        a,b=endpoints(name,angle);return (a+b)/2+np.array([0,.08*math.sin(math.radians(angle)),0])
    if name=='tibia':return tibial_transform(np.array([0.,-.33,-1.85]),angle)
    raise ValueError('unknown anatomical anchor')
def world_anchor(name,s):return (s['matrix']@np.r_[anchor(name,s['angle']),1])[:3]
