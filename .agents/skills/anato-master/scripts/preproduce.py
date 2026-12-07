#!/usr/bin/env python3
"""Preproducción declarativa: propuestas, no aprobación anatómica ni auditiva."""
import argparse, math, re, sys, unicodedata
from pathlib import Path
import anato as a
import didactic_direction as dd
import animation_needs as needs

VERSION='0.9.0'
WORD=re.compile(r'[^\W_]+(?:[-’\'][^\W_]+)*',re.UNICODE)


def norm(t):
    return ''.join(c for c in unicodedata.normalize('NFD',t.casefold()) if unicodedata.category(c)!='Mn')


def words(t): return [norm(m.group()) for m in WORD.finditer(t)]


def clean(raw):
    # Markdown simple: headings are narrated too. Reject structures whose spoken order is unclear.
    if re.search(r'^\s*(```|~~~|\||>|[-*+]\s|\d+\.\s)|!\[|\]\(|<[^>]+>',raw,re.M):
        raise ValueError('guion no lineal: proporcionar texto narrado definitivo sin tablas, listas, enlaces ni código')
    raw=re.sub(r'^\s*#{1,6}[ \t]+','',raw,flags=re.M)
    raw=raw.replace('**','').replace('__','')
    return ' '.join(raw.split())


def timestamps(root,rel,tokens,duration):
    if not rel: return None
    rows=a.load(a.path(root,rel)); out=[]; last=0.0
    for row in rows:
        ts=words(row['palabra']); lo=float(row['inicio_s']); hi=float(row['fin_s'])
        if len(ts)!=1 or not math.isfinite(lo+hi) or not 0<=lo<hi<=duration+.001 or lo<last-.001:
            raise ValueError('marcas inválidas: una palabra por fila, orden y duración reales')
        out.append((ts[0],lo,hi)); last=hi
    if [x[0] for x in out]!=tokens: raise ValueError('palabras temporizadas no coinciden con guion definitivo; resolver discrepancias')
    return out


def groups(text,frames,timed,target,protected=(),fps=a.FPS):
    matches=list(WORD.finditer(text)); count=len(matches)
    if not count: raise ValueError('guion vacío')
    bounds=[0]+[min(frames-1,max(0,round(timed[i][1]*fps))) if timed else round(i*frames/count) for i in range(1,count)]+[frames]
    ends={i for i in range(1,count) if re.search(r'[.!?;:]',text[matches[i-1].end():matches[i].start()])}
    result=[]; begin=0
    while begin<count:
        remain=frames-bounds[begin]
        if remain<=target*1.35: end=count
        else:
            candidates=[i for i in range(begin+1,count) if i not in protected and bounds[i]>bounds[begin] and bounds[i]<frames and target*.55<=bounds[i]-bounds[begin]<=target*1.35 and frames-bounds[i]>=target*.35]
            if not candidates: end=count
            else: end=min(candidates,key=lambda i:(abs(bounds[i]-bounds[begin]-target)+(0 if i in ends else target*.3),i))
        lo=0 if begin==0 else matches[begin].start(); hi=len(text) if end==count else matches[end].start()
        result.append((begin,end,bounds[begin],bounds[end],text[lo:hi].strip()))
        begin=end
    return result,bounds


def intention(text):
    t=set(words(text))
    for kind,vocab,assets in [
        ('clinica',{'paciente','lesion','lesiones','rotura','dolor','diagnostico','traumatismo','fractura','clinico'},['vista_orientadora','estructura_afectada','mecanismo_clinico','correlato_si_aporta']),
        ('movimiento',{'flexion','extension','rotacion','fuerza','movimiento','estabilidad','desplazamiento','biomecanica'},['vista_orientadora','detalle','vectores_o_arcos']),
        ('comparacion',{'diferencia','comparacion','mientras','variantes','ambos'},['vista_comparable','detalle_comparable']),
        ('orientacion',{'localiza','ubicacion','situado','situada','region','relacion','relaciones','trayecto'},['vista_orientadora','detalle_localizado'])]:
        if t&vocab: return kind,assets
    return 'anatomia',['vista_orientadora','detalle_si_aporta']


