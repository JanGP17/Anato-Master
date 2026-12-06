#!/usr/bin/env python3
"""Private multiclient workspace, versioned profiles, banks and verified transfer."""
import argparse, json, re, shutil, stat, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
import anato as a

VERSION='0.5.0'
LIMIT=8*1024**3
MARKER='.anato-cerrado.json'


def ident(s):
    if not isinstance(s,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}',s): raise ValueError('ID inválido; usar ASCII minúsculo')
    return s


def child(root,*parts):
    p=root.joinpath(*parts)
    if not p.resolve().is_relative_to(root.resolve()) or any(x.is_symlink() for x in [p,*p.parents] if x!=root and x.is_relative_to(root)): raise ValueError('ruta externa o enlace simbólico')
    return p


def client(w,c): return child(w,'clientes',ident(c))
def project(w,c,v): return child(client(w,c),'proyectos',ident(v))


def profile(w,c,source):
    d=client(w,c); src=Path(source).resolve(); p=a.load(src)
    if p.get('id')!=c or not isinstance(p.get('sfx_aprobados'),list) or any(not a.nonempty(x) for x in p['sfx_aprobados']): raise ValueError('perfil incompatible con cliente')
    key=a.sha(src); dest=d/'perfiles'/key/'perfil.json'
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists() and a.sha(dest)!=key: raise ValueError('perfil histórico alterado')
    if not dest.exists(): shutil.copyfile(src,dest)
    a.dump(d/'vigente.json',{'sha256':key}); return key


def current(w,c):
    d=client(w,c); key=a.load(d/'vigente.json')['sha256']
    if not re.fullmatch('[a-f0-9]{64}',key): raise ValueError('hash de perfil inválido')
    p=child(d,'perfiles',key,'perfil.json')
    if a.sha(p)!=key or a.load(p).get('id')!=c: raise ValueError('perfil alterado')
    return p


def new(w,c,v,theme,fps=a.FPS,formato=a.DEFAULT_FORMAT):
    src=current(w,c); dest=project(w,c,v); dest.parent.mkdir(parents=True,exist_ok=True); dest.mkdir()
    try:
        a.init(dest,c,theme,fps,formato)
        shutil.copyfile(src,dest/'identidad/perfil.json')
        p=a.load(dest/'proyecto.json'); p.update(sfx_aprobados=a.load(src)['sfx_aprobados'],perfil_sha256=a.sha(src)); a.dump(dest/'proyecto.json',p)
    except Exception:
        shutil.rmtree(dest); raise
    return dest


def bank(w,c,source,source_note):
    current(w,c); src=Path(source).resolve()
    if not src.is_file() or not src.stat().st_size or not a.nonempty(source_note): raise ValueError('recurso o procedencia ausente')
    key=a.sha(src); d=child(client(w,c),'banco',key); d.mkdir(parents=True,exist_ok=True); dest=d/'recurso'; meta=d/'registro.json'; duplicate=dest.exists()
    if duplicate and a.sha(dest)!=key: raise ValueError('banco alterado')
    if not duplicate: shutil.copyfile(src,dest)
    if not meta.exists(): a.dump(meta,{'cliente':c,'sha256':key,'nombre_original':src.name,'procedencia_declarada':source_note,'derechos':'PENDIENTE'})
    return {'sha256':key,'duplicado':duplicate}


def use(w,c,v,key):
    if not re.fullmatch('[a-f0-9]{64}',key): raise ValueError('hash inválido')
    root=project(w,c,v); a.guard_open(root); validate(root,c)
    src=child(client(w,c),'banco',key,'recurso'); meta=a.load(src.parent/'registro.json')
    if meta['cliente']!=c or a.sha(src)!=key: raise ValueError('recurso de otro cliente o alterado')
    suffix=Path(meta['nombre_original']).suffix.lower()
    if not re.fullmatch(r'\.[a-z0-9]{1,8}',suffix): suffix='.bin'
    dest=child(root,'originales',key+suffix)
    if dest.exists() and a.sha(dest)!=key: raise ValueError('destino alterado')
    if not dest.exists(): shutil.copyfile(src,dest)
    return str(dest.relative_to(root))  # inventory/licence still require explicit review


def validate(root,c):
    p=a.load(root/'proyecto.json'); f=root/'identidad/perfil.json'
    if p['cliente']!=c or a.load(f)['id']!=c or p.get('perfil_sha256')!=a.sha(f) or sorted(p['sfx_aprobados'])!=sorted(a.load(f)['sfx_aprobados']): raise ValueError('identidad no coincide con snapshot')
    if any(r.get('cliente')!=c for r in a.load(root/'recursos.json')): raise ValueError('inventario mezcla clientes')
    return p


def inventory(root):
    result={}
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root); name=rel.as_posix()
        if p.is_symlink(): raise ValueError('enlace simbólico no permitido')
        if any(x in ('cache','__pycache__','.git') for x in rel.parts): continue
        if p.is_file() and name!=MARKER: result[name]={'sha256':a.sha(p),'bytes':p.stat().st_size}
    return result


def closed(root):
    p=root/MARKER
    if not p.exists(): return False
    if a.load(p)['archivos']!=inventory(root): raise ValueError('proyecto cerrado alterado')
    return True


