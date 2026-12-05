import sys,argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig, appearance_engine as app, facial_engine as face
from preview_appearance import mesh,sphere
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
W,H=1920,1080
import dynamics_engine as dyn
from rig_engine import ease5

def create(asset):
    look=app.build(asset,'studio');look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors']);win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(4);slots=[];engine=dyn.Dynamics(asset,look)
    for rect in [(0,.10,.496,.85),(.504,.10,1,.85)]:
        ren=vtk.vtkRenderer();ren.SetViewport(*rect);ren.SetBackground(.055,.075,.105);ren.SetBackground2(.21,.30,.36);ren.GradientBackgroundOn();win.AddRenderer(ren);ren.AutomaticLightCreationOff()
        for pos,c,inten in [((-.8,-2,2.7),(1,.91,.82),.85),((1.5,-1,1.8),(.77,.87,1),.43),((0,1.4,2.4),(.9,.94,1),.65)]:
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.5);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
        layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
        for suffix in ('L','R'):
            k=asset['ix']['eye.'+suffix];center=asset['head'][k]
            for offset,scale,c in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,center+offset,sphere(ren,scale,c)))
        # A studio floor gives both characters a grounded visual reference.
        floor=vtk.vtkPlaneSource();floor.SetOrigin(-2,-2,-.002);floor.SetPoint1(2,-2,-.002);floor.SetPoint2(-2,2,-.002)
        fm=vtk.vtkPolyDataMapper();fm.SetInputConnection(floor.GetOutputPort());fa=vtk.vtkActor();fa.SetMapper(fm);fa.GetProperty().SetColor(.16,.21,.25);fa.GetProperty().SetAmbient(.55);ren.AddActor(fa)
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(0,0,1);slots.append((ren,layers,actors,eyes,cam))
    fontdir='/usr/share/fonts/truetype/dejavu/';title=ImageFont.truetype(fontdir+'DejaVuSans-Bold.ttf',46);label=ImageFont.truetype(fontdir+'DejaVuSans-Bold.ttf',28);small=ImageFont.truetype(fontdir+'DejaVuSans.ttf',27)
    def frame(t):
        for i,(ren,layers,actors,eyes,cam) in enumerate(slots):
            R,d=engine.pose(t,enabled=i==1);cache={}
            for l,(pts,poly,actor) in zip(layers,actors):
                key=l['name'];p=cache.get(key)
                if p is None:p=app.deform(asset,engine.layer(l['name'],l['rest'],t,i==1),R,d);cache[key]=p
                pts.SetData(numpy_to_vtk(p,deep=True));pts.Modified();poly.Modified()
            for k,c,actor in eyes:
                mat=vtk.vtkMatrix4x4();mat.Identity()
                for a in range(3):
                    for b in range(3):mat.SetElement(a,b,float(R[k,a,b]))
                    mat.SetElement(a,3,float((R[k]@c+d[k])[a]))
                actor.SetUserMatrix(mat)
            zoom=ease5((t-4.5)/1.25)*(1-ease5((t-9.5)/1.4));center=np.array([0.,-.03,.835+.44*zoom]);cam.SetFocalPoint(*center);cam.SetPosition(*(center+[.40,-3,.14]));cam.SetParallelScale(.94-.45*zoom);ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy());draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,W,160),fill='#101b29');draw.text((40,17),'ANATO MOTION  /  DINÁMICAS SECUNDARIAS',font=title,fill='#f0f5fa');draw.text((42,86),'v0.34   ·   Comparación de la misma gesticulación   ·   FULL HD NATIVO',font=small,fill='#b9cddc')
        draw.text((40,167),'BASE  /  MOVIMIENTO PRINCIPAL',font=label,fill='#d0e1ec');draw.text((1000,167),'NUEVO  /  RESPIRACIÓN E INERCIA',font=label,fill='#80e4ce')
        draw.rectangle((0,972,W,H),fill='#101b29');c=engine.controls(t)
        phase='Transferencia de peso y apoyos' if t<4.5 or t>10.9 else 'Detalle de torso, prendas y cabello'
        draw.text((40,990),phase,font=label,fill='#e7f4fb');draw.text((40,1030),'Desplazamientos secundarios amortiguados · Sin física de colisiones',font=small,fill='#b9cddc')
        draw.text((1220,990),f'Peso lateral: {c["shift"]*100:+.1f} cm',font=small,fill='#80e4ce');draw.text((1220,1030),f'Respiración: {c["breath"]*100:.0f} %',font=small,fill='#80e4ce');draw.rectangle((0,1075,int(W*t/12),1079),fill='#80e4ce');return im
    return win,frame

def render(source,out,start=0,end=288):
    a=rig.load(source);win,frame=create(a);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (20,72,130,152,180,225,287):im.save(out.parent/f'dynamics_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=288);a=p.parse_args();render(a.source,a.output,a.start,a.end)
