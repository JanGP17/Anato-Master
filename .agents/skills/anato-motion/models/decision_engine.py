"""Bounded utility decisions from explicit scene facts and outcome memory."""
from dataclasses import dataclass
import math
import contextual_behavior_engine as context
import personality_engine as personality

DURATION=3.; FPS=24
TARGET=(-.76,-.38,1.48)
@dataclass(frozen=True)
class Outcome:
    time:float
    success:bool
@dataclass(frozen=True)
class Situation:
    time:float=.55
    urgency:float=.45
    deadline:float=2.6
    partner_available:bool=True

def decide(situation, history=(), profile='confident'):
    s=situation
    if profile not in personality.PROFILES or not all(math.isfinite(x) for x in (s.time,s.urgency,s.deadline)) or not 0<=s.time<s.deadline<=DURATION or not 0<=s.urgency<=1 or type(s.partner_available)!=bool:raise ValueError('Invalid situation')
    records=tuple(history)
    for x in records:
        if not isinstance(x,Outcome) or not math.isfinite(x.time) or x.time<0 or type(x.success)!=bool:raise ValueError('Invalid memory')
    # Only outcomes known by decision time are eligible. Recent records matter more.
    known=tuple(x for x in records if x.time<s.time)
    w=[math.exp(-(s.time-x.time)/2) for x in known]
    trust=(1+sum(v*x.success for v,x in zip(w,known)))/(2+sum(w))
    pressure=max(s.urgency,1-min(1,(s.deadline-s.time)/2))
    scores={'assist':1.4*trust+.25*pressure,'verify':1.35*(1-trust)+.15*(1-pressure),'delegate':.65*pressure+.18,'wait':.05}
    # Explicit deadline estimates, not learned predictions.
    costs={'assist':.65,'verify':1.25,'delegate':.40,'wait':0.}
    feasible=[k for k,cost in costs.items() if cost<=s.deadline-s.time and (k!='delegate' or s.partner_available)]
    choice=max(feasible,key=lambda k:(scores[k],k))
    return dict(action=choice,scores=scores,feasible=feasible,trust=trust,pressure=pressure,memory_count=len(known),estimated_seconds=costs[choice])

class DecisionScene:
    def __init__(self,history=(),situation=Situation(),profile='confident'):
        self.result=decide(situation,history,profile);self.situation=situation;self.profile=profile
        kind={'assist':'approval','verify':'question','delegate':'alert','wait':'question'}[self.result['action']]
        self.event=context.Event('request',kind,situation.time,situation.deadline,1,TARGET)
        self.events=(self.event,);self.behavior=context.Behavior(self.events,profile,DURATION)
    def sample(self,t):
        c=self.behavior.sample(t);c['decision']=self.result['action'] if t>=self.situation.time else None;return c
    def transforms(self,asset,t):
        import acting_engine
        return acting_engine.pose_from_controls(asset,t,self.sample(t))

def demo(case):
    if case not in ('success','failure'):raise ValueError('Invalid case')
    return DecisionScene([Outcome(.05,case=='success'),Outcome(.25,case=='success')])
