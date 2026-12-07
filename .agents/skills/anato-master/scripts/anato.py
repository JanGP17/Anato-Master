#!/usr/bin/env python3
"""Anato Master v0.1: local project preflight, cached assembly and evidence gate."""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile
from fractions import Fraction
from pathlib import Path

SKILL=Path(__file__).resolve().parents[1]
W,H,FPS=1920,1080,24  # legacy/default; production uses project_fps
SUPPORTED_FPS=(24,30,60)
CANVASES={'16:9':(1920,1080),'9:16':(1080,1920),'9:19.5':(1080,2340),'9:20':(1080,2400),'4:5':(1080,1350),'3:4':(1080,1440),'1:1':(1080,1080),'4:3':(1440,1080)}
DEFAULT_FORMAT='16:9'

def project_canvas(project):
    fmt=project.get('formato',DEFAULT_FORMAT)
    if not isinstance(fmt,str) or fmt not in CANVASES: raise ValueError('formato no admitido')
    return CANVASES[fmt]

def root_canvas(root):
    p=root/'proyecto.json'
    return project_canvas(load(p)) if p.exists() else (W,H)


def project_fps(project):
    value=project.get('fps',FPS)
    if type(value) is not int or value not in SUPPORTED_FPS: raise ValueError('fps debe ser 24, 30 o 60')
    return value

def frames_at(fps,default_frames):
    return max(1,round(default_frames*fps/24))
MANIFESTS=['proyecto.json','recursos.json','escenas.json','cues.json']
VERSION='0.3.0'

def load(p): return json.loads(p.read_text(encoding='utf-8'))
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.tmp'); tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(p)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def path(root,rel):
    if not isinstance(rel,str) or not rel.strip(): raise ValueError('ruta local vacía')
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file() or p.stat().st_size==0: raise ValueError(f'archivo ausente, vacío o fuera del proyecto: {rel}')
    return p

def run(args):
    return subprocess.run([str(x) for x in args],capture_output=True,check=True).stdout

def probe(p,frames=False):
    args=['ffprobe','-v','error','-show_streams','-show_format','-of','json']
    if frames: args+=['-count_frames']
    return json.loads(run(args+[p]))
def stream(meta,t):
    s=[v for v in meta['streams'] if v['codec_type']==t]
    if len(s)!=1: raise ValueError(f'se requiere exactamente una pista {t}; encontradas {len(s)}')
    return s[0]
def audio_duration(p):
    m=probe(p); a=stream(m,'audio'); return float(a.get('duration') or m['format']['duration'])
def video_ok(p,n,pts=False,fps=FPS,canvas=(W,H)):
    fps=project_fps({'fps':fps})
    m=probe(p,True); v=stream(m,'video')
    if (v['width'],v['height'])!=canvas or Fraction(v['avg_frame_rate'])!=fps or Fraction(v['r_frame_rate'])!=fps: raise ValueError(f'{p.name}: parámetros no {canvas[0]}x{canvas[1]}/{fps} CFR')
    if int(v.get('nb_read_frames',-1))!=n: raise ValueError(f'{p.name}: número de frames incorrecto: {v.get("nb_read_frames")} vs {n}')
    if pts:
        raw=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',p]))['frames']
        if len(raw)!=n or any(abs(float(f['best_effort_timestamp_time'])-i/fps)>0.0011 for i,f in enumerate(raw)): raise ValueError(f'{p.name}: PTS no uniformes desde cero')
    return m

def audio_hash(p): return run(['ffmpeg','-v','error','-i',p,'-map','0:a:0','-c','copy','-f','streamhash','-hash','sha256','-']).decode().strip()
def decode(p): run(['ffmpeg','-v','error','-xerror','-i',p,'-map','0:v:0','-map','0:a:0','-f','null','-'])
def nonempty(v): return isinstance(v,str) and bool(v.strip())
def integer(v): return type(v) is int

def guard_open(root):
    if (root/'.anato-cerrado.json').exists(): raise ValueError('proyecto cerrado: conservar entrega y crear nueva revisión separada')

