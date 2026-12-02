"""Persistent, fixed-position word animation driven by declared frame marks."""
import re
from PIL import Image, ImageDraw


def validate(layer, s, e):
    spec = layer.get('palabras_animadas')
    if spec is None:
        return
    if layer['tipo'] != 'texto' or not isinstance(spec, dict) or set(spec) != {'frames','entrada_frames','color_activo'}:
        raise ValueError('palabras_animadas requiere texto, frames, entrada_frames y color_activo')
    text = layer.get('texto','')
    if not isinstance(text,str) or not text or text != ' '.join(text.split()) or '\n' in text or len(text.split()) > 24:
        raise ValueError('palabras_animadas requiere una linea de hasta 24 palabras, espacios simples')
    frames, d = spec['frames'], spec['entrada_frames']
    if not isinstance(frames,list) or len(frames)!=len(text.split()) or any(type(f) is not int or not s<=f<e for f in frames) or frames!=sorted(frames) or frames[0]!=s:
        raise ValueError('frames de palabras invalidos, primero debe coincidir con inicio de capa')
    if type(d) is not int or not 1<=d<=24 or frames[-1]+d>e:
        raise ValueError('entrada de palabra excede intervalo de capa')
    if not isinstance(spec['color_activo'],str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',spec['color_activo']):
        raise ValueError('color_activo requiere #RRGGBB')
    if layer.get('entrada','fade') not in ('fade','none'):
        raise ValueError('palabras_animadas no admite movimiento de entrada del rotulo')


def state(spec,f):
    d=spec['entrada_frames']
    return tuple(max(0,min(d,f-start+1)) for start in spec['frames'])


def prepare(layer, font):
    w,h=layer['rect'][2:]; words=layer['texto'].split(); stroke=layer.get('contorno',2)
    spec=layer['palabras_animadas']; color=layer.get('color','#FFFFFF'); outline=layer.get('color_contorno','#20242B')
    positions=[]; prefix=''
    for word in words:
        x=round(font.getlength(prefix)); box=font.getbbox(word,stroke_width=stroke,anchor='ls')
        positions.append((word,x,box)); prefix+=word+' '
    left=min(x+b[0] for _,x,b in positions); right=max(x+b[2] for _,x,b in positions)
    top=min(b[1] for _,x,b in positions); bottom=max(b[3] for _,x,b in positions)
    if right-left>w-24 or bottom-top>h-12:
        raise ValueError(f"{layer['id']}: texto animado no cabe")
    offset_x=(w-right+left)//2-left; offset_y=(h-bottom+top)//2-top
    items=[]
    for word,x,b in positions:
        tiles=[]
        for fill in (color,spec['color_activo']):
            im=Image.new('RGBA',(b[2]-b[0]+2,b[3]-b[1]+2))
            ImageDraw.Draw(im).text((1-b[0],1-b[1]),word,font=font,anchor='ls',fill=fill,stroke_width=stroke,stroke_fill=outline)
            tiles.append(im)
        items.append((tiles,offset_x+x+b[0]-1,offset_y+b[1]-1))
    return (w,h),items


def render(prepared,spec,f):
    size,items=prepared; op=state(spec,f); d=spec['entrada_frames']; out=Image.new('RGBA',size)
    active=max((i for i,k in enumerate(op) if k),default=-1)
    for i,((base,accent),x,y) in enumerate(items):
        k=op[i]
        if not k: continue
        tile=accent if i==active else base
        if k<d:
            t=k/d; a=t*t*(3-2*t); tile=tile.copy(); tile.putalpha(tile.getchannel('A').point(lambda v:round(v*a)))
        out.alpha_composite(tile,(x,y))
    return out


def external_frames(marks,tokens,scene,first,stop,fps):
    """Match a chosen occurrence exactly; never infer missing word marks."""
    matches=[]; seq=[m[0] for m in marks]
    import math
    for i in range(len(seq)-len(tokens)+1):
        if seq[i:i+len(tokens)] != tokens: continue
        group=marks[i:i+len(tokens)]
        frames=[round(m[1]*fps) for m in group]
        if frames[0]==first and math.ceil(group[-1][2]*fps-1e-9)==stop and all(scene['inicio']<=f<scene['fin'] for f in frames):
            matches.append([f-scene['inicio'] for f in frames])
    if len(matches)!=1:
        raise ValueError('marcas de palabra ambiguas o incompletas')
    return matches[0]
