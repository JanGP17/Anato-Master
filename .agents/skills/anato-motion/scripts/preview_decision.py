"""Full HD native room preview using the v0.34 character dynamics."""
import sys,argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig, appearance_engine as app, facial_engine as face, dynamics_engine as dyn, room_scene_engine as env
from preview_appearance import mesh,sphere
import vtk
import acting_engine as acting
import decision_engine as decision
import personality_engine as person
import speech_engine as speech
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
W,H=1920,1080

def primitive(ren,item):
    kind=item['kind'];sz=item['size'];color=env.MATERIALS[item['material']]
    if kind=='box':src=vtk.vtkCubeSource();src.SetXLength(1);src.SetYLength(1);src.SetZLength(1)
    elif kind=='cylinder':src=vtk.vtkCylinderSource();src.SetResolution(40);src.SetRadius(.5);src.SetHeight(1)
    else:src=vtk.vtkSphereSource();src.SetRadius(.5);src.SetThetaResolution(18);src.SetPhiResolution(14)
    m=vtk.vtkPolyDataMapper();m.SetInputConnection(src.GetOutputPort());a=vtk.vtkActor();a.SetMapper(m);a.SetPosition(*item['center'])
    if kind=='cylinder':a.SetScale(sz[0],sz[2],sz[1]);a.RotateX(90)
    else:a.SetScale(*sz)
    if kind=='leaf':a.RotateY(35)
    a.RotateZ(item['angle']);pr=a.GetProperty();pr.SetColor(*color);pr.SetAmbient(.35);pr.SetDiffuse(.65);pr.SetSpecular(.08);pr.SetSpecularPower(25)
    if item['material'] in ('screen','mint','glass'):pr.SetAmbient(.78);pr.SetDiffuse(.22)
    ren.AddActor(a);return a

def contact_shadow(ren,center,rx,ry,z=.022):
    # Soft nested ground ellipses: inexpensive contact cues, not cast-shadow physics.
    for i in range(8):
        q=1-i*.085;src=vtk.vtkRegularPolygonSource();src.SetNumberOfSides(64);src.SetRadius(1);src.SetNormal(0,0,1);src.SetCenter(0,0,0)
        m=vtk.vtkPolyDataMapper();m.SetInputConnection(src.GetOutputPort());a=vtk.vtkActor();a.SetMapper(m);a.SetScale(rx*q,ry*q,1);a.SetPosition(center[0],center[1],z+i*.00012);pr=a.GetProperty();pr.SetColor(.025,.04,.045);pr.SetOpacity(.045);pr.LightingOff();ren.AddActor(a)

