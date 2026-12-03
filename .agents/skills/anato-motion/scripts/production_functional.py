"""Native procedural knee extension illustration, reusable silent resource."""
import argparse,json,math,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import bridge
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import anatomy_detail as detail
import anatomy_engine as base
import functional_tissue as ft


def create(w=1920,h=1080):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    ren=vtk.vtkRenderer();ren.SetBackground(.035,.06,.09);ren.SetBackground2(.11,.19,.26);ren.GradientBackgroundOn();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(w,h);win.SetMultiSamples(0);ren.SetUseFXAA(True);win.AddRenderer(ren)
    for pos,intensity,col in [((4,-6,8),.95,(1,.95,.89)),((-6,-4,4),.55,(.82,.91,1)),((2,5,7),.65,(.96,.98,1))]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,.3);light.SetIntensity(intensity);light.SetColor(*col);ren.AddLight(light)
    light=vtk.vtkLight();light.SetLightTypeToHeadlight();light.SetIntensity(.4);ren.AddLight(light)
    actors,bundles,pose=detail.build(ren);muscle=ft.attach_muscle(actors['distal_quadriceps']);tendons={n:ft.attach_tendon(ren,n) for n in ('quadriceps_tendon','patellar_ligament')}
    for n in tendons:
        for _,s in bundles[n]:s[0].SetVisibility(False)
    for a in actors.values():a.GetProperty().SetAmbient(.30)
    fontroot='/usr/share/fonts/truetype/dejavu/DejaVuSans';fonts={};scale=w/1920
    def font(n,bold=False):
        k=(n,bold)
        if k not in fonts:fonts[k]=ImageFont.truetype(fontroot+('-Bold' if bold else '')+'.ttf',max(9,round(n*scale)))
        return fonts[k]
    def frame(t):
        s=ft.state(t);pose(dict(angle=s['angle'],reveal=0.));muscle(s)
        for a,update in tendons.values():update(s)
        # The colors remain anatomical. Highlight is limited to the teaching overlay.
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(3.95);cam.SetFocalPoint(0,0,.24);a=math.radians(24+10*base.ease(t/6));cam.SetPosition(12*math.sin(a),-12*math.cos(a),2.6);cam.SetViewUp(0,0,1);cam.SetWindowCenter(.29,0);ren.ResetCameraClippingRange();win.Render()
        f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy());d=ImageDraw.Draw(im)
        def pt(x,y):return (round(x*scale),round(y*scale))
        def tx(x,y,text,n,col,bold=False):d.text(pt(x,y),text,font=font(n,bold),fill=col,stroke_width=max(1,round(scale)),stroke_fill='#11202E')
        def project(p):
            ren.SetWorldPoint(*p,1);ren.WorldToDisplay();x,y,_=ren.GetDisplayPoint();return np.array([x,h-1-y])
        def arrow(a,b):
            a,b=project(a),project(b);v=b-a;length=np.linalg.norm(v)
            if length<10:return
            v/=length;normal=np.array([-v[1],v[0]]); tip=b;back=b-v*24*scale
            d.line([tuple(a),tuple(back)],fill='#142637',width=max(3,round(10*scale)));d.line([tuple(a),tuple(back)],fill='#FFD584',width=max(2,round(5*scale)));d.polygon([tuple(tip),tuple(back+normal*9*scale),tuple(back-normal*9*scale)],fill='#FFD584')
        tx(60,40,'ANATO MOTION  /  FUNCIÓN',23,'#A8D1DB',True);tx(60,82,'Mecanismo extensor',39,'#F5F6F1',True)
        tx(62,152,'Contracción y extensión de rodilla',22,'#D2E6EC')
        x=1190;tx(x,239,'TRANSMISIÓN DE TENSIÓN',25,'#ADD7E2',True)
        items=[('Cuádriceps distal','Acortamiento ilustrativo'),('Tendón cuadricipital','Tracción hacia proximal'),('Patela','Desplazamiento superior'),('Ligamento patelar','Transmisión hacia la tibia')]
        for i,(label,sub) in enumerate(items):
            y=302+i*112;d.ellipse([pt(x,y+7),pt(x+15,y+22)],fill='#FFD584' if s['activation']>.08 else '#85ACBA');tx(x+32,y,label,31,'#F1F4F3',True);tx(x+32,y+43,sub,22,'#C4D9E2')
        phase='EXTENSIÓN ACTIVA' if .55<t<3.0 else 'POSICIÓN EXTENDIDA' if 3.0<=t<3.8 else 'RETORNO PROGRAMADO' if t>=3.8 else 'POSICIÓN FLEXIONADA'
        tx(x,793,phase,24,'#FFD584',True);tx(x,840,f'Flexión ilustrativa: {s["angle"]:.0f}°',25,'#E6EFF2')
        tx(60,1010,'Modelo didáctico cualitativo · Sin fuerzas cuantificadas ni validación clínica',19,'#A9C0CF')
        # Parallel traction vectors, not a propagating force pulse. Offset anteriorly to remain visible.
        if s['activation']>.12 and t<3.8:
            for name in tendons:
                a,b,_=ft.tendon_endpoints(name,s);delta=np.array([.02,-.14,0]);arrow(b*.76+a*.24+delta,b*.26+a*.74+delta)
        return np.asarray(im).copy()
    return win,frame


def render(out,w=1920,h=1080):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);win,frame=create(w,h);tmp=out/'functional.tmp.mp4';dest=out/'functional.mp4';n=ft.DURATION*24
    p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','16','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
    try:
        for i in range(n):
            im=frame(i/24);p.stdin.write(im.tobytes())
            if i in (0,36,72,108,143):Image.fromarray(im).save(out/f'frame_{i:03}.png')
            if i%24==0:print('frame',i,flush=True)
        p.stdin.close()
        if p.wait():raise RuntimeError('encoder failed')
        v=bridge.video(tmp,n);assert (v['width'],v['height'])==(1920,1080);bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-f','null','-');tmp.rename(dest)
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
    files=[Path(__file__),ROOT/'models/functional_tissue.py',ROOT/'models/anatomy_detail.py',ROOT/'models/anatomy_engine.py',ROOT/'models/tissue_refinement.py',dest]
    m=dict(version='0.22.0-dev',frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,hashes={f.name:bridge.sha(f) for f in files},limitations=['Qualitative imposed muscle deformation; no calculated force or tissue physics.','Only distal quadriceps, simplified patellar trajectory and fixed flexion axis.','Silent resource, not a finished educational production.']);(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return m

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args();print(json.dumps(render(a.output,1280 if a.preview else 1920,720 if a.preview else 1080),indent=2))
