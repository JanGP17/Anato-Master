#!/usr/bin/env python3
"""Motor de composición y controles asistidos. No determina exactitud anatómica."""
import argparse, json, math, re, subprocess, sys, unicodedata, shutil, time
from pathlib import Path
import anato as a
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import numpy as np
import cv2
import motion
import transitions
import layer_fx
import anchors
import functional_fx
import word_fx

VERSION='0.12.0-rc.1'


def advanced_connector(layer):
    return any(k in layer for k in ('curva_px','motor_trazo','halo_px','color_halo'))
W,H,FPS=a.W,a.H,a.FPS

def rect(v):
    if not isinstance(v,list) or len(v)!=4 or any(type(x)!=int for x in v): raise ValueError('rect requiere [x,y,w,h] enteros')
    x,y,w,h=v
    if min(x,y)<0 or min(w,h)<=0 or x+w>W or y+h>H: raise ValueError(f'rect fuera del lienzo: {v}')
    return tuple(v)

def point(v):
    if not isinstance(v,list) or len(v)!=2 or any(type(x)!=int for x in v) or not (0<=v[0]<W and 0<=v[1]<H): raise ValueError(f'punto inválido: {v}')
    return tuple(v)

def interval(l,n):
    s,e,d=l.get('inicio',0),l.get('fin',n),l.get('entrada_frames',0)
    if any(type(x)!=int for x in (s,e,d)) or not 0<=s<e<=n or not 0<=d<=e-s: raise ValueError('intervalo de capa inválido')
    if l.get('entrada','fade') not in ('fade','scale','slide','none'): raise ValueError('entrada desconocida')
    return s,e,d

def seg_cross(a,b,c,d):
    # Incluye intersecciones colineales, salvo extremos compartidos autorizados explícitamente fuera de esta función.
    def o(p,q,r): return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    def on(p,q,r): return min(p[0],r[0])<=q[0]<=max(p[0],r[0]) and min(p[1],r[1])<=q[1]<=max(p[1],r[1])
    x,y,z,t=o(a,b,c),o(a,b,d),o(c,d,a),o(c,d,b)
    return (x*y<0 and z*t<0) or (x==0 and on(a,c,b)) or (y==0 and on(a,d,b)) or (z==0 and on(c,a,d)) or (t==0 and on(c,b,d))

