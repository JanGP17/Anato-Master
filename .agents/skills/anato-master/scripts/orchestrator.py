#!/usr/bin/env python3
"""Resume a local production without inventing approvals or overwriting QA."""
import argparse, contextlib, datetime, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import anato as a

VERSION='0.6.19'
RENDER_OUTPUTS=('output/candidato.mp4','output/render.json','output/mezcla.aac.m4a')
STATE='output/orquestador.json'


def stamp(): return datetime.datetime.now(datetime.timezone.utc).isoformat()


def hashes(root,paths):
    result={}
    for rel in sorted(set(paths)):
        try: result[rel]=a.sha(a.path(root,rel))
        except (ValueError,OSError): result[rel]=None
    return result


def signature(root,paths,extra=None):
    return a.digest({'files':hashes(root,paths),'extra':extra})


@contextlib.contextmanager
def lock(root):
    # OS advisory lock releases even if the worker is killed; direct CLIs do not acquire it.
    d=root/'cache'; d.mkdir(exist_ok=True)
    with (d/'orchestrator.lock').open('a+b') as f:
        if os.name=='nt':
            import msvcrt
            f.seek(0,2)
            if f.tell()==0: f.write(b'0'); f.flush()
            f.seek(0)
            try: msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError: raise ValueError('otro orquestador activo')
            try: yield
            finally: f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: raise ValueError('otro orquestador activo')
            try: yield
            finally: fcntl.flock(f,fcntl.LOCK_UN)


class Workflow:
    def __init__(self,root):
        self.root=root; self.file=root/STATE
        self.data=a.load(self.file) if self.file.exists() else {'version':VERSION,'etapas':{}}
        self.data['version']=VERSION
        self.engines={p.name:a.sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}
        self.engines['controles']=a.sha(a.SKILL/'templates/controles.json')

    def save(self,stage,status,**kw):
        if stage!='revision_usuario': self.data.pop('entrega',None)
        self.data['etapas'][stage]={'estado':status,'fecha':stamp(),**kw}
        self.data.update(etapa=stage,estado=status,fecha=stamp()); a.dump(self.file,self.data)

    def block(self,stage,why):
        self.save(stage,'BLOQUEADO',motivo=why); print(f'BLOQUEADO [{stage}]: {why}',file=sys.stderr); return 2

    def step(self,name,inputs,script,args,outputs):
        key=signature(self.root,inputs,[self.engines,script,list(map(str,args))]); previous=self.data['etapas'].get(name,{})
        try: current=hashes(self.root,outputs())
        except (ValueError,KeyError,TypeError,OSError): current={}
        if previous.get('estado')=='OK' and previous.get('input')==key and current and None not in current.values() and previous.get('outputs')==current:
            print(f'REUTILIZADO [{name}]'); return 0
        self.save(name,'EN_CURSO',input=key)
        r=subprocess.run([sys.executable,str(a.SKILL/'scripts'/script),*map(str,args)],capture_output=True,text=True)
        log=self.root/'output/orquestador_logs'/f'{name}.log'; log.parent.mkdir(parents=True,exist_ok=True); log.write_text(r.stdout+'\n'+r.stderr,encoding='utf-8')
        if r.returncode: return self.block(name,f'CLI devolvió {r.returncode}; ver {log.relative_to(self.root)}')
        current=hashes(self.root,outputs())
        if not current or None in current.values(): return self.block(name,'salidas incompletas')
        self.save(name,'OK',input=signature(self.root,inputs,[self.engines,script,list(map(str,args))]),outputs=current); return 0


