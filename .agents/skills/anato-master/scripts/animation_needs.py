"""Conservative automatic candidate detection; semantic decisions are made by the production agent."""
import re
import unicodedata
VERSION="0.2.0"
WORD=re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*",re.UNICODE)
# Signals indicate reasoning questions, not prescribed animations or an exhaustive taxonomy.
ACTION=re.compile(r"\b(?:sube|baja|camina|corre|cae|cayo|tropieza|levanta|incorpora|gira|salta|aterriza|golpea|sujeta|intenta|apoya|carga|mueve|dobla|endereza|realiza|transporta|sufre|recibe|conduce|conducir|al\s+caminar|al\s+correr|al\s+subir|al\s+bajar)\b")
CONTEXT=re.compile(r"\b(?:paciente|persona|mujer|hombre|nino|nina|adulto|deportista|trabajador|estudiante|sujeto|accidente|caso clinico)\b")
CHANGE=re.compile(r"\b(?:aumenta|disminuye|se reduce|se eleva|se ensancha|se estrecha|se desplaza|se deforma|se modifica|cambia|se llena|se vacia|se acumula|se libera|se separa|se une|se abre|se cierra|se rompe|se regenera|cicatriza|se comprime|se contrae|se relaja|se propaga|se transmite|fluye|circula|se dirige|atraviesa|impide|bloquea|inhibe|deja de|pierde|recupera|se activa|se desactiva)\b")
SEQUENCE=re.compile(r"\b(?:primero|despues|luego|posteriormente|a continuacion|finalmente|a medida que|progresivamente|antes de|hasta que|durante|cuando|al mismo tiempo)\b")
CAUSE=re.compile(r"\b(?:provoca|causa|origina|produce|genera|conduce a|da lugar a|como consecuencia|por lo tanto|debido a|en respuesta a|porque|lo que permite|lo que impide|lo que genera|de modo que)\b")
NEGATION=re.compile(r"\b(?:no|nunca|sin|ausencia|impide|bloquea|inhibe|deja de)\b")

def norm(t):
    return "".join(c for c in unicodedata.normalize("NFD",t.casefold()) if unicodedata.category(c)!="Mn")

def scan(fragment,word_offset,bounds,start,end,fps,method,scene,previous_context=""):
    # Partition at sentence/semicolon boundaries; decimal dots do not split.
    chunks=list(re.finditer(r".+?(?:[!?;]|\.(?!\d)|$)",fragment,re.S))
    rows=[]; previous=norm(previous_context)
    for i,m in enumerate(chunks):
        text=m.group().strip()
        tokens=WORD.findall(text)
        if not tokens: continue
        plain=norm(text); context=bool(CONTEXT.search(plain) or CONTEXT.search(previous))
        flags=[]
        if ACTION.search(plain) and context: flags.append("ACCION_EN_CONTEXTO_HUMANO")
        elif ACTION.search(plain): flags.append("ACCION_POR_RESOLVER")
        if CHANGE.search(plain): flags.append("CAMBIO_O_ESTADO")
        if SEQUENCE.search(plain): flags.append("SECUENCIA")
        if CAUSE.search(plain): flags.append("CAUSALIDAD")
        if NEGATION.search(plain): flags.append("NEGACION_O_INHIBICION")
        if re.search(r"\b(?:si|en caso de|aunque|en lugar de|a diferencia de|en condiciones normales|por el contrario)\b",plain): flags.append("CONDICION_O_CONTRASTE")
        if re.search(r"\b(?:esto|eso|ello|asi|dicha|dicho|este|esta|estos|estas|entonces)\b",plain): flags.append("REFERENCIA_AL_CONTEXTO")
        first=word_offset+len(WORD.findall(fragment[:m.start()]))
        last=first+len(tokens)
        f=max(start,min(end-1,bounds[first])); e=min(end,max(f+1,bounds[min(last,len(bounds)-1)]))
        strong="ACCION_EN_CONTEXTO_HUMANO" in flags or ("CAMBIO_O_ESTADO" in flags and any(x in flags for x in ("CAUSALIDAD","SECUENCIA")))
        # A short window never silently removes a candidate; agent may redesign timing/scene.
        priority="ALTA_CANDIDATA" if strong else "REVISAR" if flags else "ANALISIS_ABIERTO"
        rows.append(dict(id=f"{scene}:{i+1}",escena=scene,fragmento=text,inicio=f,fin=e,palabra_inicio=first,palabra_fin=last,metodo_temporal=method,
            senales=flags,prioridad=priority,ventana_breve=e-f<2*fps,
            pregunta="¿Qué pierde el estudiante si no ve el cambio, la acción o la relación? Resolver desde el significado completo, incluida negación.",
            estado="DECISION_SEMANTICA_PENDIENTE"))
        previous=plain
    return rows

