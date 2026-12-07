"""Declared editorial style diagnostics, never anatomy or perceptual certification."""
import math
from PIL import ImageColor

VERSION="0.1.0"
ROLES=("titulo","termino","secundario","credito")
PALETTE=("texto","contorno","acento","superficie")
DEFAULTS={"texto":"#FFFFFF","contorno":"#20242B","conector":"#F7F8FC","foco":"#007AFF35","lupa":"#F5F8FF","fondo":"#FFFFFFE8","borde":"#D8DFE8"}

def rgb(value):
    if isinstance(value,str):
        return ImageColor.getcolor(value,"RGBA")[:3]
    if isinstance(value,(list,tuple)) and len(value) in (3,4) and all(type(x) is int and 0<=x<=255 for x in value):
        return tuple(value[:3])
    raise ValueError("color artístico inválido")

def validate(profile):
    if not isinstance(profile,dict) or set(profile)!={"paleta","tipografia","jerarquia"}:
        raise ValueError("dirección artística requiere paleta, tipografía y jerarquía")
    colors=profile["paleta"]; fonts=profile["tipografia"]; hierarchy=profile["jerarquia"]
    if not isinstance(colors,dict) or set(colors)!=set(PALETTE): raise ValueError("roles de paleta incompletos")
    for values in colors.values():
        if not isinstance(values,list) or not 1<=len(values)<=12: raise ValueError("paleta requiere 1–12 colores por rol")
        for value in values: rgb(value)
    if not isinstance(fonts,list) or not fonts or any(not isinstance(x,str) or not x.strip() for x in fonts):
        raise ValueError("tipografías artísticas inválidas")
    if not isinstance(hierarchy,dict) or set(hierarchy)!=set(ROLES): raise ValueError("jerarquía incompleta")
    for limits in hierarchy.values():
        if not isinstance(limits,list) or len(limits)!=2 or any(type(x) is not int for x in limits) or not 16<=limits[0]<=limits[1]<=180:
            raise ValueError("rango tipográfico inválido")
    if hierarchy["titulo"][0]<hierarchy["termino"][0] or hierarchy["termino"][0]<hierarchy["secundario"][0]:
        raise ValueError("jerarquía de tamaños invertida")

def inspect(profile,scene,layout,canvas,fps):
    if profile is None: return []
    validate(profile); palette=profile["paleta"]; findings=[]
    def flag(code,l,detail,metric=None):
        row=dict(codigo=code,estado="REVISION_MANUAL",escena=scene["id"],capa=l["id"],detalle=detail)
        if metric is not None: row["metrica"]=round(metric,2)
        findings.append(row)
    def check_color(l,value,role):
        actual=rgb(value); distance=min(math.dist(actual,rgb(v)) for v in palette[role])
        if distance>32:
            detail="Color fuera de la paleta declarada para "+role+"; verificar intención, contraste y coherencia."
            if l.get("justificacion_color"): detail+=" Excepción declarada: "+str(l["justificacion_color"])
            flag("PALETA_ARTISTICA",l,detail,distance)
    for l in layout["capas"]:
        t=l["tipo"]
        if t in ("texto","tarjeta"):
            check_color(l,l.get("color",DEFAULTS["texto"]),"texto")
            if l.get("contorno",2)>0: check_color(l,l.get("color_contorno",DEFAULTS["contorno"]),"contorno")
            if t=="tarjeta":
                check_color(l,l.get("fondo",DEFAULTS["fondo"]),"superficie")
                check_color(l,l.get("borde",DEFAULTS["borde"]),"contorno")
            if l.get("fuente") not in profile["tipografia"]:
                flag("TIPOGRAFIA_ARTISTICA",l,"Fuente no incluida en la dirección artística; comprobar si es intencional.")
            role=l.get("jerarquia_visual")
            if role not in ROLES:
                flag("JERARQUIA_SIN_ROL",l,"Asignar rol visual de título, término, secundario o crédito.")
            else:
                size=l.get("tamano",52)*1080/min(canvas)
                low,high=profile["jerarquia"][role]
                if not low<=size<=high: flag("JERARQUIA_TAMANO",l,"Tamaño fuera del rango acordado para "+role,size)
        elif t in ("conector","foco","lupa"):
            check_color(l,l.get("color",DEFAULTS[t]),"acento")
            if t=="conector" and l.get("marcador") not in ("pulso","flujo"):
                check_color(l,l.get("color_contorno",DEFAULTS["contorno"]),"contorno")
        # Do not recolor source anatomical images or impose a fixed motion duration.
        if l.get("rol")=="apoyo_didactico":
            for field in ("entrada_frames","salida_frames"):
                count=l.get(field,0)
                if count and count/fps<.12:
                    flag("TRANSICION_ABRUPTA",l,"Transición menor de 120 ms; inspeccionar continuidad e intención.",count/fps*1000)
    return findings
