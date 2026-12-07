#!/usr/bin/env python3
"""Motor de composición y controles asistidos. No determina exactitud anatómica."""
import os
import argparse, json, math, re, subprocess, sys, unicodedata, shutil, time
from pathlib import Path
import anato as a
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import numpy as np
import cv2

VERSION='0.9.9'
W,H,FPS=a.W,a.H,a.FPS

def rect(v,canvas=(W,H)):
    W,H=canvas
    if not isinstance(v,list) or len(v)!=4 or any(type(x)!=int for x in v): raise ValueError('rect requiere [x,y,w,h] enteros')
    x,y,w,h=v
    if min(x,y)<0 or min(w,h)<=0 or x+w>W or y+h>H: raise ValueError(f'rect fuera del lienzo: {v}')
    return tuple(v)

def point(v,canvas=(W,H)):
    W,H=canvas
    if not isinstance(v,list) or len(v)!=2 or any(type(x)!=int for x in v) or not (0<=v[0]<W and 0<=v[1]<H): raise ValueError(f'punto inválido: {v}')
    return tuple(v)

def interval(l,n):
    s,e,d=l.get('inicio',0),l.get('fin',n),l.get('entrada_frames',0)
    if any(type(x)!=int for x in (s,e,d)) or not 0<=s<e<=n or not 0<=d<=e-s: raise ValueError('intervalo de capa inválido')
    if l.get('entrada','fade') not in ('fade','scale','slide','none'): raise ValueError('entrada desconocida')
    out=l.get('salida_frames',0)
    if type(out) is not int or not 0<=out<=e-s-d or (out and l.get('tipo') not in ('conector','foco') and not (l.get('tipo')=='imagen' and l.get('rol')=='apoyo_didactico')): raise ValueError('salida gradual inválida; disponible para conectores y focos transitorios')
    return s,e,d

def seg_cross(a,b,c,d):
    # Incluye intersecciones colineales, salvo extremos compartidos autorizados explícitamente fuera de esta función.
    def o(p,q,r): return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    def on(p,q,r): return min(p[0],r[0])<=q[0]<=max(p[0],r[0]) and min(p[1],r[1])<=q[1]<=max(p[1],r[1])
    x,y,z,t=o(a,b,c),o(a,b,d),o(c,d,a),o(c,d,b)
    return (x*y<0 and z*t<0) or (x==0 and on(a,c,b)) or (y==0 and on(a,d,b)) or (z==0 and on(c,a,d)) or (t==0 and on(c,b,d))