def create(asset,source,case):
    look=app.build(asset,'studio');look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors'])
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);ren=vtk.vtkRenderer();ren.SetBackground(.15,.20,.24);win.AddRenderer(ren);ren.AutomaticLightCreationOff();ren.UseFXAAOn()
    for pos,c,inten in [((-2,-3,3.4),(1,.92,.83),.80),((2,-1,2.8),(.77,.89,1),.48),((1,1.3,2.6),(1,.96,.88),.55)]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.25);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
    behavior=decision.demo(case)
    items=env.room();env.validate(items)
    for item in items:primitive(ren,item)
    # Character is raised by rug thickness, with matching grounded contact ellipses.
    contact_shadow(ren,(0,-.035),.42,.24);contact_shadow(ren,(1.36,.72),.53,.25,.002);contact_shadow(ren,(-2.1,.65),.23,.22,.002)
    layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
    for suffix in ('L','R'):
        k=asset['ix']['eye.'+suffix];c=asset['head'][k]
        for offset,scale,color in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,c+offset,sphere(ren,scale,color)))
    markers=[]
    for e in behavior.events:
        x,y,z=e.target; a=primitive(ren,dict(name=e.id,center=(x,y,z),size=(.11,.08,.11),material="mint",kind="box",angle=0)); markers.append((e,a))
        primitive(ren,dict(name=e.id+"_stand",center=(x,y,z/2-.025),size=(.025,.025,z-.05),material="metal",kind="box",angle=0))
    oral=[(m,mesh(ren,m["faces"],color=m["color"])) for m in speech.oral_meshes(source,asset)]
    cam=ren.GetActiveCamera();cam.ParallelProjectionOff();cam.SetViewUp(0,0,1)
    fd='/usr/share/fonts/truetype/dejavu/';bold=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',31);small=ImageFont.truetype(fd+'DejaVuSans.ttf',23)
    def frame(t):
        R,d,state=behavior.transforms(asset,t);
        for event,actor in markers:
            on=event.start<=t<event.end;selected=state["event"]==event.id;actor.GetProperty().SetColor(*(.13,.80,.70) if on else (.20,.26,.29));actor.GetProperty().SetAmbient(.95 if selected else .35)
        d=d+np.array([0,0,.024]);cache={}
        for l,(pts,poly,actor) in zip(layers,actors):
            v=app.deform(asset,l['rest'],R,d);pts.SetData(numpy_to_vtk(v,deep=True));pts.Modified();poly.Modified()
        for m,(pts,poly,actor) in oral:
            xyz=speech.deform_oral(m,R,d);pts.SetData(numpy_to_vtk(xyz,deep=True));pts.Modified();poly.Modified()
        for k,c,a in eyes:
            mat=vtk.vtkMatrix4x4();mat.Identity()
            for i in range(3):
                for j in range(3):mat.SetElement(i,j,float(R[k,i,j]))
                mat.SetElement(i,3,float((R[k]@c+d[k])[i]))
            a.SetUserMatrix(mat)
        p=np.array([.12,-3.25,1.49]);f=np.array([0,-.04,1.26]);cam.SetPosition(*p);cam.SetFocalPoint(*f);cam.SetViewAngle(31);ren.ResetCameraClippingRange();win.Render()
        grab=vtk.vtkWindowToImageFilter();grab.SetInput(win);grab.SetInputBufferTypeToRGB();grab.ReadFrontBufferOff();grab.ShouldRerenderOff();grab.Update();im=Image.fromarray(vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy())
        draw=ImageDraw.Draw(im,'RGBA');draw.rounded_rectangle((34,32,740,120),radius=13,fill=(12,25,33,225));draw.text((54,42),'ANATO MOTION  /  v0.46',font=bold,fill=(245,248,248));draw.text((55,82),'DECISIONES Y MEMORIA · FULL HD NATIVO',font=small,fill=(149,218,204))
        r=behavior.result;label={'assist':'AYUDAR','verify':'VERIFICAR','delegate':'DELEGAR','wait':'ESPERAR'};active=state['decision'] is not None
        draw.rounded_rectangle((34,145,465,365),radius=14,fill=(12,25,33,225));draw.text((54,160),'MEMORIA PREVIA',font=bold,fill=(245,248,248));draw.text((54,211),'2 resultados positivos' if case=='success' else '2 resultados negativos',font=small,fill=(149,218,204) if case=='success' else (245,168,133));draw.text((54,255),f'Confianza: {r["trust"]:.0%}',font=bold,fill=(245,248,248));draw.text((54,306),'Misma solicitud y plazo',font=small,fill=(220,235,240))
        draw.rounded_rectangle((1250,145,1886,410),radius=14,fill=(12,25,33,225));draw.text((1270,160),'ALTERNATIVAS',font=bold,fill=(245,248,248))
        for j,k in enumerate(('assist','verify','delegate','wait')):
            color=(149,218,204) if active and k==r['action'] else (220,235,240);draw.text((1270,211+j*44),label[k],font=small,fill=color);draw.text((1848,211+j*44),f'{r["scores"][k]:.2f}' if active else '—',font=small,fill=color,anchor='ra')
        draw.rounded_rectangle((34,980,1886,1054),radius=11,fill=(12,25,33,225));draw.text((54,997),'DECISIÓN: '+label[r['action']] if active else 'ESPERANDO SOLICITUD',font=bold,fill=(231,240,241));draw.text((1850,1012),'Perfil seguro · estímulo idéntico',font=small,fill=(149,218,204),anchor='rm');draw.rectangle((0,1075,int(W*t/decision.DURATION),1079),fill=(83,211,185,255));return im
    return win,frame

def render(source,out,case,start=0,end=72):
    a=rig.load(source);win,frame=create(a,source,case);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,36,71):im.save(out.parent/f'{case}_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('case',choices=('success','failure'));p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=72);a=p.parse_args();render(a.source,a.output,a.case,a.start,a.end)
