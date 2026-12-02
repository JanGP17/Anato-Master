#!/usr/bin/env python3
"""Explicit visual preset expansion; never infer anatomy, timing or client approval."""
import argparse
import copy
import json
import re
from pathlib import Path

VERSION = '1'
ROLES = ('texto', 'contorno', 'acento', 'foco', 'sombra')

# Values beginning with @ refer only to a declared palette role, never a file.
CATALOG = {
    'conector_fino': ('conector', dict(grosor=5, curva_px=28, motor_trazo='svg', halo_px=5,
                                      color='@texto', color_contorno='@contorno', color_halo='@acento')),
    'conector_protagonista': ('conector', dict(grosor=8, curva_px=42, motor_trazo='svg', halo_px=9,
                                             color='@texto', color_contorno='@contorno', color_halo='@acento')),
    'rotulo_narrado': ('texto', dict(tamano=54, contorno=3, color='@acento', color_contorno='@contorno')),
    'rotulo_secundario': ('texto', dict(tamano=40, contorno=2, color='@texto', color_contorno='@contorno')),
    'titulo': ('texto', dict(tamano=76, contorno=3, color='@texto', color_contorno='@contorno')),
    'foco_suave': ('foco', dict(color='@foco35', borde='@foco', blur=8)),
    'profundidad': ('imagen', dict(sombra=dict(dx=12, dy=16, blur=14, opacidad=.55, color='@sombra'))),
    'lupa_clara': ('lupa', dict(color='@texto', sombra=dict(dx=8,dy=12,blur=12,opacidad=.4,color='@sombra'))),
    'flujo_ilustrativo': ('flujo', dict(color='@acento', radio=7)),
}


def palette(data):
    if not isinstance(data,dict) or set(data)!=set(ROLES):
        raise ValueError('paleta requiere exactamente: '+', '.join(ROLES))
    if any(not isinstance(v,str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',v) for v in data.values()):
        raise ValueError('cada color requiere #RRGGBB')
    return {k:v.upper() for k,v in data.items()}


def resolve(value, colors):
    if isinstance(value,dict):
        return {k:resolve(v,colors) for k,v in value.items()}
    if isinstance(value,str) and value.startswith('@'):
        if value=='@foco35': return colors['foco']+'35'
        return colors[value[1:]]
    return value


def expand(layout, colors):
    """Pure, non-destructive materialization; explicit fields win over defaults."""
    colors=palette(colors)
    if not isinstance(layout,dict) or not isinstance(layout.get('capas'),list) or not layout['capas']:
        raise ValueError('composicion requiere capas')
    if layout.get('plan_origen') is not None:
        raise ValueError('no aplicar presets a salida de planificador')
    result=copy.deepcopy(layout); applied=[]
    for layer in result['capas']:
        if not isinstance(layer,dict): raise ValueError('capa invalida')
        if 'preset' not in layer: continue
        name=layer.pop('preset')
        if not isinstance(name,str) or name not in CATALOG:
            raise ValueError(f'preset desconocido: {name}')
        kind, defaults=CATALOG[name]
        if layer.get('tipo')!=kind: raise ValueError(f'{name}: tipo de capa incompatible')
        if name=='flujo_ilustrativo' and any(k not in layer for k in ('puntos','sentido','velocidad_px_s')):
            raise ValueError('flujo requiere ruta, sentido y velocidad editoriales explicitos')
        if layer.get('palabras_animadas') is not None:
            if kind!='texto' or not isinstance(layer['palabras_animadas'],dict):
                raise ValueError('palabras_animadas incompatible')
            spec=layer['palabras_animadas']
            if 'frames' not in spec or 'entrada_frames' not in spec:
                raise ValueError('no inferir marcas ni duracion de palabras')
            spec.setdefault('color_activo',colors['acento'])
            defaults={**defaults,'color':'@texto'}
        for k,v in resolve(defaults,colors).items():
            layer.setdefault(k,v)
        applied.append({'id':layer.get('id'),'preset':name})
    return result,applied


def materialize(root, draft, palette_file, dest):
    """Write only a new manual layout; validate via the real Studio before writing."""
    import anato as a
    import studio
    root=Path(root).resolve(); a.guard_open(root)
    if any((root/p).exists() for p in ('qa.json','output/candidato.mp4')):
        raise ValueError('candidato/QA existente: crear revision separada')
    src=a.path(root,draft); colors=a.path(root,palette_file)
    target=(root/dest).resolve(); originals=(root/'originales').resolve()
    if not target.is_relative_to(root) or not target.is_relative_to(originals) or target.is_relative_to(originals/'planificados') or target.suffix!='.json' or target.exists():
        raise ValueError('destino debe ser JSON manual nuevo dentro de originales')
    if src.is_relative_to(originals/'planificados'):
        raise ValueError('borrador planificado no permitido')
    obj=a.load(src)
    if not isinstance(obj,dict): raise ValueError('borrador debe ser objeto JSON')
    n=obj.get('duracion_frames')
    if type(n) is not int or n<=0: raise ValueError('borrador requiere duracion_frames positiva')
    result, applied=expand(obj,a.load(colors)); result.pop('duracion_frames')
    if not applied: raise ValueError('no hay presets para materializar')
    errors,warnings=studio.inspect_layout(result,n)
    if errors: raise ValueError('\n'.join(errors))
    # Exclusive creation prevents replacing any existing composition.
    with target.open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
    return {'archivo':str(target.relative_to(root)),'version_catalogo':VERSION,'aplicados':applied,
            'advertencias':warnings,'estado':'REVISAR_ANTES_DE_VINCULAR'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('list'); q=sub.add_parser('materialize'); q.add_argument('proyecto',type=Path)
    q.add_argument('--borrador',required=True); q.add_argument('--paleta',required=True); q.add_argument('--salida',required=True)
    args=p.parse_args(argv)
    try:
        if args.cmd=='list': print(json.dumps({'version':VERSION,'presets':{k:{'tipo':v[0],'valores':v[1]} for k,v in CATALOG.items()}},ensure_ascii=False,indent=2)); return 0
        print(json.dumps(materialize(args.proyecto,args.borrador,args.paleta,args.salida),ensure_ascii=False,indent=2)); return 0
    except (ValueError,KeyError,TypeError,OSError) as e:
        print('BLOQUEADO:',e); return 2

if __name__=='__main__': raise SystemExit(main())
