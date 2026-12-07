"""Suggest secondary didactic animation moments; never infer anatomy or approve sources."""
import re
import unicodedata

VERSION="0.3.0"

# Each rule requires a process, relation or comparison, not merely a structure name.
RULES=(
    ("flujo",8,r"\b(?:fluye[n]?|circula[n]?|flujo|circulacion|retorno venoso|se dirige[n]?|atraviesa[n]?|pasa[n]? (?:a|hacia|por)|bombea[n]?|irrigacion)\b","Flujo o trayectoria direccional sobre una ruta verificada","dirección, origen, destino y sentido del flujo"),
    ("conduccion",8,r"\b(?:impulso[s]? nervioso[s]?|conduccion nerviosa|potencial de accion|transmite[n]? (?:el|la|los|las|un|una)?\s*(?:impulso|senal)|propagacion|se propaga[n]?)\b","Pulso progresivo o secuencia de conducción","vía, sentido, contexto fisiológico"),
    ("movimiento",8,r"\b(?:flexion|extension|pronacion|supinacion|abduccion|aduccion|rotacion|desplazamiento|se flexiona[n]?|se extiende[n]?|gira[n]?)\b","Movimiento articulado, arco o comparación de posiciones","eje, plano, rango, estructuras que se mueven"),
    ("contraccion",8,r"\b(?:contraccion|se contrae[n]?|se acorta[n]?|relajacion|se relaja[n]?|tension muscular)\b","Cambio de longitud o tensión con referencias fijas","tipo de contracción, orientación y límites del modelo"),
    ("mecanismo",9,r"\b(?:apertura|cierre|se abre[n]?|se cierra[n]?|presion|resistencia|compresion|obstruccion|se comprime[n]?|mecanismo|como consecuencia|provoca[n]?|produce[n]? una lesion|se rompe[n]?|rotura)\b","Microsecuencia causal, cambio de estado o fuerza direccional","mecanismo, causalidad, unidades si se cuantifica"),
    ("comparacion",6,r"\b(?:a diferencia de|en comparacion|mientras que|en cambio|por el contrario|mayor que|menor que|antes y despues)\b","Comparación breve con orientación y escala equivalentes","comparabilidad, orientación, diferencias verificables"),
    ("relacion_espacial",5,r"\b(?:por debajo de|por encima de|entre .*? y|por detras de|por delante de|se relaciona[n]? con|trayecto|recorrido)\b","Enfoque localizado o recorrido secundario","ancla, orientación y ruta en la fuente"),
)

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD",text.casefold()) if unicodedata.category(c)!="Mn")

WORD=re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*",re.UNICODE)
CLAUSE=re.compile(r"[^.!?;:]+(?:[.!?;:]|$)")
NEGATION=re.compile(r"\b(?:no|nunca|sin|evita|impide|ausencia|inhibe|bloquea)\b")

def opportunities(fragment, word_offset, bounds, scene_start, scene_end, fps, method):
    """Return exact source fragments and proposed frames, never claim reviewed alignment."""
    rows=[]
    for clause in CLAUSE.finditer(fragment):
        original=clause.group().strip()
        plain=normalize(original)
        if not plain: continue
        matches=[]
        for kind,score,pattern,visual,needs in RULES:
            match=re.search(pattern,plain)
            if match: matches.append((score,kind,match,visual,needs))
        if not matches: continue
        score,kind,match,visual,needs=max(matches,key=lambda m:m[0])
        # Negation or inhibition may be precisely the teaching point; avoid showing the positive action.
        caution=bool(NEGATION.search(plain))
        if caution:
            visual="Revisar si conviene mostrar ausencia, bloqueo o contraste; no animar automáticamente el proceso afirmativo"
        # Anchor at the clause start, not a guessed individual phoneme. Only estimated.
        first=word_offset+len(WORD.findall(fragment[:clause.start()]))
        last=first+len(WORD.findall(original))
        start=max(scene_start,min(scene_end-1,bounds[first]))
        end=min(scene_end,max(start+1,bounds[min(last,len(bounds)-1)]))
        duration=(end-start)/fps
        # A very brief mention is not enough time to explain a complex process.
        priority="ALTA" if score>=8 and duration>=2 and not caution else "REVISAR"
        if duration<1.5: priority="REVISAR"
        rows.append(dict(tipo=kind,prioridad=priority,puntuacion=score,fragmento=original,
                         inicio_propuesto=start,fin_propuesto=end,
                         metodo_temporal=method,recurso_propuesto=visual,
                         verificar=needs,negacion_o_inhibicion=caution,
                         rol="APOYO_SECUNDARIO",estado="PROPUESTA_NO_APROBADA",
                         motivo="Proceso o relación con potencial explicativo; confirmar utilidad frente a la anatomía principal",
                         alternativas=[m[1] for m in matches if m[1]!=kind]))
    # Do not force a quota. Select proposals, not render commands. Multiple adjacent high
    # opportunities may be represented as a single coherent sequence during review.
    return rows

