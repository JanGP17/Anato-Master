"""Two native character rigs with independent speech tracks and a shared clock."""
import math,json,wave
from pathlib import Path
import numpy as np
import speech_engine as speech,full_human_rig as rig
from rig_engine import ease5
from asset_engine import swing
DURATION=8.; FPS=24
STARTS=(.35,3.65); PROFILES=('studio','warm')
CENTERS=np.array([[-.83,0,.024],[.83,0,.024]])
YAW=(math.radians(57),math.radians(-57))
def load(folder):
    folder=Path(folder);turns=[]
    for i,name in enumerate(('a','b')):
        m=json.loads((folder/(name+'.json')).read_text());turns.append(dict(speaker=i,start=STARTS[i],end=STARTS[i]+m['duration'],text=m['text'],timeline=speech.Timeline(m,lead=STARTS[i])))
    if turns[0]['end']>=turns[1]['start'] or turns[-1]['end']>DURATION:raise ValueError('Overlapping or out-of-range turns')
    return turns
def mix_audio(folder,out,turns):
    folder=Path(folder);rate=22050;result=np.zeros(round(DURATION*rate),dtype=np.int16)
    for i,name in enumerate(('a','b')):
        with wave.open(str(folder/(name+'.wav')),'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,rate):raise ValueError('Unexpected audio format')
            data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
        start=round(turns[i]['start']*rate);end=start+len(data)
        if end>len(result) or abs(len(data)/rate-(turns[i]['end']-turns[i]['start']))>1/rate:raise ValueError('Timing mismatch')
        result[start:end]=data
    with wave.open(str(out),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(result.tobytes())
def active(turns,t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
    return next((x['speaker'] for x in turns if x['start']<=t<x['end']),None)
def pulse(t,a,b):return ease5((t-a)/.48)*ease5((b-t)/.60)
class Clock:
    def __init__(self,track,t):self.track=track;self.t=t
    def sample(self,_):return self.track.sample(self.t)
def pose(asset,turns,t,i):
    active(turns,t);own=turns[i];other=turns[1-i];e=pulse(t,own['start']-.20,own['end']+.30);listen=pulse(t,other['start'],other['end']+.25)
    u=1.65+1.65*e*(.70+.30*math.sin((t-own['start'])*3.4+i))
    R,d=speech.transforms(asset,u,Clock(own['timeline'],t));h=asset['head'];ix=asset['ix'];B=R.copy();b=d.copy()
    head=ix['head'];changed=set();local={head:rig.rotation([0,0,1],(.26 if i==0 else -.26))@rig.rotation([1,0,0],.10*listen*math.sin((t-other['start'])*5.5))}
    for k in range(len(h)):
        p=asset['parent'][k]
        if k not in local and p not in changed:continue
        changed.add(k);pivot=R[p]@(B[p].T@(B[k]@h[k]+b[k]-b[p]))+d[p];R[k]=R[p]@(B[p].T@B[k])@local.get(k,np.eye(3));d[k]=pivot-R[k]@h[k]
    W=rig.rotation([0,0,1],YAW[i]);R=W@R;d=d@W.T+CENTERS[i]
    for s in ('L','R'):
        k=ix['eye.'+s];p=R[k]@h[k]+d[k];target=CENTERS[1-i]+np.array([0,-.07,1.56]);f=R[k]@np.array([0.,-1.,0.]);g=rig.unit(target-p);angle=math.acos(float(np.clip(f@g,-1,1)));q=min(1,.35/max(angle,1e-8));G=swing(f,rig.unit((1-q)*f+q*g))@R[k];R[k]=G;d[k]=p-G@h[k]
    return R,d
