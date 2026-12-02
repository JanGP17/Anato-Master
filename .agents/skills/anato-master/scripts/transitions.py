"""Opt-in scene-edge transitions with unchanged frame count and audio timeline."""
import re
from PIL import Image, ImageColor
import numpy as np


def validate(spec, n):
    if spec is None:
        return
    if not isinstance(spec, dict) or set(spec) != {'tipo', 'entrada_frames', 'salida_frames', 'color'}:
        raise ValueError('transicion requiere tipo, entrada_frames, salida_frames y color')
    if spec['tipo'] not in ('fundido', 'barrido_suave'):
        raise ValueError('tipo de transicion desconocido')
    a, b = spec['entrada_frames'], spec['salida_frames']
    if any(type(x) is not int or not 0 <= x <= 48 or x == 1 for x in (a, b)) or a+b >= n or a+b == 0:
        raise ValueError('transicion: duraciones 0 o 2–48; conservar al menos un frame central')
    if not isinstance(spec['color'], str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', spec['color']):
        raise ValueError('color de transicion requiere #RRGGBB')


def state(spec, n, f):
    if spec is None:
        return 1.0
    a, b = spec['entrada_frames'], spec['salida_frames']
    if f < a:
        k = f / (a-1)
    elif f >= n-b:
        k = (n-1-f) / (b-1)
    else:
        return 1.0
    return k*k*(3-2*k)


def apply(im, spec, n, f):
    k = state(spec, n, f)
    if k == 1:
        return im
    base = Image.new('RGB', im.size, ImageColor.getrgb(spec['color']))
    if k == 0:
        return base
    if spec['tipo'] == 'fundido':
        return Image.blend(base, im, k)
    # Reveal from left to right; exit covers right to left. Feather in output pixels.
    w, h = im.size
    feather = max(1, round(w*.055))
    boundary = -feather + k*(w+2*feather)
    alpha = np.clip((boundary - np.arange(w))/feather, 0, 1)
    mask = Image.fromarray(np.tile(np.round(alpha*255).astype(np.uint8), (h, 1)))
    return Image.composite(im, base, mask)