def init(root,cliente,tema,fps=FPS,formato=DEFAULT_FORMAT):
    project_canvas({'formato':formato})
    fps=project_fps({'fps':fps})
    guard_open(root)
    if not re.fullmatch('[a-z0-9][a-z0-9_-]*',cliente): raise ValueError('cliente: identificador ASCII en minúsculas')
    if any((root/f).exists() for f in MANIFESTS): raise ValueError('proyecto existente: init no sobrescribe')
    for d in ['originales','clips','evidencias','output','cache','identidad']: (root/d).mkdir(parents=True,exist_ok=True)
    pp=SKILL/'profiles'/cliente/'perfil.json'; profile=load(pp) if pp.exists() else {}
    if profile:
        shutil.copytree(pp.parent,root/'identidad',dirs_exist_ok=True)
    p={'cliente':cliente,'tema':tema,'guion':'','narracion':'','mezcla':'','fondo':'','firma':'','perfil_estado':'PROVISIONAL','aprobacion_identidad':'','total_frames':0,'fps':fps,'formato':formato,'sfx_aprobados':profile.get('sfx_aprobados',[]),'objetivo_mb':None}
    for n,data in zip(MANIFESTS,[p,[],[],[]]): dump(root/n,data)
    (root/'aprendizajes.md').write_text('# Aprendizajes\n\nRegistrar fecha, defecto, causa, corrección, criterio preventivo y evidencia.\n',encoding='utf-8')
    print(f'Proyecto inicializado: {root} (pendiente de completar; no aprobado)')

