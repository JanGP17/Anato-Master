"""Deterministic secondary animation on native rig. Kinematic, not cloth physics."""
import math
import numpy as np
import full_human_rig as rig
import facial_engine as face
import appearance_engine as app
from rig_engine import solve_chain,ease5
from asset_engine import swing
DURATION=12.; HZ=96

def damped(driver,hz=HZ,frequency=2.2,damping=.65,limit=.02):
    """Semi-implicit fixed-step damped spring following bounded motion input."""
    driver=np.asarray(driver,float)
    if not np.isfinite(driver).all() or hz<=0 or frequency<=0 or damping<=0 or limit<=0:raise ValueError('Invalid spring input')
    y=np.zeros_like(driver);v=np.zeros_like(driver[0]);w=2*math.pi*frequency;dt=1/hz
    if w*dt>.4:raise ValueError('Time step too large')
    for i in range(1,len(driver)):
        v+=(w*w*(driver[i]-y[i-1])-2*damping*w*v)*dt
        y[i]=np.clip(y[i-1]+v*dt,-limit,limit)
        v=np.where(abs(y[i])>=limit,0.,v)
    return y

class Dynamics:
    def __init__(self,asset,look):
        self.a=asset;self.look=look
        self.time=np.linspace(0,DURATION,int(DURATION*HZ)+1)
        q=np.array([np.r_[*rig.controls(float(t))[:2],rig.controls(float(t))[-1]] for t in self.time]);vel=np.gradient(q,1/HZ,axis=0)
        self.cloth=damped(np.clip(-.018*(vel[:,0]+vel[:,3]+.6*vel[:,1]),-.016,.016),frequency=1.6,damping=.52,limit=.018)
        self.hair=damped(np.clip(-.018*vel[:,-1],-.010,.010),frequency=2.8,damping=.48,limit=.012)
        v=asset['vertices'];x,y,z=v.T;self.n=app.normals(v,asset['faces']);self.x=x;self.y=y;self.z=z
        self.chest=np.exp(-((z-1.30)/.11)**2)*app.smooth((.24-abs(x))/.08)
        self.hem=app.smooth(look['layers'][1]['mask']/.025)*np.exp(-((z-1.00)/.105)**2)*app.smooth((.27-abs(x))/.07)
        self.sleeve=app.smooth(look['layers'][1]['mask']/.025)*app.smooth((abs(x)-.20)/.10)*np.exp(-((z-1.18)/.21)**2)
        self.hairmask=app.smooth(look['layers'][4]['mask']/.03)*app.smooth((z-1.55)/.065)
    def controls(self,t):
        if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
        env=ease5(t/.8)*ease5((DURATION-t)/1.25)
        shift=env*.028*math.sin(2*math.pi*t/6)
        drop=env*(.006+.006*(math.sin(2*math.pi*t/6)**2))
        return dict(cloth=float(np.interp(t,self.time,self.cloth))*env,hair=float(np.interp(t,self.time,self.hair))*env,breath=env*.5*(1-math.cos(2*math.pi*t/3.8)),shift=shift,drop=drop)
    def pose(self,t,enabled=True):
        R,d=face.transforms(self.a,t);c=self.controls(t)
        if not enabled:return R,d
        h=self.a['head'];ix=self.a['ix'];baseR=R.copy();based=d.copy();d+=np.array([c['shift'],0,-c['drop']]);driven={}
        for s in 'LR':
            A,B,C=(ix[k+'.'+s] for k in ('upperleg01','lowerleg01','foot'));a,b,f=h[[A,B,C]]
            hip=R[A]@a+d[A];ankle=baseR[C]@f+based[C];knee=baseR[B]@b+based[B]
            pole=knee-(baseR[A]@a+based[A]);p=solve_chain(hip,ankle,pole,np.linalg.norm(b-a),np.linalg.norm(f-b))['points'];_,mid,end=p
            U=swing(baseR[A]@(b-a),mid-hip)@baseR[A];L=swing(baseR[B]@(f-b),end-mid)@baseR[B]
            driven.update({A:U,ix['upperleg02.'+s]:U,B:L,ix['lowerleg02.'+s]:L,C:baseR[C]})
        changed=set()
        for i,name in enumerate(self.a['names']):
            p=self.a['parent'][i]
            if i not in driven and p not in changed:continue
            changed.add(i);pivot=R[p]@h[i]+d[p];G=driven[i] if i in driven else R[p]@(baseR[p].T@baseR[i]);R[i]=G;d[i]=pivot-G@h[i]
        return R,d
    def layer(self,name,rest,t,enabled=True):
        if not enabled:return rest
        c=self.controls(t);v=rest.copy()
        if name in ('skin','shirt','pants','shoes'):
            v+=self.n*(.0055*c['breath']*self.chest)[:,None]
        if name=='shirt':
            # Outward-only additional displacement, tapered at garment boundaries.
            wave=.5+.5*np.sin(34*self.x+18*self.z-5*t)
            amt=(abs(c['cloth'])*(.45+.55*wave)+.0045*c['breath']*wave)*self.hem+(.7*abs(c['cloth'])*wave)*self.sleeve
            v+=self.n*amt[:,None]
        if name=='hair':
            # Short hair cap, not physical strands. Tangential lag + outward ripple.
            wave=.5+.5*np.sin(65*self.x+30*self.z-10*t)
            v[:,0]+=c['hair']*self.hairmask;v+=self.n*(abs(c['hair'])*.55*wave*self.hairmask)[:,None]
        return v
