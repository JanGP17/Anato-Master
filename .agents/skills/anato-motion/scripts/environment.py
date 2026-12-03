"""Render a self-contained 3D context without external video or image generation."""
import argparse,json,subprocess,sys
from pathlib import Path
import character,bridge
sys.path.insert(0,str(character.MODEL_DIR))
from environment_engine import PRESETS, build
from motion_engine import sample,ACTIONS
VERSION='0.5.0-dev'


def validate(raw):
    if not isinstance(raw,dict) or set(raw)!={'environment','character'} or raw['environment'] not in PRESETS:
        raise ValueError('Invalid environment profile')
    c=character.config(raw['character'])
    if c['camera']!='full': raise ValueError('Context requires full body framing')
    if c['action'] in ('sit','stand','sit_stand') and raw['environment']=='court': raise ValueError('Seated action requires a suitable interior')
    return raw['environment'],c


def create(raw,width=1280,height=720):
    preset,c=validate(raw)
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    scene=character.create(c); win=scene.window; ren=scene.renderer
    win.SetSize(width,height); actors=build(ren,preset)
    def frame(t):
        scene.pose(t); cam=ren.GetActiveCamera(); cam.ParallelProjectionOn(); cam.SetParallelScale(3.35 if preset=='court' else 3.15)
        y=sample(c['action'],c['seconds'],t)['root_y'] if c['action'] in ACTIONS else 0.
        actors['contact_shade'].SetPosition(0,y,-.226)
        cam.SetFocalPoint(0,.4+y*.35,2.45); cam.SetPosition(7.1,-12+y*.35,5.25); cam.SetViewUp(0,0,1); ren.ResetCameraClippingRange()
        win.Render(); f=vtk.vtkWindowToImageFilter(); f.SetInput(win); f.SetInputBufferTypeToRGB(); f.ReadFrontBufferOff(); f.Update()
        return vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(height,width,3)[::-1].copy()
    return scene,actors,frame


def render(raw,out):
    preset,c=validate(raw); out=Path(out); out.mkdir(parents=True,exist_ok=False)
    from PIL import Image
    width,height=1280,720; n=c['seconds']*24; clip=out/'context.mp4'; tmp=out/'context.tmp.mp4'; scene,actors,frame=create(raw,width,height)
    proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24); proc.stdin.write(im.tobytes())
            if i in (0,n//2,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected output format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        scene.close()
    files=[Path(__file__),Path(character.__file__),*[character.MODEL_DIR/f for f in ('environment_engine.py','character_geometry.py','motion_engine.py','expression_engine.py')],clip]
    report=dict(version=VERSION,profile=raw,frames=n,fps=24,native_size=[width,height],output_size=[1920,1080],actors=sorted(actors),decoded=True,hashes={p.name:bridge.sha(p) for p in files},status='REVISAR_ANTES_DE_VINCULAR')
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n'); return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output),indent=2))
