import sys,argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig, appearance_engine as app, facial_engine as face
from preview_appearance import mesh,sphere
import speech_engine as speech, json
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
W,H=960,540

def create(asset,timeline,source):
    look=app.build(asset,'studio');look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors']);win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);slots=[]
    for rect in [(0,.10,.496,.85),(.504,.10,1,.85)]:
        ren=vtk.vtkRenderer();ren.SetViewport(*rect);ren.SetBackground(.09,.135,.185);ren.SetBackground2(.28,.36,.43);ren.GradientBackgroundOn();win.AddRenderer(ren);ren.AutomaticLightCreationOff()
        for pos,c,inten in [((-.8,-2,2.7),(1,.91,.82),.85),((1.5,-1,1.8),(.77,.87,1),.43),((0,1.4,2.4),(.9,.94,1),.65)]:
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.5);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
        layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
        for suffix in ('L','R'):
            k=asset['ix']['eye.'+suffix];center=asset['head'][k]
            for offset,scale,c in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,center+offset,sphere(ren,scale,c)))
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(0,0,1);oral=[(m,mesh(ren,m["faces"],color=m["color"])) for m in speech.oral_meshes(source,asset)]
        slots.append((ren,layers,actors,eyes,cam,oral))
    fontdir='/usr/share/fonts/truetype/dejavu/';title=ImageFont.truetype(fontdir+'DejaVuSans-Bold.ttf',24);label=ImageFont.truetype(fontdir+'DejaVuSans-Bold.ttf',15);small=ImageFont.truetype(fontdir+'DejaVuSans.ttf',15)
    def frame(t):
        for i,(ren,layers,actors,eyes,cam,oral) in enumerate(slots):
            R,d=speech.transforms(asset,t,timeline,enabled=i==1);cache={}
            for l,(pts,poly,actor) in zip(layers,actors):
                key=id(l['rest']);p=cache.get(key)
                if p is None:p=app.deform(asset,l['rest'],R,d);cache[key]=p
                pts.SetData(numpy_to_vtk(p,deep=True));pts.Modified();poly.Modified()
            for k,c,actor in eyes:
                mat=vtk.vtkMatrix4x4();mat.Identity()
                for a in range(3):
                    for b in range(3):mat.SetElement(a,b,float(R[k,a,b]))
                    mat.SetElement(a,3,float((R[k]@c+d[k])[a]))
                actor.SetUserMatrix(mat)
            for m,(pts,poly,actor) in oral:
                k=m["bone"];xyz=speech.deform_oral(m,R,d);pts.SetData(numpy_to_vtk(xyz,deep=True));pts.Modified();poly.Modified()
            k=asset['ix']['head'];center=R[k]@np.array([0.,-.065,1.548])+d[k];cam.SetFocalPoint(*center);cam.SetPosition(*(center+[.03,-1.3,.025]));cam.SetParallelScale(.145);ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy());draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,W,80),fill='#101b29');draw.text((20,8),'ANATO MOTION  /  HABLA EN ESPAÑOL',font=title,fill='#f0f5fa');draw.text((20,43),'v0.32  ·  Audio y visemas en el mismo reloj',font=small,fill='#b9cddc')
        draw.text((20,83),'BASE  /  SIN ARTICULACIÓN LABIAL',font=label,fill='#d0e1ec');draw.text((503,83),'NUEVO  /  ARTICULACIÓN LABIAL',font=label,fill='#80e4ce')
        draw.rectangle((0,486,W,H),fill='#101b29');v,labelname=timeline.sample(t)
        u=t-timeline.lead;phrase='Hola.' if 0<=u<.77 else 'Hoy vamos a aprender cómo se mueve nuestro personaje.' if .77<=u<4.974 else 'Podemos hablar, sonreír y explicar una idea con naturalidad.' if 4.974<=u<timeline.duration else ''
        draw.text((20,492),phrase,font=small,fill='#e7f4fb');draw.text((20,513),'Visema: '+labelname,font=label,fill='#80e4ce');draw.text((740,513),'Voz sintética eSpeak',font=small,fill='#b9cddc');draw.rectangle((0,537,int(W*t/12),539),fill='#80e4ce');return im
    return win,frame

def render(source,out,timing,start=0,end=288):
    a=rig.load(source);win,frame=create(a,speech.Timeline(json.loads(Path(timing).read_text())),source);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (20,72,130,152,180,225,287):im.save(out.parent/f'face_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('timing');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=288);a=p.parse_args();render(a.source,a.output,a.timing,a.start,a.end)
