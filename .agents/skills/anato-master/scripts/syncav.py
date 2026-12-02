#!/usr/bin/env python3
"""Synchronize declared audiovisual events from external word marks; never certify speech."""
import argparse, copy, math, subprocess, sys
from pathlib import Path
import numpy as np
import anato as a
import preproduce as pre
import studio as st
import word_fx

VERSION='0.7.0'
SPEC='sincronizacion.json'
REPORT='output/sincronizacion.json'
MIX='output/mezcla_sync.wav'
MIX_REPORT='output/mezcla_sync.json'
RATE=48000


def load_inputs(root):
    p=a.load(root/'proyecto.json'); scenes=a.load(root/'escenas.json'); cues=a.load(root/'cues.json'); spec=a.load(a.path(root,SPEC))
    n=p['total_frames']; duration=a.audio_duration(a.path(root,p['narracion']))
    if type(n)!=int or n<=0 or abs(n/a.FPS-duration)>1/a.FPS+.003: raise ValueError('timeline no coincide con narración')
    text=pre.clean(a.path(root,p['guion']).read_text(encoding='utf-8-sig'))
    marks=pre.timestamps(root,spec['palabras'],pre.words(text),duration)
    if not marks: raise ValueError('faltan marcas de palabra externas; no inferir de pausas')
    end=0; ids=set()
    for s in scenes:
        if s['id'] in ids or type(s['inicio'])!=int or type(s['fin'])!=int or s['inicio']!=end or s['fin']<=end: raise ValueError('timeline inválida')
        ids.add(s['id']); end=s['fin']
    if end!=n: raise ValueError('timeline incompleta')
    return p,scenes,cues,spec,marks


def occurrence(marks,phrase,scene,number=None):
    tokens=pre.words(phrase); matches=[]
    if not tokens: raise ValueError('frase vacía')
    seq=[x[0] for x in marks]
    for i in range(len(seq)-len(tokens)+1):
        if seq[i:i+len(tokens)]==tokens:
            f=round(marks[i][1]*a.FPS); stop=math.ceil(marks[i+len(tokens)-1][2]*a.FPS-1e-9)
            if scene['inicio']<=f<scene['fin'] and stop<=scene['fin']: matches.append((f,stop))
    if number is None and len(matches)==1: return matches[0]
    if type(number)==int and 1<=number<=len(matches): return matches[number-1]
    raise ValueError(f'frase ausente/ambigua o cruza escena: {phrase}; {len(matches)} coincidencias')


