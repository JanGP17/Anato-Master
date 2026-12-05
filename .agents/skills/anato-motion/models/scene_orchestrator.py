"""Bounded Spanish scene DSL, validated plan, real audio clock and native-rig composition.
No unrestricted natural-language inference. Unsupported descriptions fail closed.
"""
import json, math, re, wave
from pathlib import Path
import numpy as np
import speech_engine as speech
import dialogue_engine as dialogue
import full_human_rig as rig
from rig_engine import ease5
from asset_engine import swing

FPS=24
PROFILES={'azul':'studio','verde':'warm'}
CAMERAS=('fija','cinematográfica')

def parse(text):
    m=re.fullmatch(r'En una sala, ([\w-]+) de (azul|verde) dice: «([^«»\n]+)»\. ([\w-]+) de (azul|verde) responde: «([^«»\n]+)»\. Cámara (fija|cinematográfica)\.',text.strip(),re.IGNORECASE)
    if not m:raise ValueError('Descripción no admitida: usa la plantilla documentada')
    a,ca,ta,b,cb,tb,cam=m.groups()
    plan={'version':1,'environment':'room','actors':[{'id':a,'profile':ca.lower()},{'id':b,'profile':cb.lower()}],'turns':[{'actor':a,'text':ta},{'actor':b,'text':tb}],'camera':cam.lower(),'resolution':'fhd','fps':FPS}
    return validate(plan)

def validate(p):
    if set(p)!={'version','environment','actors','turns','camera','resolution','fps'} or p['version']!=1 or p['environment']!='room' or p['camera'] not in CAMERAS or p['resolution']!='fhd' or p['fps']!=FPS:raise ValueError('Configuración no admitida')
    if len(p['actors'])!=2 or len(p['turns'])!=2:raise ValueError('Se requieren dos personajes y dos turnos')
    ids=[]
    for a in p['actors']:
        if set(a)!={'id','profile'} or not re.fullmatch(r'[\w-]{1,24}',a['id']) or a['profile'] not in PROFILES:raise ValueError('Personaje inválido')
        ids.append(a['id'])
    if len(set(x.casefold() for x in ids))!=2:raise ValueError('Identificadores duplicados')
    for i,t in enumerate(p['turns']):
        if set(t)!={'actor','text'} or t['actor']!=ids[i] or not isinstance(t['text'],str) or not 1<=len(t['text'].strip())<=120 or any(ord(c)<32 for c in t['text']):raise ValueError('Turno inválido')
    return p

def compile_scene(plan,folder):
    plan=validate(plan);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);rate=22050;start=.25;segments=[];turns=[]
    for i,t in enumerate(plan['turns']):
        name=f'voice_{i}';m=speech.synthesize(t['text'],folder/(name+'.wav'),folder/(name+'.json'),speed=165 if i==0 else 180)
        with wave.open(str(folder/(name+'.wav')),'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,rate):raise ValueError('Audio incompatible')
            audio=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').copy()
        offset=round(start*rate);end=(offset+len(audio))/rate;segments.append((offset,audio));turns.append({'speaker':i,'start':offset/rate,'end':end,'text':t['text'],'metadata':m});start=end+.30
    frames=math.ceil((turns[-1]['end']+.35)*FPS)
    if frames>FPS*30:raise ValueError('Escena supera 30 segundos')
    duration=frames/FPS;pcm=np.zeros(math.ceil(duration*rate),dtype='<i2')
    for offset,audio in segments:pcm[offset:offset+len(audio)]=audio
    with wave.open(str(folder/'scene.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(pcm.tobytes())
    compiled={'plan':plan,'duration':duration,'frames':frames,'turns':turns}
    (folder/'compiled.json').write_text(json.dumps(compiled,ensure_ascii=False,indent=2)+'\n');return compiled

def runtime(compiled):
    return [{**t,'timeline':speech.Timeline(t['metadata'],lead=t['start'])} for t in compiled['turns']]

def active(turns,t):return next((x['speaker'] for x in turns if x['start']<=t<x['end']),None)

def camera(compiled,t):
    if not math.isfinite(t) or not 0<=t<=compiled['duration']:raise ValueError('Tiempo inválido')
    turns=compiled['turns'];who=active(turns,t);q=ease5(t/compiled['duration']) if compiled['plan']['camera']=='cinematográfica' else 0.;pos=np.array([.15-.3*q,-3.55+.2*q,1.62]);target=np.array([0,0,1.25]);angle=35;shot='Plano conjunto'
    if compiled['plan']['camera']=='cinematográfica' and who is not None:
        turn=turns[who];blend=ease5((t-turn['start'])/.45)*ease5((turn['end']-t)/.45);target[0]=(-.27 if who==0 else .27)*blend;target[2]+=.10*blend;pos[1]+=.42*blend;shot='Enfoque del hablante'
    return pos,target,angle,shot

def pose(asset,turns,t,i):
    own,other=turns[i],turns[1-i];e=dialogue.pulse(t,own['start']-.20,own['end']+.30);listen=dialogue.pulse(t,other['start'],other['end']+.25)
    u=1.65+1.65*e*(.70+.30*math.sin((t-own['start'])*3.4+i));R,d=speech.transforms(asset,u,dialogue.Clock(own['timeline'],t));h=asset['head'];ix=asset['ix'];B=R.copy();b=d.copy();head=ix['head'];changed=set();local={head:rig.rotation([0,0,1],(.26 if i==0 else -.26))@rig.rotation([1,0,0],.10*listen*math.sin((t-other['start'])*5.5))}
    for k in range(len(h)):
        p=asset['parent'][k]
        if k not in local and p not in changed:continue
        changed.add(k);pivot=R[p]@(B[p].T@(B[k]@h[k]+b[k]-b[p]))+d[p];R[k]=R[p]@(B[p].T@B[k])@local.get(k,np.eye(3));d[k]=pivot-R[k]@h[k]
    W=rig.rotation([0,0,1],dialogue.YAW[i]);R=W@R;d=d@W.T+dialogue.CENTERS[i]
    for s in ('L','R'):
        k=ix['eye.'+s];p=R[k]@h[k]+d[k];target=dialogue.CENTERS[1-i]+np.array([0,-.07,1.56]);f=R[k]@np.array([0.,-1.,0.]);g=rig.unit(target-p);angle=math.acos(float(np.clip(f@g,-1,1)));q=min(1,.35/max(angle,1e-8));G=swing(f,rig.unit((1-q)*f+q*g))@R[k];R[k]=G;d[k]=p-G@h[k]
    return R,d