def summarize(briefs,fps=24):
    rows=[dict(escena=b["escena"],**r) for b in briefs for r in b.get("animaciones_didacticas",[])]
    return dict(version=VERSION,estado="PROPUESTA_NO_APROBADA",
                oportunidades=len(rows),alta_prioridad=sum(r["prioridad"]=="ALTA" for r in rows),
                escenas_sin_propuesta=[b["escena"] for b in briefs if not b.get("animaciones_didacticas")],
                propuestas=rows,agenda=select_supports(rows,fps),revision_abierta=[dict(escena=b["escena"],fragmento=b.get("texto_narrado",""),estado="DISENAR_DESDE_CONTENIDO",nota="Analizar significado y decidir animación original o composición estática, incluso sin coincidencias léxicas.") for b in briefs],nota="Reglas léxicas y temporales orientativas, no catálogo de técnicas ni autorización para animar; revisar todo el guion. No detecta todos los mecanismos, no valida causalidad ni genera animación. Seleccionar solo si aporta comprensión, sin competir con la anatomía, texto ni narración.")

def select_supports(rows,fps):
    """Rank proposals, reserve narration intervals without moving or shortening them."""
    from bisect import bisect_right
    if type(fps) is not int or fps<=0: raise ValueError("FPS inválidos")
    gap=max(1,round(.25*fps))
    # Review-only, negated and too-short clauses never get automatic selection.
    indexed=[]
    for i,r in enumerate(rows):
        a,b=r["inicio_propuesto"],r["fin_propuesto"]
        if type(a) is not int or type(b) is not int or not 0<=a<b: raise ValueError("intervalo didáctico inválido")
        if r["prioridad"]=="ALTA" and not r.get("negacion_o_inhibicion") and b-a>=2*fps:
            indexed.append((b,a,i,r["puntuacion"]))
    indexed.sort()
    ends=[r[0] for r in indexed]
    # Weighted interval selection, including the gap. No forced number of supports.
    dp=[(0,())]
    for j,(b,a,i,score) in enumerate(indexed):
        prev=bisect_right(ends,a-gap,0,j)
        selected=(dp[prev][0]+score,dp[prev][1]+(i,))
        skip=dp[-1]
        dp.append(selected if selected[0]>skip[0] else skip)
    selected=set(dp[-1][1]); agenda=[]
    for i,r in enumerate(rows):
        a,b=r["inicio_propuesto"],r["fin_propuesto"]
        use=i in selected
        agenda.append(dict(indice=i,escena=r["escena"],fragmento=r["fragmento"],tipo=r["tipo"],
            inicio=a,fin=b,decision="PROPONER_APOYO" if use else "REVISAR_SIN_APOYO_AUTOMATICO",
            motivo="Valor explicativo y ventana sin competencia" if use else "Prioridad, contexto o proximidad requieren decisión editorial",
            entrada_frames=min(round(.25*fps),(b-a)//4) if use else 0,
            salida_frames=min(round(.25*fps),(b-a)//4) if use else 0,
            estado="PENDIENTE_REVISION",metodo_temporal=r["metodo_temporal"]))
    return dict(separacion_preventiva_frames=gap,seleccionados=len(selected),total=len(rows),intervalos=agenda,
        nota="Propuesta global, no mueve frases ni impone cuotas. Combinar apoyos en una secuencia común si mejora la comprensión. No genera capas ni certifica sincronía.")

def support_load(layers,n,fps,interval,canvas):
    """Inspect visual competition between authored support groups, not individual pieces."""
    groups={}
    for l in layers:
        if l.get("rol")!="apoyo_didactico": continue
        gid=l.get("grupo_didactico",l["id"])
        if not isinstance(gid,str) or not gid.strip(): raise ValueError("grupo didáctico inválido")
        groups.setdefault(gid,[]).append(l)
    rows=[]; warnings=[]
    for gid,items in groups.items():
        targets={l.get("objetivo_principal") for l in items}
        fragments={tuple(WORD.findall(normalize(l.get("fragmento_narrado","")))) for l in items}
        if len(targets)!=1 or len(fragments)!=1: raise ValueError("grupo didáctico mezcla objetivos o fragmentos")
        spans=[interval(l,n) for l in items]
        begin=min(x[0] for x in spans); end=max(x[1] for x in spans)
        # A coordinated group may have different entry/exit times. No internal gap is treated as active.
        windows=sorted((a,b) for a,b,_ in spans)
        merged=[]
        for a,b in windows:
            if merged and a<=merged[-1][1]: merged[-1][1]=max(merged[-1][1],b)
            else: merged.append([a,b])
        rows.append(dict(id=gid,capas=[l["id"] for l in items],inicio=begin,fin=end,ventanas=merged,
                         objetivo=next(iter(targets)),fragmento=items[0].get("fragmento_narrado","")))
    for i,x in enumerate(rows):
        for y in rows[i+1:]:
            overlap=sum(max(0,min(b,d)-max(a,c)) for a,b in x["ventanas"] for c,d in y["ventanas"])
            if overlap: warnings.append(dict(codigo="APOYOS_COMPITEN",grupos=[x["id"],y["id"]],frames=overlap,detalle="Revisar si ambos apoyos deben coexistir o integrarse en una sola secuencia."))
    occupied=[]
    for a,b in sorted(w for row in rows for w in row["ventanas"]):
        if occupied and a<=occupied[-1][1]: occupied[-1][1]=max(occupied[-1][1],b)
        else: occupied.append([a,b])
    covered=sum(b-a for a,b in occupied)
    if covered>.8*n: warnings.append(dict(codigo="APOYO_CASI_CONTINUO",frames=covered,detalle="Apoyo durante más del 80% de la escena; comprobar que cada intervención aporta comprensión."))
    return dict(grupos=rows,ocupacion_frames=covered,ocupacion_fraccion=round(covered/n,4),hallazgos=warnings,
                nota="Intervalos declarados; no mide atención, opacidad real, composición ni exactitud anatómica. Umbral orientativo, no cuota.")
