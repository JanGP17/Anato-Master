"""Shared-world clinician and seated patient choreography, offline VTK."""
import argparse,json,subprocess,sys
from pathlib import Path
import character,bridge
sys.path.insert(0,str(character.MODEL_DIR))
from character_geometry import build as model
from environment_engine import build as environment
from interaction_engine import choreography,PATIENT_ORIGIN,CLINICIAN_ORIGIN,CLINICIAN_YAW
VERSION='0.6.0-dev'


def validate(raw):
    if not isinstance(raw,dict) or set(raw)!={'seconds','patient','clinician'}:raise ValueError('Invalid interaction profile')
    n=raw['seconds']
    if type(n) is not int or not 3<=n<=8:raise ValueError('Duration must be 3–8 seconds')
    if not all(isinstance(raw[k],dict) and set(raw[k])<={'id','palette'} for k in ('patient','clinician')):raise ValueError('Only identity and palette overrides are supported')
    p=character.config(dict(raw['patient'],seconds=n,size=720,camera='full',action='sit',expression='neutral'))
    c=character.config(dict(raw['clinician'],seconds=n,size=720,camera='full',action='point',expression='friendly'))
    if p['id']==c['id']:raise ValueError('Distinct actor IDs required')
    return p,c


def create(raw,width=960,height=540):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    p,c=validate(raw); patient=model(p); ren,win=patient.renderer,patient.window
    clinician=model(c,(ren,win)); win.SetSize(width,height)
    patient.root.SetPosition(*PATIENT_ORIGIN); clinician.root.SetPosition(*CLINICIAN_ORIGIN);clinician.root.SetOrientation(0,0,CLINICIAN_YAW)
    env=environment(ren,'clinic');env['contact_shade'].SetPosition(*PATIENT_ORIGIN[:2],-.226)
    def frame(t):
        ps,cs,meta=choreography(raw['seconds'],t);patient.pose(t,ps);clinician.pose(t,cs)
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(2.94);cam.SetFocalPoint(-.1,.25,2.35);cam.SetPosition(-2.4,-12,4.1);cam.SetViewUp(0,0,1);ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update()
        return vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(height,width,3)[::-1].copy()
    return patient,clinician,env,frame


def render(raw,out):
    validate(raw);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    from PIL import Image
    w,h=960,540;n=raw['seconds']*24;tmp=out/'context.tmp.mp4';clip=out/'context.mp4';p,c,env,frame=create(raw,w,h);proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);proc.stdin.write(im.tobytes())
            if i in (0,n//2,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        c.close();p.close()
    files=[Path(__file__),Path(character.__file__),*[character.MODEL_DIR/f for f in ('interaction_engine.py','environment_engine.py','character_geometry.py','motion_engine.py','expression_engine.py')],clip]
    report=dict(version=VERSION,profile=raw,frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,status='REVISAR_ANTES_DE_VINCULAR',hashes={x.name:bridge.sha(x) for x in files},limitations=['Qualitative choreography; no force, collision or validated examination.','No narration.'])
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('profile',type=Path);a.add_argument('output',type=Path);args=a.parse_args();print(json.dumps(render(json.loads(args.profile.read_text()),args.output),indent=2))
