"""Render context, camera approach and registered knee reveal in one VTK scene."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np
import character,bridge
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'models'))
import cinematic_engine as ce
import anatomy_engine as ae
from environment_engine import build as environment
VERSION=ce.VERSION


def validate(raw):
    if not isinstance(raw,dict) or set(raw)!={'seconds','character'} or type(raw['seconds']) is not int or not 5<=raw['seconds']<=10:raise ValueError('Expected 5–10 seconds and character profile')
    if not isinstance(raw['character'],dict) or set(raw['character'])-{'id','palette'}:raise ValueError('Only identity and palette overrides')
    return character.config(dict(raw['character'],seconds=raw['seconds'],size=720,camera='full',action='knee_discomfort',expression='pain'))


def create(raw,w=960,h=540):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image,ImageDraw,ImageFont
    c=validate(raw);person=character.create(c);ren,win=person.renderer,person.window;win.SetSize(w,h)
    win.SetMultiSamples(0);ren.SetUseDepthPeeling(1);ren.SetMaximumNumberOfPeels(40);ren.SetOcclusionRatio(.05)
    env=environment(ren,'home');ren.SetBackground(.035,.065,.10);ren.SetBackground2(.10,.19,.27);ren.GradientBackgroundOn()
    bones,bundles,pose=ae.build(ren);group=vtk.vtkAssembly()
    anatomical=list(bones.values())+[item[1][0] for strands in bundles.values() for item in strands]
    for a in anatomical:ren.RemoveActor(a);group.AddPart(a)
    ren.AddActor(group)
    col=vtk.vtkActorCollection();person.root.GetActors(col);col.InitTraversal();body=[col.GetNextActor() for _ in range(col.GetNumberOfItems())]
    env_base=[(a,a.GetProperty().GetOpacity()) for a in env.values()];body_base=[(a,a.GetProperty().GetOpacity()) for a in body]
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    last_pose=[None]
    def frame(t,labels=True):
        s=ce.state(t,raw['seconds']);pose_time=min(t,raw['seconds']*.50/1.65)
        if last_pose[0]!=pose_time:
            person.pose(pose_time,s['pose']);last_pose[0]=pose_time
        q=s['reveal'];env['contact_shade'].SetPosition(0,s['pose']['root_y'],-.226)
        for a,opacity in body_base+env_base:
            a.SetVisibility(q<.9999);a.GetProperty().SetOpacity(opacity*(1-q))
        group.SetVisibility(q>0.0001)
        m=vtk.vtkMatrix4x4();m.DeepCopy(s['matrix'].ravel());group.SetUserMatrix(m)
        # Model's deeper-plane settings are independent of the context fade.
        pose(dict(angle=s['angle'],reveal=s['deep']))
        for name,a in bones.items():
            a.GetProperty().SetOpacity(a.GetProperty().GetOpacity()*q if name in ('femur','patella') else q)
        for strands in bundles.values():
            for _,strand in strands:
                prop=strand[0].GetProperty();prop.SetOpacity(prop.GetOpacity()*q)
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetFocalPoint(*s['target']);cam.SetPosition(*s['position']);cam.SetParallelScale(s['scale']);cam.SetViewUp(0,0,1);cam.SetWindowCenter(0,0);ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
        if not labels:return im
        image=Image.fromarray(im);d=ImageDraw.Draw(image);z=w/960
        def tx(x,y,text,size,color,heavy=False):d.text((int(x*z),int(y*z)),text,font=ImageFont.truetype(bold if heavy else font,max(10,int(size*z))),fill=color,stroke_width=max(1,int(z)),stroke_fill='#132330')
        titles={'context':'Molestia de rodilla','focus':'Acercamiento a la articulación','reveal':'Revelado anatómico','mechanism':'Flexión y extensión'}
        tx(28,20,'ANATO MOTION  /  CINEMATIC ENGINE',12,'#D4E6ED',True);tx(28,45,titles[s['phase']],24,'#FFFFFF',True)
        if s['phase']=='mechanism':
            for i,(name,color) in enumerate([('Ligamento cruzado anterior','#FAB240'),('Ligamento cruzado posterior','#669EFA'),('Meniscos','#4ABAB8')]):
                tx(28,400+i*26,name,14,color,True)
        tx(28,510,'Demostración cualitativa · geometría propia no validada',12,'#DFE8EF')
        return np.asarray(image).copy()
    return person,group,frame


def render(raw,out):
    from PIL import Image
    validate(raw);out=Path(out);out.mkdir(parents=True,exist_ok=False);w,h=960,540;n=raw['seconds']*24;person,group,frame=create(raw,w,h);tmp=out/'cinematic.tmp.mp4';clip=out/'cinematic.mp4';proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);proc.stdin.write(im.tobytes())
            if i in (0,n//3,n//2,2*n//3,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected output format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        person.close()
    files=[Path(__file__),Path(character.__file__),*[BASE/'models'/x for x in ('cinematic_engine.py','anatomy_engine.py','character_geometry.py','motion_engine.py','expression_engine.py','environment_engine.py')],clip]
    report=dict(version=VERSION,profile=raw,frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,status='REVISAR_ANTES_DE_VINCULAR',hashes={p.name:bridge.sha(p) for p in files},limitations=['Registered qualitative model, not a segmented anatomical body. Context fades as the model appears.','Simplified joint motion, no collision or physiological validation.','Silent demonstration.'])
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output),indent=2))
