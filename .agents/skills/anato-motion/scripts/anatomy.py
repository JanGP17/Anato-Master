"""Offline render of a reusable procedural knee scene, qualitative only."""
import argparse,json,math,subprocess,sys
from pathlib import Path
import numpy as np
import bridge
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'models'))
import anatomy_engine as ae
VERSION='0.7.0-dev'
REFERENCES=['https://www.ncbi.nlm.nih.gov/books/NBK500017/','https://www.ncbi.nlm.nih.gov/books/NBK519534/']


def validate(raw):
    if not isinstance(raw,dict) or set(raw)!={'model','seconds'} or raw['model']!='knee' or type(raw['seconds']) is not int or not 4<=raw['seconds']<=10:raise ValueError('Knee profile requires 4–10 integer seconds')
    return raw.copy()


def create(raw,w=1280,h=720):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image,ImageDraw,ImageFont
    c=validate(raw);ren=vtk.vtkRenderer();ren.SetBackground(.035,.063,.10);ren.SetBackground2(.09,.16,.23);ren.GradientBackgroundOn();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetMultiSamples(4);win.SetSize(w,h);win.AddRenderer(ren)
    ren.SetUseDepthPeeling(0);ren.SetMaximumNumberOfPeels(40);win.SetAlphaBitPlanes(1)
    for p,intensity,color in [((4,-6,8),.85,(1,.95,.85)),((-6,-3,4),.45,(.65,.82,1)),((2,5,7),.7,(.9,.95,1))]:
        l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*p);l.SetFocalPoint(0,0,.3);l.SetIntensity(intensity);l.SetColor(*color);ren.AddLight(l)
    actors,bundles,pose=ae.build(ren)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    def frame(t,labels=True):
        state=ae.sample(t,c['seconds']);pose(state);a=math.radians(state['orbit']);cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(4.02);cam.SetFocalPoint(0,0,.25);cam.SetPosition(12*math.sin(a),-12*math.cos(a),3.8);cam.SetViewUp(0,0,1);cam.SetWindowCenter(-.31,0);ren.ResetCameraClippingRange();win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
        if not labels:return im
        image=Image.fromarray(im);d=ImageDraw.Draw(image);s=w/1280
        def txt(x,y,text,size,color,heavy=False):d.text((int(x*s),int(y*s)),text,font=ImageFont.truetype(bold if heavy else font,max(10,int(size*s))),fill=color)
        txt(42,38,'ANATO MOTION  /  ANATOMY ENGINE',16,'#9FC8D9',True);txt(42,80,'RODILLA',45,'#F6F3EB',True);txt(44,142,'Flexión y extensión',25,'#BFE4E4');d.line((44*s,192*s,340*s,192*s),fill='#41667D',width=max(1,int(2*s)))
        txt(44,220,'Vista anatómica cualitativa',18,'#A7C2D2')
        for i,(name,color) in enumerate([('Fémur · tibia · fíbula','#E8D4B0'),('Meniscos','#4ABAB8'),('Ligamento cruzado anterior','#FAB240'),('Ligamento cruzado posterior','#669EFA'),('Mecanismo extensor','#EAC088')]):
            yy=278+i*45;d.ellipse((44*s, (yy+5)*s,58*s,(yy+19)*s),fill=color);txt(72,yy,name,17,'#EFF4F6')
        phase='EXTENSIÓN' if state['angle']<4 else ('FLEXIÓN' if t/c['seconds']<.76 else 'RETORNO A EXTENSIÓN');txt(44,548,phase,22,'#F5C17D',True)
        txt(44,588,'Movimiento ilustrativo; sin física validada.',15,'#B0C3D0');
        if state['reveal']>.3:txt(44,616,'Planos profundos visibles por transparencia.',15,'#B0C3D0')
        txt(44,670,'Referencias: StatPearls · Knee / Knee Patella',13,'#9EB7C7')
        return np.asarray(image).copy()
    return win,actors,bundles,frame


def render(raw,out):
    from PIL import Image
    c=validate(raw);out=Path(out);out.mkdir(parents=True,exist_ok=False);w,h=1280,720;n=c['seconds']*24;win,actors,bundles,frame=create(c,w,h);tmp=out/'anatomy.tmp.mp4';clip=out/'anatomy.mp4';proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);proc.stdin.write(im.tobytes());
            if i in (0,n//2,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoder failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected format')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        win.Finalize()
    files=[Path(__file__),BASE/'models/anatomy_engine.py',clip]
    report=dict(version=VERSION,profile=c,frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,status='REVISAR_ANTES_DE_VINCULAR',structures=list(ae.STRUCTURES),references=REFERENCES,hashes={p.name:bridge.sha(p) for p in files},limitations=['Own approximate geometry; not patient-derived.','Simplified single-axis rotation; no measured strain, collision or clinical validation.','No narration.'])
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output),indent=2))
