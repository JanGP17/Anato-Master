"""Compose two verified square alpha animations side by side without stretching."""
import argparse
from pathlib import Path
import bridge


def compare(classic,refined,out,frames=72):
    classic,refined,out=map(Path,(classic,refined,out))
    if out.exists():raise FileExistsError(out)
    for f in (classic,refined):bridge.check_alpha(f,bridge.video(f,frames),frames)
    # libvpx decoder preserves alpha; same size and placement in each half.
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    filters=("[0:v]format=rgba,scale=900:900,setsar=1[a];[1:v]format=rgba,scale=900:900,setsar=1[b];"
             "color=c=0x192433:s=1920x1080:r=24[bg];[bg][a]overlay=30:125:format=auto:repeatlast=0[m];"
             "[m][b]overlay=990:125:format=auto:repeatlast=0," 
             "drawbox=x=959:y=88:w=2:h=915:color=0x5C7187:t=fill,"
             f"drawtext=fontfile={font}:text='MATERIAL ORIGINAL':fontsize=35:fontcolor=0xC7D7E3:x=290:y=48,"
             f"drawtext=fontfile={font}:text='MATERIAL STUDIO':fontsize=35:fontcolor=0xE6F3EF:x=1270:y=48,format=yuv420p[v]")
    tmp=out.with_suffix('.tmp.mp4')
    bridge.run('ffmpeg','-v','error','-xerror','-nostdin','-filter_complex_threads','1','-c:v','libvpx-vp9','-i',classic,'-c:v','libvpx-vp9','-i',refined,'-filter_complex',filters,'-map','[v]','-frames:v',frames,'-an','-c:v','libx264','-threads','3','-preset','fast','-crf','15','-r','24','-video_track_timescale','24000',tmp)
    v=bridge.video(tmp,frames)
    if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Output format')
    bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-')
    tmp.rename(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('classic');p.add_argument('refined');p.add_argument('out');p.add_argument('--frames',type=int,default=72);a=p.parse_args();compare(a.classic,a.refined,a.out,a.frames)
