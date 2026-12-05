"""Illustrative authored communication styles; no personality inference.
A common stimulus drives profile-specific reaction timing and the v0.43 pose solver.
"""
import math
from dataclasses import dataclass
import numpy as np
import acting_engine as acting
from rig_engine import ease5
DURATION=2.; STIMULUS=.30; FPS=24
@dataclass(frozen=True)
class Profile:
    label:str; delay:float; rise:float; hold:float; release:float
    face:float; gesture:float; lean:float; tilt:float; gaze:float
    curl:float; breath_period:float; blink:float; asymmetry:float
PROFILES={
    'calm':Profile('Tranquilo',.16,.35,.22,.65,.42,.32,.025,.025,.035,.20,3.8,1.55,.06),
    'energetic':Profile('Enérgico',.035,.50,.15,.66,1.,1.,-.045,.02,.015,.08,2.8,1.66,.05),
    'reserved':Profile('Reservado',.28,.37,.22,.62,.56,.24,.10,-.085,-.14,.43,3.5,1.75,.24),
    'confident':Profile('Seguro',.09,.45,.14,.67,.68,.76,-.025,.055,.055,.13,3.4,1.54,.23),
}

def sample(t,key):
    if not math.isfinite(t) or not 0<=t<=DURATION or key not in PROFILES:raise ValueError('Invalid profile or time')
    p=PROFILES[key];a=STIMULUS+p.delay;b=a+p.rise;c=b+p.hold
    q=ease5((t-a)/p.rise)*(1-ease5((t-c)/p.release))
    n,s=acting.PRESETS['neutral'],acting.PRESETS['surprise'];v=np.array(n[0])+q*p.face*(np.array(s[0])-np.array(n[0]));out=dict(zip(acting.CHANNELS,v))
    out['lean']+=p.lean*(.4+.6*q);out['tilt']+=p.tilt*(.4+.6*q);out['gz']+=p.gaze*(.25+.75*q)
    out['curl']=p.curl*(1-.65*q);out['breath']=.008*math.sin(2*math.pi*t/p.breath_period)
    out['blink']=ease5((t-p.blink+.08)/.08)*ease5((p.blink+.14-t)/.14)
    for i,name,sign in [(1,'left',1),(2,'right',-1)]:
        amp=p.gesture*(1-p.asymmetry if i==2 else 1);goal=np.array(n[i])+q*amp*(np.array(s[i])-np.array(n[i]));goal[0]+= .008*math.sin(5*t+i)*q;out[name]=goal*np.array([sign,1,1])
    out.update(beat='surprise' if q>.5 else 'neutral',response=q,profile=key)
    return out

def transforms(asset,t,key):
    return acting.pose_from_controls(asset,t,sample(t,key))
