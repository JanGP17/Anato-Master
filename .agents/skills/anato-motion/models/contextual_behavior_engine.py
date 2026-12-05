"""Deterministic event arbitration, interruptible acting and bounded attention.
Events are supplied by a scene, not detected from sensory input.
"""
from dataclasses import dataclass
import math
import numpy as np
import acting_engine as acting
import personality_engine as personality
from rig_engine import ease5

DURATION=6.; FPS=24
KINDS={'question':'doubt','alert':'surprise','approval':'joy'}
@dataclass(frozen=True)
class Event:
    id:str; kind:str; start:float; end:float; priority:int; target:tuple

DEMO=(Event('question','question',1.,4.35,1,(-.76,-.38,1.48)),
      Event('alert','alert',2.35,3.45,3,(.76,-.38,1.48)))

class Behavior:
    def __init__(self,events=DEMO,profile='confident',duration=DURATION):
        if profile not in personality.PROFILES or not math.isfinite(duration) or duration<=0:raise ValueError('Invalid scene')
        self.profile=profile;self.p=personality.PROFILES[profile];self.duration=duration;self.events=tuple(events);ids=set()
        for e in self.events:
            if not isinstance(e,Event) or not e.id or e.id in ids or e.kind not in KINDS or not 0<=e.start<e.end<=duration or type(e.priority)!=int or np.asarray(e.target).shape!=(3,) or not np.isfinite(e.target).all():raise ValueError('Invalid event')
            ids.add(e.id)
        # Compile only decision boundaries. Lower-priority event changes do not restart a response.
        self.transitions=[(0.,None,None)]
        for t in sorted({x for e in self.events for x in (e.start,e.end)}):
            winner=self.winner(t)
            if winner!=self.transitions[-1][1]:self.transitions.append((t,winner,self.sample(t)['vector']))
    def winner(self,t):
        return max((e for e in self.events if e.start<=t<e.end),key=lambda e:(e.priority,e.start,e.id),default=None)
    def goal(self,t,event):
        p=self.p;n=acting.PRESETS['neutral'];s=acting.PRESETS[KINDS[event.kind] if event else 'joy'];amp=1. if event else .36+.10*math.sin(3*t)
        v=np.array(n[0])+amp*p.face*(np.array(s[0])-n[0]);v[7]+=p.lean*.4;v[9]+=p.tilt*.4;v[11]=p.curl*(1-.5*amp)
        if event:
            x,y,z=event.target;v[5]=np.clip(math.atan2(x,-y)*.34,-.34,.34);v[6]=np.clip(math.atan2(1.545-z,math.hypot(x,y)),-.20,.20);v[8]=.12*np.sign(x)
        hands=[]
        for i,sign in ((1,1),(2,-1)):
            g=np.array(n[i])+amp*p.gesture*(1-p.asymmetry if i==2 else 1)*(np.array(s[i])-n[i]);hands.extend(g*[sign,1,1])
        return np.r_[v,hands]
    def sample(self,t):
        if not math.isfinite(t) or not 0<=t<=self.duration:raise ValueError('Invalid time')
        start,event,initial=next(x for x in reversed(self.transitions) if x[0]<=t);target=self.goal(t,event)
        if initial is not None:
            delay=self.p.delay if event else 0.;rise=max(.42,self.p.rise);q=ease5((t-start-delay)/rise);target=(1-q)*initial+q*target
        c=dict(zip(acting.CHANNELS,target[:12]));c['left']=target[12:15];c['right']=target[15:18];c['breath']=.008*math.sin(2*math.pi*t/self.p.breath_period);c['blink']=max(ease5((t-b+.08)/.08)*ease5((b+.14-t)/.14) for b in (1.78,3.96,5.6));c.update(vector=target,event=event.id if event else None,beat=KINDS[event.kind] if event else 'joy');return c
    def transforms(self,asset,t):return acting.pose_from_controls(asset,t,self.sample(t))
