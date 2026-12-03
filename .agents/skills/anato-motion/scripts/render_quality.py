"""Native FHD cinematic render with explicit quality preset and provenance."""
import argparse,json,subprocess,sys,time
from pathlib import Path
from PIL import Image
import bridge,cinematic
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'models'))
import render_engine as re


def create(raw, quality='studio'):
    p=re.preset(quality); w,h=p['size']
    person,group,frame=cinematic.create(raw,w,h)
    try: re.configure(person.renderer,person.window,quality)
    except Exception:
        person.close();raise
    return person,group,frame


def render(raw,out,quality='studio'):
    cinematic.validate(raw);p=re.preset(quality);w,h=p['size'];n=raw['seconds']*24
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    person,group,frame=create(raw,quality);tmp=out/'cinematic.tmp.mp4';clip=out/'cinematic.mp4';proc=None;started=time.monotonic()
    try:
        args=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an']
        if (w,h)!=(1920,1080):args+=['-vf','scale=1920:1080:flags=lanczos']
        args+=['-c:v','libx264','-threads','2','-preset','fast','-crf',str(p['crf']),'-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)]
        proc=subprocess.Popen(args,stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24)
            if im.shape!=(h,w,3):raise ValueError('Unexpected native frame')
            proc.stdin.write(im.tobytes())
            if i in (0,n//3,n//2,2*n//3,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
            if (i+1)%24==0:print(f'{i+1}/{n} frames',flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected output format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        person.close()
    files=[Path(__file__),Path(cinematic.__file__),*sorted((BASE/'models').glob('*.py')),clip]
    report=dict(version=re.VERSION,quality=quality,profile=raw,frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],fxaa=p['fxaa'],crf=p['crf'],upscaled=(w,h)!=(1920,1080),decoded=True,elapsed_seconds=round(time.monotonic()-started,2),status='REVISAR_ANTES_DE_VINCULAR',hashes={str(f.relative_to(BASE)) if f.is_relative_to(BASE) else f.name:bridge.sha(f) for f in files},limitations=['Same approximate anatomy and character geometry; no clinical validation.','Phong lighting and FXAA; no physical shadows, new textures or PBR materials.','Silent demonstration.'])
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);p.add_argument('--quality',choices=tuple(re.PRESETS),default='studio');a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output,a.quality),indent=2))
