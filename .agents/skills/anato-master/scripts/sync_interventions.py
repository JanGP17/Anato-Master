"""Compare authored intervention events to external word marks. Never retime or certify speech."""
import math
import studio as st

VERSION="0.1.0"
KEY_TYPES={"movimiento":"movimiento","deformacion":"deformacion","estado":"estado_opacidad","redistribucion":"redistribucion","camara":"camara"}
LAYER_EVENTS={"entrada","visible","salida","flujo_inicio","flujo_fin"}

def event_frame(scene,layout,item,sounds):
    n=scene["fin"]-scene["inicio"]; kind=item["evento"]; ident=item.get("capa")
    if kind=="sonido":
        i=item.get("cue")
        if type(i) is not int or i not in sounds: raise ValueError("intervención sonora sin SFX declarado")
        return sounds[i]
    if kind=="camara":
        if ident is not None: raise ValueError("cámara no admite capa")
        keys=layout["camara"]["claves"]; offset=0
    else:
        byid={l["id"]:l for l in layout["capas"]}
        if ident not in byid: raise ValueError("capa de intervención ausente")
        l=byid[ident]; start,end,d=st.interval(l,n)
        if kind in LAYER_EVENTS:
            if kind=="entrada": local=start
            elif kind=="visible": local=start+max(0,d-1)
            elif kind=="salida":
                out=l.get("salida_frames",0)
                if not out: raise ValueError("intervención sin salida gradual")
                local=end-out
            else:
                if l.get("marcador")!="flujo": raise ValueError("intervención no es flujo")
                flow=l["flujo"]
                local=start+1 if kind=="flujo_inicio" else start+(flow["cantidad"]-1)*flow["intervalo_frames"]+flow["transito_frames"]-2
            if not start<=local<end: raise ValueError("evento fuera de capa")
            return scene["inicio"]+local
        if kind not in KEY_TYPES: raise ValueError("evento audiovisual desconocido")
        spec=l[KEY_TYPES[kind]]
        keys=spec if kind=="estado" else spec["claves"]
        offset=0 if kind=="redistribucion" else start
    index=item.get("clave")
    if type(index) is not int or not 0<=index<len(keys): raise ValueError("clave audiovisual inválida")
    local=offset+keys[index]["frame"]
    if not 0<=local<n: raise ValueError("evento fuera de escena")
    if kind!="camara" and not start<=local<end: raise ValueError("clave audiovisual fuera de capa activa")
    return scene["inicio"]+local

def evaluate(scenes,layouts,marks,items,sounds,fps,occurrence):
    if not isinstance(items,list): raise ValueError("intervenciones requiere lista")
    byid={s["id"]:s for s in scenes}; seen=set(); rows=[]; errors=[]
    for item in items:
        required={"escena","evento","frase","referencia"}
        if not isinstance(item,dict) or not required<=set(item) or set(item)-required-{"capa","cue","clave","ocurrencia","offset_ms","tolerancia_ms","motivo"}: raise ValueError("contrato audiovisual inválido")
        sid=item["escena"]; scene=byid[sid]; kind=item["evento"]
        if item["referencia"] not in ("inicio","fin"): raise ValueError("referencia debe ser inicio/fin")
        offset=item.get("offset_ms",0); tolerance=item.get("tolerancia_ms",125)
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (offset,tolerance)) or abs(offset)>1000 or not 0<=tolerance<=250:
            raise ValueError("offset/tolerancia audiovisual fuera de rango")
        if offset and (not isinstance(item.get("motivo"),str) or not item["motivo"].strip()): raise ValueError("anticipación o demora requiere motivo")
        key=(sid,kind,item.get("capa"),item.get("clave"),item.get("cue"))
        if key in seen: raise ValueError("intervención audiovisual duplicada")
        seen.add(key)
        f,stop=occurrence(marks,item["frase"],scene,item.get("ocurrencia"),fps=fps)
        expected=(f if item["referencia"]=="inicio" else stop)+round(offset*fps/1000)
        if not scene["inicio"]<=expected<scene["fin"]: raise ValueError("referencia audiovisual fuera de escena")
        actual=event_frame(scene,layouts.get(sid,{"capas":[]}),item,sounds)
        if not scene["inicio"]<=actual<scene["fin"]: raise ValueError("intervención audiovisual fuera de escena")
        delta=round((actual-expected)*1000/fps,3)
        ok=abs(actual-expected)<=round(tolerance*fps/1000)
        rows.append(dict(escena=sid,evento=kind,capa=item.get("capa"),clave=item.get("clave"),cue=item.get("cue"),frase=item["frase"],frame_objetivo=expected,frame_real=actual,desfase_ms=delta,tolerancia_frames=round(tolerance*fps/1000),estado="COHERENTE_CON_MARCAS" if ok else "DESFASE",metodo="MARCAS_EXTERNAS_NO_CERTIFICADAS"))
        if not ok: errors.append(f"{sid}/{kind}/{item.get('capa','')}: desfase {delta} ms; ajustar composición o evento declarado")
    return rows,errors
