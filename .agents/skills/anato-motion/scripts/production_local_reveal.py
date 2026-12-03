"""Shared-world localized clothing reveal, animated directly in VTK."""
import argparse,json,sys,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import character,bridge
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import local_reveal as lr
import anatomy_detail as detail
import anatomy_engine as base
import functional_tissue as ft
import fiber_engine as fe

def create(w=1280,h=720):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    person=character.create(dict(id='reveal_demo',seconds=6,size=720,camera='full',action='point',expression='neutral',detail='portrait'))
    ren,win=person.renderer,person.window;win.SetSize(w,h);win.SetMultiSamples(0);ren.SetUseFXAA(True);ren.SetBackground(.045,.08,.12);ren.SetBackground2(.13,.22,.28);ren.GradientBackgroundOn();ren.SetUseDepthPeeling(True);ren.SetMaximumNumberOfPeels(30);ren.SetOcclusionRatio(.05)
    leg=person.leg_actors[1];shell=base._actor(vtk.vtkPolyData(),leg.GetProperty().GetColor());shell.GetProperty().DeepCopy(leg.GetProperty());ren.AddActor(shell)
    bones,bundles,pose=detail.build(ren)
    paths=fe.fibre_paths(bones['distal_quadriceps'].GetMapper().GetInput()); muscle=ft.attach_muscle(bones['distal_quadriceps']);fibers,updates=fe.attach_paths(ren,paths,.010)
    tendons={n:ft.attach_tendon(ren,n) for n in ('quadriceps_tendon','patellar_ligament')}
    hidden=[s[0] for n in tendons for _,s in bundles[n]]
    anatomy=list(bones.values())+[s[0] for n,ss in bundles.items() if n not in tendons for _,s in ss]+fibers+[v[0] for v in tendons.values()]
    group=vtk.vtkAssembly()
    for a in anatomy:ren.RemoveActor(a);group.AddPart(a);a.GetProperty().SetAmbient(.40)
    ren.AddActor(group)
    floor=vtk.vtkCubeSource();floor.SetCenter(0,0,-.24);floor.SetXLength(8);floor.SetYLength(8);floor.SetZLength(.06);floor.Update();fa=base._actor(floor.GetOutput(),(.18,.25,.30));ren.AddActor(fa)
    fonts={};scale=w/1280
    def text(d,x,y,s,n,color='#E8F3F5',bold=False):
        key=(n,bold)
        if key not in fonts:fonts[key]=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',round(n*scale))
        d.text((round(x*scale),round(y*scale)),s,font=fonts[key],fill=color,stroke_width=1,stroke_fill='#101C26')
    def frame(t):
        s=lr.state(t);person.pose(t,s['pose']);q=s['reveal'];z=s['zoom'];k=s['knee'];poly=leg.GetMapper().GetInput()
        if q>1e-5:
            outside,inside=lr.split_mesh(poly,k);leg.GetMapper().SetInputData(outside);shell.GetMapper().SetInputData(inside);shell.SetVisibility(q<.999);shell.GetProperty().SetOpacity(1-q)
        else:shell.SetVisibility(False)
        group.SetVisibility(q>1e-5);m=vtk.vtkMatrix4x4();m.DeepCopy(s['matrix'].ravel());group.SetUserMatrix(m)
        pose(dict(angle=s['angle'],reveal=0.));muscle(s)
        for fn,p in zip(updates,paths):fn(ft.deform(p,s['activation']))
        for a,fn in tendons.values():fn(s)
        for a in hidden:a.SetVisibility(False)
        for a in anatomy:a.GetProperty().SetOpacity(q)
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();target=(1-z)*np.array([0,0,2.02])+z*(k+np.array([0,0,.19]));cam.SetFocalPoint(*target);cam.SetPosition(*(target+np.array([3.1,-10,1.3-.7*z])));cam.SetParallelScale(2.65*(1-z)+1.02*z);cam.SetViewUp(0,0,1);cam.SetWindowCenter(.20,0);ren.ResetCameraClippingRange();win.Render()
        f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy());d=ImageDraw.Draw(im)
        text(d,30,24,'ANATO MOTION  /  REVELADO LOCAL',17,'#A8D1DA',True);text(d,30,52,'Mecanismo extensor',31,bold=True)
        text(d,30,652,f'Flexión: {s["angle"]:.0f}°',24,'#FFD78C',True);text(d,30,686,'Ventana didáctica · modelo aproximado',16)
        if q>.92 and z>.8:
            p=ft.tendon_rings('quadriceps_tendon',s)[14];v=p[np.argmin(p[:,1])];world=(s['matrix']@np.r_[v,1])[:3];ren.SetWorldPoint(*world,1);ren.WorldToDisplay();x,y,_=ren.GetDisplayPoint();y=h-1-y
            if 0<x<w*.73 and 0<y<h:
                d.line([(x,y),(w*.73,y),(w*.75,h*.40)],fill='#FFE0A0',width=max(2,round(2*scale)));r=3*scale;d.ellipse((x-r,y-r,x+r,y+r),fill='#FFE0A0');text(d,970,278,'Tendón',23,'#FFE0A0',True);text(d,970,308,'cuadricipital',23,'#FFE0A0',True)
        return np.asarray(im).copy()
    return person,frame

def render(out,w=1280,h=720):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);person,frame=create(w,h);tmp=out/'tmp.mp4';dest=out/'reveal.mp4';n=144
    p=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
    try:
        for i in range(n):
            im=frame(i/24);p.stdin.write(im.tobytes())
            if i in (0,36,72,108,143):Image.fromarray(im).save(out/f'frame_{i:03}.png')
            if i%24==0:print(i,flush=True)
        p.stdin.close();assert p.wait()==0;bridge.video(tmp,n);bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-f','null','-');tmp.rename(dest)
    finally:
        if p.poll() is None:p.kill();p.wait()
        person.close()
    (out/'manifest.json').write_text(json.dumps(dict(version='0.24.0-dev',frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,sha256=bridge.sha(dest),limitations=['Anterior garment window, not segmented skin.','Approximate registration and simplified tissue geometry; no collision physics.','Silent clip.']),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--fhd',action='store_true');a=p.parse_args();render(a.output,1920 if a.fhd else 1280,1080 if a.fhd else 720)
