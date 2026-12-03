"""Render opt-in studio environments with the original character and camera."""
import argparse,json,subprocess,sys
from pathlib import Path
import environment,bridge,character
sys.path.insert(0,str(character.MODEL_DIR))
from environment_detail import decorate,STYLES


def validate(raw):
    if not isinstance(raw,dict) or set(raw)!={'environment','character','style'} or raw['style'] not in STYLES:raise ValueError('Invalid studio context profile')
    preset,c=environment.validate({k:raw[k] for k in ('environment','character')})
    if c['morphology']!='standard' or c['motion_style']!='classic':raise ValueError('Context contact calibration requires standard morphology and classic motion')
    return preset,c,raw['style']


def create(raw,width=960,height=540):
    preset,c,style=validate(raw)
    scene,actors,frame=environment.create({k:raw[k] for k in ('environment','character')},width,height)
    try:
        if style=='studio':decorate(scene.renderer,actors,preset)
        return scene,actors,frame
    except BaseException:
        scene.close();raise


def render(raw,out,width=960,height=540):
    from PIL import Image
    _,c,_=validate(raw)
    if (width,height) not in ((960,540),(1920,1080)):raise ValueError('Unsupported render size')
    out=Path(out);out.mkdir(parents=True,exist_ok=False);n=c['seconds']*24
    scene,actors,frame=create(raw,width,height);tmp=out/'context.tmp.mp4';clip=out/'context.mp4';proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);proc.stdin.write(im.tobytes())
            if i in (0,n//2,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Wrong output format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        scene.close()
    files=[Path(__file__),Path(environment.__file__),Path(character.__file__),*sorted(character.MODEL_DIR.glob('*.py')),clip]
    report=dict(version='0.16.0-dev',profile=raw,frames=n,fps=24,native_size=[width,height],output_size=[1920,1080],actors=sorted(actors),decoded=True,hashes={p.name:bridge.sha(p) for p in files},status='REVISAR_ANTES_DE_VINCULAR')
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);p.add_argument('--fhd',action='store_true');a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output,*( (1920,1080) if a.fhd else (960,540))),indent=2))
