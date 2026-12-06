"""Finite symbolic plan search and deterministic hand/object execution.
Replans at action boundaries on explicit destination availability; no general collision solver.
"""
from dataclasses import dataclass
import heapq, math
import numpy as np
import acting_engine as acting
import object_engine as obj
import full_human_rig as rig
from rig_engine import ease5, solve_chain
from asset_engine import swing

FPS=24; DURATION=6.; START=.25; TABLE_Z=1.025
POSITIONS={'source':np.array([.32,-.26,1.08]),'primary':np.array([.47,-.26,1.08]),'alternate':np.array([.35,-.39,1.08])}
@dataclass(frozen=True)
class State:
    location:str='source'
    finished:bool=False
@dataclass(frozen=True)
class Action:
    name:str; duration:float; cost:float; before:str; after:str
ACTIONS=(Action('take',1.5,1.5,'source','held'),Action('place_primary',2.,2.,'held','primary'),Action('place_alternate',2.,2.5,'held','alternate'),Action('retreat',1.2,1.2,'delivered','delivered'))

def step(s,a,blocked):
    if s.finished:return None
    if a.name=='retreat':return State(s.location,True) if s.location in ('primary','alternate') else None
    if s.location!=a.before or a.after in blocked:return None
    return State(a.after)

def plan(s=State(),blocked=()):
    blocked=frozenset(blocked)
    if not blocked<= {'primary','alternate'} or s.location not in (*POSITIONS,'held') or (s.finished and s.location not in ('primary','alternate')):raise ValueError('Invalid world state')
    queue=[(0.,0,s,())];best={s:0.};serial=0
    while queue:
        cost,_,state,path=heapq.heappop(queue)
        if cost>best[state]:continue
        if state.finished:return path
        for a in ACTIONS:
            nxt=step(state,a,blocked)
            if nxt is None or cost+a.cost>=best.get(nxt,math.inf):continue
            best[nxt]=cost+a.cost;serial+=1;heapq.heappush(queue,(cost+a.cost,serial,nxt,path+(a,)))
    return None

class Scene:
    def __init__(self,blocked_after_take=('primary',)):
        self.blocked=frozenset(blocked_after_take); self.initial=plan(); self.executed=[];self.replans=[];s=State();t=START;blocked=frozenset();pending=self.initial
        while pending:
            a=pending[0];nxt=step(s,a,blocked)
            if nxt is None:raise RuntimeError('Invalid execution')
            self.executed.append((t,t+a.duration,a,s,nxt));t+=a.duration;s=nxt;pending=pending[1:]
            if a.name=='take':
                blocked=self.blocked;new=plan(s,blocked);self.replans.append((t,tuple(x.name for x in pending),None if new is None else tuple(x.name for x in new)));pending=new
        self.final=s;self.end=t
    def sample(self,t):
        if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
        center=POSITIONS['source'].copy();reach=grip=0.;attached=False;phase='ready';above=.14;dest=None
        # Approach over the tabletop; keep object stationary until grasp is complete.
        if t>=START:
            u=min(1,(t-START)/ACTIONS[0].duration);reach=ease5(u/.70);grip=ease5((u-.70)/.30);phase='take';attached=u>=1
        for a,b,action,old,new in self.executed[1:]:
            if t<a:break
            u=float(np.clip((t-a)/(b-a),0,1));phase=action.name
            if action.name.startswith('place_'):
                dest=new.location;reach=1.;grip=1.-ease5((u-.85)/.15);attached=u<.85
                f=ease5((u-.20)/.45);center=(1-f)*POSITIONS['source']+f*POSITIONS[dest];center[2]+=above*ease5(u/.20)*(1-ease5((u-.65)/.20))
            else:
                reach=1.-ease5(u);grip=0.;attached=False
        if t>=self.end:phase='done' if self.final.finished else 'wait'
        # When grasping, palm center is the object center; approach and retreat above it.
        return dict(center=center,reach=reach,grip=grip,attached=attached,phase=phase,destination=dest,blocked=self.blocked if t>=START+ACTIONS[0].duration else frozenset(),complete=self.final.finished and t>=self.end)
    def transforms(self,asset,t):
        s=self.sample(t);c=acting.sample(0,0);c['breath']=0.;c['blink']=0.;R,d,_=acting.pose_from_controls(asset,0,c);baseR=R.copy();based=d.copy();h=asset['head'];ix=asset['ix'];w,anchor,orientation,n=obj.palm(asset)
        A,B,C=[ix[k] for k in ('upperarm01.L','lowerarm01.L','wrist.L')];a,b,f=h[[A,B,C]];shoulder=R[A]@a+d[A];neutral=R[C]@f+d[C];q=s['reach'];desired=s['center']-orientation@(anchor-w)
        target=(1-q)*neutral+q*desired;target[2]+=.22*math.sin(math.pi*q)**2
        pole=(1-q)*(R[B]@b+d[B]-shoulder)+q*np.array([.25,.10,-.45]);sol=solve_chain(shoulder,target,pole,np.linalg.norm(b-a),np.linalg.norm(f-b));_,elbow,end=sol['points'];U=swing(baseR[A]@(b-a),elbow-shoulder)@baseR[A];L=swing(baseR[B]@(f-b),end-elbow)@baseR[B];G=obj.mix(baseR[C],orientation,q)
        drive={A:U,ix['upperarm02.L']:U,B:L,ix['lowerarm02.L']:L,C:G};changed=set()
        for i,name in enumerate(asset['names']):
            p=asset['parent'][i]
            if i!=A and p not in changed:continue
            changed.add(i);pivot=R[p]@h[i]+d[p];rel=baseR[p].T@baseR[i]
            if name.startswith('finger') and name.endswith('.L'):
                f,j=map(int,name[6:-2].split('-'));axis=np.cross(rig.unit(asset['tail'][i]-h[i]),n)
                if np.linalg.norm(axis)>1e-8:rel=obj.mix(rel,rig.rotation(axis,(.36 if f==1 else .83)*[.85,1,.78][j-1]*s['grip']),q)
            R[i]=drive.get(i,R[p]@rel);d[i]=pivot-R[i]@h[i]
        s['hand_anchor']=R[C]@anchor+d[C];s['contact_error']=float(np.linalg.norm(s['hand_anchor']-s['center']));s['ik_error']=sol['residual'];return R,d,s
