"""Offline comparison render for the opt-in detailed qualitative knee."""
import argparse,json,math,subprocess,sys
from pathlib import Path
import numpy as np
import bridge
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'models'))
import anatomy_engine as classic
import anatomy_detail as detail
REFERENCES=['https://www.ncbi.nlm.nih.gov/books/NBK500017/','https://www.ncbi.nlm.nih.gov/books/NBK570163/','https://pmc.ncbi.nlm.nih.gov/articles/PMC9463428/']

def validate(raw):
    if not isinstance(raw,dict) or set(raw)!={'model','seconds','detail'} or raw['model']!='knee' or raw['detail'] not in ('classic','studio') or type(raw['seconds']) is not int or not 3<=raw['seconds']<=10:raise ValueError('Invalid anatomy studio profile')
    return raw.copy()

def create(raw,w=1280,h=720):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image,ImageDraw,ImageFont
    c=validate(raw);model=detail if c['detail']=='studio' else classic
    ren=vtk.vtkRenderer();ren.SetBackground(.04,.065,.10);ren.SetBackground2(.12,.18,.24);ren.GradientBackgroundOn();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(w,h);win.SetMultiSamples(4);win.AddRenderer(ren)
    for p,i,col in [((4,-6,8),.83,(1,.96,.91)),((-6,-3,4),.47,(.77,.87,1)),((2,5,7),.65,(.92,.97,1))]:
        l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*p);l.SetFocalPoint(0,0,.3);l.SetIntensity(i);l.SetColor(*col);ren.AddLight(l)
    headlight=vtk.vtkLight();headlight.SetLightTypeToHeadlight();headlight.SetIntensity(.45);ren.AddLight(headlight)
    actors,bundles,pose=model.build(ren)
    s=w/1280;fonts={}
    def font(size,bold=False):
        key=(size,bold)
        if key not in fonts:fonts[key]=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',round(size*s))
        return fonts[key]
    def frame(t,labels=True):
        state=classic.sample(t,c['seconds']);pose(state);u=t/c['seconds'];a=math.radians(-40+94*classic.ease(u));cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(4.05);cam.SetFocalPoint(0,0,.27);cam.SetPosition(12*math.sin(a),-12*math.cos(a),2.7);cam.SetViewUp(0,0,1);cam.SetWindowCenter(-.26,0);ren.ResetCameraClippingRange();win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
        if not labels:return im
        img=Image.fromarray(im);d=ImageDraw.Draw(img)
        def txt(x,y,text,size,col,bold=False):d.text((round(x*s),round(y*s)),text,font=font(size,bold),fill=col)
        txt(40,35,'ANATO MOTION  /  ANATOMY ENGINE',16,'#9FC8D9',True);txt(40,76,'RODILLA',44,'#F6F3EB',True);txt(42,137,'Flexión y extensión',24,'#BFE4E4');d.line((42*s,184*s,368*s,184*s),fill='#41667D',width=max(1,round(2*s)))
        txt(42,207,'V0.17 · ESTUDIO' if c['detail']=='studio' else 'V0.7 · MODELO ORIGINAL',18,'#A7C2D2',True)
        items=[('Huesos','#E0D1B3'),('Meniscos','#52B2AE'),('Cruzado anterior','#FAB240'),('Cruzado posterior','#669EFA'),('Mecanismo extensor','#EAC088')]
        if c['detail']=='studio':items += [('Colaterales','#DCC291'),('Cuádriceps distal','#BB5B50')]
        for i,(name,col) in enumerate(items):
            yy=252+i*37;d.ellipse((42*s,(yy+5)*s,55*s,(yy+18)*s),fill=col);txt(68,yy,name,19,'#EFF4F6')
        txt(42,553,'EXTENSIÓN' if state['angle']<4 else 'FLEXIÓN',23,'#F5C17D',True);txt(42,593,'Modelo didáctico cualitativo',16,'#B0C3D0');txt(42,672,'Referencias: StatPearls · Knee; Knee (NCBI); Review of Meniscus Anatomy and Biomechanics',12,'#9EB7C7')
        return np.asarray(img).copy()
    return win,actors,bundles,frame

def render(raw,out,w=1920,h=1080):
    from PIL import Image
    c=validate(raw);out=Path(out);out.mkdir(parents=True,exist_ok=False);n=c['seconds']*24;win,actors,bundles,frame=create(c,w,h);tmp=out/'tmp.mp4';clip=out/'anatomy.mp4';proc=None
    try:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-pix_fmt','yuv420p','-video_track_timescale','24000',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);proc.stdin.write(im.tobytes())
            if i in (0,n//2,n-1):Image.fromarray(im).save(out/f'frame_{i:03}.png')
            if i%24==0:print('frame',i,flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoder failed')
        v=bridge.video(tmp,n)
        if (v['width'],v['height'],v['codec_name'])!=(1920,1080,'h264'):raise ValueError('Unexpected output')
        bridge.run('ffmpeg','-v','error','-xerror','-i',tmp,'-map','0:v:0','-f','null','-');tmp.rename(clip)
    finally:
        if proc is not None and proc.poll() is None:proc.kill();proc.wait()
        win.Finalize()
    files=[Path(__file__),BASE/'models/anatomy_detail.py',BASE/'models/anatomy_engine.py',clip]
    report=dict(version='0.17.0-dev',profile=c,frames=n,fps=24,native_size=[w,h],output_size=[1920,1080],decoded=True,structures=list(actors)+list(bundles),references=REFERENCES,hashes={p.name:bridge.sha(p) for p in files},status='REVISAR_ANTES_DE_VINCULAR',limitations=['Approximate model coordinates; no patient geometry or medical validation.','No collision, contact, quantified deformation or muscle contraction.'])
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',type=Path);p.add_argument('output',type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args();print(json.dumps(render(json.loads(a.profile.read_text()),a.output,960 if a.preview else 1920,540 if a.preview else 1080),indent=2))
