import sys,argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig, appearance_engine as app, facial_engine as face
from preview_appearance import mesh,sphere
import speech_engine as speech, object_engine as obj, json
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
W,H=960,540

def solid(ren,kind,scale,color,position):
    if kind=='cylinder':
        src=vtk.vtkCylinderSource();src.SetResolution(48);src.SetRadius(1);src.SetHeight(1)
    else:
        src=vtk.vtkCubeSource();src.SetXLength(1);src.SetYLength(1);src.SetZLength(1)
    mp=vtk.vtkPolyDataMapper();mp.SetInputConnection(src.GetOutputPort());actor=vtk.vtkActor();actor.SetMapper(mp);actor.SetScale(*scale);actor.SetPosition(*position);actor.GetProperty().SetColor(*color);actor.GetProperty().SetAmbient(.25);actor.GetProperty().SetDiffuse(.75);actor.GetProperty().SetSpecular(.25);actor.GetProperty().SetSpecularPower(25)
    if kind=='cylinder':actor.RotateX(90)
    ren.AddActor(actor);return actor

def create(asset,timeline,source):
    look=app.build(asset,'studio');look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors']);win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);slots=[]
    for rect in [(0,.10,.65,.85),(.66,.10,1,.85)]:
        ren=vtk.vtkRenderer();ren.SetViewport(*rect);ren.SetBackground(.09,.135,.185);ren.SetBackground2(.28,.36,.43);ren.GradientBackgroundOn();win.AddRenderer(ren);ren.AutomaticLightCreationOff()
        for pos,c,inten in [((-.8,-2,2.7),(1,.91,.82),.85),((1.5,-1,1.8),(.77,.87,1),.43),((0,1.4,2.4),(.9,.94,1),.65)]:
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.5);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
        layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
        for suffix in ('L','R'):
            k=asset['ix']['eye.'+suffix];center=asset['head'][k]
            for offset,scale,c in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,center+offset,sphere(ren,scale,c)))
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(0,0,1);oral=[(m,mesh(ren,m["faces"],color=m["color"])) for m in speech.oral_meshes(source,asset)]
        # Small display table at the side of the actor.
        solid(ren,'cube',(.27,.25,.035),(.29,.22,.16),(.29,-.245,obj.TABLE_Z-.0175))
        solid(ren,'cube',(.09,.09,obj.TABLE_Z-.035),(.18,.23,.28),(.29,-.245,(obj.TABLE_Z-.035)/2))
        bottle=[]
        for dz,rad,height,color in [(0,obj.RADIUS,obj.HEIGHT,(.12,.59,.63)),(.015,.0255,.034,(.82,.87,.84)),(.052,.019,.016,(.12,.21,.26))]:
            bottle.append((dz,solid(ren,'cylinder',(rad,height,rad),color,(0,0,0))))
        slots.append((ren,layers,actors,eyes,cam,oral,bottle))
    fontdir='/usr/share/fonts/truetype/dejavu/';title=ImageFont.truetype(fontdir+'DejaVuSans-Bold.ttf',24);label=ImageFont.truetype(fontdir+'DejaVuSans-Bold.ttf',15);small=ImageFont.truetype(fontdir+'DejaVuSans.ttf',15)
    def frame(t):
        R,d,state=obj.transforms(asset,t,timeline);cache={}
        for i,(ren,layers,actors,eyes,cam,oral,bottle) in enumerate(slots):
            for dz,actor in bottle:actor.SetPosition(*(state["center"]+[0,0,dz]))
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
            if i==0:
                center=np.array([.13,-.05,1.24]);cam.SetFocalPoint(*center);cam.SetPosition(*(center+[.75,-2.4,.22]));cam.SetParallelScale(.53)
            else:
                center=state['center']+np.array([.02,.035,.01]);cam.SetFocalPoint(*center);cam.SetPosition(*(center+[.9,-.9,.32]));cam.SetParallelScale(.18)
            ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy());draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,W,80),fill='#101b29');draw.text((20,8),'ANATO MOTION  /  INTERACCIÓN CON OBJETOS',font=title,fill='#f0f5fa');draw.text((20,43),'v0.33  ·  Alcance, agarre, elevación y liberación',font=small,fill='#b9cddc')
        draw.text((20,83),'ESCENA  /  PERSONAJE Y MESA',font=label,fill='#d0e1ec');draw.text((640,83),'DETALLE  /  AGARRE',font=label,fill='#80e4ce')
        draw.rectangle((0,486,W,H),fill='#101b29');st=obj.state(t);draw.text((20,493),st['phase'],font=title,fill='#e7f4fb');draw.text((500,510),'Objeto sujeto' if st['attached'] else 'Objeto sobre la mesa',font=small,fill='#80e4ce');draw.rectangle((0,537,int(W*t/12),539),fill='#80e4ce');return im
    return win,frame

def render(source,out,timing,start=0,end=288):
    a=rig.load(source);win,frame=create(a,speech.Timeline(json.loads(Path(timing).read_text())),source);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,53,72,110,160,225,260,287):im.save(out.parent/f'object_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('timing');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=288);a=p.parse_args();render(a.source,a.output,a.timing,a.start,a.end)
