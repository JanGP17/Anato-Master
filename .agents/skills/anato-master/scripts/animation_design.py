"""Structural verification of authored animation intent, not semantic or perceptual QA."""
import preproduce as pre

VERSION="0.1.0"
PROTOCOL="abierto-v1"

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def validate(scene,script):
    brief=scene.get("direccion_animacion")
    required={"fragmento","objetivo","decision","justificacion","intervenciones"}
    if not isinstance(brief,dict) or not required<=set(brief) or set(brief)-required-{"escenificacion"}:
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