def rels(root,p,resources,scenes,*,clips=False):
    out=set(a.MANIFESTS)
    out.update(p[k] for k in ('guion','narracion','mezcla','fondo','aprobacion_identidad') if a.nonempty(p.get(k)))
    if p.get('perfil_sha256'): out.add('identidad/perfil.json')
    art=p.get('direccion_artistica')
    if isinstance(art,dict) and isinstance(art.get('tipografia'),list): out.update(x for x in art['tipografia'] if a.nonempty(x))
    for r in resources:
        out.update(r[k] for k in ('archivo','mascara') if a.nonempty(r.get(k)))
    for s in scenes:
        out.update(s.get('dependencias',[]))
        if a.nonempty(s.get('movimiento_clinico')): out.add(s['movimiento_clinico'])
        if clips and a.nonempty(s.get('clip')): out.add(s['clip'])
        if s.get('composicion'):
            rel=s['composicion']; out.add(rel)
            try:
                l=a.load(a.path(root,rel)); out.update(l.get('plan_origen',{}).get('fuentes',{}))
                for x in l['capas']: out.update(x[k] for k in ('archivo','fuente','evidencia_didactica') if a.nonempty(x.get(k)))
            except (ValueError,KeyError,TypeError,OSError): pass
    if (root/'planes.json').exists(): out.add('planes.json')
    if (root/'sincronizacion.json').exists():
        out.add('sincronizacion.json')
        spec=a.load(root/'sincronizacion.json')
        if a.nonempty(spec.get('palabras')): out.add(spec['palabras'])
        for sound in spec.get('sonidos',[]):
            if a.nonempty(sound.get('archivo')): out.add('identidad/sonidos/'+sound['archivo'])
        if p.get('mezcla')=='output/mezcla_sync.wav': out.add('output/mezcla_sync.json')
    return out


def candidate_valid(root):
    try:
        p,r,s,c,errors,closing,deps=a.inspect(root,True)
        rr=a.load(root/'output/render.json'); cand=a.path(root,'output/candidato.mp4'); audio=a.path(root,'output/mezcla.aac.m4a')
        return not errors and rr.get('fps',a.FPS)==a.project_fps(p) and tuple(rr.get('canvas',(a.W,a.H)))==a.project_canvas(p) and rr['input_sha256']==a.inputs_hash(root,deps) and rr['candidate_sha256']==a.sha(cand) and rr['audio_sha256']==a.sha(audio)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError): return False


def render_origin(w,inputs):
    record=w.data.get('etapas',{}).get('render',{})
    current=hashes(w.root,RENDER_OUTPUTS)
    key=signature(w.root,inputs,[w.engines,'anato.py',['render',str(w.root)]])
    return (record.get('estado')=='OK' and record.get('input')==key
            and None not in current.values() and record.get('outputs')==current)


def delivery_record(w,compress):
    root=w.root; candidate=RENDER_OUTPUTS[0]
    master=a.sha(a.path(root,candidate))
    audit=a.path(root,'output/auditoria.json'); report=a.load(audit)
    if report['estado']!='LISTO_PARA_REVISION_USUARIO' or report.get('incumplimientos') or report['tecnico']['candidate_sha256']!=master:
        raise ValueError('auditoría no vinculada al master conforme')
    frame_report=a.path(root,'output/frame_quality.json')
    fr=a.load(frame_report)
    frame_hash=a.sha(frame_report)
    if fr.get('candidate_sha256')!=master or not fr.get('muestras') or w.data.get('etapas',{}).get('frame_quality',{}).get('outputs')!={'output/frame_quality.json':frame_hash}:
        raise ValueError('inspección de fotogramas ausente u obsoleta')
    audio_report=a.path(root,'output/audio_quality.json')
    ar=a.load(audio_report); audio_hash=a.sha(audio_report)
    if ar.get('candidate_sha256')!=master or w.data.get('etapas',{}).get('audio_quality',{}).get('outputs')!={'output/audio_quality.json':audio_hash}:
        raise ValueError('inspección acústica ausente u obsoleta')
    import evidence_review
    review_report=a.path(root,evidence_review.REPORT)
    if a.load(review_report)!=evidence_review.verify(root):
        raise ValueError('informe de revisión de evidencias obsoleto')
    result={'master':{'archivo':candidate,'sha256':master,'estado':'LISTO_PARA_REVISION_USUARIO'},
            'auditoria_sha256':a.sha(audit),'frame_quality_sha256':frame_hash,'audio_quality_sha256':audio_hash,'evidence_review_sha256':a.sha(review_report)}
    if a.load(root/'proyecto.json').get('produccion_animacion')=='trazable-v1':
        import animation_production as ap
        report=a.path(root,ap.FINAL); rh=a.sha(report)
        if a.load(report)!=ap.rendered(root) or w.data.get('etapas',{}).get('animaciones_render',{}).get('outputs')!={ap.FINAL:rh}: raise ValueError('trazabilidad de animación obsoleta')
        result['animaciones_sha256']=rh
    if compress:
        rel='output/entrega_comprimida.mp4'; h=a.sha(a.path(root,rel))
        report_path=a.path(root,'output/compresion.json'); cr=a.load(report_path)
        if cr.get('master_sha256')!=master or cr.get('entrega_sha256')!=h or cr.get('archivo')!=rel:
            raise ValueError('compresión no vinculada a master y copia exactos')
        import delivery_quality as dq
        report=a.path(root,dq.REPORT); data=a.load(report); rh=a.sha(report)
        if data.get('master_sha256')!=master or data.get('copy_sha256')!=h or w.data.get('etapas',{}).get('delivery_quality',{}).get('outputs')!={dq.REPORT:rh}:
            raise ValueError('diagnóstico de compresión ausente u obsoleto')
        result['comprimida']={'archivo':rel,'sha256':h,'informe_sha256':a.sha(report_path),'diagnostico_sha256':rh,
                              'estado':'PENDIENTE_REVISION_VISUAL'}
        try: result['comprimida'].update(dq.verify(root))
        except (ValueError,KeyError,TypeError,OSError): pass
    return result


