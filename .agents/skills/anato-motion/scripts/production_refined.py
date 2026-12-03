"""Render context, camera approach and registered knee reveal in one VTK scene."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np
import character,bridge
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'models'))
import cinematic_engine as ce
import anatomy_detail as ae
import continuous_trial as ct
import didactic_overlay as do
import tissue_refinement as tr
from environment_detail import decorate
from environment_engine import build as environment
VERSION='0.21.0-dev'


def validate(raw):
    if not isinstance(raw,dict) or set(raw)-{'seconds','character','cues'} or not {'seconds','character'}<=set(raw) or type(raw['seconds']) is not int or not 5<=raw['seconds']<=18:raise ValueError('Expected 5–18 seconds and character profile')
    if not isinstance(raw['character'],dict) or set(raw['character'])-{'id','palette'}:raise ValueError('Only identity and palette overrides')
    return character.config(dict(raw['character'],seconds=6,size=720,camera='full',action='knee_discomfort',expression='neutral',detail='portrait'))


def create(raw,w=1920,h=1080):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image,ImageDraw,ImageFont
    c=validate(raw);cues=do.schedule(raw['cues'],raw['seconds']*24);person=character.create(c);ren,win=person.renderer,person.window;win.SetSize(w,h)
    win.SetMultiSamples(0);ren.SetUseFXAA(True);ren.SetUseDepthPeeling(1);ren.SetMaximumNumberOfPeels(40);ren.SetOcclusionRatio(.05)
    env=environment(ren,'clinic');decorate(ren,env,'clinic');ren.SetBackground(.035,.065,.10);ren.SetBackground2(.10,.19,.27);ren.GradientBackgroundOn()
    bones,bundles,pose=ae.build(ren);group=vtk.vtkAssembly()
    anatomical=list(bones.values())+[item[1][0] for strands in bundles.values() for item in strands]
    for a in anatomical:ren.RemoveActor(a);group.AddPart(a);a.GetProperty().SetAmbient(.38);a.GetProperty().SetDiffuse(.72)
    ren.AddActor(group)
    tendons={name:tr.build(ren,name) for name in tr.NAMES}
    for a,_ in tendons.values():ren.RemoveActor(a);group.AddPart(a)
    light=vtk.vtkLight();light.SetLightTypeToHeadlight();light.SetIntensity(0);ren.AddLight(light)
    col=vtk.vtkActorCollection();person.root.GetActors(col);col.InitTraversal();body=[col.GetNextActor() for _ in range(col.GetNumberOfItems())]
    env_base=[(a,a.GetProperty().GetOpacity(),a.GetVisibility()) for a in env.values()];body_base=[(a,a.GetProperty().GetOpacity(),a.GetVisibility()) for a in body]
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    last_pose=[None]
    def frame(t,labels=True):
        s=ct.state(t,raw['seconds'],raw.get('cues',[{'frame':round(raw['seconds']*.43*24)}])[0]['frame']/24-.15);pose_time=s['pose_time']
        if last_pose[0]!=pose_time:
            person.pose(pose_time,s['pose']);last_pose[0]=pose_time
        q=s['reveal'];light.SetIntensity(.55*q);env['contact_shade'].SetPosition(0,s['pose']['root_y'],-.226)
        layers=tr.visibility(q)
        for entries,opacity_factor in ((body_base,layers['body']),(env_base,layers['environment'])):
            for a,opacity,vis in entries:
                a.SetVisibility(vis and opacity_factor>.0001);a.GetProperty().SetOpacity(opacity*opacity_factor)
        group.SetVisibility(q>0.0001)
        m=vtk.vtkMatrix4x4();m.DeepCopy(s['matrix'].ravel());group.SetUserMatrix(m)
        # Model's deeper-plane settings are independent of the context fade.
        pose(dict(angle=s['angle'],reveal=0.0))
        visible,active,progress=do.status(cues,round(t*24))
        for name,a in bones.items():a.GetProperty().SetColor(*tr.highlight((.62,.25,.22) if name=='distal_quadriceps' else (.32,.70,.68) if 'meniscus' in name else (.88,.82,.70),bool(active and active['structure']==name)))
        for name,strands in bundles.items():
            for _,item in strands:item[0].GetProperty().SetColor(*((1.,.63,.16) if active and active['structure']==name else (.98,.78,.40) if name in ('quadriceps_tendon','patellar_ligament') else (.86,.76,.57) if name in ('mcl','lcl') else (.98,.68,.25) if name=='acl' else (.40,.66,.98)))
        for name,a in bones.items():
            a.GetProperty().SetOpacity(layers['anatomy'])
        for name,strands in bundles.items():
            for _,strand in strands:
                strand[0].SetVisibility(name not in tendons);strand[0].GetProperty().SetOpacity(layers['anatomy'])
        for name,(a,update) in tendons.items():
            update(s['angle']);a.GetProperty().SetOpacity(layers['anatomy']);a.GetProperty().SetColor(*tr.highlight((.92,.83,.70),bool(active and active['structure']==name)))
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetFocalPoint(*s['target']);cam.SetPosition(*s['position']);cam.SetParallelScale(s['scale']*(1+.025*q));cam.SetViewUp(0,0,1);cam.SetWindowCenter(-.28*(1-q)+.25*q,.015*q);ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
        if not labels:return im
        image=Image.fromarray(im);d=ImageDraw.Draw(image);z=w/960
        def pt(x,y):return (round(x*z),round(y*z))
        def tx(x,y,text,size,color,heavy=False):
            d.text(pt(x,y),text,font=ImageFont.truetype(bold if heavy else font,max(10,int(size*z))),fill=color,stroke_width=max(1,int(z)),stroke_fill='#101D2A')
        d.rounded_rectangle([pt(22,16),pt(405,75)],radius=round(9*z),fill='#122537')
        tx(34,23,'ANATO MOTION',11,'#B7D3E0',True);tx(34,38,'Mecanismo extensor',24,'#FFFFFF',True)
        d.rounded_rectangle([pt(618,505),pt(938,534)],radius=round(5*z),fill='#122537')
        tx(625,508,'Modelo didáctico 3D',10,'#DFE8EF');tx(625,520,'Revisión anatómica pendiente',10,'#DFE8EF')
        if q>.99 and visible:
            tx(618,101,'TRANSMISIÓN DE FUERZA',13,'#B7D3E0',True)
            for j,cue in enumerate(visible):
                yy=139+61*j;current=cue is active
                col='#FFE2A0' if current else '#E0EDF2'
                d.rounded_rectangle([pt(622,yy-5),pt(936,yy+42)],radius=round(7*z),fill='#20364A' if current else '#162839')
                d.ellipse([pt(633,yy+10),pt(642,yy+19)],fill='#FFC65A' if current else '#7EACB9')
                tx(650,yy+4,cue['term'].capitalize(),20 if current else 17,col,True)
                if current:
                    wpt=(s['matrix']@np.r_[tr.center(cue['structure'],s['angle']),1])[:3] if cue['structure'] in tr.NAMES else ct.world_anchor(cue['structure'],s);ren.SetWorldPoint(*wpt,1);ren.WorldToDisplay();x,y,_=ren.GetDisplayPoint();y=h-1-y
                    if 0<=x<w and 0<=y<h and x<610*z:
                        target=pt(622,yy+14);elbow=(610*z,y);route=do.prefix([(x,y),elbow,target],progress)
                        d.line(route,fill='#122537',width=max(4,int(6*z)),joint='curve')
                        d.line(route,fill='#FFE2A0',width=max(2,int(2.8*z)),joint='curve')
                        r=4*z;d.ellipse((x-r,y-r,x+r,y+r),fill='#FFD275',outline='#102030',width=max(1,int(z)))
        return np.asarray(image).copy()
    return person,group,frame


def render(raw,out):
    from PIL import Image
    validate(raw);out=Path(out);out.mkdir(parents=True,exist_ok=False);w,h=1920,1080;n=raw['seconds']*24;person,group,frame=create(raw,w,h);tmp=out/'cinematic.tmp.mp4';clip=out/'cinematic.mp4';proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);proc.stdin.write(im.tobytes())
            if i%24==0:print("frame",i,flush=True)
            if i in (0,n//3,n//2,2*n//3,n-1) or i in [c['frame']+4 for c in raw.get('cues',[])]:Image.fromarray(im).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected output format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        person.close()
    files=[Path(__file__),Path(character.__file__),*[BASE/'models'/x for x in ('cinematic_engine.py','continuous_trial.py','didactic_overlay.py','tissue_refinement.py','anatomy_detail.py','environment_detail.py','anatomy_engine.py','character_geometry.py','motion_engine.py','expression_engine.py','environment_engine.py')],clip]
    report=dict(version=VERSION,profile=raw,frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,status='REVISAR_ANTES_DE_VINCULAR',hashes={p.name:bridge.sha(p) for p in files},limitations=['Registered qualitative model, not a segmented anatomical body. Staggered environment/body/anatomy fade; not actual tissue dissection.','Simplified joint motion, no collision or physiological validation.','Silent source clip; narration is muxed by Anato Master. Extensor tendons use continuous illustrative surfaces; prior labels persist; one active leader is drawn from the projected model anchor. Anatomical accuracy requires human review.'])
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output),indent=2))
