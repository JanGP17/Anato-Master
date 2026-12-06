"""Validate preservation in H264 streams with frame reordering. Not a semantic sync test."""
from fractions import Fraction
import argparse
import json, subprocess as sp

def packets(path, stream):
    return json.loads(sp.check_output(['ffprobe','-v','error','-select_streams',stream,'-show_packets','-show_data_hash','sha256','-show_entries','packet=pts,dts,duration,flags,data_hash','-of','json',str(path)]))['packets']

def verify(src,dst,intervals,step):
    n=len(src)
    if not n or len(dst)!=n: raise ValueError('Changed number of packets')
    if type(step) is not int or step<=0: raise ValueError('Invalid step')
    A={int(p['pts']):p for p in src}; B={int(p['pts']):p for p in dst}
    if len(A)!=n or len(B)!=n or set(A)!=set(range(0,n*step,step)) or set(A)!=set(B): raise ValueError('Nonmatching presentation timeline')
    last=0
    for a,b in intervals:
        if not (type(a) is int and type(b) is int and last<=a<b<=n):raise ValueError('Invalid interval')
        for i in [a]+([b] if b<n else []):
            if 'K' not in A[i*step]['flags'] or 'K' not in B[i*step]['flags']:raise ValueError('Not keyframe boundary')
        last=b
    count=0
    for t,p in A.items():
        q=B[t]
        if int(p['duration'])!=step or int(q['duration'])!=step:raise ValueError('Nonconstant duration')
        if not any(a*step<=t<b*step for a,b in intervals):
            if p!=q:raise ValueError(f'Outside edit changed: {t}')
            count+=1
    for seq in (src,dst):
        if any(int(b['dts'])<=int(a['dts']) for a,b in zip(seq,seq[1:])):raise ValueError('Nonmonotonic DTS')
    return count

def stream_info(path):
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    v=[s for s in streams if s['codec_type']=='video']; a=[s for s in streams if s['codec_type']=='audio']
    if len(v)!=1 or len(a)!=1: raise ValueError('Expected one video and one audio stream')
    fps=Fraction(v[0]['avg_frame_rate'])
    if (v[0]['width'],v[0]['height'])not in {(1920,1080),(1080,1920),(1080,2340),(1080,2400),(1080,1350),(1080,1440),(1080,1080),(1440,1080)} or fps not in (24,30,60) or Fraction(v[0]['r_frame_rate'])!=fps: raise ValueError('Expected supported native canvas / 24,30,60 CFR')
    return v[0],a[0]

def audit(src,dst,intervals):
    v1,a1=stream_info(src);v2,a2=stream_info(dst)
    for x,y,keys in [(v1,v2,('width','height','codec_name','pix_fmt','time_base','avg_frame_rate','r_frame_rate')),(a1,a2,('codec_name','time_base','sample_rate','channels'))]:
        for k in keys:
            if x[k]!=y[k]:raise ValueError(f'Stream parameter changed: {k}')
    step=(1/Fraction(v1['avg_frame_rate']))/Fraction(v1['time_base'])
    if step.denominator!=1:raise ValueError('Noninteger frame step')
    a,b=packets(src,'v:0'),packets(dst,'v:0');count=verify(a,b,intervals,int(step))
    if packets(src,'a:0')!=packets(dst,'a:0'):raise ValueError('Audio altered')
    sp.run(['ffmpeg','-v','error','-xerror','-threads','4','-i',str(dst),'-f','null','-'],check=True)
    return {'video_packets':len(b),'unchanged_packets':count,'audio_packets_identical':True,'exact_pts':True,'decoded_completely':True,'intervals':intervals,'limitation':'Packet equality is not semantic QA or proof of pixel equivalence at cut boundaries.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('candidate');p.add_argument('--intervals',required=True,help='JSON half-open presentation frame intervals');args=p.parse_args()
    print(json.dumps(audit(args.source,args.candidate,json.loads(args.intervals)),indent=2))