def inspect(root,clips=False):
    p,resources,scenes,cues=[load(root/f) for f in MANIFESTS]
    errors=[]; closing=[]; deps=set(MANIFESTS)
    fps=project_fps(p); canvas=project_canvas(p)
    def need(rel,desc):
        try: path(root,rel); deps.add(rel); return True
        except ValueError as e: errors.append(f'{desc}: {e}'); return False
    for k in ['cliente','tema','firma']:
        if not nonempty(p.get(k)):
            (closing if k=='firma' else errors).append(f'{k} pendiente')
    if p.get('perfil_estado')!='APROBADO': closing.append('identidad no aprobada')
    else: need(p.get('aprobacion_identidad'),'aprobación de identidad')
    for k in ['guion','narracion','mezcla','fondo']: need(p.get(k),k)
    n=p.get('total_frames'); valid_n=integer(n) and n>0
    if not valid_n: errors.append('total_frames debe ser entero positivo')
    allowed=p.get('sfx_aprobados',[])
    if not isinstance(allowed,list) or not all(nonempty(x) for x in allowed): errors.append('sfx_aprobados inválido'); allowed=[]
    profilepath=root/'identidad/perfil.json' if p.get('perfil_sha256') else SKILL/'profiles'/str(p.get('cliente'))/'perfil.json'
    if p.get('perfil_sha256'):
        try:
            if sha(profilepath)!=p['perfil_sha256'] or load(profilepath).get('id')!=p['cliente']: errors.append('snapshot de perfil alterado')
        except (OSError,ValueError,KeyError): errors.append('snapshot de perfil ausente o inválido')
    if profilepath.exists() and set(allowed)!=set(load(profilepath)['sfx_aprobados']): errors.append('catálogo SFX no coincide con perfil vigente')
    for k in ['narracion','mezcla']:
        if valid_n and nonempty(p.get(k)):
            try:
                if abs(audio_duration(path(root,p[k]))-n/fps)>1/fps+0.003: errors.append(f'{k}: duración incompatible con timeline')
            except (ValueError,subprocess.CalledProcessError) as e: errors.append(f'{k}: no se pudo verificar: {e}')
    ids={}
    if not resources: errors.append('inventario vacío')
    for r in resources:
        i=r.get('id')
        if not nonempty(i) or i in ids: errors.append(f'ID de recurso vacío/duplicado: {i}'); continue
        ids[i]=r
        if r.get('cliente')!=p.get('cliente'): errors.append(f'{i}: recurso de otro cliente')
        need(r.get('archivo'),i)
        if r.get('mascara'): need(r['mascara'],f'{i} máscara')
        for k in ['fuente','localizador','licencia','atribucion']:
            if not nonempty(r.get(k)): closing.append(f'{i}: {k} pendiente')
        if r.get('derechos')=='NO_AUTORIZADO': errors.append(f'{i}: uso no autorizado; sustituir')
        elif r.get('derechos')!='AUTORIZADO': closing.append(f'{i}: derechos pendientes')
    protocol=p.get('protocolo_animacion'); animation_script=None
    if protocol is not None and protocol not in ('abierto-v1','abierto-v2'): errors.append('protocolo de animación desconocido')
    if protocol in ('abierto-v1','abierto-v2') or any('direccion_animacion' in scene for scene in scenes):
        try:
            import preproduce as pre
            animation_script=pre.clean(path(root,p['guion']).read_text(encoding='utf-8-sig'))
        except (ValueError,KeyError,TypeError,OSError) as e: errors.append(f'dirección de animación: {e}')
    end=0; sid={}
    if not scenes: errors.append('timeline vacío')
    for s in scenes:
        i=s.get('id'); start=s.get('inicio'); fin=s.get('fin')
        if not nonempty(i) or i in sid: errors.append(f'ID escena inválido: {i}'); continue
        sid[i]=s
        if not integer(start) or not integer(fin) or start!=end or fin<=start: errors.append(f'{i}: hueco, solape o intervalo inválido')
        if integer(fin): end=fin
        rr=s.get('recursos',[])
        if not rr or any(x not in ids for x in rr): errors.append(f'{i}: recursos inexistentes o vacíos')
        if animation_script is not None and (protocol in ('abierto-v1','abierto-v2') or 'direccion_animacion' in s):
            try:
                import animation_design as ad
                ad.validate(s,animation_script)
            except (ValueError,KeyError,TypeError) as e: errors.append(f'{i}: dirección de animación: {e}')
        if 'movimiento_clinico' in s and need(s['movimiento_clinico'],f'{i} movimiento clínico'):
            try:
                import clinical_motion as cm
                if not s.get('direccion_animacion',{}).get('escenificacion'): raise ValueError('movimiento clínico requiere escenificación declarada')
                cm.evaluate(load(path(root,s['movimiento_clinico'])),fin-start)
            except (ValueError,KeyError,TypeError,OSError) as e: errors.append(f'{i}: movimiento clínico: {e}')
        for dep in s.get('dependencias',[]): need(dep,f'{i} dependencia')
        if clips and s.get('composicion'):
            try:
                from studio import verify_composed
                verify_composed(root,s)
            except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: errors.append(str(e))
        if clips and need(s.get('clip'),f'{i} clip') and integer(start) and integer(fin) and fin>start:
            try: video_ok(path(root,s['clip']),fin-start,True,fps,canvas)
            except (ValueError,subprocess.CalledProcessError) as e: errors.append(str(e))
    if valid_n and end!=n: errors.append('timeline no cubre total_frames')
    narrated=0
    for c in cues:
        i=c.get('escena'); f=c.get('frame'); e=c.get('fin'); tipo=c.get('tipo'); method=c.get('metodo')
        s=sid.get(i)
        if not s or not integer(f) or not integer(e) or not integer(s.get('inicio')) or not integer(s.get('fin')) or not s['inicio']<=f<e<=s['fin']: errors.append(f'cue fuera de escena: {c}'); continue
        if tipo not in ['narrado','complementario','accion','sonido'] or not nonempty(c.get('texto')): errors.append(f'cue sin tipo/texto válido: {i}')
        if tipo=='narrado': narrated+=1
        if method not in ['ESCUCHA','ALINEACION_REVISADA','ESTIMADA','NO_APLICA']: errors.append(f'método de cue inválido: {i}')
        if tipo=='narrado' and method not in ['ESCUCHA','ALINEACION_REVISADA']: closing.append(f'{i}: cue narrado sin validación auditiva: {c.get("texto")}')
        if c.get('sfx') and c['sfx'] not in allowed: errors.append(f'SFX no autorizado: {c["sfx"]}')
    if not narrated: closing.append('sin cues narrados registrados')
    if scenes and any(not any(c.get('escena')==i for c in cues) for i in sid): closing.append('hay escenas sin cues registrados')
    if clips and (root/'sincronizacion.json').exists():
        try:
            from syncav import verify
            deps.update(verify(root))
        except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: errors.append(f'sincronización: {e}')
    if protocol=='abierto-v2' and animation_script is not None:
        try:
            import animation_design as ad
            ad.verify_coverage(scenes,animation_script,canvas)
        except (ValueError,KeyError,TypeError) as e: errors.append(f'cobertura de animación: {e}')
    if clips and p.get('produccion_animacion')=='trazable-v1' and not errors:
        try:
            import animation_production as ap
            report=ap.evaluate(root)
            if report['pendientes']: errors.extend(f"{x['escena']} intervención {x['intervencion']}: {x['motivo']}" for x in report['momentos'] if x['estado']=='PENDIENTE_REALIZACION')
        except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: errors.append(f'realización de animaciones: {e}')
    return p,resources,scenes,cues,errors,closing,deps