def analyze(root):
    p,scenes,cues,spec,marks=load_inputs(root); by={s['id']:s for s in scenes}; layouts={}; errors=[]; changes=[]; events=[]; covered=set(); layer_requests={}; word_requests={}
    proposed=copy.deepcopy(cues)
    if len({s['composicion'] for s in scenes if s.get('composicion')})!=sum(bool(s.get('composicion')) for s in scenes): raise ValueError('usar composición independiente por escena')
    for b in spec['vinculos']:
        idx=b['cue']
        if type(idx)!=int or not 0<=idx<len(cues) or idx in covered or cues[idx]['tipo']!='narrado': raise ValueError('vínculo de cue narrado inválido/duplicado')
        covered.add(idx); cue=cues[idx]; scene=by[cue['escena']]; sid=scene['id']; n=scene['fin']-scene['inicio']; rel=scene['composicion']; layout=layouts.setdefault(sid,a.load(a.path(root,rel))); ls={x['id']:x for x in layout['capas']}
        target=ls[b['objetivo']]; label=ls[b['rotulo']]; conn=ls[b['conector']]
        if target['tipo'] not in ('imagen','lupa') or label['tipo'] not in ('texto','tarjeta') or conn['tipo']!='conector' or pre.words(label['texto'])!=pre.words(cue['texto']): raise ValueError('tipos de capa o texto de rótulo incompatibles')
        f,stop=occurrence(marks,b.get('frase',cue['texto']),scene,b.get('ocurrencia')); local=f-scene['inicio']; begin,finish,entry=st.interval(target,n)
        if label.get('palabras_animadas') is not None:
            tokens=pre.words(label['texto'])
            if tokens!=pre.words(b.get('frase',cue['texto'])) or len(tokens)!=len(label['texto'].split()): raise ValueError('rotulo animado requiere frase literal y marcas por palabra compatibles')
            frames=word_fx.external_frames(marks,tokens,scene,f,stop,a.FPS); key=(sid,label['id'])
            if key not in word_requests or frames[0]<word_requests[key][0]: word_requests[key]=frames
        if local<begin+entry or finish<n: errors.append(f'{sid}/{cue["texto"]}: objetivo no está estable y persistente hasta cambio de escena')
        for layer in (label,conn):
            key=(sid,layer['id']); old=layer_requests.get(key)
            if old and (old[1]!=pre.words(cue['texto']) or old[2]!=target['id']): raise ValueError('capa reutilizada para términos u objetivos distintos')
            layer_requests[key]=(min(local,old[0]) if old else local,pre.words(cue['texto']),target['id'])
        proposed[idx].update(frame=f,fin=scene['fin'])
        if (cue['frame'],cue['fin'])!=(f,scene['fin']): proposed[idx]['metodo']='ESTIMADA'; changes.append({'cue':idx,'actual':[cue['frame'],cue['fin']],'propuesto':[f,scene['fin']]})
        events.append({'cue':idx,'escena':sid,'texto':cue['texto'],'inicio_frame':f,'fin_frase_frame':stop,'desfase_ms':round((cue['frame']-f)*1000/a.FPS,2),'metodo':'MARCAS_EXTERNAS_NO_CERTIFICADAS'})
    if covered!={i for i,c in enumerate(cues) if c['tipo']=='narrado'} or not covered: raise ValueError('cada cue narrado debe tener vínculo explícito')
    for (sid,lid),(f,_,_) in layer_requests.items():
        scene=by[sid]; n=scene['fin']-scene['inicio']; layer=next(x for x in layouts[sid]['capas'] if x['id']==lid); old=list(st.interval(layer,n)); d=min(old[2] or (8 if layer['tipo']!='conector' else 12),n-f)
        if old!=[f,n,d] or (layer['tipo']!='conector' and layer.get('entrada')=='none'):
            changes.append({'escena':sid,'capa':lid,'actual':old,'propuesto':[f,n,d],'desfase_ms':round((old[0]-f)*1000/a.FPS,2)})
            layer.update(inicio=f,fin=n,entrada_frames=d)
            if layer.get('entrada')=='none': layer['entrada']='fade'
    for (sid,lid),frames in word_requests.items():
        layer=next(x for x in layouts[sid]['capas'] if x['id']==lid); spec_words=layer['palabras_animadas']
        if spec_words.get('frames')!=frames:
            changes.append({'escena':sid,'capa':lid,'campo':'palabras_animadas.frames','actual':spec_words.get('frames'),'propuesto':frames})
            spec_words['frames']=frames
    for sid,l in layouts.items():
        errs,findings=st.inspect_layout(l,by[sid]['fin']-by[sid]['inicio']); errors.extend(f'{sid}: {e}' for e in errs+findings if e in errs or 'solape' in e)
    # Validate scheduled sounds even when no mix is requested.
    sound_events(root,p,scenes,cues,spec,events)
    report={'version':VERSION,'estado':'BLOQUEADO' if errors else ('AJUSTES_PENDIENTES' if changes else 'COHERENTE_CON_MARCAS'),'eventos':events,'cambios':changes,'errores':errors,'nota':'Marcas externas; no demuestra correspondencia fonética ni ancla anatómica. Inspeccionar imagen y escuchar. Persistencia hasta fin de escena.'}
    return report,proposed,layouts


def sound_events(root,p,scenes,cues,spec,events):
    by={s['id']:s for s in scenes}; cue_frames={e['cue']:e['inicio_frame'] for e in events}; result=[]; seen=set()
    for e in spec.get('sonidos',[]):
        i=e['cue']; name=e['archivo']; gain=float(e.get('ganancia_db',-22))
        if type(i)!=int or not 0<=i<len(cues) or i in seen or name not in p['sfx_aprobados'] or Path(name).name!=name or cues[i].get('sfx')!=name or not math.isfinite(gain) or not -36<=gain<=-18: raise ValueError('SFX no autorizado, duplicado o ganancia inválida')
        seen.add(i); rel='identidad/sonidos/'+name; a.path(root,rel); frame=cue_frames.get(i,cues[i]['frame']); offset=e.get('offset_frames',0); scene=by[cues[i]['escena']]
        if type(offset)!=int or abs(offset)>3 or not scene['inicio']<=frame+offset<scene['fin']: raise ValueError('SFX fuera de escena o desfase excesivo')
        result.append((i,rel,frame+offset,gain))
    if seen!={i for i,c in enumerate(cues) if c.get('sfx')}: raise ValueError('faltan eventos de SFX declarados en cues')
    return result


def deps(root,p,spec,events):
    paths=[SPEC,'cues.json',p['narracion'],p['guion'],spec['palabras']]+[e[1] for e in events]
    result={r:a.sha(a.path(root,r)) for r in sorted(set(paths))}
    result['@timeline']=a.digest([{k:s[k] for k in ('id','inicio','fin')} for s in a.load(root/'escenas.json')]); return result


def pcm(root,rel,channels):
    raw=a.run(['ffmpeg','-v','error','-i',a.path(root,rel),'-map','0:a:0','-vn','-ar',str(RATE),'-ac',str(channels),'-f','f32le','-'])
    x=np.frombuffer(raw,dtype='<f4').reshape(-1,channels)
    if not len(x) or not np.isfinite(x).all(): raise ValueError('PCM inválido')
    return x


def mutable(root):
    a.guard_open(root)
    if any((root/r).exists() for r in ('output/candidato.mp4','qa.json')): raise ValueError('candidato/QA existente: crear revisión separada antes de ajustar')