def lexical_candidates(text):
    heads={"ligamento","ligamentos","menisco","meniscos","musculo","musculos","tendon","tendones","nervio","nervios","arteria","arterias","vena","venas","hueso","huesos","articulacion","articulaciones","seno","senos","fascia","cartilago","capsula","tracto","femur","tibia","rotula"}
    mods={"anterior","posterior","medial","lateral","superior","inferior","cruzado","cruzados","colateral","iliotibial","esfenoidal","femoral","tibial","patelar","rotuliano","interno","externo","profundo","superficial"}
    seq=list(WORD.finditer(text)); found=set()
    for i,m in enumerate(seq):
        if norm(m.group()) not in heads: continue
        j=i+1
        while j<len(seq) and j<i+4 and norm(seq[j].group()) in mods and text[seq[j-1].end():seq[j].start()].isspace(): j+=1
        found.add(text[m.start():seq[j-1].end()])
    return sorted(found,key=norm)


def catalog(root,rel):
    rows=a.load(a.path(root,rel)) if rel else []
    ids=set(); result=[]
    for t in rows:
        if not a.nonempty(t.get('id')) or t['id'] in ids or not a.nonempty(t.get('texto')): raise ValueError('catálogo de términos inválido')
        aliases=t.get('alias',[])
        if not isinstance(aliases,list) or any(not a.nonempty(x) for x in aliases): raise ValueError('alias inválidos')
        forms={tuple(words(x)) for x in [t['texto']]+aliases}
        if not all(forms): raise ValueError('término sin palabras')
        ids.add(t['id']); result.append((t,forms))
    return result


def occurrences(tokens,cat):
    hits=[]
    for t,forms in cat:
        for f in forms:
            for i in range(len(tokens)-len(f)+1):
                if tuple(tokens[i:i+len(f)])==f: hits.append((i,i+len(f),t))
    # Longest phrase first; overlapping aliases of same term deduplicate; distinct competing terms stay visible.
    result=[]
    for i,j,t in sorted(hits,key=lambda h:(-(h[1]-h[0]),h[0],h[2]['id'])):
        if not any(t['id']==x['id'] and max(i,u)<min(j,v) for u,v,x in result): result.append((i,j,t))
    return sorted(result,key=lambda h:(h[0],-(h[1]-h[0]),h[2]['id']))


