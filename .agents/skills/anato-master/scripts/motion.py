"""Optional vector connectors and whole-scene camera; no anatomical inference."""
import io
import math
import re
from PIL import Image, ImageDraw, ImageFilter, ImageColor


def route(layer):
    pts = [tuple(p) for p in layer['puntos']]
    radius = layer.get('curva_px', 0)
    if type(radius) is not int or not 0 <= radius <= 200:
        raise ValueError('curva_px debe ser entero entre 0 y 200')
    if not radius or len(pts) < 3:
        return pts
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        ab, bc = math.dist(a, b), math.dist(b, c)
        if not ab or not bc:
            raise ValueError('conector degenerado')
        r = min(radius, ab / 3, bc / 3)
        u = tuple(bi + (ai-bi)*r/ab for ai, bi in zip(a,b))
        v = tuple(bi + (ci-bi)*r/bc for ci, bi in zip(c,b))
        out.append(u)
        for i in range(1, 25):
            t = i/24
            out.append(tuple((1-t)**2*x+2*t*(1-t)*y+t*t*z for x,y,z in zip(u,b,v)))
    out.append(pts[-1])
    return out


def partial(points, progress):
    lengths = [math.dist(a,b) for a,b in zip(points, points[1:])]
    remaining = sum(lengths)*max(0,min(1,progress))
    out = [points[0]]
    for a,b,d in zip(points,points[1:],lengths):
        if remaining <= 0:
            break
        if d == 0:
            continue
        k = min(1, remaining/d)
        out.append(tuple(x+(y-x)*k for x,y in zip(a,b)))
        remaining -= d
    return out


def validate_connector(layer):
    backend = layer.get('motor_trazo', 'pillow')
    glow = layer.get('halo_px', 0)
    if backend not in ('pillow','svg'):
        raise ValueError('motor_trazo desconocido')
    if type(glow) is not int or not 0 <= glow <= 32:
        raise ValueError('halo_px debe ser entero entre 0 y 32')
    width = layer.get('grosor',6)
    if type(width) is not int or not 1 <= width <= 64:
        raise ValueError('grosor fuera de rango')
    for key, default in [('color','#F7F8FC'),('color_contorno','#20242B'),('color_halo','#00C8FF')]:
        if not isinstance(layer.get(key,default), str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',layer.get(key,default)):
            raise ValueError(f'{key} debe ser #RRGGBB')
    if backend == 'svg':
        try:
            import cairosvg
        except (ImportError,OSError) as exc:
            raise ValueError('motor SVG requiere CairoSVG operativo') from exc
    return route(layer)


def draw(im, layer, progress):
    pts = partial(route(layer),progress)
    if len(pts)<2:
        return
    g=layer.get('grosor',6); h=layer.get('halo_px',0)
    c=layer.get('color','#F7F8FC'); border=layer.get('color_contorno','#20242B')
    pad=g+6+3*h
    x=max(0,math.floor(min(p[0] for p in pts))-pad); y=max(0,math.floor(min(p[1] for p in pts))-pad)
    X=min(im.width,math.ceil(max(p[0] for p in pts))+pad+1); Y=min(im.height,math.ceil(max(p[1] for p in pts))+pad+1)
    if X<=x or Y<=y:
        return
    size=(X-x,Y-y); local=[(u-x,v-y) for u,v in pts]
    if h:
        mask=Image.new('L',size); ImageDraw.Draw(mask).line(local,fill=185,width=g+2*h,joint='curve')
        mask=mask.filter(ImageFilter.GaussianBlur(h))
        glow=Image.new('RGBA',size,ImageColor.getrgb(layer.get('color_halo','#00C8FF'))+(0,)); glow.putalpha(mask); im.alpha_composite(glow,(x,y))
    if layer.get('motor_trazo','pillow')=='svg':
        import cairosvg
        xy=' '.join(f'{u:.5f},{v:.5f}' for u,v in local); u,v=local[-1]
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="0 0 {size[0]} {size[1]}"><g fill="none" stroke-linecap="round" stroke-linejoin="round"><polyline points="{xy}" stroke="{border}" stroke-width="{g+4}"/><polyline points="{xy}" stroke="{c}" stroke-width="{g}"/></g><circle cx="{u:.5f}" cy="{v:.5f}" r="{g+2}" fill="{c}" stroke="{border}" stroke-width="2"/></svg>'
        with Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))) as tile:
            im.alpha_composite(tile.convert('RGBA'),(x,y))
    else:
        d=ImageDraw.Draw(im); d.line(pts,fill=border,width=g+4,joint='curve'); d.line(pts,fill=c,width=g,joint='curve'); u,v=pts[-1]; r=g+2
        d.ellipse((u-r,v-r,u+r,v+r),fill=c,outline=border,width=2)


def validate_camera(camera,n,W,H):
    if camera is None:
        return
    if not isinstance(camera,dict) or set(camera)!= {'inicio','fin','desde','hasta'}:
        raise ValueError('camara requiere inicio, fin, desde, hasta')
    s,e=camera['inicio'],camera['fin']
    if type(s) is not int or type(e) is not int or not 0<=s<e<n:
        raise ValueError('intervalo camara inválido')
    for p in (camera['desde'],camera['hasta']):
        if not isinstance(p,list) or len(p)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p):
            raise ValueError('camara requiere [centro_x,centro_y,zoom]')
        x,y,z=p
        if not 1<=z<=2 or not W/(2*z)<=x<=W-W/(2*z) or not H/(2*z)<=y<=H-H/(2*z):
            raise ValueError('recorte de camara fuera del lienzo')


def camera_box(camera,f,W,H):
    s,e=camera['inicio'],camera['fin']; k=max(0,min(1,(f-s)/(e-s))); k=k*k*(3-2*k)
    def edges(p):
        x,y,z=p; return (x-W/(2*z),y-H/(2*z),x+W/(2*z),y+H/(2*z))
    return tuple(a+(b-a)*k for a,b in zip(edges(camera['desde']),edges(camera['hasta'])))


def apply_camera(im,camera,f):
    if camera is None:
        return im
    box=camera_box(camera,f,*im.size)
    if box==(0,0,*im.size):
        return im
    return im.resize(im.size,Image.Resampling.LANCZOS,box=box)
