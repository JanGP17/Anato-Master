"""Sample decoded master pixels; diagnostics, not semantic or full-frame QA."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
import anato as a
import studio
import visual_quality as v

VERSION = "0.4.0"
REPORT = "output/frame_quality.json"
EXTRA_SAMPLES = 8
COLOR_TOLERANCE = 48


def sample_indices(scene, layers, camera=None):
    n = scene["fin"] - scene["inicio"]
    if n <= 0:
        raise ValueError("escena vacía")
    basic = {0, (n-1)//2, n-1}
    settled = set()
    for l in layers:
        if l["tipo"] not in ("texto", "tarjeta", "conector", "foco") and "movimiento" not in l and "estado_opacidad" not in l and "deformacion" not in l and "redistribucion" not in l and "vector_animado" not in l:
            continue
        s, e, d = studio.interval(l, n)
        settled.add(min(e-1, s+max(0,d-1)))
        if l.get("marcador")=="pulso" and d>1: settled.add(s+(d-1)//2)
        if l.get("marcador")=="flujo":
            flow=l["flujo"]; settled.add(s+flow["transito_frames"]//2); settled.add(s+(flow["cantidad"]-1)*flow["intervalo_frames"]+flow["transito_frames"]//2)
        if "estado_opacidad" in l:
            keys=l["estado_opacidad"]; settled.add(s+keys[-1]["frame"]); settled.add(s+keys[-1]["frame"]//2)
        if "redistribucion" in l:
            for akey,bkey in zip(l["redistribucion"]["claves"],l["redistribucion"]["claves"][1:]):
                settled.add(bkey["frame"]); settled.add((akey["frame"]+bkey["frame"])//2)
        if "vector_animado" in l:
            import vector_motion as vm
            settled.update(s+f for f in vm.sample_frames(l["vector_animado"]))
        if "deformacion" in l:
            keys=l["deformacion"]["claves"]
            for akey,bkey in zip(keys,keys[1:]):
                settled.add(s+(akey["frame"]+bkey["frame"])//2); settled.add(s+bkey["frame"])
        if "movimiento" in l:
            keys=l["movimiento"]["claves"]; settled.add(s+keys[-1]["frame"]); settled.add(s+keys[-1]["frame"]//2)
    if camera:
        for akey,bkey in zip(camera['claves'],camera['claves'][1:]):
            settled.add(bkey['frame']); settled.add((akey['frame']+bkey['frame'])//2)
    extra = sorted(settled - basic)
    if len(extra) > EXTRA_SAMPLES:
        extra = [extra[i] for i in np.linspace(0, len(extra)-1, EXTRA_SAMPLES, dtype=int)]
    return sorted(basic | set(extra))


def decoded_frames(candidate, indices, canvas=(a.W,a.H)):
    W,H=canvas
    """One decode pass; bounded memory, exact frame indices, no interpolation."""
    if not indices or indices != sorted(set(indices)) or indices[0] < 0:
        raise ValueError("índices de muestra inválidos")
    select = "+".join(f"eq(n\\,{i})" for i in indices)
    args = ["ffmpeg","-v","error","-xerror","-i",str(candidate),"-map","0:v:0",
            "-an","-vf","select="+select,"-fps_mode","passthrough",
            "-frames:v",str(len(indices)),"-pix_fmt","rgb24","-threads","1","-f","rawvideo","pipe:1"]
    size = W*H*3
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=err)
        try:
            for i in indices:
                raw = proc.stdout.read(size)
                if len(raw) != size:
                    raise ValueError(f"fotograma {i} incompleto")
                yield i, np.frombuffer(raw, dtype=np.uint8).reshape(H,W,3)
            if proc.stdout.read(1) or proc.wait():
                err.seek(0)
                raise ValueError("falló decodificación de muestras: "+err.read().decode("utf-8","replace"))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            proc.stdout.close()


def layer_probe(root, layer,progress=1):
    canvas=a.root_canvas(root)
    """Expected opaque glyph/connector core, not the full bounding box."""
    t = layer["tipo"]
    if layer.get("marcador")=="flujo": return None
    if t not in ("texto", "tarjeta", "conector"):
        return None
    fg = v.rgba(layer.get("color", "#F7F8FC" if t=="conector" else "#FFFFFF"))
    if fg[3] != 255:
        return None
    probe = dict(layer, color="#FFFFFFFF", color_contorno="#00000000")
    if t == "conector":
        tile = Image.new("RGBA", canvas)
        studio.draw_connector(tile, probe, progress)
        bbox = tile.getbbox()
        if not bbox:
            return None
        x,y,X,Y = bbox
        tile = tile.crop(bbox)
    else:
        x,y,_,_ = studio.rect(layer["rect"],canvas)
        if t == "tarjeta":
            probe.update(fondo="#00000000", borde="#00000000")
        tile = studio.prep(root, probe)
    mask = np.asarray(tile.getchannel("A")) >= 224
    if not mask.any():
        return None
    return x,y,mask,fg[:3]


def camera_probe(probe,camera,local,canvas):
    import scene_camera as sc
    x,y,mask,color=probe
    h,w=mask.shape
    full=Image.new("L",canvas)
    full.paste(Image.fromarray(mask.astype(np.uint8)*255),(x,y))
    transformed=sc.render(full,sc.pose(camera,local))
    bbox=transformed.getbbox()
    if bbox is None: return None
    X,Y,U,V=bbox
    core=np.asarray(transformed.crop(bbox))>=224
    if not core.any(): return None
    return X,Y,core,color

def measure_core(frame, x, y, mask, color):
    h,w = mask.shape
    crop = frame[y:y+h,x:x+w]
    if crop.shape[:2] != mask.shape or not mask.any():
        raise ValueError("máscara de inspección inválida")
    delta = np.max(np.abs(crop[mask].astype(np.int16)-np.asarray(color,dtype=np.int16)),axis=1)
    match = float(np.mean(delta <= COLOR_TOLERANCE))
    ring = cv2.dilate(mask.astype(np.uint8),np.ones((7,7),np.uint8)).astype(bool) & ~mask
    ratio = None
    if ring.any():
        l1 = float(np.median(v.luminance(crop[mask])))
        l2 = float(np.median(v.luminance(crop[ring])))
        ratio = (max(l1,l2)+.05)/(min(l1,l2)+.05)
    return match,ratio


def evaluate(root):
    candidate = a.path(root,"output/candidato.mp4")
    receipt = a.load(root/"output/render.json")
    initial = a.sha(candidate)
    if receipt["candidate_sha256"] != initial:
        raise ValueError("máster no coincide con registro de render")
    project=a.load(root/"proyecto.json"); fps=a.project_fps(project); canvas=a.project_canvas(project)
    if tuple(receipt.get("canvas",(a.W,a.H)))!=canvas: raise ValueError("lienzo distinto del render registrado")
    if receipt.get('fps',a.FPS)!=fps: raise ValueError('frecuencia distinta del render registrado')
    scenes = a.load(root/"escenas.json")
    if not scenes:
        raise ValueError("sin escenas")
    plan = {}
    by_scene = {}
    for s in scenes:
        layout = a.load(a.path(root,s["composicion"])) if s.get("composicion") else {"capas":[]}
        layers=layout["capas"]; camera=layout.get("camara")
        by_scene[s["id"]] = (s,layers,camera)
        for f in sample_indices(s,layers,camera):
            index = s["inicio"]+f
            if index in plan:
                raise ValueError("escenas solapadas")
            plan[index] = (s["id"],f)
    findings, samples = [], []
    active_id, probes, previous = None, {}, None
    for index, frame in decoded_frames(candidate, sorted(plan),canvas):
        sid, local = plan[index]
        s,layers,camera = by_scene[sid]
        n = s["fin"]-s["inicio"]
        if sid != active_id:
            active_id, previous = sid, None
            probes = {l["id"]:layer_probe(root,l) for l in layers}
        small = cv2.resize(frame,(160,max(1,round(160*canvas[1]/canvas[0]))),interpolation=cv2.INTER_AREA)
        grey = cv2.cvtColor(small,cv2.COLOR_RGB2GRAY)
        row = dict(escena=sid,frame=index,frame_local=local,
                   desviacion_luma=round(float(grey.std()),3),
                   diferencia_rgb_muestra_anterior=None if previous is None else round(float(np.abs(small.astype(np.int16)-previous).mean()),3),
                   capas=[])
        previous = small.astype(np.int16)
        def flag(code,detail,layer=None):
            findings.append(dict(codigo=code,estado="REVISION_MANUAL",escena=sid,frame=index,capa=layer,detalle=detail))
        if grey.std()<2:
            flag("IMAGEN_CASI_UNIFORME","Muestra casi uniforme; verificar si es intencional")
        for l in layers:
            if l["tipo"] not in ("texto","tarjeta","conector"):
                continue
            start,end,d = studio.interval(l,n)
            if l.get("marcador")=="flujo":
                if start<=local<end: row["capas"].append(dict(capa=l["id"],estado="FLUJO_REQUIERE_REVISION_DINAMICA"))
                continue
            pulse=l.get("marcador")=="pulso"
            if not start <= local < end or (not pulse and local < start+max(0,d-1)) or (l.get('salida_frames',0) and local>=end-l['salida_frames']):
                continue
            probe = layer_probe(root,l,studio.ease(min(1,(local-start+1)/d))) if pulse else probes[l["id"]]
            if probe is None:
                row["capas"].append(dict(capa=l["id"],estado="NO_MEDIBLE"))
                flag("CAPA_NO_MEDIBLE","Núcleo opaco no medible; inspeccionar manualmente",l["id"])
                continue
            if l.get("redistribucion"):
                import scene_reflow as sr
                dx,dy=sr.offset(l,local); X,Y,mask,color=probe
                probe=(X+dx,Y+dy,mask,color)
            if camera:
                probe = camera_probe(probe,camera,local,canvas)
                if probe is None:
                    flag("CAMARA_NUCLEO_NO_MEDIBLE","Núcleo transformado no medible; revisar fotograma",l["id"])
                    continue
            match,ratio = measure_core(frame,*probe)
            row["capas"].append(dict(capa=l["id"],coincidencia_color=round(match,4),
                                     contraste_local=None if ratio is None else round(ratio,3)))
            if match < .65:
                flag("VISIBILIDAD_COLOR","Baja coincidencia de color con núcleo esperado; posible oclusión, degradación o discrepancia",l["id"])
            if ratio is not None and ratio < 2:
                flag("CONTRASTE_LOCAL","Contraste local bajo en muestra decodificada; revisar legibilidad",l["id"])
        samples.append(row)
    animation_moments=[]
    if project.get('protocolo_animacion')=='abierto-v2':
        import animation_design as ad
        import preproduce as pre
        script=pre.clean(a.path(root,project['guion']).read_text(encoding='utf-8-sig'))
        jobs=ad.verify_coverage(scenes,script,canvas)
        animation_moments=ad.probe_moments(jobs,decoded_frames,candidate,canvas)
        for item in animation_moments:
            if item['estado']=='SIN_CAMBIO_MEDIBLE_REVISAR': findings.append(dict(codigo='ANIMACION_IMPRESCINDIBLE_NO_MEDIBLE',estado='REVISION_MANUAL',escena=item['escena'],frame=item['inicio'],capa=None,detalle='No se observa cambio suficiente en muestras; comprobar intervención o corregir.'))
    if a.sha(candidate) != initial:
        raise ValueError("máster cambió durante inspección")
    return dict(version=VERSION,fps=fps,canvas=list(canvas),candidate_sha256=initial,estado="REVISION_MANUAL" if findings else "SIN_HALLAZGOS_HEURISTICOS",
                muestras=len(samples),hallazgos=findings,fotogramas=samples,momentos_imprescindibles=animation_moments,
                limite="Muestreo acotado, no inspección exhaustiva. Color y contraste heurísticos; no certifica oclusión, anclas, resalte focal, continuidad, anatomía ni escucha. Los clips aplanados solo tienen métricas globales. QA integral obligatoria.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto",type=Path)
    args=parser.parse_args()
    try:
        root=args.proyecto.resolve()
        a.guard_open(root)
        report=evaluate(root)
        a.dump(root/REPORT,report)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return 0
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as exc:
        print("BLOQUEADO:",exc,file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