def inputs_hash(root,deps): return digest({r:sha(path(root,r)) for r in sorted(deps)})
def preflight(root):
    *_,errs,closing,deps=inspect(root)
    result={'estado':'BLOQUEADO' if errs else 'PREPRODUCCION_POSIBLE','errores':errs,'pendientes_cierre':closing}
    dump(root/'output/preflight.json',result); print(json.dumps(result,ensure_ascii=False,indent=2)); return 2 if errs else 0

def render(root):
    p,res,scenes,cues,errs,closing,deps=inspect(root,True)
    if errs: raise ValueError('\n'.join(errs))
    fps=project_fps(p); canvas=project_canvas(p)
    root.joinpath('cache').mkdir(exist_ok=True); out=root/'output'; out.mkdir(exist_ok=True)
    # Cache includes clip bytes, relevant dependencies, per-scene manifest, encoder and tool version.
    versions=run(['ffmpeg','-version']).decode().splitlines()[0]; byid={x['id']:x for x in res}; paths=[]; log=[]
    for s in scenes:
        ds=[s['clip'],p['fondo']]+s.get('dependencias',[])
        for i in s['recursos']:
            ds.append(byid[i]['archivo']);
            if byid[i].get('mascara'): ds.append(byid[i]['mascara'])
        key=digest({'v':VERSION,'fps':fps,'canvas':canvas,'ffmpeg':versions,'scene':s,'cues':[c for c in cues if c['escena']==s['id']],'files':{x:sha(path(root,x)) for x in sorted(set(ds))}})
        dest=root/'cache'/f'{key}.mp4'; count=s['fin']-s['inicio']; hit=False
        if dest.exists():
            try: video_ok(dest,count,True,fps,canvas); hit=True
            except (ValueError,subprocess.CalledProcessError): dest.unlink()
        if not hit:
            tmp=dest.with_suffix('.tmp.mp4')
            run(['ffmpeg','-v','error','-y','-i',path(root,s['clip']),'-map','0:v:0','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-r',str(fps),'-fps_mode','cfr','-g',str(2*fps),'-keyint_min',str(2*fps),'-sc_threshold','0','-x264-params','open-gop=0','-video_track_timescale','24000',tmp]); video_ok(tmp,count,True,fps,canvas); tmp.replace(dest)
        paths.append(dest); log.append({'escena':s['id'],'cache':key,'reutilizado':hit,'frames':count})
    # Concatenation list uses only hashes and explicit durations, avoids filesystem quoting/injection.
    concat=root/'cache'/'concat.txt'; concat.write_text(''.join(f"file '{x.name}'\nduration {(s['fin']-s['inicio'])/fps:.9f}\n" for x,s in zip(paths,scenes)))
    audio=out/'mezcla.aac.m4a'; a_temp=out/'mezcla.tmp.m4a'
    run(['ffmpeg','-v','error','-y','-i',path(root,p['mezcla']),'-map','0:a:0','-vn','-c:a','aac','-b:a','192k','-ar','48000',a_temp]); a_temp.replace(audio)
    candidate=out/'candidato.mp4'; tmp=out/'candidato.tmp.mp4'
    run(['ffmpeg','-v','error','-y','-f','concat','-safe','1','-i',concat,'-i',audio,'-map','0:v:0','-map','1:a:0','-c','copy','-movflags','+faststart',tmp]); video_ok(tmp,p['total_frames'],True,fps,canvas); decode(tmp)
    if audio_hash(tmp)!=audio_hash(audio): raise ValueError('AAC muxado difiere de referencia')
    tmp.replace(candidate)
    dump(out/'render.json',{'version':VERSION,'fps':fps,'canvas':list(canvas),'input_sha256':inputs_hash(root,deps),'candidate_sha256':sha(candidate),'audio_sha256':sha(audio),'audio_streamhash':audio_hash(audio),'bloques':log,'pendientes_cierre':closing})
    print(json.dumps({'archivo':str(candidate),'frames':p['total_frames'],'bloques_reutilizados':sum(x['reutilizado'] for x in log),'bloques':len(log),'pendientes_cierre':closing},ensure_ascii=False,indent=2)); return 0

