#!/usr/bin/env python3
"""Planificación geométrica determinista; no identifica anatomía."""
import argparse, copy, itertools, json, math, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import anato as a
import studio as s

VERSION = '0.4.0'


def active(x, y, n):
    i, j, _ = s.interval(x, n)
    k, l, _ = s.interval(y, n)
    return max(i, k) < min(j, l)


def edges(r, pad=0):
    x, y, w, h = r
    x -= pad; y -= pad; w += 2*pad; h += 2*pad
    p = [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
    return list(zip(p,p[1:]+p[:1]))


def inside(p, r, pad=0):
    x,y,w,h = r
    return x-pad <= p[0] <= x+w+pad and y-pad <= p[1] <= y+h+pad


def hit(p,q,r,pad=0):
    return inside(p,r,pad) or inside(q,r,pad) or any(s.seg_cross(p,q,u,v) for u,v in edges(r,pad))


def overlap(r,t,pad=0):
    x,y,w,h=r; X,Y,V,Z=t
    return x-pad<X+V and X-pad<x+w and y-pad<Y+Z and Y-pad<y+h


def segments(p): return list(zip(p,p[1:]))


def route(start,end,boxes,lines,canvas=(a.W,a.H)):
    W,H=canvas
    # Search finite orthogonal rails; prefer short, few-bend routes.
    xs={start[0],end[0],(start[0]+end[0])//2,32,W-33}
    ys={start[1],end[1],(start[1]+end[1])//2,32,H-33}
    for x,y,w,h in boxes:
        xs.update((max(0,x-16),min(W-1,x+w+16)))
        ys.update((max(0,y-16),min(H-1,y+h+16)))
    candidates=[[start,end]]
    candidates += [[start,(x,start[1]),(x,end[1]),end] for x in sorted(xs)]
    candidates += [[start,(start[0],y),(end[0],y),end] for y in sorted(ys)]
    for x,y in itertools.product(sorted(xs),sorted(ys)):
        candidates.extend(([start,(x,start[1]),(x,y),(end[0],y),end], [start,(start[0],y),(x,y),(x,end[1]),end]))
    valid=[]
    for p in candidates:
        p=[v for i,v in enumerate(p) if i==0 or v!=p[i-1]]
        if len(p)<2 or len(set(p))!=len(p): continue
        ss=segments(p)
        if any(s.seg_cross(x,y,u,v) for i,(x,y) in enumerate(ss) for u,v in ss[i+2:]): continue
        if any(hit(x,y,r,8) for x,y in ss for r in boxes): continue
        if any(s.seg_cross(x,y,u,v) for x,y in ss for line in lines for u,v in segments(line)): continue
        valid.append((sum(math.dist(x,y) for x,y in ss)+45*(len(p)-2),p))
    return min(valid)[1] if valid else None


def anchor(root,layer,p):
    # Match Studio's contain and center exactly. Never infer an anatomical point.
    with Image.open(a.path(root,layer['archivo'])) as src:
        im=src.convert('RGBA')
    X,Y,V,Z=layer.get('crop',[0,0,im.width,im.height]) if layer['tipo']=='lupa' else (0,0,im.width,im.height)
    if len(p)!=2 or any(type(t)!=int for t in p) or not (0<=X<=p[0]<X+V<=im.width and 0<=Y<=p[1]<Y+Z<=im.height): raise ValueError('ancla fuera del recurso/crop')
    if im.getpixel(tuple(p))[3]<128: raise ValueError('ancla sobre transparencia')
    x,y,w,h=layer['rect']; view=ImageOps.contain(im.crop((X,Y,X+V,Y+Z)),(w,h))
    u=x+(w-view.width)//2+int((p[0]-X+.5)*view.width/V)
    v=y+(h-view.height)//2+int((p[1]-Y+.5)*view.height/Z)
    if layer['tipo']=='lupa' and ((u-x-w/2)/max(1,w/2-4))**2+((v-y-h/2)/max(1,h/2-4))**2>1: raise ValueError('ancla fuera de lupa visible')
    return (u,v)


def luminance(c):
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',c): raise ValueError('color debe ser #RRGGBB')
    rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
    return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),rgb))