def inspect_layout(layout,n):
    if not isinstance(layout.get('capas'),list) or not layout['capas']: raise ValueError('capas vacías')
    ids=set(); connectors=[]; boxes=[]; findings=[]
    transitions.validate(layout.get('transicion'),n)
    if layout.get('transicion') is not None: findings.append('transicion: revisar visibilidad de terminos, citas y narracion')
    camera=layout.get('camara'); motion.validate_camera(camera,n,W,H)
    if camera is not None: findings.append('camara global: revisar encuadre, textos, referencias y anclas en todo el movimiento')
    for l in layout['capas']:
        if 'preset' in l: raise ValueError('preset no materializado: ejecutar presets.py materialize')
        i=l.get('id'); t=l.get('tipo'); s,e,d=interval(l,n)
        if not a.nonempty(i) or i in ids: raise ValueError('id capa duplicado/vacío')
        ids.add(i)
        if t in ('imagen','texto','tarjeta','lupa','foco'): r=rect(l['rect'])
        word_fx.validate(l,s,e)
        functional_fx.validate(l,W,H,s,e,d)
        if l.get('deformacion') is not None: findings.append(f"{i}: deformacion esquematica, no fisiologica")
        if t=='flujo': findings.append(f"{i}: flujo ilustrativo; verificar ruta y sentido")
        layer_fx.validate(l,n,W,H,s,e,d)
        anchors.validate_reveal(l,s,e,d)
        if l.get('ancla_movil') is not None and t!='conector': raise ValueError('ancla_movil solo admite conector')
        if l.get('movimiento') is not None: findings.append(f'{i}: revisar pivote anatomico y fidelidad del movimiento')
        if t in ('imagen','lupa') and not a.nonempty(l.get('archivo')): raise ValueError('imagen sin archivo')
        if t=='lupa':
            crop=l.get('crop');
            if not isinstance(crop,list) or len(crop)!=4 or any(type(x)!=int for x in crop) or min(crop[:2])<0 or min(crop[2:])<=0: raise ValueError('crop inválido')
        if t in ('texto','tarjeta'):
            if not a.nonempty(l.get('texto')) or not a.nonempty(l.get('fuente')): raise ValueError('texto/fuente ausente')
            boxes.append((i,s,e,r))
            if l.get('tamano',52)<32: findings.append(f'{i}: texto pequeño, inspeccionar legibilidad')
        if t=='conector':
            pts=[point(x) for x in l['puntos']];
            if len(pts)<2 or any(x==y for x,y in zip(pts,pts[1:])): raise ValueError('conector degenerado')
            if advanced_connector(l): pts=motion.validate_connector(l)
            connectors.append((i,s,e,pts))
            if l.get('grosor',6)<3: findings.append(f'{i}: grosor bajo')
        if t not in ('imagen','texto','tarjeta','lupa','foco','conector','flujo'): raise ValueError(f'tipo desconocido {t}')
        if t in ('imagen','lupa') and not l.get('persistente',False) and (not d or l.get('entrada')=='none'): findings.append(f'{i}: entrada nueva sin animación')
    errors=anchors.geometry_errors(connectors,layout['capas'],n,interval,seg_cross,advanced_connector,W,H)
    for l in layout['capas']:
        if l.get('deformacion') is not None:
            s,e,_=interval(l,n)
            for i,u,v,_ in connectors:
                if max(s,u)<min(e,v): errors.append(f"{l['id']}: deformacion incompatible con conector {i}")
    for j,(i,s,e,(x,y,w,h)) in enumerate(boxes):
        for k,u,v,(X,Y,V,Z) in boxes[j+1:]:
            if max(s,u)<min(e,v) and max(x,X)<min(x+w,X+V) and max(y,Y)<min(y+h,Y+Z): findings.append(f'solape de cajas de texto simultáneas: {i} / {k}')
    return errors,findings

