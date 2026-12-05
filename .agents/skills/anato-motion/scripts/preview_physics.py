"""Native FHD paired physics experiment, slowed playback of identical initial conditions."""
import argparse,sys,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import physics_engine as e
import vtk
from vtk.util.numpy_support import vtk_to_numpy
W,H=1920,1080; FPS=24; N=240; COLORS=((.22,.81,.73),(.97,.55,.20),(.53,.66,.95))
def actor(ren,center,size,color,kind='box',opacity=1.):
    if kind=='sphere':
        src=vtk.vtkSphereSource();src.SetRadius(1);src.SetThetaResolution(48);src.SetPhiResolution(32)
    else:src=vtk.vtkCubeSource()
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(src.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mapper);a.SetPosition(*center);a.SetScale(*size);pr=a.GetProperty();pr.SetColor(*color);pr.SetAmbient(.23);pr.SetDiffuse(.77);pr.SetSpecular(.30 if kind=='sphere' else .05);pr.SetSpecularPower(30);pr.SetOpacity(opacity);ren.AddActor(a);return a

def create():
    physical,vel,events=e.simulate();free,_,_=e.simulate(False);win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(4);slots=[]
    for j,rect in enumerate(((0,.18,.496,.83),(.504,.18,1,.83))):
        ren=vtk.vtkRenderer();ren.SetViewport(*rect);ren.SetBackground(.055,.085,.12);ren.SetBackground2(.17,.25,.31);ren.GradientBackgroundOn();ren.AutomaticLightCreationOff();win.AddRenderer(ren)
        for pos,c,power in [((-3,-4,5),(1,.92,.82),.9),((3,-2,3),(.73,.87,1),.55),((1,3,4),(.9,1,1),.45)]:
            l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,.8);l.SetColor(*c);l.SetIntensity(power);ren.AddLight(l)
        actor(ren,(0,0,-.04),(3.6,2.2,.08),(.23,.31,.35),opacity=.42 if j==0 else 1)
        for c,h in e.BOXES:actor(ren,c,2*h,(.36,.47,.53),opacity=.38 if j==0 else 1)
        for x in (-.75,.75):
            for y in (-.43,.43):actor(ren,(x,y,.34),(.065,.065,.68),(.24,.33,.38),opacity=.4 if j==0 else 1)
        balls=[actor(ren,e.P0[i],(r,r,r),COLORS[i],'sphere') for i,r in enumerate(e.R)]
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetFocalPoint(-.12,0,.92);cam.SetPosition(2.5,-6.5,3.15);cam.SetViewUp(0,0,1);cam.SetParallelScale(1.43);ren.ResetCameraClippingRange();slots.append(balls)
    fd='/usr/share/fonts/truetype/dejavu/';title=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',47);head=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',30);small=ImageFont.truetype(fd+'DejaVuSans.ttf',25);metric=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',34)
    def frame(n):
        t=n/FPS;sim=min(2.4,t*.24);idx=min(int(sim*e.HZ),len(physical)-1)
        for j,balls in enumerate(slots):
            pts=e.sample(free if j==0 else physical,sim)
            for i,a in enumerate(balls):a.SetPosition(*pts[i]);a.SetVisibility(bool(pts[i,2]>-.6))
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy());d=ImageDraw.Draw(im)
        d.rectangle((0,0,W,182),fill='#0c1723');d.text((48,24),'ANATO MOTION  /  FÍSICA Y COLISIONES',font=title,fill='#f2f7fa');d.text((50,93),'v0.36  ·  Misma gravedad y posiciones iniciales  ·  Reproducción lenta',font=small,fill='#a7c3d3');d.text((50,142),'01   SIN RESOLUCIÓN DE CONTACTOS',font=head,fill='#edaf83');d.text((1015,142),'02   CON RESOLUCIÓN DE CONTACTOS',font=head,fill='#78e3d0')
        d.rectangle((0,885,W,H),fill='#0c1723');d.text((50,905),'Las esferas atraviesan las superficies' if sim>.45 else 'Caída libre',font=head,fill='#edaf83');d.text((1015,905),'Choques, rebote y fricción' if sim>.24 else 'Caída libre',font=head,fill='#78e3d0');d.text((50,955),'Gravedad: 9,81 m/s²',font=small,fill='#bcd0df');d.text((1015,955),'240 pasos de simulación/s  ·  5 iteraciones de contacto',font=small,fill='#bcd0df');d.text((50,1010),f'Tiempo físico: {sim:0.2f} s',font=metric,fill='#eef7fa');d.text((1015,1010),f'Choques entre esferas: {int(events[:idx+1,2].sum())}',font=metric,fill='#eef7fa');d.rectangle((0,1074,int(W*(n+1)/N),1079),fill='#78e3d0');return im
    return win,frame

def render(out,start=0,end=N):
    win,frame=create();out=Path(out);p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,40,100,200,239):im.save(out.parent/f'physics_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encoding failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument("--start",type=int,default=0);p.add_argument("--end",type=int,default=N);a=p.parse_args();render(a.output,a.start,a.end)
