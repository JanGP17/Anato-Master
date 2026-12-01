#!/usr/bin/env python3
"""Resume a local production without inventing approvals or overwriting QA."""
import argparse, contextlib, datetime, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import anato as a

VERSION='0.6.0'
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
    for r in resources:
        out.update(r[k] for k in ('archivo','mascara') if a.nonempty(r.get(k)))
    for s in scenes:
        out.update(s.get('dependencias',[]))
        if clips and a.nonempty(s.get('clip')): out.add(s['clip'])
        if s.get('composicion'):
            rel=s['composicion']; out.add(rel)
            try:
                l=a.load(a.path(root,rel)); out.update(l.get('plan_origen',{}).get('fuentes',{}))
                for x in l['capas']: out.update(x[k] for k in ('archivo','fuente') if a.nonempty(x.get(k)))
            except (ValueError,KeyError,TypeError,OSError): pass
    if (root/'planes.json').exists(): out.add('planes.json')
    return out


def candidate_valid(root):
    try:
        p,r,s,c,errors,closing,deps=a.inspect(root,True)
        rr=a.load(root/'output/render.json'); cand=a.path(root,'output/candidato.mp4'); audio=a.path(root,'output/mezcla.aac.m4a')
        return not errors and rr['input_sha256']==a.inputs_hash(root,deps) and rr['candidate_sha256']==a.sha(cand) and rr['audio_sha256']==a.sha(audio)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError): return False


def archive(root):
    # Preserve the previous review candidate and its QA before any replacement, never delete originals.
    dest=root/'revisiones'; dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        stage=Path(temp)/'snapshot'; stage.mkdir()
        paths=['qa.json','output/candidato.mp4','output/mezcla.aac.m4a','output/render.json','output/auditoria.json','output/compresion.json','output/entrega_comprimida.mp4','output/orquestador.json','output/composiciones.json']
        paths += [str(p.relative_to(root)) for p in (root/'evidencias').rglob('*') if p.is_file()]
        for rel in paths:
            src=root/rel
            if not src.exists(): continue
            src=a.path(root,rel); out=stage/rel; out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,out)
            if a.sha(src)!=a.sha(out): raise ValueError('falló verificación de archivo histórico')
        name=dest/('revision-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')); stage.rename(name)
    # Remove only current review artifacts after verified copy; old candidate must not masquerade as current.
    for rel in ('qa.json','output/candidato.mp4','output/mezcla.aac.m4a','output/render.json','output/auditoria.json','output/compresion.json','output/entrega_comprimida.mp4'):
        (root/rel).unlink(missing_ok=True)
    print(f'ARCHIVADO: {name.relative_to(root)}')


def run(root,apply_plans=False,archive_stale=False,compress=False,mb=75,words=None,catalog=None):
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
        if w.step('preparacion',inputs,'preproduce.py',args,lambda:['output/preproduccion.json','output/escenas.propuestas.json','output/cues.propuestos.json']): return 2
        return w.block('revision_preproduccion','Revisar y aplicar propuesta con preproduce --apply; completar recursos y anclas')
    has_candidate=(root/'output/candidato.mp4').exists() or (root/'qa.json').exists()
    valid=candidate_valid(root) if has_candidate else False
    if has_candidate and not valid:
        if not archive_stale: return w.block('revision_anterior','Candidato o QA obsoletos; usar --archive-stale tras comprobar la revisión anterior')
        archive(root)
    inputs=rels(root,p,r,s)
    if w.step('preflight',inputs,'anato.py',['preflight',root],lambda:['output/preflight.json']): return 2
    if (root/'planes.json').exists():
        import planner
        try:
            byid={x['id']:x for x in s}; plans=a.load(root/'planes.json')
            for spec in plans:
                scene=byid[spec['escena']]; rel=scene.get('composicion','')
                if not rel.startswith('originales/planificados/'): raise ValueError('plan sin aplicar')
                planner.verify(root,scene,a.load(a.path(root,rel)))
        except (ValueError,KeyError,TypeError,OSError):
            if not apply_plans: return w.block('planificacion','Revisar planes.json y usar --apply-plans; no se sustituyen composiciones manuales')
            if valid: return w.block('planificacion','El candidato existente debe conservarse; iniciar revisión separada')
            if w.step('planificacion',inputs,'planner.py',[root,'--apply'],lambda:['output/planificacion.json','escenas.json']+[x['composicion'] for x in a.load(root/'escenas.json') if x.get('composicion','').startswith('originales/planificados/')]): return 2
            s=a.load(root/'escenas.json'); inputs=rels(root,p,r,s)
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
        if w.step('render',inputs,'anato.py',['render',root],lambda:['output/candidato.mp4','output/render.json','output/mezcla.aac.m4a']): return 2
    if not candidate_valid(root): return w.block('render','candidato no verificable')
    candidate='output/candidato.mp4'; rr=a.load(root/'output/render.json')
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
    qa=a.load(q)
    if qa.get('candidate_sha256')!=rr['candidate_sha256'] or qa.get('input_sha256')!=rr['input_sha256']: return w.block('auditoria','QA de otra revisión; no se sobrescribe')
    evidence={rel for x in qa.get('checks',[]) for rel in x.get('evidencia',[])}
    snapshot={'qa':a.sha(q),'evidencias':hashes(root,evidence)}
    prior=w.data.get('auditoria_evidencias')
    if prior and prior['qa']==snapshot['qa'] and prior['evidencias']!=snapshot['evidencias']: return w.block('revision_evidencias','Evidencias alteradas tras auditoría; reinspeccionar y actualizar QA explícitamente')
    if w.step('auditoria',inputs|{candidate,'qa.json','output/render.json','output/mezcla.aac.m4a'}|evidence,'anato.py',['audit',root],lambda:['output/auditoria.json']): return 2
    if a.load(root/'output/auditoria.json')['estado']!='LISTO_PARA_REVISION_USUARIO': return w.block('auditoria','auditoría no conforme')
    w.data['auditoria_evidencias']=snapshot
    if compress and w.step('compresion',[candidate,'proyecto.json'],'studio.py',['compress',root,'--mb',mb],lambda:['output/entrega_comprimida.mp4','output/compresion.json','output/ssim.log']): return 2
    w.save('revision_usuario','LISTO_PARA_REVISION_USUARIO',candidate_sha256=rr['candidate_sha256'],nota='No cierra ni aprueba automáticamente; revisar edición completa y compresión si existe'); return 0


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('proyecto',type=Path); p.add_argument('--status',action='store_true'); p.add_argument('--apply-plans',action='store_true'); p.add_argument('--archive-stale',action='store_true'); p.add_argument('--compress',action='store_true'); p.add_argument('--mb',type=float,default=75); p.add_argument('--palabras'); p.add_argument('--catalogo'); z=p.parse_args(); root=z.proyecto.resolve()
    try:
        if z.status:
            print(json.dumps(a.load(root/STATE),ensure_ascii=False,indent=2)); return 0
        return run(root,z.apply_plans,z.archive_stale,z.compress,z.mb,z.palabras,z.catalogo)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