def layout_data(root,s):
    p=a.load(root/'proyecto.json'); rel=s['composicion']; l=a.load(a.path(root,rel)); n=s['fin']-s['inicio']; errors,warnings=inspect_layout(l,n)
    if s['composicion'].startswith('originales/planificados/'):
        from planner import verify
        verify(root,s,l)
    deps={rel,p['fondo']} | set(l.get('plan_origen',{}).get('fuentes',{})); byid={r['id']:r for r in a.load(root/'recursos.json')}
    for x in l['capas']:
        for k in ('archivo','fuente'):
            if k in x: deps.add(x[k])
        if x['tipo'] in ('imagen','lupa'):
            rid=x.get('recurso'); r=byid.get(rid)
            if not r or rid not in s['recursos'] or r.get('archivo')!=x['archivo']: errors.append(f"{x['id']}: archivo no coincide con recurso inventariado de escena")
    for dep in deps: a.path(root,dep)
    if errors: raise ValueError('\n'.join(errors))
    vector_version=None
    if any(x.get('motor_trazo')=='svg' for x in l['capas']):
        import cairosvg
        vector_version=cairosvg.__version__
    key=a.digest({'version':VERSION,'engine':a.sha(Path(__file__)),'motion':a.sha(Path(motion.__file__)),'transitions':a.sha(Path(transitions.__file__)),'layer_fx':a.sha(Path(layer_fx.__file__)),'anchors':a.sha(Path(anchors.__file__)),'functional_fx':a.sha(Path(functional_fx.__file__)),'word_fx':a.sha(Path(word_fx.__file__)),'cairosvg':vector_version,'pillow':Image.__version__,'ffmpeg':a.run(['ffmpeg','-version']).decode().splitlines()[0],'scene':{k:v for k,v in s.items() if k!='dependencias'},'background_offset':s['inicio'],'files':{d:a.sha(a.path(root,d)) for d in sorted(deps)}})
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
    if t in ('conector','flujo'): return None
    x,y,w,h=rect(l['rect'])
    if t in ('imagen','lupa'):
        im=Image.open(a.path(root,l['archivo'])).convert('RGBA')
        if t=='lupa':
            X,Y,V,Z=l['crop'];
            if X+V>im.width or Y+Z>im.height: raise ValueError('crop fuera de imagen')
            im=im.crop((X,Y,X+V,Y+Z))
        im=ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS)
        tile=Image.new('RGBA',(w,h)); tile.alpha_composite(im,((w-im.width)//2,(h-im.height)//2))
        if t=='lupa':
            mask=Image.new('L',(w,h)); ImageDraw.Draw(mask).ellipse((3,3,w-4,h-4),fill=255)
            tile.putalpha(Image.fromarray(np.minimum(np.array(tile.getchannel('A')),np.array(mask))))
            ImageDraw.Draw(tile).ellipse((3,3,w-4,h-4),outline=l.get('color','#F5F8FF'),width=5)
        functional_fx.check_tile(tile,l.get('deformacion'))
        return tile
    im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    if t=='foco':
        d.ellipse((12,12,w-13,h-13),fill=l.get('color','#007AFF35'),outline=l.get('borde','#007AFF'),width=4); return im.filter(ImageFilter.GaussianBlur(l.get('blur',4)))
    f=font(root,l)
    if l.get('palabras_animadas') is not None: return word_fx.prepare(l,f)
    text=l['texto']; sw=l.get('contorno',2); b=d.multiline_textbbox((0,0),text,font=f,stroke_width=sw,spacing=8)
    if b[2]-b[0]>w-24 or b[3]-b[1]>h-12: raise ValueError(f"{l['id']}: texto no cabe")
    if t=='tarjeta': d.rounded_rectangle((3,3,w-4,h-4),radius=l.get('radio',24),fill=l.get('fondo','#FFFFFFE8'),outline=l.get('borde','#D8DFE8'),width=2)
    d.multiline_text(((w-(b[2]-b[0]))/2-b[0],(h-(b[3]-b[1]))/2-b[1]),text,font=f,fill=l.get('color','#FFFFFF'),stroke_width=sw,stroke_fill=l.get('color_contorno','#20242B'),align='center',spacing=8)
    return im

def ease(x): return x*x*(3-2*x)
def draw_connector(im,l,k):
    if advanced_connector(l): return motion.draw(im,l,k)
    pts=l['puntos']; lengths=[math.dist(x,y) for x,y in zip(pts,pts[1:])]; remaining=sum(lengths)*k; pp=[tuple(pts[0])]
    for (x,y), (u,v), le in zip(pts,pts[1:],lengths):
        if remaining<=0: break
        f=min(1,remaining/le); pp.append((round(x+(u-x)*f),round(y+(v-y)*f))); remaining-=le
    if len(pp)<2: return
    d=ImageDraw.Draw(im); g=l.get('grosor',6); c=l.get('color','#F7F8FC'); d.line(pp,fill=l.get('color_contorno','#20242B'),width=g+4,joint='curve'); d.line(pp,fill=c,width=g,joint='curve'); x,y=pp[-1]; r=g+2; d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=l.get('color_contorno','#20242B'),width=2)

def frame(bg,layers,n,f,copy_background=True,camera=None,transition=None):
    im=bg.copy() if copy_background else bg
    by_id={l['id']:l for l,_ in layers}
    for l,tile in layers:
        s,e,d=interval(l,n)
        if not s<=f<e: continue
        k=ease(min(1,(f-s+1)/d)) if d else 1
        if l['tipo']=='flujo': functional_fx.draw(im,l,f,s,FPS,k); continue
        if l['tipo']=='conector':
            b=l.get('ancla_movil'); target=by_id[b['capa']] if b is not None else None
            draw_connector(im,anchors.position(l,target,f),k); continue
        x,y,w,h=rect(l['rect']); mode=l.get('entrada','fade'); part=word_fx.render(tile,l['palabras_animadas'],f) if l.get('palabras_animadas') is not None else tile
        if mode=='scale' and k<1:
            z=.12+.88*k; X,Y=l.get('origen',[x+w//2,y+h//2]); ww,hh=max(1,round(w*z)),max(1,round(h*z)); part=tile.resize((ww,hh),Image.Resampling.LANCZOS); x=round(X+(x+w/2-X)*k-ww/2); y=round(Y+(y+h/2-Y)*k-hh/2)
        elif mode=='slide': x+=round(l.get('dx',36)*(1-k)); y+=round(l.get('dy',0)*(1-k))
        if mode!='none': part=alpha(part,k)
        part=anchors.reveal(part,l.get('revelado'),f)
        if l.get('deformacion') is not None and f>=l['deformacion']['inicio']: part=functional_fx.deform(part,l['deformacion'],f)
        layer_fx.composite(im,part,l,f,s,x,y)
    return transitions.apply(motion.apply_camera(im.convert('RGB'),camera,f),transition,n,f)

class FrameReuse:
    """One-frame cache; reuse only equal layer state and exact background bytes.

    Prepared layers and static background must remain immutable within a scene.
    Dynamic RGB is owned by the caller and converted only on cache miss.
    No changes to timeline, animation, encoder or visual quality.
    """
    def __init__(self,layers,n,background=None,camera=None,transition=None):
        self.layers=layers; self.n=n; self.background=background; self.camera=camera
        motion.validate_camera(camera,n,W,H)
        self.transition=transition; transitions.validate(transition,n)
        self.intervals=[interval(l,n) for l,_ in layers]
        self.previous_key=None; self.previous_raw=None; self.previous_rgb=None
        self.calculated=0; self.reused=0
        if background is not None and (background.mode!='RGBA' or background.size!=(W,H)):
            raise ValueError('fondo estático no RGBA FHD')

    def render(self,f,raw=None):
        if type(f)!=int or not 0<=f<self.n: raise ValueError('frame fuera de escena')
        if self.background is None:
            if not isinstance(raw,bytes) or len(raw)!=W*H*3: raise ValueError('fondo dinámico incompleto')
        elif raw is not None: raise ValueError('fondo estático con bytes dinámicos')
        # -1 inactive, 0 settled; positive integer is exact entry progress.
        key=tuple(-1 if not s<=f<e else (f-s+1 if d and f-s+1<d else 0) for s,e,d in self.intervals)
        key+=tuple(layer_fx.state(l,f,s,e) for (l,_),(s,e,d) in zip(self.layers,self.intervals) if l.get('movimiento') is not None or l.get('pulso_focal') is not None)
        key+=tuple(anchors.progress(l['revelado'],f) if s<=f<e else None for (l,_),(s,e,d) in zip(self.layers,self.intervals) if l.get('revelado') is not None)
        key+=tuple(functional_fx.phase(l,f,s,FPS) if s<=f<e else None for (l,_),(s,e,d) in zip(self.layers,self.intervals) if l['tipo']=='flujo')
        key+=tuple(functional_fx.amplitude(l['deformacion'],f) if s<=f<e else None for (l,_),(s,e,d) in zip(self.layers,self.intervals) if l.get('deformacion') is not None)
        key+=tuple(word_fx.state(l['palabras_animadas'],f) if s<=f<e else None for (l,_),(s,e,d) in zip(self.layers,self.intervals) if l.get('palabras_animadas') is not None)
        if self.camera is not None: key+=(motion.camera_box(self.camera,f,W,H),)
        if self.transition is not None: key+=(transitions.state(self.transition,self.n,f),)
        if self.previous_rgb is not None and key==self.previous_key and raw==self.previous_raw:
            self.reused+=1; return self.previous_rgb
        if self.background is None:
            bg=Image.frombytes('RGB',(W,H),raw).convert('RGBA')
            rgb=frame(bg,self.layers,self.n,f,copy_background=False,camera=self.camera,transition=self.transition).tobytes()
        else:
            rgb=frame(self.background,self.layers,self.n,f,camera=self.camera,transition=self.transition).tobytes()
        self.previous_key=key; self.previous_raw=raw; self.previous_rgb=rgb
        self.calculated+=1; return rgb

def compose(root):
    scenes=a.load(root/'escenas.json'); logs=root/'output/composiciones.json'; results=a.load(logs) if logs.exists() else {}; count=0
    for s in scenes:
        if not s.get('composicion'): continue
        p,l,n,deps,key,warnings=layout_data(root,s); dest=(root/s['clip']).resolve()
        if not dest.is_relative_to((root/'clips').resolve()) or not dest.parent.is_dir() or dest.suffix!='.mp4' or dest in {a.path(root,x) for x in deps}: raise ValueError('ruta de clip inválida')
        hit=False; started=time.perf_counter()
        if dest.exists() and results.get(s['id'],{}).get('key')==key and results[s['id']].get('clip_sha256')==a.sha(dest): a.video_ok(dest,n,True); hit=True
        if not hit:
            layers=[(x,prep(root,x)) for x in l['capas']]; bp=a.path(root,p['fondo']); bgproc=None
            if bp.suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
                bg=Image.open(bp).convert('RGBA');
                if bg.size!=(W,H): raise ValueError('fondo estático no nativo FHD')
            else:
                meta=a.stream(a.probe(bp),'video');
                if (meta['width'],meta['height'])!=(W,H) or a.Fraction(meta['avg_frame_rate'])!=FPS: raise ValueError('fondo dinámico no FHD/24')
                bgproc=subprocess.Popen(['ffmpeg','-v','error','-stream_loop','-1','-i',str(bp),'-ss',str(s['inicio']/FPS),'-frames:v',str(n),'-an','-f','rawvideo','-pix_fmt','rgb24','-threads','1','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            renderer=FrameReuse(layers,n,None if bgproc else bg,camera=l.get('camara'),transition=l.get('transicion'))
            tmp=dest.with_suffix('.tmp.mp4'); proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','15','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
            try:
                for f in range(n):
                    raw=bgproc.stdout.read(W*H*3) if bgproc else None
                    proc.stdin.write(renderer.render(f,raw))
                proc.stdin.close()
                if proc.wait(): raise ValueError('error codificador de composición')
                if bgproc and bgproc.wait(): raise ValueError('error decodificador de fondo')
                a.video_ok(tmp,n,True); tmp.replace(dest)
            finally:
                for pr in (proc,bgproc):
                    if pr and pr.poll() is None: pr.kill(); pr.wait()
                for stream in (proc.stdin,bgproc.stdout if bgproc else None):
                    if stream is not None and not stream.closed:
                        try: stream.close()
                        except OSError: pass
                if tmp.exists(): tmp.unlink()
        s['dependencias']=sorted(set(s.get('dependencias',[]))|deps)
        results[s['id']]={'key':key,'clip_sha256':a.sha(dest),'cache':hit,'advertencias':warnings,'frames':n,'rendimiento':{'modo':'clip_cache' if hit else 'frame_cache','frames_calculados':0 if hit else renderer.calculated,'frames_reutilizados':0 if hit else renderer.reused,'segundos_etapa':round(time.perf_counter()-started,4)}}; count+=1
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
    words=a.load(a.path(root,wordfile)); terms=a.load(a.path(root,termfile)); p=a.load(root/'proyecto.json'); scenes={s['id']:s for s in a.load(root/'escenas.json')}; expanded=[]; last=0
    for x in words:
        s,e=float(x['inicio_s']),float(x['fin_s']);
        if not math.isfinite(s+e) or not 0<=s<e<=p['total_frames']/FPS+.05 or s<last-.001: raise ValueError('timestamps inválidos/desordenados')
        last=e; expanded.extend((t,s,e) for t in tokens(x['palabra']))
    proposed=[]; issues=[]
    for x in terms:
        scene=scenes[x['escena']]; term=tokens(x['texto']); matches=[]
        if not term: raise ValueError('término vacío')
        for i in range(len(expanded)-len(term)+1):
            if [w[0] for w in expanded[i:i+len(term)]]==term:
                f=round(expanded[i][1]*FPS)
                if scene['inicio']<=f<scene['fin']: matches.append(f)
        idx=x.get('ocurrencia'); f=None
        if idx is None and len(matches)==1: f=matches[0]
        elif type(idx)==int and 1<=idx<=len(matches): f=matches[idx-1]
        if f is None: issues.append({'texto':x['texto'],'escena':x['escena'],'coincidencias':matches}); continue
        proposed.append(dict(escena=x['escena'],texto=x['texto'],frame=f,fin=scene['fin'],tipo='narrado',metodo='ESTIMADA',sfx=None))
    report={'cues_propuestos':proposed,'ambiguos_o_ausentes':issues,'nota':'importación de marcas temporales externas, no transcripción ni certificación; verificar escucha; no sobrescribe cues.json'}; a.dump(root/'output/sync_propuestas.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); return 0

def compress(root,mb):
    if not math.isfinite(mb) or mb<=0: raise ValueError('objetivo MB inválido')
    src=a.path(root,'output/candidato.mp4'); p=a.load(root/'proyecto.json'); n=p['total_frames']; a.video_ok(src,n,True); dur=n/FPS; meta=a.probe(src); aud=a.stream(meta,'audio'); abr=int(aud.get('bit_rate') or 192000); rate=int(mb*1e6*8/dur*.985-abr)
    if rate<250000: raise ValueError('presupuesto demasiado bajo para FHD; aumentar objetivo')
    out=root/'output'; dest=out/'entrega_comprimida.mp4'; tmp=out/'entrega_comprimida.tmp.mp4'; log=out/'passlog'; base=['ffmpeg','-v','error','-y','-i',src,'-map','0:v:0','-c:v','libx264','-threads','4','-preset','fast','-b:v',str(rate),'-pix_fmt','yuv420p','-passlogfile',log]
    try:
        a.run(base+['-pass','1','-an','-f','null','/dev/null']); a.run(base+['-pass','2','-map','0:a:0','-c:a','copy','-movflags','+faststart',tmp]); a.video_ok(tmp,n,True); a.decode(tmp)
        if a.audio_hash(src)!=a.audio_hash(tmp): raise ValueError('pista AAC alterada')
        # SSIM sobre toda la duración: medida orientativa, no sustituye observación.
        stats=out/'ssim.log'; subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-i',str(tmp),'-lavfi',f'[0:v][1:v]ssim=stats_file={stats.name}','-an','-f','null','-'],cwd=out,check=True,capture_output=True)
        vals=[float(x) for x in re.findall(r'All:([0-9.]+)',stats.read_text())];
        if len(vals)!=n: raise ValueError('SSIM no cubre todos los frames')
        tmp.replace(dest); report={'archivo':str(dest.relative_to(root)),'master_sha256':a.sha(src),'entrega_sha256':a.sha(dest),'size_mb':dest.stat().st_size/1e6,'objetivo_mb':mb,'ssim_medio':sum(vals)/len(vals),'ssim_minimo':min(vals),'estado':'REVISAR_VISUALMENTE','nota':'No reemplaza master; tamaño objetivo aproximado y SSIM no certifica legibilidad.'}; a.dump(out/'compresion.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); return 0
    finally:
        if tmp.exists(): tmp.unlink()
        for x in out.glob('passlog*'): x.unlink()

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='cmd',required=True)
    for c in ('compose','masks','sync','compress'):
        q=sub.add_parser(c); q.add_argument('proyecto',type=Path)
        if c=='sync': q.add_argument('--palabras',required=True); q.add_argument('--terminos',required=True)
        if c=='compress': q.add_argument('--mb',type=float,default=75)
    z=parser.parse_args(); root=z.proyecto.resolve()
    try:
        a.guard_open(root)
        if z.cmd=='sync': return sync(root,z.palabras,z.terminos)
        if z.cmd=='compress': return compress(root,z.mb)
        return globals()[z.cmd](root)
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e: print(f'BLOQUEADO: {e}',file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