def prepare(root,wordfile=None,termfile=None,seconds=12):
    if not math.isfinite(seconds) or not 4<=seconds<=30: raise ValueError('objetivo de escena 4–30 segundos')
    p=a.load(root/'proyecto.json'); fps=a.project_fps(p); raw=a.path(root,p['guion']).read_text(encoding='utf-8-sig'); text=clean(raw); ts=words(text)
    audio=a.path(root,p['narracion']); duration=a.audio_duration(audio); frames=round(duration*fps)
    if not math.isfinite(duration) or frames<=0: raise ValueError('narración inválida')
    if p.get('total_frames',0) not in (0,frames): raise ValueError('duración de proyecto incompatible: no ajustar audio')
    timed=timestamps(root,wordfile,ts,duration); cat=catalog(root,termfile); hits=occurrences(ts,cat)
    gs,bounds=groups(text,frames,timed,round(seconds*fps),{k for u,v,_ in hits for k in range(u+1,v)},fps=fps)
    resources=a.load(root/'recursos.json'); scenes=[]; cues=[]; briefs=[]; issues=[]; counts={}
    for n,(i,j,start,end,fragment) in enumerate(gs,1):
        sid=f'B{n:03d}'; kind,types=intention(fragment); terms=[]; candidates=set()
        for u,v,t in hits:
            if not i<=u<j: continue
            if v>j: issues.append({'escena':sid,'termino':t['id'],'motivo':'término cruza corte; revisar continuidad'}); continue
            counts[t['id']]=counts.get(t['id'],0)+1
            f=max(start,min(end-1,round(timed[u][1]*fps) if timed else bounds[u])); terms.append({'id':t['id'],'texto':t['texto'],'ocurrencia_global':counts[t['id']],'frame_propuesto':f,'ancla':'PENDIENTE'})
            cues.append(dict(escena=sid,frame=f,fin=end,texto=t['texto'],tipo='narrado',metodo='ESTIMADA',sfx=None))
            for r in resources:
                if r.get('cliente')==p['cliente'] and r.get('derechos')=='AUTORIZADO' and t['id'] in r.get('terminos',[]):
                    a.path(root,r['archivo']); candidates.add(r['id'])
        scenes.append(dict(id=sid,inicio=start,fin=end,clip=f'clips/{sid}.mp4',recursos=[],dependencias=[]))
        briefs.append(dict(escena=sid,texto_narrado=fragment,inicio=start,fin=end,intencion_propuesta=kind,recursos_necesarios=types,terminos=terms,terminos_por_revisar=lexical_candidates(fragment),candidatos_banco=sorted(candidates),estado='REQUIERE_REVISION',composicion_propuesta='orientacion > detalle > mecanismo/correlato si aporta',animacion_propuesta='Diseñar desde el significado del fragmento; decidir si animar o mantener composición estática, sin limitar técnicas'))
        if end-start>seconds*fps*1.35: issues.append({'escena':sid,'motivo':'bloque largo sin corte seguro; revisar segmentación'})
        if not terms: issues.append({'escena':sid,'motivo':'sin términos del catálogo; identificar manualmente; no implica ausencia de anatomía'})
    method='PALABRAS_EXTERNAS_POR_REVISAR' if timed else 'PROPORCIONAL_ESTIMADO'
    previous_context=''
    for brief,(i,j,start,end,fragment) in zip(briefs,gs):
        brief['animaciones_didacticas']=dd.opportunities(fragment,i,bounds,start,end,fps,method)
        brief['necesidades_animacion']=needs.scan(fragment,i,bounds,start,end,fps,method,brief['escena'],previous_context)
        previous_context=fragment
    paths=[p['guion'],p['narracion'],'recursos.json']+[x for x in (wordfile,termfile) if x]
    return dict(version=VERSION,estado='PROPUESTA_NO_APROBADA',cliente=p['cliente'],tema=p['tema'],total_frames=frames,fps=fps,duracion_audio=duration,metodo_temporal='PALABRAS_EXTERNAS_POR_REVISAR' if timed else 'PROPORCIONAL_ESTIMADO',fuentes={x:a.sha(a.path(root,x)) for x in paths},texto_narrado=text,escenas=scenes,cues=cues,fichas=briefs,direccion_didactica=dd.summarize(briefs,fps),necesidades_animacion=needs.report(briefs),incidencias=issues,nota='No transcribe ni certifica sincronía. Intenciones heurísticas y catálogo explícito; revisar términos, cortes, fuentes, anclas y perfil. No asigna recursos ni genera anatomía.')


def run(root,wordfile=None,termfile=None,seconds=12,apply=False):
    if apply and any(a.load(root/x) for x in ('escenas.json','cues.json')): raise ValueError('proyecto con edición existente: no sobrescribir timeline/cues')
    report=prepare(root,wordfile,termfile,seconds)
    a.dump(root/'output/preproduccion.json',report)
    a.dump(root/'output/direccion_didactica.json',report['direccion_didactica'])
    a.dump(root/'output/necesidades_animacion.json',report['necesidades_animacion'])
    a.dump(root/'output/escenas.propuestas.json',report['escenas']); a.dump(root/'output/cues.propuestos.json',report['cues'])
    if apply:
        p=a.load(root/'proyecto.json'); p['total_frames']=report['total_frames']; a.dump(root/'proyecto.json',p)
        a.dump(root/'escenas.json',report['escenas']); a.dump(root/'cues.json',report['cues'])
    print(f"{len(report['escenas'])} escenas propuestas, {len(report['cues'])} cues estimados; revisión requerida")
    return 0


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('proyecto',type=Path); p.add_argument('--palabras'); p.add_argument('--catalogo'); p.add_argument('--segundos',type=float,default=12); p.add_argument('--apply',action='store_true'); z=p.parse_args()
    try:
        a.guard_open(z.proyecto.resolve())
        return run(z.proyecto.resolve(),z.palabras,z.catalogo,z.segundos,z.apply)
    except (ValueError,KeyError,TypeError,OSError) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
