"""Provisional educational integration trial from verified 3D clips."""
from pathlib import Path
import subprocess,json,hashlib,math,wave
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent; O=R/'originales'; FPS=24; SR=48000
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def cmd(*args):subprocess.run([str(x) for x in args],check=True)
def dump(name,x):(R/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
scenes=[('C01','clinica.mp4','clinica_manifest.json','v0.16','context.mp4','EXTENSIÓN DE RODILLA',[('Levantarse de una silla requiere extender la rodilla.','Extensión de rodilla')],48),('C02','cinematica.mp4','cinematica_manifest.json','v0.9','cinematic.mp4','DE LA SUPERFICIE A LA ARTICULACIÓN',[('Si aparece molestia, observemos la articulación desde distintos planos.','Revelado anatómico'),('El dolor por sí solo no identifica una lesión.','Molestia de rodilla')],144),('C03','anatomy.mp4','manifest.json','v0.17','anatomy.mp4','MECANISMO EXTENSOR',[('El cuádriceps transmite fuerza mediante el tendón cuadricipital,','Cuádriceps · tendón cuadricipital'),('la patela y el ligamento patelar,','Patela · ligamento patelar'),('hasta la tibia.','Tibia')],96)]
for _,name,m,_,key,*_ in scenes:assert sha(O/name)==json.loads((O/m).read_text())['hashes'][key],name
Image.new('RGB',(1920,1080),'#0B1724').save(O/'fondo.png')
resource=[];timeline=[];cues=[];narration=[];offset=0;source_hashes={};script=[]
for sid,name,man,version,key,title,phrases,sourceframes in scenes:
    chunks=[];timings=[];k=0
    for i,(text,label) in enumerate(phrases):
        tmp=O/f'{sid}_{i}_espeak.wav';wav=O/f'{sid}_{i}.wav'
        cmd('espeak','-v','es-la','-s','155','-w',tmp,text)
        cmd('ffmpeg','-v','error','-y','-i',tmp,'-ar',SR,'-ac','1','-c:a','pcm_s16le',wav)
        with wave.open(str(wav)) as w:ar=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').copy()
        lead=SR//8;tail=SR//8;n=math.ceil((len(ar)+lead+tail)/(SR//FPS));pad=n*(SR//FPS)-len(ar)-lead
        chunks.append(np.pad(ar,(lead,pad)));timings.append((k,k+n,label,text,k+lead//(SR//FPS)));k+=n;script.append(text)
    n=max(sourceframes,k);audio=np.concatenate(chunks);narration.append(np.pad(audio,(0,n*(SR//FPS)-len(audio))))
    plate=Image.new('RGBA',(1920,1080),'#0B1724');plate.paste((0,0,0,0),(160,90,1760,990));p=ImageDraw.Draw(plate);p.rectangle((0,0,1920,86),fill='#0E2535');p.rectangle((0,992,1920,1080),fill='#0E2535');p.line((0,87,1920,87),fill='#45C8C4',width=3)
    f=ImageFont.truetype(bold,39);s=ImageFont.truetype(font,23);p.text((40,23),title,font=f,fill='#F0F6F8');p.text((1510,33),'ANATO MOTION  /  0.18',font=s,fill='#91BDC8');p.text((40,1032),'Demostración educativa · geometría cualitativa',font=s,fill='#91BDC8')
    platepath=O/f'{sid}_plate.png';plate.save(platepath);opts=[]
    for i,(a,b,label,text,voice_start) in enumerate(timings):
        end=timings[i+1][4] if i+1<len(timings) else n;file=O/f'{sid}_term{i}.txt';file.write_text(label,encoding='utf8')
        opts.append(f"drawtext=fontfile={bold}:textfile={file}:fontsize=30:fontcolor=0x77E4DC:x=w-tw-42:y=1021:enable='between(n,{voice_start},{end-1})'")
        cues.append(dict(escena=sid,frame=offset+voice_start,fin=offset+end,tipo='narrado',texto=label,metodo='ESTIMADA'))
    filt=f"[0:v]setpts={n/sourceframes:.10f}*PTS,fps=24,scale=1600:900:flags=lanczos,pad=1920:1080:160:90:color=0x0B1724,tpad=stop_mode=clone:stop_duration=1[vid];[vid][1:v]overlay=0:0:format=auto,format=yuv420p,"+','.join(opts)+'[out]'
    clip=R/'clips'/f'{sid}.mp4';cmd('ffmpeg','-v','error','-y','-i',O/name,'-loop','1','-framerate',24,'-i',platepath,'-filter_complex_threads','1','-filter_complex',filt,'-map','[out]','-frames:v',n,'-an','-c:v','libx264','-threads','3','-preset','fast','-crf','16','-pix_fmt','yuv420p','-video_track_timescale','24000',clip)
    rid=f'MOTION_{sid}';resource.append(dict(id=rid,cliente='motion-demo',archivo=f'originales/{name}',fuente='Anato Motion · geometría programática propia',localizador=version,licencia='Recurso propio de demostración del proyecto',atribucion='Anato Motion',derechos='AUTORIZADO'))
    dep=[f'originales/{man}',f'originales/{sid}_plate.png','preparar.py']+[f'originales/{sid}_term{i}.txt' for i in range(len(phrases))]+[f'originales/{sid}_{i}.wav' for i in range(len(phrases))]
    timeline.append(dict(id=sid,inicio=offset,fin=offset+n,clip=f'clips/{sid}.mp4',recursos=[rid],dependencias=dep));source_hashes[name]=sha(O/name);offset+=n;print(sid,n,n/FPS,flush=True)
voice=np.concatenate(narration);assert len(voice)==offset*SR//FPS
with wave.open(str(O/'narracion.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(voice.astype('<i2').tobytes())
(O/'guion.md').write_text('# El mecanismo extensor de la rodilla\n\n'+'\n\n'.join(script)+'\n',encoding='utf8')
p=json.loads((R/'proyecto.json').read_text());p.update(guion='originales/guion.md',narracion='originales/narracion.wav',mezcla='originales/narracion.wav',fondo='originales/fondo.png',firma='Anato Motion · demostración',total_frames=offset,perfil_estado='PROVISIONAL',sfx_aprobados=[])
for name,x in [('proyecto.json',p),('recursos.json',resource),('escenas.json',timeline),('cues.json',cues),('evidencias/origen.json',source_hashes)]:dump(name,x)
print('frames total',offset,'duration',offset/FPS,flush=True)
