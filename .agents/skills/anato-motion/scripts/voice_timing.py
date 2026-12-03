import ctypes as C
class ID(C.Union): _fields_=[('number',C.c_int),('name',C.c_char_p),('string',C.c_char*8)]
class Event(C.Structure): _fields_=[('type',C.c_int),('unique_identifier',C.c_uint),('text_position',C.c_int),('length',C.c_int),('audio_position',C.c_int),('sample',C.c_int),('user_data',C.c_void_p),('id',ID)]
lib=C.CDLL('libespeak.so.1');lib.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int];lib.espeak_Initialize.restype=C.c_int
sr=lib.espeak_Initialize(2,0,None,0);lib.espeak_SetVoiceByName.argtypes=[C.c_char_p];print(lib.espeak_SetVoiceByName(b'es-la'));lib.espeak_SetParameter(1,155,0)
CB=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.POINTER(Event)); evs=[];audio=[]
@CB
def cb(wav,n,ev):
 if wav and n:audio.append(C.string_at(wav,n*2))
 if ev:
  i=0
  while ev[i].type:
   e=ev[i];evs.append((e.type,e.text_position,e.length,e.audio_position));i+=1
 return 0
lib.espeak_SetSynthCallback.argtypes=[CB];lib.espeak_SetSynthCallback(cb)
lib.espeak_Synth.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.POINTER(C.c_uint),C.c_void_p];lib.espeak_Synth.restype=C.c_int

import json,sys,math,wave,subprocess
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
text='La rodilla se flexiona. Observemos su mecanismo extensor. El cuádriceps transmite fuerza al tendón cuadricipital, la patela y el ligamento patelar, hasta la tibia.'
s=text.encode();buf=C.create_string_buffer(s);assert lib.espeak_Synth(buf,len(buf),0,1,0,1,None,None)==0
raw=b''.join(audio);lead=.35;seconds=math.ceil(len(raw)/2/sr+lead+.35)
with wave.open(str(out/'voz_raw.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(raw)
subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'voz_raw.wav'),'-af',f'adelay=350:all=1,apad,atrim=duration={seconds}','-ar','48000','-ac','1',str(out/'narracion.wav')],check=True)
terms={'cuádriceps':'distal_quadriceps','tendón cuadricipital':'quadriceps_tendon','patela':'patella','ligamento patelar':'patellar_ligament','tibia':'tibia'}
cues=[]
for term,structure in terms.items():
 pos=text.index(term)+1;e=next(e for e in evs if e[0]==1 and e[1]==pos);cues.append(dict(term=term,structure=structure,frame=math.ceil((e[3]/1000+lead)*24)))
for i,c in enumerate(cues):c['end']=cues[i+1]['frame'] if i+1<len(cues) else seconds*24
profile=dict(seconds=seconds,character=dict(id='motion-demo',palette=dict(jacket='#326D75',pants='#25384B')),cues=cues)
(out/'profile.json').write_text(json.dumps(profile,ensure_ascii=False,indent=2));(out/'word_events.json').write_text(json.dumps(dict(text=text,events=evs,lead=lead,method='ESPEAK_WORD_EVENT'),ensure_ascii=False,indent=2));(out/'guion.md').write_text('# Mecanismo extensor\n\n'+text+'\n');print(profile)