def mix(root):
    mutable(root); report,_,_=analyze(root)
    if report['estado']!='COHERENTE_CON_MARCAS': raise ValueError('corregir desfases visuales antes de mezclar')
    p,scenes,cues,spec,_=load_inputs(root); events=sound_events(root,p,scenes,cues,spec,report['eventos'])
    if a.audio_duration(a.path(root,p['narracion']))>1800: raise ValueError('mezcla local limitada a 30 min')
    ch=int(a.stream(a.probe(a.path(root,p['narracion'])),'audio')['channels'])
    if ch not in (1,2): raise ValueError('mezcla admite mono/estéreo')
    voice=pcm(root,p['narracion'],ch); fx=np.zeros_like(voice); intervals=[]; records=[]
    for i,rel,frame,gain in events:
        if a.audio_duration(a.path(root,rel))>10: raise ValueError('SFX demasiado largo')
        clip=pcm(root,rel,ch); start=frame*(RATE//a.FPS); stop=start+len(clip)
        if stop>len(voice): raise ValueError('SFX excede narración; no truncar')
        intervals.append((start,stop)); fx[start:stop]+=clip*(10**(gain/20)); records.append({'cue':i,'archivo':rel,'frame':frame,'muestra_inicio':start,'muestra_fin':stop,'ganancia_db':gain})
    for f,_ in intervals:
        if sum(x<=f<y for x,y in intervals)>2: raise ValueError('más de dos SFX simultáneos')
    vp=float(np.max(np.abs(voice))); fp=float(np.max(np.abs(fx)))
    if vp>1: raise ValueError('narración supera rango PCM; revisar original')
    scale=min(1,max(0,(.999-vp)/fp)) if fp else 1
    if fp and scale<=0: raise ValueError('voz sin margen para SFX; revisar mezcla')
    mixed=voice+fx*scale; dest=root/MIX; dest.parent.mkdir(exist_ok=True); tmp=dest.with_suffix('.tmp.wav')
    try:
        subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(RATE),'-ac',str(ch),'-i','pipe:0','-c:a','pcm_s24le',str(tmp)],input=mixed.astype('<f4').tobytes(),check=True,capture_output=True)
        decoded=pcm(root,str(tmp.relative_to(root)),ch)
        if decoded.shape!=voice.shape or float(np.max(np.abs(decoded-mixed)))>2e-6: raise ValueError('mezcla no conserva duración/muestras esperadas')
        tmp.replace(dest)
    finally: tmp.unlink(missing_ok=True)
    a.dump(root/MIX_REPORT,{'fuentes':deps(root,p,spec,events),'sha256':a.sha(dest),'samples':len(voice),'channels':ch,'pico_voz':vp,'pico_mezcla':float(np.max(np.abs(decoded))),'factor_sfx':scale,'eventos':records,'nota':'No atenúa voz, ajusta solo SFX por margen de pico; revisar escucha y balance. PCM 48 kHz/24 bits.'})
    p['mezcla']=MIX; a.dump(root/'proyecto.json',p); return 0


def check(root,apply=False,require_mix=True):
    a.guard_open(root); report,cues,layouts=analyze(root); a.dump(root/REPORT,report)
    if apply:
        mutable(root)
        if report['errores']: return 2
        scenes={s['id']:s for s in a.load(root/'escenas.json')}
        changed={c['escena'] for c in report['cambios'] if 'capa' in c}
        if any(scenes[s]['composicion'].startswith('originales/planificados/') or layouts[s].get('plan_origen') for s in changed): raise ValueError('plan generado: ajustar planes.json y regenerar planner; no editar salida')
        for s in changed: a.dump(a.path(root,scenes[s]['composicion']),layouts[s])
        a.dump(root/'cues.json',cues); return check(root,require_mix=False)
    if report['estado']!='COHERENTE_CON_MARCAS': return 2
    p,scenes,cues,spec,_=load_inputs(root); events=sound_events(root,p,scenes,cues,spec,report['eventos'])
    if require_mix: verify_mix(root,p,spec,events)
    return 0


def verify_mix(root,p,spec,events):
    if events or p.get('mezcla')==MIX:
        m=a.load(a.path(root,MIX_REPORT))
        if p.get('mezcla')!=MIX or m['fuentes']!=deps(root,p,spec,events) or m['sha256']!=a.sha(a.path(root,MIX)): raise ValueError('mezcla obsoleta o no verificada: ejecutar mix')

def verify(root):
    report,_,_=analyze(root)
    if report['estado']!='COHERENTE_CON_MARCAS': raise ValueError('sincronización pendiente: ejecutar syncav.py check')
    p,scenes,cues,spec,_=load_inputs(root); events=sound_events(root,p,scenes,cues,spec,report['eventos']); verify_mix(root,p,spec,events)
    paths=(set(deps(root,p,spec,events))-{'@timeline'})|{s['composicion'] for s in scenes if s.get('composicion')}
    if events or p.get('mezcla')==MIX: paths.update((MIX,MIX_REPORT))
    return paths


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('proyecto',type=Path); p.add_argument('accion',choices=['check','apply','mix']); z=p.parse_args(); root=z.proyecto.resolve()
    try: return mix(root) if z.accion=='mix' else check(root,apply=z.accion=='apply')
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