def verify_delivery(root,filename):
    w=Workflow(root)
    if w.data.get('estado')!='LISTO_PARA_REVISION_USUARIO':
        raise ValueError('orquestador no listo para revisión')
    p,r,s,c=[a.load(root/f) for f in a.MANIFESTS]
    if not candidate_valid(root) or not render_origin(w,rels(root,p,r,s,clips=True)):
        raise ValueError('candidato o procedencia de render obsoletos')
    qa=a.load(root/'qa.json')
    evidence={rel for x in qa.get('checks',[]) for rel in x.get('evidencia',[])}
    snapshot={'qa':a.sha(root/'qa.json'),'evidencias':hashes(root,evidence)}
    if snapshot!=w.data.get('auditoria_evidencias') or None in snapshot['evidencias'].values():
        raise ValueError('QA o evidencias modificadas')
    record=w.data.get('entrega')
    if not isinstance(record,dict):
        raise ValueError('registro de entrega ausente')
    # Validate the master independently: damage to an optional copy cannot invalidate it.
    if {k:v for k,v in record.items() if k!='comprimida'}!=delivery_record(w,False):
        raise ValueError('registro de máster obsoleto')
    h=a.sha(Path(filename))
    if h==record['master']['sha256']: return record['master']
    if 'comprimida' not in record or record!=delivery_record(w,True):
        raise ValueError('registro de copia ausente u obsoleto')
    copy=record.get('comprimida',{})
    if h==copy.get('sha256') and copy.get('estado')=='LISTO_PARA_REVISION_USUARIO':
        return copy
    raise ValueError('archivo no autorizado; copia comprimida requiere revisión independiente')


def archive(root):
    # Preserve the previous review candidate and its QA before any replacement, never delete originals.
    dest=root/'revisiones'; dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        stage=Path(temp)/'snapshot'; stage.mkdir()
        paths=['qa.json','output/candidato.mp4','output/mezcla.aac.m4a','output/render.json','output/auditoria.json','output/compresion.json','output/entrega_comprimida.mp4','output/orquestador.json','output/composiciones.json','output/frame_quality.json','output/audio_quality.json','revision_evidencias.json','output/evidence_review.json','revision_compresion.json','output/delivery_quality.json','output/ssim.log','output/produccion_animaciones.json','output/produccion_animaciones_render.json','output/contraste_contextual.json']
        paths += [str(p.relative_to(root)) for p in (root/'evidencias').rglob('*') if p.is_file()]
        for rel in paths:
            src=root/rel
            if not src.exists(): continue
            src=a.path(root,rel); out=stage/rel; out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,out)
            if a.sha(src)!=a.sha(out): raise ValueError('falló verificación de archivo histórico')
        name=dest/('revision-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')); stage.rename(name)
    # Remove only current review artifacts after verified copy; old candidate must not masquerade as current.
    for rel in ('qa.json','output/candidato.mp4','output/mezcla.aac.m4a','output/render.json','output/auditoria.json','output/compresion.json','output/entrega_comprimida.mp4','output/frame_quality.json','output/audio_quality.json','revision_evidencias.json','output/evidence_review.json','revision_compresion.json','output/delivery_quality.json','output/ssim.log','output/produccion_animaciones.json','output/produccion_animaciones_render.json','output/contraste_contextual.json'):
        (root/rel).unlink(missing_ok=True)
    print(f'ARCHIVADO: {name.relative_to(root)}')


