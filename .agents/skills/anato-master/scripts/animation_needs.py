"""Conservative automatic candidate detection; semantic decisions are made by the production agent."""
import re
import unicodedata
VERSION="0.1.0"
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

def scan(fragment,word_offset,bounds,start,end,fps,method,scene):
    # Partition at sentence/semicolon boundaries; decimal dots do not split.
    chunks=list(re.finditer(r".+?(?:[!?;]|\.(?!\d)|$)",fragment,re.S))
    rows=[]; previous=""
    for i,m in enumerate(chunks):
        text=m.group().strip()
        tokens=WORD.findall(text)
        if not tokens: continue
        plain=norm(text); context=bool(CONTEXT.search(plain) or CONTEXT.search(previous))
        flags=[]
        if ACTION.search(plain) and context: flags.append("ACCION_EN_CONTEXTO_HUMANO")
        if CHANGE.search(plain): flags.append("CAMBIO_O_ESTADO")
        if SEQUENCE.search(plain): flags.append("SECUENCIA")
        if CAUSE.search(plain): flags.append("CAUSALIDAD")
        if NEGATION.search(plain): flags.append("NEGACION_O_INHIBICION")
        first=word_offset+len(WORD.findall(fragment[:m.start()]))
        last=first+len(tokens)
        f=max(start,min(end-1,bounds[first])); e=min(end,max(f+1,bounds[min(last,len(bounds)-1)]))
        strong="ACCION_EN_CONTEXTO_HUMANO" in flags or ("CAMBIO_O_ESTADO" in flags and any(x in flags for x in ("CAUSALIDAD","SECUENCIA")))
        # A short window never silently removes a candidate; agent may redesign timing/scene.
        priority="ALTA_CANDIDATA" if strong else "REVISAR" if flags else "ANALISIS_ABIERTO"
        rows.append(dict(id=f"{scene}:{i+1}",escena=scene,fragmento=text,inicio=f,fin=e,metodo_temporal=method,
            senales=flags,prioridad=priority,ventana_breve=e-f<2*fps,
            pregunta="¿Qué pierde el estudiante si no ve el cambio, la acción o la relación? Resolver desde el significado completo, incluida negación.",
            estado="DECISION_SEMANTICA_PENDIENTE"))
        previous=plain
    return rows

def report(briefs):
    rows=[r for b in briefs for r in b["necesidades_animacion"]]
    return dict(version=VERSION,estado="ANALISIS_SEMANTICO_REQUERIDO",fragmentos=rows,
        candidatos_altos=sum(r["prioridad"]=="ALTA_CANDIDATA" for r in rows),
        nota="Barrido automático orientativo, no clasificación semántica final. Todos los fragmentos requieren decisión del agente. No usar señales como catálogo ni animar afirmaciones negadas.")