def contrast(c,d):
    l,h=sorted((luminance(c),luminance(d))); return (h+.05)/(l+.05)


def size_text(root,t,width=440):
    preferred=56 if t.get('jerarquia','narrado')=='narrado' else 42
    minimum=44 if preferred==56 else 34
    d=ImageDraw.Draw(Image.new('L',(1,1)))
    for z in range(preferred,minimum-1,-2):
        f=ImageFont.truetype(str(a.path(root,t['fuente'])),z)
        words=t['texto'].split(); rows=[]; line=''
        for word in words:
            trial=(line+' '+word).strip()
            if d.textlength(trial,font=f)>width-30 and line: rows.append(line); line=word
            else: line=trial
        if line: rows.append(line)
        text='\n'.join(rows); b=d.multiline_textbbox((0,0),text,font=f,stroke_width=3,spacing=8)
        w,h=b[2]-b[0]+30,b[3]-b[1]+20
        if w<=width and h<=160: return text,z,max(180,w),max(65,h)
    raise ValueError('rótulo largo: dividir información, no reducir legibilidad')


def plan(root,spec,n):
    fps=a.project_fps(a.load(root/'proyecto.json')) if (root/'proyecto.json').exists() else a.FPS
    canvas=a.root_canvas(root); W,H=canvas
    layers=copy.deepcopy(spec['capas']); labels=copy.deepcopy(spec.get('rotulos',[])); findings=[]
    if not layers: raise ValueError('faltan capas anatómicas')
    auto=[l for l in layers if l.pop('auto_rect',False)]
    if auto:
        if len(auto)>2 or any(l['tipo'] not in ('imagen','lupa') or l.get('persistente') for l in auto): raise ValueError('auto_rect admite 1 o 2 imágenes/lupas')
        # Reserve two lateral columns for callouts; keep the anatomical region central.
        positions=[[510,145,900,790]] if len(auto)==1 else [[520,155,430,770],[970,155,430,770]]
        if canvas!=(a.W,a.H):
            if H>=W:
                # Portrait: upper/lower label bands, generous central anatomy.
                positions=[[round(.16*W),round(.23*H),round(.68*W),round(.52*H)]] if len(auto)==1 else [[round(.16*W),round(.20*H),round(.68*W),round(.29*H)],[round(.16*W),round(.51*H),round(.68*W),round(.29*H)]]
            else:
                positions=[[round(.27*W),round(.14*H),round(.46*W),round(.73*H)]] if len(auto)==1 else [[round(.27*W),round(.14*H),round(.22*W),round(.73*H)],[round(.51*W),round(.14*H),round(.22*W),round(.73*H)]]
        for l,r in zip(auto,positions): l['rect']=r
        for l in auto:
            if any(o is not l and 'rect' in o and o['tipo'] in ('imagen','lupa','texto','tarjeta') and active(o,l,n) and overlap(o['rect'],l['rect'],8) for o in layers):
                raise ValueError('auto_rect invade otra capa fija: '+l['id'])
    for l in layers:
        if l['tipo'] in ('imagen','lupa') and not l.get('persistente',False) and 'entrada_frames' not in l:
            i,j,_=s.interval(l,n); l.setdefault('entrada','scale' if 'origen' in l else ('slide' if l.get('intencion')=='comparar' else 'fade')); l['entrada_frames']=min(a.frames_at(fps,12),j-i)
        if l.get('persistente') and l['tipo'] in ('imagen','lupa') and 'entrada_frames' not in l: l.update(entrada='none',entrada_frames=0)
    errs,warnings=s.inspect_layout({'capas':layers},n,canvas)
    if errs: raise ValueError('; '.join(errs))
    findings.extend(warnings)
    ids={l['id']:l for l in layers}
    labels.sort(key=lambda t:(t.get('jerarquia','narrado')!='narrado',t.get('inicio',0),t['id']))
    for t in labels:
        i=t['id']; target=ids.get(t['objetivo']); rid=i+'__trazo'
        if t.get('jerarquia','narrado') not in ('narrado','complementario'): raise ValueError('jerarquía inválida: '+i)
        if not target or target['tipo'] not in ('imagen','lupa') or i in ids or rid in ids: raise ValueError('objetivo o id de rótulo inválido: '+i)
        if not a.nonempty(t.get('evidencia_ancla')): raise ValueError('falta evidencia de ancla: '+i)
        a.path(root,t['evidencia_ancla'])
        end=anchor(root,target,t['ancla_px']); start,stop,_=s.interval(t,n); ti,tj,td=s.interval(target,n)
        if start<ti+td or stop>tj: raise ValueError('rótulo fuera de visibilidad estable del objetivo: '+i)
        txt,z,w,h=size_text(root,t)
        color=t.get('color','#FFFFFF'); outline=max(('#101318','#FFFFFF'),key=lambda c:contrast(color,c))
        if contrast(color,outline)<4.5: raise ValueError('contraste insuficiente: '+i)
        l=dict(id=i,tipo='texto',texto=txt,fuente=t['fuente'],tamano=z,color=color,color_contorno=outline,contorno=3,inicio=start,fin=stop,entrada='fade',entrada_frames=min(a.frames_at(fps,8),stop-start))
        obstacles=[o['rect'] for o in layers if 'rect' in o and o['tipo'] in ('imagen','lupa','texto','tarjeta') and active(o,l,n)]
        others=[o['rect'] for o in layers if 'rect' in o and o['tipo'] in ('imagen','lupa','texto','tarjeta') and o is not target and active(o,l,n)]
        lines=[o['puntos'] for o in layers if o['tipo']=='conector' and active(o,l,n)]
        candidates=[]
        if canvas==(a.W,a.H):
            xs=(64,480-w,1440,1856-w); ys=range(110,961-h,46)
        else:
            margin=round(.06*W)
            xs=range(margin,W-margin-w+1,max(30,round(.045*W)))
            ys=range(round(.10*H),round(.86*H)-h+1,max(30,round(.035*H)))
        for x in xs:
            for y in ys:
                r=[x,y,w,h]
                if any(overlap(r,b,14) for b in obstacles): continue
                if any(hit(p,q,r,8) for line in lines for p,q in segments(line)): continue
                candidates.append((math.dist((x+w/2,y+h/2),end),r))
        placed=False
        for _,r in sorted(candidates):
            x,y,w,h=r; ports=[((x+w+10,y+h//2),(x+w,y+h//2)),((x-10,y+h//2),(x,y+h//2)),((x+w//2,y-10),(x+w//2,y)),((x+w//2,y+h+10),(x+w//2,y+h))]
            for port,edge in sorted(ports,key=lambda p:math.dist(p[0],end)):
                if not (0<=port[0]<W and 0<=port[1]<H): continue
                p=route(port,end,others+[r],lines,canvas)
                if p is None or any(hit(edge,port,b,8) for b in others) or any(s.seg_cross(edge,port,u,v) for line in lines for u,v in segments(line)): continue
                l['rect']=r
                c=dict(id=rid,tipo='conector',puntos=[list(v) for v in reversed([edge]+p)],ancla_extremo='inicio',marcador='punto',grosor=6,color=color,color_contorno=outline,inicio=start,fin=stop,entrada_frames=min(a.frames_at(fps,12),stop-start))
                if s.inspect_layout({'capas':layers+[c,l]},n,canvas)[0]: continue
                layers.extend([c,l]); ids.update({i:l,rid:c}); placed=True; break
            if placed: break
        if not placed: raise ValueError('sin espacio/ruta segura para '+i+'; dividir escena o ajustar capas fijas')
    errs,w=s.inspect_layout({'capas':layers},n,canvas)
    if errs: raise ValueError('; '.join(errs))
    findings.extend(w)
    times=sorted({s.interval(l,n)[0] for l in layers}|{0})
    for f in times:
        boxes=[l['rect'] for l in layers if l['tipo'] in ('texto','tarjeta') and s.interval(l,n)[0]<=f<s.interval(l,n)[1]]
        if len(boxes)>6 or sum(r[2]*r[3] for r in boxes)>W*H*.24: raise ValueError(f'frame {f}: límite preventivo de saturación; dividir escena')
    return {'capas':layers},sorted(set(findings))


def run_plan(root,apply=False):
    scenes=a.load(root/'escenas.json'); byid={x['id']:x for x in scenes}; specs=a.load(root/'planes.json'); report=[]; outputs=[]; seen=set()
    for spec in specs:
        i=spec['escena']
        if i in seen or not re.fullmatch(r'[A-Za-z0-9_-]+',i): raise ValueError('id de plan repetido o inválido')
        seen.add(i); scene=byid[i]; rel='originales/planificados/'+i+'.json'
        try:
            if apply and scene.get('composicion') not in (None,'',rel): raise ValueError('composición manual existente; no sobrescribir')
            layout,w=plan(root,spec,scene['fin']-scene['inicio']); layout['plan_origen']={'hash':a.digest(spec),'fps':a.project_fps(a.load(root/'proyecto.json')) if (root/'proyecto.json').exists() else a.FPS,'canvas':list(a.root_canvas(root)),'motor':a.sha(Path(__file__)),'fuentes':{p:a.sha(a.path(root,p)) for p in sorted({t['evidencia_ancla'] for t in spec.get('rotulos',[])} | {l[k] for l in layout['capas'] for k in ('archivo','fuente','evidencia_didactica') if k in l})}}; outputs.append((scene,rel,layout)); report.append({'escena':i,'estado':'PROPUESTA','advertencias':w})
        except (ValueError,KeyError,TypeError,OSError) as e: report.append({'escena':i,'estado':'BLOQUEADO','motivo':str(e)})
    if not specs: raise ValueError('planes vacíos')
    a.dump(root/'output/planificacion.json',report)
    if any(x['estado']=='BLOQUEADO' for x in report): return 2
    for scene,rel,layout in outputs:
        if apply:
            a.dump(root/rel,layout); scene['composicion']=rel
        else: a.dump(root/'output/planes'/Path(rel).name,layout)
    if apply: a.dump(root/'escenas.json',scenes)
    return 0


def verify(root,scene,layout):
    if not scene['composicion'].startswith('originales/planificados/'): return
    plans=[x for x in a.load(root/'planes.json') if x['escena']==scene['id']]
    origin=layout.get('plan_origen',{})
    if len(plans)!=1 or origin.get('hash')!=a.digest(plans[0]) or origin.get('fps',a.FPS)!=(a.project_fps(a.load(root/'proyecto.json')) if (root/'proyecto.json').exists() else a.FPS) or tuple(origin.get('canvas',(a.W,a.H)))!=a.root_canvas(root) or origin.get('motor')!=a.sha(Path(__file__)) or any(a.sha(a.path(root,p))!=h for p,h in origin.get('fuentes',{}).items()):
        raise ValueError('plan obsoleto: ejecutar planner.py --apply')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('proyecto',type=Path); p.add_argument('--apply',action='store_true'); z=p.parse_args()
    try:
        a.guard_open(z.proyecto.resolve())
        return run_plan(z.proyecto.resolve(),z.apply)
    except (ValueError,KeyError,TypeError,OSError) as e: print('BLOQUEADO:',e,file=sys.stderr); return 2


if __name__=='__main__': sys.exit(main())
