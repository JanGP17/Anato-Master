"""Structural verification of authored animation intent, not semantic or perceptual QA."""
import preproduce as pre

VERSION="0.2.0"
PROTOCOL="abierto-v1"

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def validate(scene,script):
    brief=scene.get("direccion_animacion")
    required={"fragmento","objetivo","decision","justificacion","intervenciones"}
    if not isinstance(brief,dict) or not required<=set(brief) or set(brief)-required-{"escenificacion","necesidades"}:
        raise ValueError("dirección de animación incompleta")
    for k in ("fragmento","objetivo","justificacion"):
        if not nonempty(brief[k]): raise ValueError("campo de dirección vacío: "+k)
    tokens=pre.words(brief["fragmento"]); words=pre.words(script)
    if not tokens or not any(words[i:i+len(tokens)]==tokens for i in range(len(words)-len(tokens)+1)):
        raise ValueError("fragmento de dirección no pertenece al guion")
    decision=brief["decision"]; items=brief["intervenciones"]
    if decision not in ("ANIMAR","ESTATICO") or not isinstance(items,list) or bool(items)!=(decision=="ANIMAR"):
        raise ValueError("decisión ANIMAR/ESTATICO incompatible con intervenciones")
    n=scene["fin"]-scene["inicio"]
    for item in items:
        if not isinstance(item,dict) or set(item)!={"inicio","fin","accion","resultado","recursos","verificacion"}:
            raise ValueError("intervención incompleta")
        a,b=item["inicio"],item["fin"]
        if type(a) is not int or type(b) is not int or not 0<=a<b<=n:
            raise ValueError("intervención fuera de escena")
        if not all(nonempty(item[k]) for k in ("accion","resultado","verificacion")):
            raise ValueError("intervención sin acción, resultado o verificación")
        r=item["recursos"]
        if not isinstance(r,list) or not all(nonempty(x) for x in r) or len(set(r))!=len(r) or not set(r)<=set(scene.get("recursos",[])):
            raise ValueError("intervención con recursos no inventariados en escena")
    staging=brief.get("escenificacion")
    if "escenificacion" in brief:
        fields={"contexto","personajes","puesta_en_escena","continuidad","limites_clinicos","transicion_anatomica"}
        if not isinstance(staging,dict) or set(staging)!=fields or not all(nonempty(staging[k]) for k in fields-{"personajes"}):
            raise ValueError("escenificación clínica incompleta")
        people=staging["personajes"]
        if not isinstance(people,list) or not people or not all(nonempty(x) for x in people):
            raise ValueError("escenificación sin descripción de personajes")
    return dict(escena=scene["id"],decision=decision,intervenciones=len(items),escenificacion=staging is not None,estado="ESTRUCTURA_VALIDA_REVISION_MANUAL")

def verify_coverage(scenes,script,canvas):
    """All spoken words must have a contextual decision. Essential moments require an executable visual intervention."""
    all_words=[]; jobs=[]
    for scene in scenes:
        validate(scene,script)
        d=scene["direccion_animacion"]; parts=d.get("necesidades")
        if not isinstance(parts,list) or not parts: raise ValueError("escena sin análisis integral de necesidades")
        scene_words=[]; n=scene["fin"]-scene["inicio"]; items=d["intervenciones"]
        previous=0; assigned=set()
        for part in parts:
            fields={"fragmento","inicio","fin","nivel","razon","intervenciones"}
            if not isinstance(part,dict) or set(part)!=fields or not nonempty(part["fragmento"]) or not nonempty(part["razon"]): raise ValueError("decisión contextual incompleta")
            f,e=part["inicio"],part["fin"]
            if type(f) is not int or type(e) is not int or not 0<=f<e<=n or f<previous: raise ValueError("ventana contextual inválida o fuera de orden")
            previous=f
            scene_words.extend(pre.words(part["fragmento"]))
            level=part["nivel"]; links=part["intervenciones"]
            if level not in ("IMPRESCINDIBLE","COMPLEMENTARIA","ESTATICA") or not isinstance(links,list): raise ValueError("nivel contextual inválido")
            if any(type(i) is not int or not 0<=i<len(items) for i in links) or len(set(links))!=len(links): raise ValueError("intervención no existe")
            if level=="IMPRESCINDIBLE" and not links: raise ValueError("momento imprescindible sin animación diseñada")
            if level=="ESTATICA" and links: raise ValueError("fragmento estático con animación asignada")
            for i in links:
                item=items[i]
                if max(f,item["inicio"])>=min(e,item["fin"]): raise ValueError("intervención no coincide con ventana contextual")
                assigned.add(i)
                if level=="IMPRESCINDIBLE":
                    if not item["recursos"]: raise ValueError("animación imprescindible sin recurso inventariado")
                    jobs.append(dict(escena=scene["id"],intervencion=i,inicio=scene["inicio"]+max(f,item["inicio"]),fin=scene["inicio"]+min(e,item["fin"]),fragmento=part["fragmento"],accion=item["accion"],resultado=item["resultado"]))
        if scene_words!=pre.words(d["fragmento"]): raise ValueError("análisis omite o repite palabras de escena")
        if assigned!=set(range(len(items))): raise ValueError("intervención no justificada por necesidad contextual")
        all_words.extend(scene_words)
    if all_words!=pre.words(script): raise ValueError("análisis no cubre el guion completo en orden")
    return jobs

def probe_moments(jobs,decode,candidate,canvas):
    """Sample actual rendered output. A changed image does NOT prove meaningful animation."""
    import numpy as np
    import cv2
    requests={}; rows=[]
    for i,j in enumerate(jobs):
        f,e=j["inicio"],j["fin"]
        indices=sorted(set(int(round(f+(e-f-1)*k/6)) for k in range(7)))
        row=dict(j,frames=indices,cambio_max=0.,estado="REVISION_REQUERIDA")
        rows.append(row)
        for k in indices: requests.setdefault(k,[]).append(i)
    previous={}
    for index,frame in decode(candidate,sorted(requests),canvas) if requests else ():
        small=cv2.resize(frame,(192,max(1,round(192*canvas[1]/canvas[0]))),interpolation=cv2.INTER_AREA).astype(np.int16)
        for i in requests[index]:
            if i in previous:
                delta=float(np.mean(np.max(np.abs(small-previous[i]),axis=2)>12))
                rows[i]["cambio_max"]=max(rows[i]["cambio_max"],delta)
            previous[i]=small
    for row in rows:
        row["cambio_max"]=round(row["cambio_max"],6)
        row["estado"]="CAMBIO_VISUAL_OBSERVADO" if row["cambio_max"]>=.001 else "SIN_CAMBIO_MEDIBLE_REVISAR"
    return rows