def inspect_layout(layout,n,canvas=(W,H)):
    if not isinstance(layout.get('capas'),list) or not layout['capas']: raise ValueError('capas vacías')
    ids=set(); connectors=[]; boxes=[]; findings=[]
    for l in layout['capas']:
        i=l.get('id'); t=l.get('tipo'); s,e,d=interval(l,n)
        if not a.nonempty(i) or i in ids: raise ValueError('id capa duplicado/vacío')
        ids.add(i)
        if t in ('imagen','texto','tarjeta','lupa','foco'): r=rect(l['rect'],canvas)
        if t in ('imagen','lupa') and not a.nonempty(l.get('archivo')): raise ValueError('imagen sin archivo')
        if 'vector_animado' in l:
            import vector_motion as vm
            if t!='imagen' or l.get('rol')=='ambiental' or any(k in l for k in ('movimiento','articulacion','deformacion')) or l.get('entrada','fade') not in ('fade','none'): raise ValueError('vector animado requiere imagen de contenido y fade/none, sin otra transformación local')
            vm.validate(l['vector_animado'],r[2:4],e-s)
        if 'deformacion' in l:
            import didactic_deform as df
            if t!='imagen' or l.get('rol')!='apoyo_didactico' or 'movimiento' in l or 'articulacion' in l or l.get('entrada','fade') not in ('fade','none'): raise ValueError('deformación solo en imagen secundaria sin movimiento rígido')
            df.validate(l['deformacion'],r[2:4],e-s)
        if 'estado_opacidad' in l:
            import didactic_effects as de
            if t not in ('imagen','foco') or l.get('rol')!='apoyo_didactico': raise ValueError('estado solo en imagen/foco de apoyo')
            de.validate_visibility(l['estado_opacidad'],e-s)
        if 'movimiento' in l:
            import didactic_motion as dm
            if t!='imagen' or l.get('rol')!='apoyo_didactico' or l.get('entrada','fade') not in ('fade','none'): raise ValueError('movimiento solo en imagen de apoyo con entrada fade/none')
            dm.validate(l['movimiento'],r[2],r[3],e-s)
        if t=='lupa':
            crop=l.get('crop');
            if not isinstance(crop,list) or len(crop)!=4 or any(type(x)!=int for x in crop) or min(crop[:2])<0 or min(crop[2:])<=0: raise ValueError('crop inválido')
            # Contain preserves aspect ratio; a mismatch leaves empty bands inside the lens.
            fit=min(r[2]/crop[2],r[3]/crop[3]); coverage=min(crop[2]*fit/r[2],crop[3]*fit/r[3])
            if coverage<.9: findings.append(f'{i}: recorte ocupa solo {coverage:.0%} del eje menor de la lupa; revisar bandas vacías o ajustar crop sin deformar anatomía')
        if t in ('texto','tarjeta'):
            if not a.nonempty(l.get('texto')) or not a.nonempty(l.get('fuente')): raise ValueError('texto/fuente ausente')
            boxes.append((i,s,e,r))
            if l.get('tamano',52)<32: findings.append(f'{i}: texto pequeño, inspeccionar legibilidad')
        if l.get('entrada')=='scale':
            z=l.get('zoom_inicio',.35 if 'origen' in l else .82)
            if type(z) not in (int,float) or not .1<=z<=1: raise ValueError('zoom_inicio debe estar entre .1 y 1')
        if t=='conector':
            g=l.get('grosor',6)
            if type(g) is not int or not 1<=g<=32: raise ValueError('grosor de conector inválido')
            if l.get('ancla_extremo','fin') not in ('inicio','fin') or l.get('marcador','punto') not in ('punto','flecha','ninguno','pulso','flujo'): raise ValueError('estilo de conector inválido')
            if l.get('marcador')=='pulso' and (d<2 or l.get('rol')!='apoyo_didactico'): raise ValueError('pulso requiere entrada progresiva y rol de apoyo didáctico')
            if l.get('marcador')=='flujo':
                import didactic_effects as de
                if l.get('rol')!='apoyo_didactico' or not l.get('salida_frames'): raise ValueError('flujo requiere apoyo didáctico y salida gradual')
                de.validate_flow(l.get('flujo'),e-s,d,l['salida_frames'])
            pts=[point(x,canvas) for x in l['puntos']];
            if len(pts)<2 or any(x==y for x,y in zip(pts,pts[1:])): raise ValueError('conector degenerado')
            connectors.append((i,s,e,pts))
            if l.get('grosor',6)<3: findings.append(f'{i}: grosor bajo')
        if t not in ('imagen','texto','tarjeta','lupa','foco','conector'): raise ValueError(f'tipo desconocido {t}')
        if t in ('imagen','lupa') and not l.get('persistente',False) and (not d or l.get('entrada')=='none'): findings.append(f'{i}: entrada nueva sin animación')
    errors=[]
    import didactic_motion as dm
    dm.validate_chain(layout['capas'],n,interval)
    byid={l['id']:l for l in layout['capas']}
    supports=[l for l in layout['capas'] if l.get('rol')=='apoyo_didactico']
    for l in supports:
        i=l['id']; target=byid.get(l.get('objetivo_principal'))
        if not target or target is l or target['tipo'] not in ('imagen','lupa') or target.get('rol')=='apoyo_didactico':
            errors.append(f'{i}: apoyo sin recurso anatómico principal válido'); continue
        start,end,_=interval(l,n); ts,te,td=interval(target,n)
        if not ts+td<=start<end<=te: errors.append(f'{i}: apoyo fuera de intervalo estable del recurso principal')
        if not all(a.nonempty(l.get(k)) for k in ('motivo_didactico','evidencia_didactica','fragmento_narrado')):
            errors.append(f'{i}: falta propósito, fragmento o evidencia del apoyo')
        if l.get('marcador')=='pulso' and not l.get('salida_frames'):
            errors.append(f'{i}: pulso didáctico requiere salida gradual')
        if l['tipo'] in ('imagen','lupa','tarjeta'):
            x,y,w,h=rect(l['rect'],canvas); X,Y,V,Z=rect(target['rect'],canvas)
            if w*h>.30*math.prod(canvas): findings.append(f'{i}: apoyo ocupa más del 30% del lienzo; revisar protagonismo')
            if max(x,X)<min(x+w,X+V) and max(y,Y)<min(y+h,Y+Z):
                findings.append(f'{i}: apoyo solapa recurso principal; revisar oclusión real')
        findings.append(f'{i}: comprobar utilidad didáctica, exactitud y sincronía de apoyo')
    panels=[l for l in supports if l['tipo'] in ('imagen','lupa','tarjeta')]
    for j,l in enumerate(panels):
        x,y,_=interval(l,n)
        for other in panels[j+1:]:
            u,v,_=interval(other,n)
            if max(x,u)<min(y,v): findings.append(f"{l['id']} / {other['id']}: apoyos simultáneos; revisar carga visual")
    for j,(i,s,e,p) in enumerate(connectors):
        for k,u,v,q in connectors[j+1:]:
            if max(s,u)<min(e,v) and any(seg_cross(x,y,z,t) for x,y in zip(p,p[1:]) for z,t in zip(q,q[1:])): errors.append(f'cruce/contacto de conectores simultáneos: {i} / {k}')
        if any(seg_cross(x,y,z,t) for m,(x,y) in enumerate(zip(p,p[1:])) for j2,(z,t) in enumerate(zip(p,p[1:])) if j2>m+1): errors.append(f'autocruce: {i}')
    for j,(i,s,e,(x,y,w,h)) in enumerate(boxes):
        for k,u,v,(X,Y,V,Z) in boxes[j+1:]:
            if max(s,u)<min(e,v) and max(x,X)<min(x+w,X+V) and max(y,Y)<min(y+h,Y+Z): findings.append(f'solape de cajas de texto simultáneas: {i} / {k}')
    if any(l.get('rol')=='ambiental' for l in layout['capas']) and not layout.get('camara',{}).get('profundidad'): raise ValueError('plano ambiental requiere cámara con profundidad')
    if 'camara' in layout:
        import scene_camera as sc
        sc.validate(layout['camara'],layout['capas'],n,canvas,interval)
    import scene_reflow as sr
    findings.extend(sr.validate(layout,n,canvas,interval,seg_cross))
    return errors,findings