def samples(root):
    p=load(root/'proyecto.json'); fps=project_fps(p); canvas=project_canvas(p); scenes=load(root/'escenas.json'); candidate=path(root,'output/candidato.mp4'); d=root/'evidencias'/'muestras'; d.mkdir(parents=True,exist_ok=True); records=[]
    for j,s in enumerate(scenes):
        for tag,frame in [('inicio',s['inicio']),('medio',(s['inicio']+s['fin']-1)//2),('fin',s['fin']-1)]:
            dest=d/f'{j:03d}_{tag}.png'; run(['ffmpeg','-v','error','-y','-ss',f'{frame/fps:.9f}','-i',candidate,'-frames:v','1',dest]); records.append({'escena':s['id'],'frame':frame,'archivo':str(dest.relative_to(root))})
    dump(d/'indice.json',{'candidate_sha256':sha(candidate),'muestras':records}); print(f'{len(records)} muestras extraídas; inspección pendiente'); return 0

def expected_checks(scenes):
    ctr=load(SKILL/'templates/controles.json')
    return {(c['id'],sid):c for c in ctr for sid in ([None] if c['scope']=='global' else [s['id'] for s in scenes])}
def evidence(root):
    if (root/'qa.json').exists(): raise ValueError('qa.json ya existe; archiva antes de regenerar')
    p,r,s,c,err,closing,deps=inspect(root,True)
    if err: raise ValueError('\n'.join(err))
    cand=path(root,'output/candidato.mp4'); rr=load(root/'output/render.json'); h=inputs_hash(root,deps)
    if rr['candidate_sha256']!=sha(cand) or rr['input_sha256']!=h: raise ValueError('candidato/manifiestos modificados tras render; renderizar de nuevo')
    dump(root/'qa.json',{'candidate_sha256':sha(cand),'input_sha256':h,'checks':[{'id':i,'escena':sid,'criterio':x['criterio'],'estado':'PENDIENTE','responsable':'','metodo':'','evidencia':[],'observacion':''} for (i,sid),x in expected_checks(s).items()]}); print('QA creada: todos los controles PENDIENTE'); return 0

def audit(root):
    p,r,s,c,errs,closing,deps=inspect(root,True); technical={}; issues=list(errs)+list(closing); fps=project_fps(p); canvas=project_canvas(p)
    try:
        cand=path(root,'output/candidato.mp4'); ref=path(root,'output/mezcla.aac.m4a'); rr=load(root/'output/render.json'); ih=inputs_hash(root,deps); ch=sha(cand)
        m=video_ok(cand,p['total_frames'],True,fps,canvas); a=stream(m,'audio'); decode(cand)
        if abs(audio_duration(cand)-p['total_frames']/fps)>1/fps+0.05: issues.append('duración de audio final incompatible')
        if abs(float(m['format']['duration'])-p['total_frames']/fps)>1/fps+0.05: issues.append('duración de archivo incompatible')
        if audio_hash(cand)!=audio_hash(ref) or sha(ref)!=rr['audio_sha256']: issues.append('audio muxado no coincide con referencia de render')
        if ch!=rr['candidate_sha256'] or ih!=rr['input_sha256']: issues.append('candidato o dependencias modificados después del render')
        technical={'width':canvas[0],'height':canvas[1],'fps':fps,'frames':p['total_frames'],'duration_s':float(m['format']['duration']),'size_mb':round(cand.stat().st_size/1e6,3),'decode':'OK','pts':'OK','audio_codec':a['codec_name'],'candidate_sha256':ch,'input_sha256':ih,'nota_audio':'hash de pista AAC contra referencia; no certifica escucha ni igualdad PCM con narración'}
        qa=load(root/'qa.json')
        if qa.get('candidate_sha256')!=ch or qa.get('input_sha256')!=ih: issues.append('QA corresponde a candidato o insumos anteriores')
        exp=expected_checks(s); actual={}
        for x in qa.get('checks',[]):
            k=(x.get('id'),x.get('escena'))
            if k in actual or k not in exp: issues.append(f'control duplicado o desconocido: {k}'); continue
            actual[k]=x
            status=x.get('estado')
            if status not in ('CONFORME','NO_APLICA'): issues.append(f'{k}: {status}'); continue
            if status=='NO_APLICA' and not exp[k]['na_permitido']: issues.append(f'{k}: NO_APLICA no permitido')
            if not all(nonempty(x.get(v)) for v in ['responsable','metodo','observacion']): issues.append(f'{k}: falta responsable, método u observación')
            if status=='CONFORME' and not x.get('evidencia'): issues.append(f'{k}: falta evidencia')
            for e in x.get('evidencia',[]):
                try: path(root,e)
                except ValueError as ex: issues.append(f'{k}: {ex}')
        for k in exp.keys()-actual.keys(): issues.append(f'control faltante: {k}')
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as ex: issues.append(f'auditoría incompleta: {ex}')
    report={'estado':'BLOQUEADO' if issues else 'LISTO_PARA_REVISION_USUARIO','tecnico':technical,'incumplimientos':issues,'nota':'Validación automática de estructura, archivos, parámetros y presencia de evidencia; no certifica veracidad visual, anatómica, jurídica o auditiva. Cierre requiere aprobación explícita.'}
    dump(root/'output/auditoria.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); return 2 if issues else 0

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='cmd',required=True)
    for cmd in ['init','preflight','render','samples','evidence','audit']:
        x=sub.add_parser(cmd); x.add_argument('proyecto',type=Path)
        if cmd=='init': x.add_argument('--cliente',required=True); x.add_argument('--tema',required=True); x.add_argument('--fps',type=int,choices=SUPPORTED_FPS,default=FPS); x.add_argument('--formato',choices=CANVASES,default=DEFAULT_FORMAT)
    a=parser.parse_args(); root=a.proyecto.resolve()
    try:
        guard_open(root)
        if a.cmd=='init': init(root,a.cliente,a.tema,a.fps,a.formato); return 0
        return globals()[a.cmd](root)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as ex:
        print(f'BLOQUEADO: {ex}',file=sys.stderr)
        if isinstance(ex,subprocess.CalledProcessError) and ex.stderr: print(ex.stderr.decode(errors='replace')[-2000:],file=sys.stderr)
        return 2
if __name__=='__main__': sys.exit(main())