def report(briefs):
    rows=[r for b in briefs for r in b["necesidades_animacion"]]
    for i,row in enumerate(rows):
        row["contexto_anterior"]=[dict(id=x["id"],escena=x["escena"],fragmento=x["fragmento"]) for x in rows[max(0,i-2):i]]
        row["contexto_siguiente"]=[dict(id=x["id"],escena=x["escena"],fragmento=x["fragmento"]) for x in rows[i+1:i+3]]
        row["revisar_con"]=[x["id"] for x in rows[max(0,i-1):i]+rows[i+1:i+2]]
    return dict(version=VERSION,estado="ANALISIS_SEMANTICO_REQUERIDO",fragmentos=rows,
        candidatos_altos=sum(r["prioridad"]=="ALTA_CANDIDATA" for r in rows),
        nota="Barrido automático orientativo, no clasificación semántica final. Todos los fragmentos requieren decisión del agente. No usar señales como catálogo ni animar afirmaciones negadas.")

def review_decisions(rows,scenes):
    """Map scan candidates to authored semantic decisions by word index, independent of cuts.
    A warning requests editorial review, never overrides contextual reasoning.
    """
    intervals=[]; cursor=0
    for scene in scenes:
        for part in scene["direccion_animacion"]["necesidades"]:
            count=len(WORD.findall(part["fragmento"]))
            if not count: raise ValueError("fragmento de decisión vacío")
            intervals.append((cursor,cursor+count,scene["id"],part))
            cursor+=count
    result=[]; previous=0
    for row in rows:
        lo,hi=row["palabra_inicio"],row["palabra_fin"]
        if type(lo) is not int or type(hi) is not int or lo!=previous or not lo<hi<=cursor: raise ValueError("barrido incompleto o desordenado")
        previous=hi
        linked=[(a,b,s,p) for a,b,s,p in intervals if max(a,lo)<min(b,hi)]
        if not linked: raise ValueError("fragmento sin decisión contextual")
        levels={p["nivel"] for _,_,_,p in linked}
        alert=row["prioridad"]=="ALTA_CANDIDATA" and "IMPRESCINDIBLE" not in levels
        # Unmatched text remains visible in the audit; no assumption of static content.
        result.append(dict(id=row["id"],fragmento=row["fragmento"],senales=row["senales"],
            decisiones=[dict(escena=s,nivel=p["nivel"],razon=p["razon"],palabras_solapadas=min(b,hi)-max(a,lo)) for a,b,s,p in linked],
            estado="RECONSIDERAR_PRIORIDAD" if alert else "DECISION_REGISTRADA"))
    if previous!=cursor: raise ValueError("barrido no cubre el guion")
    return result

def audit_project(root):
    import anato as a
    import preproduce as pre
    import animation_design as ad
    project=a.load(root/"proyecto.json"); scenes=a.load(root/"escenas.json")
    script=pre.clean(a.path(root,project["guion"]).read_text(encoding="utf-8-sig"))
    canvas=a.project_canvas(project); fps=a.project_fps(project); total=project["total_frames"]
    ad.verify_coverage(scenes,script,canvas)
    count=len(WORD.findall(script))
    if not count or not total: raise ValueError("guion o duración vacíos")
    # Review the whole script independently of timeline cuts, using word indices for mapping.
    bounds=[round(i*total/count) for i in range(count+1)]
    rows=scan(script,0,bounds,0,total,fps,"SOLO_INDICES_PALABRAS","GUION")
    reviewed=review_decisions(rows,scenes)
    report=dict(version=VERSION,estado="REVISION_SEMANTICA_REQUERIDA",
        guion_sha256=a.sha(a.path(root,project["guion"])),escenas_sha256=a.sha(root/"escenas.json"),
        fragmentos=len(reviewed),alertas=sum(x["estado"]=="RECONSIDERAR_PRIORIDAD" for x in reviewed),decisiones=reviewed,
        nota="Contraste independiente por palabras, no por tiempos. El agente revisa también fragmentos sin señales y resuelve avisos; no certifica comprensión ni impone animación.")
    a.dump(root/"output/contraste_contextual.json",report)
    return report

if __name__=="__main__":
    import argparse,sys
    from pathlib import Path
    import anato as a
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("proyecto",type=Path); args=parser.parse_args()
    try:
        root=args.proyecto.resolve(); a.guard_open(root); report=audit_project(root)
        print(f"Contraste contextual: {report['fragmentos']} fragmentos, {report['alertas']} alertas de prioridad; revisar contenido.")
    except (ValueError,KeyError,TypeError,OSError) as e:
        print("BLOQUEADO:",e,file=sys.stderr); sys.exit(2)