def layout_data(root,s):
    p=a.load(root/'proyecto.json'); rel=s['composicion']; l=a.load(a.path(root,rel)); n=s['fin']-s['inicio']; errors,warnings=inspect_layout(l,n,a.project_canvas(p))
    if s['composicion'].startswith('originales/planificados/'):
        from planner import verify
        verify(root,s,l)
    deps={rel,p['fondo']} | set(l.get('plan_origen',{}).get('fuentes',{})); byid={r['id']:r for r in a.load(root/'recursos.json')}
    for x in l['capas']:
        for k in ('archivo','fuente','evidencia_didactica'):
            if k in x: deps.add(x[k])
        if x['tipo'] in ('imagen','lupa'):
            rid=x.get('recurso'); r=byid.get(rid)
            if not r or rid not in s['recursos'] or r.get('archivo')!=x['archivo']: errors.append(f"{x['id']}: archivo no coincide con recurso inventariado de escena")
    for dep in deps: a.path(root,dep)
    if errors: raise ValueError('\n'.join(errors))
    key=a.digest({'version':VERSION,'fps':a.project_fps(p),'canvas':a.project_canvas(p),'engine':{name:a.sha(Path(__file__).with_name(name)) for name in ('studio.py','didactic_motion.py','didactic_effects.py','didactic_deform.py','scene_camera.py','scene_reflow.py','vector_motion.py')},'pillow':Image.__version__,'ffmpeg':a.run(['ffmpeg','-version']).decode().splitlines()[0],'scene':{k:v for k,v in s.items() if k!='dependencias'},'background_offset':s['inicio'],'files':{d:a.sha(a.path(root,d)) for d in sorted(deps)}})
    return p,l,n,deps,key,warnings

def verify_composed(root,s):
    _,_,_,deps,key,_=layout_data(root,s)
    if not deps.issubset(set(s.get('dependencias',[]))): raise ValueError(f"{s['id']}: faltan dependencias de composición")
    log=a.load(root/'output/composiciones.json').get(s['id'],{})
    if log.get('key')!=key or log.get('clip_sha256')!=a.sha(a.path(root,s['clip'])): raise ValueError(f"{s['id']}: composición obsoleta, ejecutar compose")

def alpha(im,k):
    if k>=.999: return im
    im=im.copy(); im.putalpha(im.getchannel('A').point(lambda x: round(x*k))); return im

def font(root,l): return ImageFont.truetype(str(a.path(root,l['fuente'])),l.get('tamano',52))

