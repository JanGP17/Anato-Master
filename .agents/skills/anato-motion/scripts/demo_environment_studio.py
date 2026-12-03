"""Assemble the three verified studio contexts and the matched clinic comparison."""
import argparse
from pathlib import Path
import bridge


def assemble(root):
    root=Path(root).resolve(); names=('classic_clinic_v016','studio_clinic','studio_home','studio_court')
    for name in names:
        f=root/name/'context.mp4';v=bridge.video(f,48)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Incompatible context clip')
    comparison=root/'clinic_comparison.mp4'; sequence=root/'Anato_Motion_Environment_v016.mp4'; concat=root/'concat.txt'
    if any(p.exists() for p in (comparison,sequence,concat)):raise FileExistsError('Preserve prior outputs')
    filters='[0:v]scale=960:540[a];[1:v]scale=960:540[b];[a][b]hstack,pad=1920:1080:0:270:color=0x111e29[v]'
    bridge.run('ffmpeg','-v','error','-i',root/names[0]/'context.mp4','-i',root/names[1]/'context.mp4','-filter_complex',filters,'-map','[v]','-an','-c:v','libx264','-threads','3','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',comparison)
    concat.write_text(''.join(f"file '{n}/context.mp4'\n" for n in names[1:]))
    bridge.run('ffmpeg','-v','error','-f','concat','-safe','1','-i',concat,'-c','copy','-movflags','+faststart',sequence)
    for f,n in [(comparison,48),(sequence,144)]:
        bridge.video(f,n);bridge.run('ffmpeg','-v','error','-xerror','-i',f,'-map','0:v:0','-f','null','-')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root');assemble(p.parse_args().root)
