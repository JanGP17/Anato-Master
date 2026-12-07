"""Visual diagnostics for native Master layouts; findings require editorial review."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageColor
import anato as a
import studio
import art_direction as art

VERSION = "0.3.0"
REPORT = "output/visual_quality.json"


def rgba(value):
    if isinstance(value, str):
        return ImageColor.getcolor(value, "RGBA")
    if isinstance(value, (list, tuple)) and len(value) in (3, 4) and all(type(x) is int and 0 <= x <= 255 for x in value):
        return tuple(value) + ((255,) if len(value) == 3 else ())
    raise ValueError("color no interpretable")


def luminance(rgb):
    x = np.asarray(rgb, dtype=float) / 255.0
    x = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    return x @ np.array([.2126, .7152, .0722])


def contrast(first, second):
    x, y = luminance(first), luminance(second)
    return (np.maximum(x, y) + .05) / (np.minimum(x, y) + .05)


def palette_ratio(first, second):
    x, y = rgba(first), rgba(second)
    if x[3] != 255 or y[3] != 255:
        return None
    return float(contrast(x[:3], y[:3]))


def static_background_ratio(background, layer):
    """Conservative sample of the bare background, not the final composited glyphs."""
    if background is None:
        return None
    fg = rgba(layer.get("color", "#FFFFFF"))
    if fg[3] != 255 or layer["tipo"] != "texto":
        return None
    x, y, w, h = studio.rect(layer["rect"],background.size)
    crop = background.crop((x, y, x+w, y+h)).convert("RGB")
    crop.thumbnail((96, 96))
    return float(np.percentile(contrast(fg[:3], np.asarray(crop)), 10))


def label_key(value):
    return " ".join(str(value).casefold().split())


def inspect_scene(scene, layout, cues, background=None):
    n = scene["fin"] - scene["inicio"]
    findings = []
    def add(code, detail, layer=None, metric=None):
        row = dict(codigo=code, estado="REVISION_MANUAL", escena=scene["id"], capa=layer, detalle=detail)
        if metric is not None:
            row["metrica"] = round(metric, 3)
        findings.append(row)
    labels = [l for l in layout["capas"] if l["tipo"] in ("texto", "tarjeta")]
    for l in labels:
        lid = l["id"]
        size = l.get("tamano", 52)
        if size < 32:
            add("TAMANO_TEXTO", "Texto inferior a 32 px en FHD; verificar a escala móvil", lid, size)
        if l.get("contorno", 2) > 0:
            ratio = palette_ratio(l.get("color", "#FFFFFF"), l.get("color_contorno", "#20242B"))
            if ratio is not None and ratio < 3:
                add("CONTRASTE_CONTORNO", "Contraste nominal entre relleno y contorno inferior a 3:1", lid, ratio)
        if l["tipo"] == "tarjeta":
            ratio = palette_ratio(l.get("color", "#FFFFFF"), l.get("fondo", "#FFFFFFE8"))
            if ratio is not None and ratio < 4.5:
                add("CONTRASTE_TARJETA", "Contraste nominal texto/fondo inferior a 4.5:1", lid, ratio)
        else:
            ratio = static_background_ratio(background, l)
            if ratio is not None and ratio < 4.5:
                add("CONTRASTE_FONDO_BASE", "Contraste bajo en muestra del fondo estático sin capas; revisar contorno y composición real", lid, ratio)
        if l.get("entrada", "fade") == "none" or l.get("entrada_frames", 0) == 0:
            if not l.get("persistente", False):
                add("ENTRADA_ROTULO", "Rótulo nuevo sin transición declarada; comprobar intención", lid)
    for c in cues:
        if c.get("escena") != scene["id"] or c.get("tipo") != "narrado":
            continue
        matching = [l for l in labels if label_key(l.get("texto")) == label_key(c.get("texto"))]
        if not matching:
            add("ROTULO_NO_VINCULADO", "Sin coincidencia textual exacta para cue: " + str(c.get("texto")) + "; revisar equivalencias y visibilidad")
            continue
        start = c["frame"] - scene["inicio"]
        stop = n
        if not any(studio.interval(l,n)[0] <= start and studio.interval(l,n)[1] >= stop for l in matching):
            add("PERSISTENCIA_ROTULO", "No hay una capa coincidente que cubra desde la mención hasta el fin de escena", matching[0]["id"])
    return findings


# Illustrative logical viewport sizes, not hardware-specific safe areas.
VIEWPORTS=((320,568),(360,640),(360,800),(390,844),(432,960),(640,360),(800,360),(600,720),(960,720),(768,1024),(1024,768),(1366,768),(1920,1080),(3840,2160))

def screen_fit(canvas,viewport):
    scale=min(viewport[0]/canvas[0],viewport[1]/canvas[1])
    return dict(pantalla=list(viewport),video=[round(canvas[0]*scale,2),round(canvas[1]*scale,2)],escala=round(scale,6))

def screen_review(scene,layout,canvas):
    W,H=canvas; rows=[]; findings=[]
    # In the intended orientation, identify small nominal fonts and edge proximity.
    view=(320,568) if H>=W else (640,360)
    scale=min(view[0]/W,view[1]/H)
    for l in layout["capas"]:
        if l["tipo"] not in ("texto","tarjeta"): continue
        x,y,w,h=studio.rect(l["rect"],canvas)
        size=l.get("tamano",52); projected=size*scale
        projections=[]
        for viewport in VIEWPORTS:
            fit=screen_fit(canvas,viewport)
            nominal=size*min(viewport[0]/W,viewport[1]/H)
            projections.append(dict(pantalla=fit["pantalla"],tamano_proyectado_px=round(nominal,2),requiere_revision=nominal<12))
        rows.append(dict(escena=scene["id"],capa=l["id"],tamano_nominal=size,tamano_proyectado_px=round(projected,2),pantalla=list(view),proyecciones=projections))
        if projected<12:
            findings.append(dict(codigo="TEXTO_PANTALLA_PEQUENA",estado="REVISION_MANUAL",escena=scene["id"],capa=l["id"],detalle="Tamaño nominal proyectado inferior a 12 px; inspeccionar legibilidad real",metrica=round(projected,2)))
        if H>W and (x<.05*W or x+w>.95*W or y<.08*H or y+h>.92*H):
            findings.append(dict(codigo="MARGEN_VERTICAL",estado="REVISION_MANUAL",escena=scene["id"],capa=l["id"],detalle="Rótulo cerca del borde; comprobar interfaz, recortes y zona segura específica"))
    return rows,findings

def evaluate(root):
    project, resources, scenes, cues = [a.load(root / f) for f in a.MANIFESTS]
    profile=project.get("direccion_artistica")
    if profile is not None:
        art.validate(profile)
        for font in profile["tipografia"]: a.path(root,font)
    background = None
    bg = a.path(root, project["fondo"])
    if bg.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        with Image.open(bg) as im:
            if im.size == a.project_canvas(project):
                background = im.convert("RGB")
    rows = []; screen_rows=[]; canvas=a.project_canvas(project)
    for scene in scenes:
        if not scene.get("composicion"):
            rows.append(dict(codigo="CLIP_SIN_CAPAS", estado="REVISION_MANUAL", escena=scene["id"], capa=None, detalle="Revisar píxeles, rótulos y anclas en clip aplanado"))
            continue
        layout = a.load(a.path(root, scene["composicion"]))
        rows.extend(inspect_scene(scene, layout, cues, background))
        rows.extend(art.inspect(profile,scene,layout,canvas,a.project_fps(project)))
        if layout.get("camara",{}).get("profundidad"):
            rows.append(dict(codigo="PROFUNDIDAD_VISUAL",estado="REVISION_MANUAL",escena=scene["id"],capa=None,detalle="Comprobar separación de planos, contraste real y que los elementos ambientales no contengan información anatómica ni anclajes."))
        sizes,flags=screen_review(scene,layout,canvas); screen_rows.extend(sizes); rows.extend(flags)
    return dict(version=VERSION, estado="REVISION_MANUAL" if rows else "SIN_HALLAZGOS_HEURISTICOS",
                revision_manual=len(rows), hallazgos=rows,canvas=list(canvas),pantallas=[screen_fit(canvas,v) for v in VIEWPORTS],rotulos_pantalla=screen_rows,
                fondo_estatico_muestreado=background is not None,
                direccion_artistica="DECLARADA_POR_REVISAR" if profile is not None else "SIN_PERFIL_ARTISTICO_DECLARADO",
                limite="Diagnóstico de colores declarados, fondo base y coincidencias textuales exactas. No analiza fotogramas finales, fondos dinámicos, oclusión, exactitud anatómica, sincronía acústica ni contraste de contornos reales. Las pantallas son simulaciones contain en píxeles lógicos, no modelos físicos ni zonas seguras de apps. Los umbrales son orientativos; QA obligatoria.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto", type=Path)
    args = parser.parse_args()
    try:
        root = args.proyecto.resolve()
        a.guard_open(root)
        report = evaluate(root)
        a.dump(root / REPORT, report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("BLOQUEADO:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