def prep(root,l):
    t=l['tipo']
    if t=='conector': return None
    x,y,w,h=rect(l['rect'],a.root_canvas(root))
    if t in ('imagen','lupa'):
        im=Image.open(a.path(root,l['archivo'])).convert('RGBA')
        if 'vector_animado' in l:
            import vector_motion as vm
            initial=vm.render(l['vector_animado'],(w,h),0)
            if im.size!=initial.size or im.tobytes()!=initial.tobytes(): raise ValueError(f"{l['id']}: vista inicial vectorial no coincide con recurso inventariado")
            return initial
        if t=='lupa':
            X,Y,V,Z=l['crop'];
            if X+V>im.width or Y+Z>im.height: raise ValueError('crop fuera de imagen')
            im=im.crop((X,Y,X+V,Y+Z))
        im=ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS)
        tile=Image.new('RGBA',(w,h)); tile.alpha_composite(im,((w-im.width)//2,(h-im.height)//2))
        if t=='lupa':
            mask=Image.new('L',(w*2,h*2)); ImageDraw.Draw(mask).ellipse((6,6,w*2-8,h*2-8),fill=255)
            mask=mask.resize((w,h),Image.Resampling.LANCZOS)
            tile.putalpha(Image.fromarray(np.minimum(np.array(tile.getchannel('A')),np.array(mask))))
            border=Image.new('RGBA',(w*2,h*2)); ImageDraw.Draw(border).ellipse((6,6,w*2-8,h*2-8),outline=l.get('color','#F5F8FF'),width=8)
            tile.alpha_composite(border.resize((w,h),Image.Resampling.LANCZOS))
        return tile
    im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    if t=='foco':
        # Soft elliptical emphasis; no opaque fill or compulsory decorative ring.
        from PIL import ImageColor
        color=ImageColor.getcolor(l.get('color','#007AFF35'),'RGBA')
        yy,xx=np.ogrid[-1:1:complex(0,h),-1:1:complex(0,w)]
        radius=np.sqrt(xx*xx+yy*yy)
        strength=np.clip((1-radius)/.55,0,1)
        strength=strength*strength*(3-2*strength)
        mask=Image.fromarray(np.rint(strength*min(color[3],96)).astype(np.uint8))
        im=Image.new('RGBA',(w,h),color[:3]+(0,)); im.putalpha(mask)
        if 'borde' in l and min(w,h)>26:
            ring=Image.new('RGBA',(w,h)); ImageDraw.Draw(ring).ellipse((12,12,w-13,h-13),outline=l['borde'],width=3)
            im.alpha_composite(ring.filter(ImageFilter.GaussianBlur(l.get('blur',3))))
        return im
    f=font(root,l); text=l['texto']; sw=l.get('contorno',2); b=d.multiline_textbbox((0,0),text,font=f,stroke_width=sw,spacing=8)
    if b[2]-b[0]>w-24 or b[3]-b[1]>h-12: raise ValueError(f"{l['id']}: texto no cabe")
    if t=='tarjeta': d.rounded_rectangle((3,3,w-4,h-4),radius=l.get('radio',24),fill=l.get('fondo','#FFFFFFE8'),outline=l.get('borde','#D8DFE8'),width=2)
    d.multiline_text(((w-(b[2]-b[0]))/2-b[0],(h-(b[3]-b[1]))/2-b[1]),text,font=f,fill=l.get('color','#FFFFFF'),stroke_width=sw,stroke_fill=l.get('color_contorno','#20242B'),align='center',spacing=8)
    return im

def ease(x): return x*x*(3-2*x)
def draw_connector(im,l,k,opacity=1):
    """Distance-based progressive tracing; antialias a bounded region at 3x."""
    pts=[tuple(p) for p in l['puntos']]
    lengths=[math.dist(x,y) for x,y in zip(pts,pts[1:])]
    if l.get('marcador')=='pulso':
        # Localized moving signal, with a short soft tail, not a persistent decorative line.
        total=sum(lengths); pos=total*max(0,min(1,k))
        def at(distance):
            remaining=max(0,min(total,distance))
            for (x,y),(u,v),le in zip(pts,pts[1:],lengths):
                if remaining<=le: return (x+(u-x)*remaining/le,y+(v-y)*remaining/le)
                remaining-=le
            return pts[-1]
        from PIL import ImageColor
        c=ImageColor.getcolor(l.get('color','#65E1F7'),'RGBA')
        g=l.get('grosor',6); tail=min(total*.16,12*g)
        points=[at(pos-tail*i/10) for i in range(10,-1,-1)]
        pad=4*g+5; x0=max(0,math.floor(min(x for x,y in points))-pad); y0=max(0,math.floor(min(y for x,y in points))-pad)
        x1=min(im.width,math.ceil(max(x for x,y in points))+pad+1); y1=min(im.height,math.ceil(max(y for x,y in points))+pad+1)
        if x1<=x0 or y1<=y0: return
        scale=3; tile=Image.new('RGBA',((x1-x0)*scale,(y1-y0)*scale)); draw=ImageDraw.Draw(tile)
        for i,(x,y) in enumerate(points):
            radius=max(1,round(g*scale*(.35+.45*i/10)))
            X,Y=round((x-x0)*scale),round((y-y0)*scale)
            draw.ellipse((X-radius,Y-radius,X+radius,Y+radius),fill=c[:3]+(round(c[3]*(.12+.65*i/10)),))
        X,Y=round((points[-1][0]-x0)*scale),round((points[-1][1]-y0)*scale)
        radius=round(g*scale*1.25)
        glow=Image.new('RGBA',tile.size); gd=ImageDraw.Draw(glow)
        gd.ellipse((X-radius,Y-radius,X+radius,Y+radius),fill=c[:3]+(min(120,c[3]),))
        glow=glow.filter(ImageFilter.GaussianBlur(max(1,g*scale*.45))); glow.alpha_composite(tile)
        gd=ImageDraw.Draw(glow); radius=max(1,round(g*scale*.55))
        gd.ellipse((X-radius,Y-radius,X+radius,Y+radius),fill=c)
        im.alpha_composite(alpha(glow.resize((x1-x0,y1-y0),Image.Resampling.LANCZOS),opacity),(x0,y0))
        return
    remaining=sum(lengths)*max(0,min(1,k)); pp=[pts[0]]
    for (x,y),(u,v),le in zip(pts,pts[1:],lengths):
        if remaining<=0 or le<=0: break
        f=min(1,remaining/le); pp.append((x+(u-x)*f,y+(v-y)*f)); remaining-=le
    if len(pp)<2: return
    g=l.get('grosor',6); c=l.get('color','#F7F8FC'); outline=l.get('color_contorno','#20242B')
    style=l.get('marcador','punto'); at=l.get('ancla_extremo','fin')
    pad=5*g+12; x0=max(0,math.floor(min(p[0] for p in pp))-pad); y0=max(0,math.floor(min(p[1] for p in pp))-pad)
    x1=min(im.width,math.ceil(max(p[0] for p in pp))+pad+1); y1=min(im.height,math.ceil(max(p[1] for p in pp))+pad+1)
    if x1<=x0 or y1<=y0: return
    S=3; tile=Image.new('RGBA',((x1-x0)*S,(y1-y0)*S)); d=ImageDraw.Draw(tile)
    path=[(round((x-x0)*S),round((y-y0)*S)) for x,y in pp]
    def dot(p,r,fill):
        x,y=p; d.ellipse((x-r,y-r,x+r,y+r),fill=fill)
    def stroke(width,color):
        w=width*S; d.line(path,fill=color,width=w,joint='curve')
        for p in path: dot(p,w//2,color)
    stroke(g+4,outline); stroke(g,c)
    if style=='punto':
        anchor=path[0] if at=='inicio' else path[-1]
        dot(anchor,(g+2)*S,outline); dot(anchor,g*S,c)
    elif style=='flecha':
        # Arrow head follows the authored trajectory, not an inferred anatomy route.
        x,y=path[-1]; u,v=path[-2]; dist=math.hypot(x-u,y-v)
        if dist>0:
            ux,uy=(x-u)/dist,(y-v)/dist; L=min(4*g*S,dist); B=min(1.7*g*S,L*.55)
            poly=[(x,y),(x-L*ux-B*uy,y-L*uy+B*ux),(x-L*ux+B*uy,y-L*uy-B*ux)]
            d.polygon(poly,fill=c,outline=outline,width=2*S)
    im.alpha_composite(alpha(tile.resize((x1-x0,y1-y0),Image.Resampling.LANCZOS),opacity),(x0,y0))

def frame(bg,layers,n,f,copy_background=True,camera=None,preserve_alpha=False):
    import scene_camera as sc
    if camera and "profundidad" in camera:
        # Keep all instructional layers in a single transparent plane; no detached labels.
        im=sc.render(bg,sc.plane_pose(camera,f,"fondo")).copy()
        for plane in ("ambiental","contenido"):
            subset=[(l,t) for l,t in layers if sc.layer_plane(l)==plane]
            if not subset: continue
            transparent=Image.new("RGBA",bg.size)
            flat=frame(transparent,subset,n,f,copy_background=False,preserve_alpha=True)
            im.alpha_composite(sc.render(flat,sc.plane_pose(camera,f,plane)))
        return im if preserve_alpha else im.convert("RGB")
    import scene_reflow as sr
    layers=[(sr.shifted(l,f),tile) for l,tile in layers]
    im=bg.copy() if copy_background else bg
    import didactic_motion as dm
    import didactic_effects as de
    transforms=dm.scene_matrices([l for l,_ in layers],n,f,interval) if any('movimiento' in l for l,_ in layers) else {}
    for l,tile in layers:
        s,e,d=interval(l,n)
        if not s<=f<e: continue
        k=ease(min(1,(f-s+1)/d)) if d else 1
        out=l.get('salida_frames',0); opacity=ease(min(1,(e-f-1)/out)) if out else 1
        if l['tipo']=='conector':
            if l.get('marcador')=='flujo': de.draw_flow(im,l,f-s,k*opacity)
            else: draw_connector(im,l,k,opacity)
            continue
        if 'estado_opacidad' in l: opacity*=de.visibility(l['estado_opacidad'],f-s)
        x,y,w,h=rect(l['rect'],im.size); mode=l.get('entrada','fade'); part=tile
        if 'vector_animado' in l:
            import vector_motion as vm
            part=vm.render(l['vector_animado'],(w,h),f-s)
        if 'movimiento' in l:
            part=dm.render_matrix(tile,transforms[l['id']])
        if 'deformacion' in l:
            import didactic_deform as df
            part=df.render(tile,l['deformacion'],f-s)
        if mode=='scale' and k<1:
            initial=l.get('zoom_inicio',.35 if 'origen' in l else .82); z=initial+(1-initial)*k; X,Y=l.get('origen',[x+w//2,y+h//2]); ww,hh=max(1,round(w*z)),max(1,round(h*z)); part=tile.resize((ww,hh),Image.Resampling.LANCZOS); x=round(X+(x+w/2-X)*k-ww/2); y=round(Y+(y+h/2-Y)*k-hh/2)
        elif mode=='slide': x+=round(l.get('dx',36)*(1-k)); y+=round(l.get('dy',0)*(1-k))
        part=alpha(part,(k if mode!='none' else 1)*opacity)
        im.alpha_composite(part,(x,y))
    import scene_camera as sc
    return sc.render(im if preserve_alpha else im.convert('RGB'),sc.pose(camera,f))

class FrameReuse:
    """One-frame cache; reuse only equal layer state and exact background bytes.

    Prepared layers and static background must remain immutable within a scene.
    Dynamic RGB is owned by the caller and converted only on cache miss.
    No changes to timeline, animation, encoder or visual quality.
    """
    def __init__(self,layers,n,background=None,canvas=(W,H),camera=None):
        self.canvas=canvas; self.camera=camera
        self.layers=layers; self.n=n; self.background=background
        self.intervals=[interval(l,n) for l,_ in layers]
        self.previous_key=None; self.previous_raw=None; self.previous_rgb=None
        self.calculated=0; self.reused=0
        if background is not None and (background.mode!='RGBA' or background.size!=self.canvas):
            raise ValueError('fondo estático no RGBA FHD')

    def render(self,f,raw=None):
        if type(f)!=int or not 0<=f<self.n: raise ValueError('frame fuera de escena')
        if self.background is None:
            if not isinstance(raw,bytes) or len(raw)!=math.prod(self.canvas)*3: raise ValueError('fondo dinámico incompleto')
        elif raw is not None: raise ValueError('fondo estático con bytes dinámicos')
        # Cache distinguishes entry, steady and exit states; never reuse a changing fade.
        key=tuple((-1,0) if not s<=f<e else (f-s+1 if d and f-s+1<d else 0,
                  e-f if l.get('salida_frames',0) and e-f<=l['salida_frames'] else 0,
                  min(f-s,l['movimiento']['claves'][-1]['frame']) if 'movimiento' in l else 0,
                  f-s if l.get('marcador')=='flujo' else 0,
                  min(f-s,l['estado_opacidad'][-1]['frame']) if 'estado_opacidad' in l else 0,
                  min(f-s,l['deformacion']['claves'][-1]['frame']) if 'deformacion' in l else 0)
                  for (l,_),(s,e,d) in zip(self.layers,self.intervals))
        import scene_camera as sc
        import scene_reflow as sr
        import vector_motion as vm
        key=(key,sc.pose(self.camera,f),tuple(sr.offset(l,f) for l,_ in self.layers),tuple(min(f-s,vm.last_frame(l['vector_animado'])) if s<=f<e and 'vector_animado' in l else -1 for (l,_),(s,e,_) in zip(self.layers,self.intervals)))
        if self.previous_rgb is not None and key==self.previous_key and raw==self.previous_raw:
            self.reused+=1; return self.previous_rgb
        if self.background is None:
            bg=Image.frombytes('RGB',self.canvas,raw).convert('RGBA')
            rgb=frame(bg,self.layers,self.n,f,copy_background=False,camera=self.camera).tobytes()
        else:
            rgb=frame(self.background,self.layers,self.n,f,camera=self.camera).tobytes()
        self.previous_key=key; self.previous_raw=raw; self.previous_rgb=rgb
        self.calculated+=1; return rgb

def compose(root):
    scenes=a.load(root/'escenas.json'); logs=root/'output/composiciones.json'; results=a.load(logs) if logs.exists() else {}; count=0
    for s in scenes:
        if not s.get('composicion'): continue
        p,l,n,deps,key,warnings=layout_data(root,s); fps=a.project_fps(p); canvas=a.project_canvas(p); W,H=canvas; dest=(root/s['clip']).resolve()
        if not dest.is_relative_to((root/'clips').resolve()) or not dest.parent.is_dir() or dest.suffix!='.mp4' or dest in {a.path(root,x) for x in deps}: raise ValueError('ruta de clip inválida')
        hit=False; started=time.perf_counter()
        if dest.exists() and results.get(s['id'],{}).get('key')==key and results[s['id']].get('clip_sha256')==a.sha(dest): a.video_ok(dest,n,True,fps,canvas); hit=True
        if not hit:
            layers=[(x,prep(root,x)) for x in l['capas']]
            import didactic_motion as dm
            dm.check_scene_bounds(layers,n,interval)
            bp=a.path(root,p['fondo']); bgproc=None
            if bp.suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
                bg=Image.open(bp).convert('RGBA');
                if bg.size!=(W,H): raise ValueError('fondo estático no coincide con lienzo nativo')
            else:
                meta=a.stream(a.probe(bp),'video');
                if (meta['width'],meta['height'])!=(W,H) or a.Fraction(meta['avg_frame_rate'])!=fps or a.Fraction(meta['r_frame_rate'])!=fps: raise ValueError(f'fondo dinámico debe ser {W}x{H}/{fps} nativo')
                bgproc=subprocess.Popen(['ffmpeg','-v','error','-stream_loop','-1','-i',str(bp),'-ss',str(s['inicio']/fps),'-frames:v',str(n),'-an','-f','rawvideo','-pix_fmt','rgb24','-threads','1','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            renderer=FrameReuse(layers,n,None if bgproc else bg,canvas,l.get('camara'))
            tmp=dest.with_suffix('.tmp.mp4'); proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','pipe:0','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','15','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
            try:
                for f in range(n):
                    raw=bgproc.stdout.read(W*H*3) if bgproc else None
                    proc.stdin.write(renderer.render(f,raw))
                proc.stdin.close()
                if proc.wait(): raise ValueError('error codificador de composición')
                if bgproc and bgproc.wait(): raise ValueError('error decodificador de fondo')
                a.video_ok(tmp,n,True,fps,canvas); tmp.replace(dest)
            finally:
                for pr in (proc,bgproc):
                    if pr and pr.poll() is None: pr.kill(); pr.wait()
                for stream in (proc.stdin,bgproc.stdout if bgproc else None):
                    if stream is not None and not stream.closed:
                        try: stream.close()
                        except OSError: pass
                if tmp.exists(): tmp.unlink()
        s['dependencias']=sorted(set(s.get('dependencias',[]))|deps)
        results[s['id']]={'key':key,'clip_sha256':a.sha(dest),'cache':hit,'advertencias':warnings,'frames':n,'fps':fps,'canvas':list(canvas),'rendimiento':{'modo':'clip_cache' if hit else 'frame_cache','frames_calculados':0 if hit else renderer.calculated,'frames_reutilizados':0 if hit else renderer.reused,'segundos_etapa':round(time.perf_counter()-started,4)}}; count+=1
        a.dump(logs,results); a.dump(root/'escenas.json',scenes)
    if not count: raise ValueError('ninguna escena con composicion')
    print(json.dumps(results,ensure_ascii=False,indent=2)); return 0

def masks(root):
    resources=a.load(root/'recursos.json'); out=root/'evidencias/mascaras'; out.mkdir(parents=True,exist_ok=True); records=[]
    for j,r in enumerate(resources):
        p=a.path(root,r.get('mascara') or r['archivo'])
        if p.suffix.lower() not in ('.png','.webp'): continue
        im=Image.open(p); has_alpha='A' in im.getbands() or 'transparency' in im.info
        if not has_alpha and not r.get('mascara'): records.append({'recurso':r['id'],'estado':'SIN_ALPHA','nota':'inspeccionar si requiere extracción'}); continue
        rgba=im.convert('RGBA'); mask=np.array(rgba.getchannel('A') if has_alpha else im.convert('L')); b=(mask>=128).astype('uint8'); n,labels,stats,_=cv2.connectedComponentsWithStats(b,connectivity=8); sizes=stats[1:,4]; largest=int(sizes.max()) if len(sizes) else 0; islands=int(np.sum(sizes<max(10,largest*.001))) if len(sizes) else 0
        # Residuo de cierre/apertura pequeño: señala irregularidad, no distingue anatomía real.
        kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)); closed=cv2.morphologyEx(b,cv2.MORPH_CLOSE,kernel); opened=cv2.morphologyEx(b,cv2.MORPH_OPEN,kernel); rough=int(np.count_nonzero(closed!=b)+np.count_nonzero(opened!=b)); overlay=np.zeros((*b.shape,4),dtype=np.uint8); overlay[(closed!=b)|(opened!=b)]=[255,60,60,220]; view=rgba.copy(); view.alpha_composite(Image.fromarray(overlay)); view.thumbnail((800,620)); sheet=Image.new('RGB',(1600,620),'#20242B'); light=Image.new('RGBA',view.size,'#F7F8FC'); light.alpha_composite(view); dark=Image.new('RGBA',view.size,'#20242B'); dark.alpha_composite(view); sheet.paste(light.convert('RGB'),(0,0)); sheet.paste(dark.convert('RGB'),(800,0)); dest=out/f'{j:03d}.png'; sheet.save(dest)
        records.append({'recurso':r['id'],'estado':'INSPECCION_REQUERIDA','pixeles_irregularidad_5px':rough,'componentes_pequenos':islands,'pixeles_semialpha':int(np.count_nonzero((mask>0)&(mask<255))),'muestra':str(dest.relative_to(root)),'nota':'heurística a resolución del recurso, no prueba de baches ni corrección automática'})
    a.dump(out/'informe.json',records); print(json.dumps(records,ensure_ascii=False,indent=2)); return 0

def tokens(s): return re.findall(r'\w+', ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn'))
def sync(root,wordfile,termfile):
    words=a.load(a.path(root,wordfile)); terms=a.load(a.path(root,termfile)); p=a.load(root/'proyecto.json'); fps=a.project_fps(p); scenes={s['id']:s for s in a.load(root/'escenas.json')}; expanded=[]; last=0
    for x in words:
        s,e=float(x['inicio_s']),float(x['fin_s']);
        if not math.isfinite(s+e) or not 0<=s<e<=p['total_frames']/fps+.05 or s<last-.001: raise ValueError('timestamps inválidos/desordenados')
        last=e; expanded.extend((t,s,e) for t in tokens(x['palabra']))
    proposed=[]; issues=[]
    for x in terms:
        scene=scenes[x['escena']]; term=tokens(x['texto']); matches=[]
        if not term: raise ValueError('término vacío')
        for i in range(len(expanded)-len(term)+1):
            if [w[0] for w in expanded[i:i+len(term)]]==term:
                f=round(expanded[i][1]*fps)
                if scene['inicio']<=f<scene['fin']: matches.append(f)
        idx=x.get('ocurrencia'); f=None
        if idx is None and len(matches)==1: f=matches[0]
        elif type(idx)==int and 1<=idx<=len(matches): f=matches[idx-1]
        if f is None: issues.append({'texto':x['texto'],'escena':x['escena'],'coincidencias':matches}); continue
        proposed.append(dict(escena=x['escena'],texto=x['texto'],frame=f,fin=scene['fin'],tipo='narrado',metodo='ESTIMADA',sfx=None))
    report={'cues_propuestos':proposed,'ambiguos_o_ausentes':issues,'nota':'importación de marcas temporales externas, no transcripción ni certificación; verificar escucha; no sobrescribe cues.json'}; a.dump(root/'output/sync_propuestas.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); return 0

def compression_passes(mb,duration,abr):
    """A requested size is an initial hint, never a hard ceiling."""
    if mb is not None and (not math.isfinite(mb) or mb<=0):
        raise ValueError('referencia MB inválida')
    if duration<=0: raise ValueError('duración inválida')
    rate=int(mb*1e6*8/duration*.985-abr) if mb is not None else 0
    return ([('BITRATE_REFERENCIA',rate)] if rate>=250000 else []) + [('CRF',17),('CRF',14),('CRF',11)]


def compression_score(values,scenes):
    if not values or any(not math.isfinite(v) or not 0<=v<=1 for v in values):
        raise ValueError('SSIM inválido')
    end=0; metrics=[]
    for s in scenes:
        lo,hi=s['inicio'],s['fin']
        if lo!=end or not lo<hi<=len(values): raise ValueError('cobertura SSIM inválida')
        v=values[lo:hi]; metrics.append({'escena':s['id'],'medio':sum(v)/len(v),'minimo':min(v)})
        end=hi
    if end!=len(values): raise ValueError('cobertura SSIM incompleta')
    return metrics,all(m['medio']>=.96 and m['minimo']>=.90 for m in metrics)


def compress(root,mb=None):
    if (root/'revision_compresion.json').exists(): raise ValueError('conservar la copia revisada; nueva compresión requiere revisión separada')
    src=a.path(root,'output/candidato.mp4'); p=a.load(root/'proyecto.json'); n=p['total_frames']; fps=a.project_fps(p); canvas=a.project_canvas(p)
    a.video_ok(src,n,True,fps,canvas); dur=n/fps; meta=a.probe(src); aud=a.stream(meta,'audio'); abr=int(aud.get('bit_rate') or 192000)
    passes=compression_passes(mb,dur,abr); scenes=a.load(root/'escenas.json')
    master_hash=a.sha(src); out=root/'output'; dest=out/'entrega_comprimida.mp4'
    tmp=out/'entrega_comprimida.tmp.mp4'; log=out/'passlog'; stats=out/'ssim.tmp.log'
    attempts=[]; chosen=None
    base=['ffmpeg','-v','error','-y','-i',src,'-map','0:v:0','-c:v','libx264','-threads','4','-preset','fast','-pix_fmt','yuv420p']
    try:
        for mode,setting in passes:
            tmp.unlink(missing_ok=True); stats.unlink(missing_ok=True)
            if mode=='BITRATE_REFERENCIA':
                args=base+['-b:v',str(setting),'-passlogfile',log]
                a.run(args+['-pass','1','-an','-f','null',os.devnull]); a.run(args+['-pass','2','-map','0:a:0','-c:a','copy','-movflags','+faststart',tmp])
            else:
                a.run(base+['-crf',str(setting),'-map','0:a:0','-c:a','copy','-movflags','+faststart',tmp])
            a.video_ok(tmp,n,True,fps,canvas); a.decode(tmp)
            if a.audio_hash(src)!=a.audio_hash(tmp): raise ValueError('pista AAC alterada')
            subprocess.run(['ffmpeg','-v','error','-xerror','-y','-i',str(src),'-i',str(tmp),'-lavfi',f'[0:v][1:v]ssim=stats_file={stats.name}','-an','-f','null','-'],cwd=out,check=True,capture_output=True)
            vals=[float(x) for x in re.findall(r'All:([0-9.]+)',stats.read_text())]
            if len(vals)!=n: raise ValueError('SSIM no cubre todos los frames')
            metrics,ok=compression_score(vals,scenes)
            record={'modo':mode,'parametro':setting,'size_mb':tmp.stat().st_size/1e6,'ssim_medio':sum(vals)/len(vals),'ssim_minimo':min(vals),'ssim_por_escena':metrics,'umbral_automatico':ok}
            attempts.append(record)
            if ok:
                chosen=record; break
        if a.sha(src)!=master_hash: raise ValueError('máster modificado durante compresión')
        if chosen is None:
            a.dump(out/'compresion_intentos.json',{'master_sha256':master_hash,'fps':fps,'objetivo_mb':mb,'intentos':attempts,'estado':'SIN_COPIA_RECOMENDADA'})
            raise ValueError('ningún intento cumple umbrales orientativos; entregar máster tras su verificación')
        tmp.replace(dest); stats.replace(out/'ssim.log')
        report={'archivo':str(dest.relative_to(root)),'fps':fps,'canvas':list(canvas),'master_sha256':master_hash,'entrega_sha256':a.sha(dest),'size_mb':dest.stat().st_size/1e6,'objetivo_mb':mb,'politica':'CALIDAD_PRIORITARIA','modo':chosen['modo'],'parametro':chosen['parametro'],'ssim_medio':chosen['ssim_medio'],'ssim_minimo':chosen['ssim_minimo'],'intentos':attempts,'estado':'REVISAR_VISUALMENTE','nota':'MB es referencia opcional; SSIM por escena orientativo, no certifica legibilidad. Conservar master y revisar copia completa.'}
        a.dump(out/'compresion.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); return 0
    finally:
        tmp.unlink(missing_ok=True); stats.unlink(missing_ok=True)
        for x in out.glob('passlog*'): x.unlink()

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='cmd',required=True)
    for c in ('compose','masks','sync','compress'):
        q=sub.add_parser(c); q.add_argument('proyecto',type=Path)
        if c=='sync': q.add_argument('--palabras',required=True); q.add_argument('--terminos',required=True)
        if c=='compress': q.add_argument('--mb',type=float,default=None)
    z=parser.parse_args(); root=z.proyecto.resolve()
    try:
        a.guard_open(root)
        if z.cmd=='sync': return sync(root,z.palabras,z.terminos)
        if z.cmd=='compress': return compress(root,z.mb)
        return globals()[z.cmd](root)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: print(f'BLOQUEADO: {e}',file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
