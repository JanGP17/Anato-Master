#!/usr/bin/env python3
"""Evidencias de máscara y diario de correcciones. Nunca aprueba anatomía."""
import argparse, json, re, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import anato as a


def metrics(alpha):
    b=(alpha>=128).astype(np.uint8)
    count,_,stats,_=cv2.connectedComponentsWithStats(b,connectivity=8)
    sizes=stats[1:,4]; largest=int(sizes.max()) if len(sizes) else 0
    edge=cv2.morphologyEx(b,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
    semi=(alpha>0)&(alpha<255)
    union=np.zeros_like(b,dtype=bool); result={}
    for k in (3,5,9):
        kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
        close=cv2.morphologyEx(b,cv2.MORPH_CLOSE,kernel)
        op=cv2.morphologyEx(b,cv2.MORPH_OPEN,kernel)
        holes=close>b; spikes=op<b; union|=holes|spikes
        result[str(k)]={'entrantes_candidatos':int(holes.sum()),'salientes_candidatos':int(spikes.sum())}
    return {'escalas_px':result,'componentes':count-1,'islas_pequenas':int(np.sum(sizes<max(10,largest*.001))) if len(sizes) else 0,'pixeles_borde':int(edge.sum()),'fraccion_borde_semialpha':float((edge&semi).sum()/max(1,edge.sum())),'alfa_vacio':not bool(b.any()),'alfa_opaco':bool(b.all())},union


def masks(root):
    out=root/'evidencias/mascaras_avanzadas'; out.mkdir(parents=True,exist_ok=True); rows=[]
    for i,r in enumerate(a.load(root/'recursos.json')):
        p=a.path(root,r.get('mascara') or r['archivo'])
        if p.suffix.lower() not in ('.png','.webp'): continue
        with Image.open(p) as im:
            has_alpha='A' in im.getbands() or 'transparency' in im.info
            if not has_alpha and not r.get('mascara'): continue
            rgba=im.convert('RGBA'); alpha=np.asarray(rgba.getchannel('A') if has_alpha else im.convert('L'))
        m,candidates=metrics(alpha)
        # The mask itself is never changed. Mark candidate locations on a copy.
        overlay=np.zeros((*alpha.shape,4),np.uint8); overlay[candidates]=[255,75,60,235]
        rgba.putalpha(Image.fromarray(alpha)); rgba.alpha_composite(Image.fromarray(overlay)); rgba.thumbnail((900,760))
        sheet=Image.new('RGB',(2*rgba.width,rgba.height),'#FFFFFF')
        for j,bg in enumerate(('#F7F8FC','#20242B')):
            tile=Image.new('RGBA',rgba.size,bg); tile.alpha_composite(rgba); sheet.paste(tile.convert('RGB'),(j*rgba.width,0))
        dest=out/f'{i:03d}.png'; sheet.save(dest)
        rows.append({'recurso':r['id'],'fuente_sha256':a.sha(p),'estado':'REVISAR','indicadores':m,'muestra':str(dest.relative_to(root))})
    a.dump(out/'informe.json',{'nota':'Heurísticas en píxeles del original. No prueban baches, dientes, halos cromáticos ni precisión anatómica; inspeccionar a escala de salida. No modifican máscaras.','recursos':rows}); return 0


def record(root,rel):
    item=a.load(a.path(root,rel)); required=('id','fecha','defecto','causa','correccion','regla_propuesta','alcance','estado')
    if any(not a.nonempty(item.get(k)) for k in required): raise ValueError('corrección incompleta')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',item['id']) or item['alcance'] not in ('escena','cliente','transversal') or item['estado'] not in ('OBSERVADA','APROBADA_USUARIO'): raise ValueError('id/alcance/estado inválido')
    evidence=item.get('evidencias',[])
    if not isinstance(evidence,list) or not evidence: raise ValueError('sin evidencias')
    if item['estado']=='APROBADA_USUARIO': evidence=evidence+[item['aprobacion']]
    refs={x:a.sha(a.path(root,x)) for x in evidence}
    data={'id':item['id'],'fecha':item['fecha'],'defecto':item['defecto'],'causa':item['causa'],'correccion':item['correccion'],'regla_propuesta':item['regla_propuesta'],'alcance':item['alcance'],'estado':item['estado'],'evidencias_sha256':refs,'promocion':'PENDIENTE_REVISION_Y_REGRESION'}
    dest=root/'aprendizajes.json'; rows=a.load(dest) if dest.exists() else []
    old=next((x for x in rows if x['id']==data['id']),None)
    if old:
        if old!=data: raise ValueError('ID ya registrado; utilizar nuevo ID para revisión')
        return 0
    a.dump(dest,rows+[data]); return 0


def main():
    p=argparse.ArgumentParser(description=__doc__); sp=p.add_subparsers(dest='cmd',required=True)
    q=sp.add_parser('masks'); q.add_argument('proyecto',type=Path)
    q=sp.add_parser('record'); q.add_argument('proyecto',type=Path); q.add_argument('--ficha',required=True)
    z=p.parse_args()
    try:
        a.guard_open(z.proyecto.resolve())
        return masks(z.proyecto.resolve()) if z.cmd=='masks' else record(z.proyecto.resolve(),z.ficha)
    except (ValueError,KeyError,TypeError,OSError) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
