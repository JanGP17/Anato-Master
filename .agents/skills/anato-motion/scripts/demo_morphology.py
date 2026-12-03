"""Compare three independently rendered alpha characters on a common FHD canvas."""
import argparse
from pathlib import Path
import bridge


def compare(inputs,out,frames=48):
    inputs=list(map(Path,inputs));out=Path(out)
    if len(inputs)!=3:raise ValueError('Three inputs required')
    if out.exists():raise FileExistsError(out)
    for f in inputs:bridge.check_alpha(f,bridge.video(f,frames),frames)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    filters=';'.join(f'[{i}:v]format=rgba,scale=640:640,setsar=1[c{i}]' for i in range(3))
    filters+=';color=c=0x1A2939:s=1920x1080:r=24[bg];[bg][c0]overlay=0:200:format=auto:repeatlast=0[a];[a][c1]overlay=640:200:format=auto:repeatlast=0[b];[b][c2]overlay=1280:200:format=auto:repeatlast=0,'
    filters+=f"drawtext=fontfile={font}:text='ANATO MOTION  /  MORFOLOGIAS':fontsize=38:fontcolor=white:x=64:y=64,"
    for i,label in enumerate(('ADULTO DELGADO','ADULTO ATLETICO','ADULTO MAYOR')):
        filters+=f"drawtext=fontfile={font}:text='{label}':fontsize=30:fontcolor=0xDBE9F2:x={640*i}+(640-tw)/2:y=895,"
    filters+='drawbox=x=639:y=168:w=2:h=800:color=0x465D72:t=fill,drawbox=x=1279:y=168:w=2:h=800:color=0x465D72:t=fill,format=yuv420p[v]'
    args=[]
    for f in inputs:args+=['-c:v','libvpx-vp9','-i',f]
    tmp=out.with_suffix('.tmp.mp4')
    bridge.run('ffmpeg','-v','error','-xerror','-nostdin','-filter_complex_threads','1',*args,'-filter_complex',filters,'-map','[v]','-frames:v',frames,'-an','-c:v','libx264','-threads','3','-preset','fast','-crf','15','-r','24','-video_track_timescale','24000',tmp)
    v=bridge.video(tmp,frames)
    if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected output format')
    bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('inputs',nargs=3);p.add_argument('output');p.add_argument('--frames',type=int,default=48);a=p.parse_args();compare(a.inputs,a.output,a.frames)
