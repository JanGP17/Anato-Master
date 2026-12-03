"""Side-by-side live 3D character and functional anatomy sharing one timeline."""
import argparse,json,sys,subprocess,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import bridge,character
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import anatomy_detail as detail
import functional_tissue as ft
import fiber_engine as fe


def create(w=1280,h=720):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    config=character.config(dict(id='functional_demo',seconds=6,size=720,camera='full',action='point',expression='neutral',detail='portrait'))
    person=character.create(config);win=person.window;left=person.renderer;win.SetSize(w,h);win.SetMultiSamples(0);left.SetViewport(0,0,.38,1);left.SetBackground(.05,.09,.13);left.SetBackground2(.12,.20,.25);left.GradientBackgroundOn();left.SetUseFXAA(True)
    right=vtk.vtkRenderer();right.SetViewport(.38,0,1,1);right.SetBackground(.035,.06,.09);right.SetBackground2(.10,.17,.22);right.GradientBackgroundOn();right.SetUseFXAA(True);win.AddRenderer(right)
    for pos,intensity,col in [((4,-6,8),.95,(1,.95,.89)),((-6,-4,4),.55,(.82,.91,1)),((2,5,7),.65,(.96,.98,1))]:
        l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,.3);l.SetIntensity(intensity);l.SetColor(*col);right.AddLight(l)
    actors,bundles,pose=detail.build(right);m=actors['distal_quadriceps'];paths=fe.fibre_paths(m.GetMapper().GetInput());_,fupdate=fe.attach_paths(right,paths)
    muscle=ft.attach_muscle(m);tendons={n:ft.attach_tendon(right,n) for n in ('quadriceps_tendon','patellar_ligament')};tracks={}
    for n in tendons:
        for _,strand in bundles[n]:strand[0].SetVisibility(False)
        _,tracks[n]=fe.attach_paths(right,fe.tendon_paths(n,ft.state(0)),.008,(.76,.62,.44))
    for a in actors.values():a.GetProperty().SetAmbient(.36)
    # grounded floor, only in character viewport
    floor=vtk.vtkCubeSource();floor.SetCenter(0,0,-.21);floor.SetXLength(7);floor.SetYLength(7);floor.SetZLength(.06);floor.Update();mp=vtk.vtkPolyDataMapper();mp.SetInputConnection(floor.GetOutputPort());fa=vtk.vtkActor();fa.SetMapper(mp);fa.GetProperty().SetColor(.16,.23,.28);left.AddActor(fa)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans';scale=w/1920;fonts={}
    def font(n,b=False):
        k=(n,b)
        if k not in fonts:fonts[k]=ImageFont.truetype(fontpath+('-Bold' if b else '')+'.ttf',max(8,round(n*scale)))
        return fonts[k]
    def frame(t):
        s=ft.state(t);person.pose(t,fe.person_state(t));pose(dict(angle=s['angle'],reveal=0.));muscle(s)
        for update,p in zip(fupdate,paths):update(ft.deform(p,s['activation']))
        for name,(a,update) in tendons.items():
            update(s)
            for fn,p in zip(tracks[name],fe.tendon_paths(name,s)):fn(p)
        cam=left.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(3.15);cam.SetPosition(7,-11,3.4);cam.SetFocalPoint(0,0,2.10);cam.SetViewUp(0,0,1);left.ResetCameraClippingRange()
        cam=right.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(4.40);cam.SetPosition(3.5,-12,2.3);cam.SetFocalPoint(0,0,.3);cam.SetViewUp(0,0,1);cam.SetWindowCenter(.31,0);right.ResetCameraClippingRange();win.Render()
        f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy());d=ImageDraw.Draw(im)
        def pt(x,y):return (round(x*scale),round(y*scale))
        def text(x,y,txt,n,c='#F2F5F5',b=False):d.text(pt(x,y),txt,font=font(n,b),fill=c,stroke_width=max(1,round(scale)),stroke_fill='#0D1A24')
        d.line([pt(730,0),pt(730,1080)],fill='#45616D',width=max(1,round(2*scale)))
        text(38,28,'ACCIÓN CORPORAL',24,'#A9D2DC',True);text(38,68,'Flexión y extensión',36,b=True)
        text(38,940,f'Flexión de rodilla: {s["angle"]:.0f}°',29,'#FFD584',True)
        text(38,985,'Movimiento coordinado · pies fijos',21,'#B8CFD7')
        text(765,28,'MECANISMO EXTENSOR',24,'#A9D2DC',True);text(765,68,'Fibras y tendones',36,b=True)
        def project(p):
            right.SetWorldPoint(*p,1);right.WorldToDisplay();x,y,_=right.GetDisplayPoint();return x,h-1-y
        def callout(p,y,label):
            a=project(p);b=pt(1460,y+12);mid=pt(1420,y+12);d.line([a,(mid[0],a[1]),mid,b],fill='#E7C387',width=max(1,round(2.5*scale)));r=4*scale;d.ellipse((a[0]-r,a[1]-r,a[0]+r,a[1]+r),fill='#FFE0A0');text(1470,y,label,23,'#F5E5C5',True)
        callout(ft.deform(paths[len(paths)//2][len(paths[0])//3],s['activation']),290,'Fibras musculares')
        p=fe.tendon_paths('quadriceps_tendon',s)[3];callout(p[len(p)//2],460,'Tendón cuadricipital')
        p=fe.tendon_paths('patellar_ligament',s)[3];callout(p[len(p)//2],640,'Ligamento patelar')
        text(765,1010,'Modelo cualitativo · sin simulación de fuerzas ni validación clínica',19,'#B8CFD7')
        return np.asarray(im).copy()
    return person,frame


def render(out,w,h):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);person,frame=create(w,h);tmp=out/'tmp.mp4';dest=out/'fibers.mp4';n=144
    p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
    try:
        for i in range(n):
            im=frame(i/24);p.stdin.write(im.tobytes());
            if i in (0,36,72,108,143):Image.fromarray(im).save(out/f'frame_{i:03}.png')
            if i%24==0:print('frame',i,flush=True)
        p.stdin.close();assert p.wait()==0;bridge.video(tmp,n);bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-f','null','-');tmp.rename(dest)
    finally:
        if p.poll() is None:p.kill();p.wait()
        person.close()
    files=[Path(__file__),ROOT/'models/fiber_engine.py',ROOT/'models/functional_tissue.py',dest];report=dict(version='0.23.0-dev',frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,hashes={f.name:bridge.sha(f) for f in files},limitations=['Surface traces are illustrative, not histological fibers.','Side-by-side synchronized angles, not patient-specific registration or contact physics.','Silent resource.']);(out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--native-fhd',action='store_true');a=p.parse_args();print(json.dumps(render(a.output,1920 if a.native_fhd else 1280,1080 if a.native_fhd else 720),indent=2))