def close(w,c,v,approval):
    root=project(w,c,v); a.guard_open(root); validate(root,c)
    # Explicit approval must name the actual candidate. Audit is rerun, not merely read.
    approved=a.load(a.path(root,approval)); candidate=a.path(root,'output/candidato.mp4')
    if approved.get('estado')!='APROBADO_USUARIO' or approved.get('candidate_sha256')!=a.sha(candidate) or not a.nonempty(approved.get('constancia')): raise ValueError('aprobación explícita del candidato ausente')
    if a.audit(root)!=0: raise ValueError('auditoría bloqueada')
    import orchestrator
    orchestrator.verify_delivery(root,candidate)
    a.dump(root/MARKER,{'cliente':c,'video':v,'aprobacion':approval,'archivos':inventory(root)})


def export(w,c,v,dest):
    root=project(w,c,v); validate(root,c); isclosed=closed(root); files=inventory(root)
    if isclosed:
        p=root/MARKER; files[MARKER]={'sha256':a.sha(p),'bytes':p.stat().st_size}
    dest=Path(dest).resolve()
    if dest.is_relative_to(root.resolve()) or len(files)>20000 or sum(x['bytes'] for x in files.values())>LIMIT: raise ValueError('destino o tamaño de paquete inválido')
    with dest.open('xb') as f:
        try:
            with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
                z.writestr('transfer.json',json.dumps({'version':1,'cliente':c,'video':v,'archivos':files},ensure_ascii=False))
                for name in files: z.write(root/name,'proyecto/'+name)
        except Exception:
            f.close(); dest.unlink(); raise


def restore(w,c,v,source):
    dest=project(w,c,v); current(w,c); dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists(): raise ValueError('proyecto existente: no sobrescribir')
    with zipfile.ZipFile(source) as z:
        infos=z.infolist(); names=[x.filename for x in infos]
        if len(names)!=len(set(names)) or len(names)>20001 or sum(x.file_size for x in infos)>LIMIT or z.getinfo('transfer.json').file_size>16*1024**2: raise ValueError('paquete inválido o excesivo')
        m=json.loads(z.read('transfer.json')); files=m['archivos']
        if m['version']!=1 or (m['cliente'],m['video'])!=(c,v) or set(names)!={'transfer.json'}|{'proyecto/'+n for n in files}: raise ValueError('identidad o inventario de transferencia incompatible')
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            stage=Path(tmp)/'proyecto'; stage.mkdir()
            for name,meta in files.items():
                parts=PurePosixPath(name).parts
                if not parts or any(x in ('..','.') for x in name.split('/')) or '\\' in name or ':' in name or PurePosixPath(name).is_absolute() or '/'.join(parts)!=name: raise ValueError('ruta insegura')
                info=z.getinfo('proyecto/'+name)
                if info.is_dir() or stat.S_ISLNK(info.external_attr>>16) or info.file_size!=meta['bytes']: raise ValueError('entrada inválida')
                p=child(stage,*parts); p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(info) as inp,p.open('xb') as out: shutil.copyfileobj(inp,out)
                if a.sha(p)!=meta['sha256']: raise ValueError('hash de transferencia incorrecto')
            validate(stage,c); closed(stage)
            if dest.exists(): raise ValueError('destino existente')
            stage.rename(dest)
    return dest


def status(w):
    rows=[]
    for d in sorted((w/'clientes').glob('*')):
        if not d.is_dir() or d.is_symlink(): continue
        for p in sorted((d/'proyectos').glob('*')):
            if not p.is_dir() or p.is_symlink(): continue
            try:
                data=validate(p,d.name); state='CERRADO' if closed(p) else 'EN_PRODUCCION'
                rows.append({'cliente':d.name,'video':p.name,'tema':data['tema'],'estado':state,'perfil_vigente':data['perfil_sha256']==a.sha(current(w,d.name))})
            except (ValueError,KeyError,OSError) as e: rows.append({'cliente':d.name,'video':p.name,'estado':'BLOQUEADO','motivo':str(e)})
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('workspace',type=Path); sub=p.add_subparsers(dest='cmd',required=True)
    for cmd,args in [('profile',['cliente','source']),('new',['cliente','video','theme']),('bank',['cliente','source','source_note']),('use',['cliente','video','key']),('close',['cliente','video','approval']),('export',['cliente','video','dest']),('restore',['cliente','video','source']),('status',[])]:
        q=sub.add_parser(cmd)
        for name in args: q.add_argument(name)
        if cmd=='new': q.add_argument('--fps',type=int,choices=a.SUPPORTED_FPS,default=a.FPS); q.add_argument('--formato',choices=a.CANVASES,default=a.DEFAULT_FORMAT)
    z=p.parse_args(); w=z.workspace.resolve(); values=vars(z); args=[v for k,v in values.items() if k not in ('workspace','cmd')]
    try:
        result=globals()[z.cmd](w,*args); print(json.dumps(result,ensure_ascii=False,default=str,indent=2)); return 0
    except (ValueError,KeyError,TypeError,OSError,zipfile.BadZipFile) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