def run(root,apply_plans=False,archive_stale=False,compress=False,mb=None,words=None,catalog=None):
    a.guard_open(root)
    with lock(root):
        w=Workflow(root)
        try: return advance(w,apply_plans,archive_stale,compress,mb,words,catalog)
        except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: return w.block(w.data.get('etapa','inicio'),str(e))


def advance(w,apply_plans,archive_stale,compress,mb,words,catalog):
    root=w.root; p,r,s,c=[a.load(root/f) for f in a.MANIFESTS]
    if not s:
        args=[root]; inputs=['proyecto.json','recursos.json']+[p[k] for k in ('guion','narracion') if a.nonempty(p.get(k))]
        for opt,rel in (('--palabras',words),('--catalogo',catalog)):
            if rel: args.extend([opt,rel]); inputs.append(rel)
        if w.step('preparacion',inputs,'preproduce.py',args,lambda:['output/preproduccion.json','output/direccion_didactica.json','output/necesidades_animacion.json','output/escenas.propuestas.json','output/cues.propuestos.json']): return 2
        return w.block('revision_preproduccion','El agente debe analizar todos los fragmentos de necesidades_animacion.json, decidir cuáles son imprescindibles, diseñar y producir recursos específicos, completar escenas y anclas y reanudar; no pedir al usuario que elija animaciones rutinarias')
    has_candidate=(root/'output/candidato.mp4').exists() or (root/'qa.json').exists()
    valid=candidate_valid(root) if has_candidate else False
    if has_candidate and (not valid or not render_origin(w,rels(root,p,r,s,clips=True))):
        if not archive_stale: return w.block('revision_anterior','Candidato o QA obsoletos o render sin procedencia del orquestador; usar --archive-stale tras comprobar la revisión anterior')
        archive(root); valid=False
    inputs=rels(root,p,r,s)
    if w.step('preflight',inputs,'anato.py',['preflight',root],lambda:['output/preflight.json']): return 2
    if p.get('protocolo_animacion')=='abierto-v2':
        if w.step('contraste_contextual',inputs,'animation_needs.py',[root],lambda:['output/contraste_contextual.json']): return 2
    if (root/'planes.json').exists():
        import planner
        try:
            byid={x['id']:x for x in s}; plans=a.load(root/'planes.json')
            for spec in plans:
                scene=byid[spec['escena']]; rel=scene.get('composicion','')
                if not rel.startswith('originales/planificados/'): raise ValueError('plan sin aplicar')
                planner.verify(root,scene,a.load(a.path(root,rel)))
        except (ValueError,KeyError,TypeError,OSError):
            if not (apply_plans or p.get('protocolo_animacion')=='abierto-v2'): return w.block('planificacion','Revisar planes.json y usar --apply-plans; no se sustituyen composiciones manuales')
            if valid: return w.block('planificacion','El candidato existente debe conservarse; iniciar revisión separada')
            if w.step('planificacion',inputs,'planner.py',[root,'--apply'],lambda:['output/planificacion.json','escenas.json']+[x['composicion'] for x in a.load(root/'escenas.json') if x.get('composicion','').startswith('originales/planificados/')]): return 2
            s=a.load(root/'escenas.json'); inputs=rels(root,p,r,s)
    if p.get('protocolo_animacion')=='abierto-v2':
        if w.step('realizacion_animaciones',inputs,'animation_production.py',[root,'prepare'],lambda:['output/produccion_animaciones.json']): return 2
    if (root/'sincronizacion.json').exists():
        import syncav
        try: syncav.verify(root)
        except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: return w.block('sincronizacion',str(e))
    for name,script,outs in ([] if valid and (root/'qa.json').exists() else [('mascaras','studio.py','evidencias/mascaras/informe.json'),('mascaras_detalle','quality.py','evidencias/mascaras_avanzadas/informe.json')]):
        def outputs(rel=outs):
            file=root/rel
            if not file.exists(): return [rel]
            data=a.load(file); rows=data if isinstance(data,list) else data['recursos']
            return [rel]+[x['muestra'] for x in rows if x.get('muestra')]
        if w.step(name,inputs,script,['masks',root],outputs): return 2
    if w.step('quality_gate',inputs,'quality_gate.py',[root],lambda:['output/quality_gate.json']): return 2
    if a.load(root/'output/quality_gate.json')['estado']!='SIN_BLOQUEOS_AUTOMATICOS':
        return w.block('quality_gate','existen defectos previos al render')
    if w.step('visual_quality',inputs,'visual_quality.py',[root],lambda:['output/visual_quality.json']): return 2
    if any(x.get('composicion') for x in s):
        import studio
        try:
            for x in s:
                if x.get('composicion'): studio.verify_composed(root,x)
        except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError):
            if w.step('composicion',inputs,'studio.py',['compose',root],lambda:['output/composiciones.json','escenas.json']+[x['clip'] for x in a.load(root/'escenas.json') if x.get('composicion')]): return 2
        s=a.load(root/'escenas.json')
    inputs=rels(root,p,r,s,clips=True)
    if not candidate_valid(root):
        if w.step('render',inputs,'anato.py',['render',root],lambda:list(RENDER_OUTPUTS)): return 2
    if not candidate_valid(root) or not render_origin(w,inputs): return w.block('render','candidato o procedencia de render no verificable')
    candidate='output/candidato.mp4'; rr=a.load(root/'output/render.json')
    if w.step('frame_quality',inputs|{candidate,'output/render.json'},'frame_quality.py',[root],lambda:['output/frame_quality.json']): return 2
    if a.load(root/'output/frame_quality.json').get('candidate_sha256')!=rr['candidate_sha256']:
        return w.block('frame_quality','informe de fotogramas obsoleto')
    if p.get('protocolo_animacion')=='abierto-v2':
        if w.step('animaciones_render',inputs|{candidate,'output/frame_quality.json'},'animation_production.py',[root,'rendered'],lambda:['output/produccion_animaciones_render.json']): return 2
    if w.step('audio_quality',inputs|{candidate,'output/render.json','output/mezcla.aac.m4a'},'audio_quality.py',[root],lambda:['output/audio_quality.json']): return 2
    if a.load(root/'output/audio_quality.json').get('candidate_sha256')!=rr['candidate_sha256']:
        return w.block('audio_quality','informe acústico obsoleto')
    def sample_outputs():
        rel='evidencias/muestras/indice.json'; file=root/rel
        if not file.exists(): return [rel]
        data=a.load(file)
        if data['candidate_sha256']!=rr['candidate_sha256']: return [rel,'__muestras_obsoletas__']
        return [rel]+[x['archivo'] for x in data['muestras']]
    q=root/'qa.json'
    if q.exists():
        existing=hashes(root,sample_outputs())
        if None in existing.values(): return w.block('muestras','QA existente con muestras faltantes u obsoletas; regenerar y revisar evidencias explícitamente')
    elif w.step('muestras',[candidate,'escenas.json'],'anato.py',['samples',root],sample_outputs): return 2
    if not q.exists():
        if w.step('evidencia',inputs|{candidate},'anato.py',['evidence',root],lambda:['qa.json']): return 2
    import evidence_review
    if not (root/evidence_review.REVIEW).exists():
        if w.step('preparar_revision',inputs|{candidate,'qa.json',*evidence_review.diagnostic_paths(p)},'evidence_review.py',[root,'prepare'],lambda:[evidence_review.REVIEW]): return 2
    qa=a.load(q)
    if qa.get('candidate_sha256')!=rr['candidate_sha256'] or qa.get('input_sha256')!=rr['input_sha256']: return w.block('auditoria','QA de otra revisión; no se sobrescribe')
    evidence={rel for x in qa.get('checks',[]) for rel in x.get('evidencia',[])}
    snapshot={'qa':a.sha(q),'evidencias':hashes(root,evidence)}
    prior=w.data.get('auditoria_evidencias')
    if prior and prior['qa']==snapshot['qa'] and prior['evidencias']!=snapshot['evidencias']: return w.block('revision_evidencias','Evidencias alteradas tras auditoría; reinspeccionar y actualizar QA explícitamente')
    if w.step('auditoria',inputs|{candidate,'qa.json','output/render.json','output/mezcla.aac.m4a','output/frame_quality.json','output/audio_quality.json'}|evidence,'anato.py',['audit',root],lambda:['output/auditoria.json']): return 2
    if a.load(root/'output/auditoria.json')['estado']!='LISTO_PARA_REVISION_USUARIO': return w.block('auditoria','auditoría no conforme')
    try:
        reviewed=evidence_review.verify(root)
        a.dump(root/evidence_review.REPORT,reviewed)
    except (ValueError,KeyError,TypeError,OSError) as e:
        return w.block('revision_evidencias',str(e))
    w.data['auditoria_evidencias']=snapshot
    def master_only(reason):
        # Keep the failure diagnostic, but retain an independently verifiable master.
        w.data['entrega']=delivery_record(w,False)
        w.save('revision_usuario','LISTO_PARA_REVISION_USUARIO',candidate_sha256=rr['candidate_sha256'],
               compresion_estado='NO_DISPONIBLE',compresion_motivo=reason,
               nota='Máster conforme en registros; solicitud de copia no completada. No autoriza una copia.')
        return 2
    try:
        if compress:
            import delivery_quality as dq
            if (root/dq.REVIEW).exists():
                cr=a.load(root/'output/compresion.json')
                if cr.get('objetivo_mb')!=mb or cr.get('master_sha256')!=rr['candidate_sha256'] or cr.get('entrega_sha256')!=a.sha(a.path(root,dq.COPY)):
                    w.block('revision_compresion','conservar revisión existente antes de recomprimir; crear revisión separada')
                    return master_only('cambio de presupuesto rechazado; copia previa conservada')
            if w.step('compresion',[candidate,'proyecto.json'],'studio.py',['compress',root]+(['--mb',mb] if mb is not None else []),lambda:[dq.COPY,'output/compresion.json','output/ssim.log']): return master_only('compresión fallida; consultar registro de etapa')
            if w.step('delivery_quality',inputs|{candidate,dq.COPY,'output/compresion.json'},'delivery_quality.py',[root,'evaluate'],lambda:[dq.REPORT]): return master_only('diagnóstico de copia fallido')
            if not (root/dq.REVIEW).exists():
                if w.step('preparar_compresion',[dq.REPORT],'delivery_quality.py',[root,'prepare'],lambda:[dq.REVIEW]): return master_only('preparación de revisión de copia fallida')
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as exc:
        if not compress: raise
        w.block('revision_compresion',str(exc))
        return master_only('fallo de copia opcional: '+str(exc))
    try: w.data['entrega']=delivery_record(w,compress)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        if not compress: raise
        return master_only('registro de copia no verificable: '+str(exc))
    w.save('revision_usuario','LISTO_PARA_REVISION_USUARIO',candidate_sha256=rr['candidate_sha256'],nota='Master y copia tienen autorizaciones independientes. No cierra ni aprueba automáticamente.'); return 0


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('proyecto',type=Path); p.add_argument('--status',action='store_true'); p.add_argument('--verify-delivery',type=Path); p.add_argument('--apply-plans',action='store_true'); p.add_argument('--archive-stale',action='store_true'); p.add_argument('--compress',action='store_true'); p.add_argument('--mb',type=float,default=None); p.add_argument('--palabras'); p.add_argument('--catalogo'); z=p.parse_args(); root=z.proyecto.resolve()
    try:
        if z.verify_delivery:
            with lock(root): print(json.dumps(verify_delivery(root,z.verify_delivery),ensure_ascii=False,indent=2))
            return 0
        if z.status:
            print(json.dumps(a.load(root/STATE),ensure_ascii=False,indent=2)); return 0
        return run(root,z.apply_plans,z.archive_stale,z.compress,z.mb,z.palabras,z.catalogo)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
