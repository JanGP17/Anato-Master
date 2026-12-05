"""Spanish synthetic speech with timing events emitted by the same audio generator."""
import ctypes as C, ctypes.util, wave, json, math
from pathlib import Path
import numpy as np
import facial_engine as face
import full_human_rig as rig

class EventId(C.Union):
    _fields_=[('number',C.c_int),('name',C.c_char_p),('string',C.c_char*8)]
class Event(C.Structure):
    _fields_=[('type',C.c_int),('unique_identifier',C.c_uint),('text_position',C.c_int),('length',C.c_int),('audio_position',C.c_int),('sample',C.c_int),('user_data',C.c_void_p),('id',EventId)]
CALLBACK=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.POINTER(Event))
TEXT='Hola. Hoy vamos a aprender cómo se mueve nuestro personaje. Podemos hablar, sonreír y explicar una idea con naturalidad.'

def synthesize(text, wav_path, timeline_path, speed=150):
    """Synchronous eSpeak synthesis; phoneme events and PCM share a clock."""
    lib=C.CDLL(ctypes.util.find_library('espeak') or 'libespeak.so.1')
    lib.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int]
    lib.espeak_Initialize.restype=C.c_int
    rate=lib.espeak_Initialize(2,0,None,1)
    if rate<=0:raise RuntimeError('eSpeak init failed')
    lib.espeak_SetSynthCallback.argtypes=[CALLBACK];lib.espeak_SetVoiceByName.argtypes=[C.c_char_p]
    lib.espeak_SetParameter.argtypes=[C.c_int,C.c_int,C.c_int]
    lib.espeak_Synth.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.POINTER(C.c_uint),C.c_void_p]
    audio=[];events=[]
    @CALLBACK
    def callback(wav,n,ev):
        if wav and n:audio.append(C.string_at(wav,n*2))
        i=0
        while ev and ev[i].type:
            e=ev[i]
            if e.type==7:events.append({'t':e.audio_position/1000.,'phoneme':bytes(e.id.string).decode('ascii','replace')})
            i+=1
        return 0
    try:
        lib.espeak_SetSynthCallback(callback)
        if lib.espeak_SetVoiceByName(b'es-la')!=0:raise RuntimeError('Spanish voice unavailable')
        lib.espeak_SetParameter(1,int(speed),0);lib.espeak_SetParameter(3,47,0)
        buf=C.create_string_buffer(text.encode('utf8'));uid=C.c_uint(0)
        if lib.espeak_Synth(buf,len(buf),0,1,0,1,C.byref(uid),None)!=0:raise RuntimeError('Speech failed')
        lib.espeak_Synchronize()
    finally:lib.espeak_Terminate()
    pcm=b''.join(audio);duration=len(pcm)/2/rate
    if not pcm or not events:raise RuntimeError('No audio or phoneme timing')
    events=[e for e in events if 0<=e['t']<=duration]
    with wave.open(str(wav_path),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(pcm)
    result=dict(text=text,rate=rate,duration=duration,engine='eSpeak es-la',events=events)
    Path(timeline_path).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');return result

# jaw opening, lip rounding, lip spread, closure, tongue-tip raise
VISEMES={'REST':(0,0,0,0,0),'A':(.84,0,.15,0,0),'E':(.38,0,.65,0,0),'I':(.18,0,.9,0,0),'O':(.47,.82,0,0,0),'U':(.19,1,0,0,0),'MBP':(0,0,0,1,0),'T/D/N/L':(.23,0,.22,0,.88),'S':(.14,0,.48,0,.24),'R':(.29,0,.15,0,.45),'K/G':(.34,0,.08,0,.1),'F/B':(.12,.06,.12,.28,0)}

def classify(p):
    if not p or p.startswith('_'):return 'REST'
    if p in ('**',';'):return 'REST'
    if p in ('m','b','p'):return 'MBP'
    if p in ('B','f','v'):return 'F/B'
    if p[0] in 'aA':return 'A'
    if p[0] in 'eE':return 'E'
    if p[0] in 'iIj':return 'I'
    if p[0] in 'oO':return 'O'
    if p[0] in 'uUw':return 'U'
    if p[0] in 'tdDnNlL':return 'T/D/N/L'
    if p[0] in 'sSzZ':return 'S'
    if p[0] in 'rR':return 'R'
    if p[0] in 'kgGx':return 'K/G'
    return 'REST'

class Timeline:
    def __init__(self,metadata,lead=.4):
        self.duration=float(metadata['duration']);self.lead=float(lead);self.events=metadata['events'];self.times=[];self.labels=[]
        if not math.isfinite(self.duration) or self.duration<=0 or not math.isfinite(self.lead) or self.lead<0:raise ValueError('Invalid duration')
        last=-1.
        for e in self.events:
            t=float(e['t']);p=e['phoneme']
            if not math.isfinite(t) or t<last or t<0 or t>self.duration:raise ValueError('Invalid event clock')
            last=t
            if self.times and self.times[-1]==t:self.labels[-1]=classify(p)
            else:self.times.append(t);self.labels.append(classify(p))
        if not self.times:raise ValueError('Empty timeline')
        # Each segment holds its target; smooth blends around boundaries, including anticipation.
        self.times=np.asarray(self.times);self.targets=np.array([VISEMES[x] for x in self.labels]);self.boundaries=np.r_[self.times,self.duration]
    def sample(self,t):
        if not math.isfinite(t):raise ValueError('Invalid time')
        u=t-self.lead
        if u<0 or u>=self.duration:return np.zeros(5),'REST'
        j=int(np.searchsorted(self.times,u,side='right')-1)
        if j<0:return np.zeros(5),'REST'
        a,b=self.boundaries[j:j+2];v=self.targets[j].copy();left=min(.035,(b-a)*.35,(a-self.times[j-1])*.35 if j else .035);right=min(.045,(b-a)*.35,(self.boundaries[j+2]-b)*.35 if j+1<len(self.times) else .045)
        if left>0 and u<a+left:
            p=self.targets[j-1] if j else np.zeros(5);w=.5+.5*face.ease5((u-a)/left);v=(1-w)*p+w*v
        if right>0 and u>b-right:
            n=self.targets[j+1] if j+1<len(self.times) else np.zeros(5);w=.5*face.ease5((u-b+right)/right);v=(1-w)*v+w*n
        return np.clip(v,0,1),self.labels[j]

def transforms(asset,t,timeline,enabled=True):
    # Keep expressive eyes/eyebrows from v0.31, but speech replaces the jaw track.
    baseR,based=face.transforms(asset,t);R=baseR.copy();d=based.copy();h=asset['head'];ix=asset['ix'];j=ix['jaw'];p=asset['parent'][j]
    jaw,rounding,spread,close,tongue=timeline.sample(t)[0] if enabled else np.zeros(5)
    local={};shift={};local['jaw']=rig.rotation([1,0,0],.23*jaw)
    # Native jaw/face weights. Offsets are in meters in the source rest axes.
    for s,sign in [('L',1),('R',-1)]:
        shift['risorius03.'+s]=np.array([sign*(.0045*spread-.0055*rounding),-.002*rounding,0])
        shift['oris03.'+s]=np.array([-sign*.0045*rounding+sign*.002*spread,-.0045*rounding,-.002*close])
        shift['oris07.'+s]=np.array([-sign*.0045*rounding+sign*.002*spread,-.0045*rounding,.004*close-.003*jaw])
    shift['oris05']=np.array([0,-.004*rounding,-.0015*close])
    shift['oris01']=np.array([0,-.003*rounding,.004*close-.0045*jaw])
    local['tongue03']=rig.rotation([1,0,0],-.13*tongue);local['tongue04']=rig.rotation([1,0,0],-.18*tongue)
    for i,n in enumerate(asset['names']):
        p=asset['parent'][i]
        if p<0:continue
        if n not in local and n not in shift and np.array_equal(R[p],baseR[p]) and np.array_equal(d[p],based[p]):continue
        rel=baseR[p].T@baseR[i];pivot=R[p]@(baseR[p].T@(baseR[i]@h[i]+based[i]-based[p]))+d[p]+R[p]@shift.get(n,np.zeros(3))
        R[i]=R[p]@(local[n] if n=='jaw' else rel@local.get(n,np.eye(3)));d[i]=pivot-R[i]@h[i]
    return R,d

def oral_meshes(folder,asset):
    """Original CC0 helper meshes; upper/lower dental arches are not individual teeth."""
    import collections
    v=[];f=collections.defaultdict(list);group='';body=[]
    for line in (Path(folder)/'base.obj').read_text().splitlines():
        x=line.split()
        if not x:continue
        if x[0]=='v':v.append(list(map(float,x[1:4])))
        elif x[0]=='g':group=' '.join(x[1:])
        elif x[0]=='f' and group in ('body','helper-upper-teeth','helper-lower-teeth','helper-tongue'):
            ids=[int(z.split('/')[0])-1 for z in x[1:]];f[group].extend((ids[0],ids[k],ids[k+1]) for k in range(1,len(ids)-1))
    v=np.array(v)[:,[0,2,1]]*.1;v[:,1]*=-1;v[:,2]-=v[np.unique(f['body']),2].min();out=[]
    weights=json.loads((Path(folder)/'default_weights.mhw').read_text())['weights']
    w=np.zeros((len(v),len(asset['names'])))
    for name,entries in weights.items():
        for idx,value in entries:w[idx,asset['ix'][name]]+=value
    for name,bone,color in [('helper-upper-teeth','head',(.84,.81,.71)),('helper-lower-teeth','jaw',(.84,.81,.71)),('helper-tongue','tongue02',(.43,.15,.19))]:
        ids,faces=np.unique(f[name],return_inverse=True);local=w[ids];total=local.sum(1)
        if (total<=0).any():raise ValueError('Unweighted oral helper')
        local/=total[:,None];sparse=[(np.flatnonzero(local[:,i]),local[local[:,i]>0,i]) for i in range(local.shape[1])]
        xyz=v[ids].copy()
        # Recess dental helpers to reduce visible intersections with the lip surface.
        xyz[:,1]+=.004 if 'teeth' in name else .003
        if 'teeth' in name:xyz[:,0]*=.91
        out.append(dict(name=name,vertices=xyz,faces=faces.reshape(-1,3),bone=asset['ix'][bone],color=color,sparse=sparse))
    return out


def deform_oral(mesh,R,d):
    v=mesh['vertices'];out=np.zeros_like(v)
    for i,(ids,w) in enumerate(mesh['sparse']):
        if len(ids):out[ids]+=w[:,None]*(v[ids]@R[i].T+d[i])
    return out
