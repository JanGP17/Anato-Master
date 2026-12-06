"""Full HD native room preview using the v0.34 character dynamics."""
import sys,argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig, appearance_engine as app, facial_engine as face, dynamics_engine as dyn, room_scene_engine as env
from preview_appearance import mesh,sphere
import vtk
import action_planner as planner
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

def create(asset,source):
    scene=planner.Scene()
    look=app.build(asset,'studio');look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors'])
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);ren=vtk.vtkRenderer();ren.SetBackground(.15,.20,.24);win.AddRenderer(ren);ren.AutomaticLightCreationOff();ren.UseFXAAOn()
    for pos,c,inten in [((-2,-3,3.4),(1,.92,.83),.80),((2,-1,2.8),(.77,.89,1),.48),((1,1.3,2.6),(1,.96,.88),.55)]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.25);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
    items=env.room();env.validate(items)
    for item in items:primitive(ren,item)
    # Character is raised by rug thickness, with matching grounded contact ellipses.
    contact_shadow(ren,(0,-.035),.42,.24);contact_shadow(ren,(1.36,.72),.53,.25,.002);contact_shadow(ren,(-2.1,.65),.23,.22,.002)
    layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
    for suffix in ('L','R'):
        k=asset['ix']['eye.'+suffix];c=asset['head'][k]
        for offset,scale,color in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,c+offset,sphere(ren,scale,color)))
    def prop(name,center,size,material,kind="box"):
        return primitive(ren,dict(name=name,center=center,size=size,material=material,kind=kind,angle=0))
    prop("worktop",(.39,-.325,planner.TABLE_Z-.02),(.34,.33,.04),"wood2")
    prop("stand",(.39,-.325,.50),(.08,.08,1.0),"metal")
    pads={}
    for k in ("primary","alternate"):
        x,y,z=planner.POSITIONS[k];pads[k]=prop(k,(x,y,planner.TABLE_Z+.001),(.103,.10,.002),"mint")
    bottle=prop("bottle",planner.POSITIONS["source"],(.05,.05,.11),"mint","cylinder")
    cap=prop("cap",planner.POSITIONS["source"]+[0,0,.055],(.037,.037,.016),"metal","cylinder")
    oral=[(m,mesh(ren,m["faces"],color=m["color"])) for m in speech.oral_meshes(source,asset)]
    cam=ren.GetActiveCamera();cam.ParallelProjectionOff();cam.SetViewUp(0,0,1)
    fd='/usr/share/fonts/truetype/dejavu/';bold=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',31);small=ImageFont.truetype(fd+'DejaVuSans.ttf',23)
    def frame(t):
        R,d,state=scene.transforms(asset,t);cache={}
        bottle.SetPosition(*state["center"]);cap.SetPosition(*(state["center"]+[0,0,.055]))
        for k,pad in pads.items():
            pad.GetProperty().SetColor(*((.85,.16,.11) if k in state["blocked"] else (.19,.76,.58)))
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
        p=np.array([1.35,-2.60,1.90]);f=np.array([.16,-.13,1.20]);cam.SetPosition(*p);cam.SetFocalPoint(*f);cam.SetViewAngle(29);ren.ResetCameraClippingRange();win.Render()
        grab=vtk.vtkWindowToImageFilter();grab.SetInput(win);grab.SetInputBufferTypeToRGB();grab.ReadFrontBufferOff();grab.ShouldRerenderOff();grab.Update();im=Image.fromarray(vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy())
        draw=ImageDraw.Draw(im,'RGBA');draw.rounded_rectangle((34,32,875,124),radius=13,fill=(12,25,33,230));draw.text((54,42),'ANATO MOTION  /  v0.47',font=bold,fill=(245,248,248));draw.text((55,85),'PLANIFICACIÓN DE ACCIONES · FULL HD NATIVO',font=small,fill=(149,218,204))
        draw.rounded_rectangle((1300,34,1886,218),radius=14,fill=(12,25,33,230));draw.text((1320,49),'PLAN DE ENTREGA',font=bold,fill=(245,248,248));draw.text((1320,100),'1. Tomar el objeto',font=small,fill=(220,235,240));draw.text((1320,139),'2. Destino alternativo' if state['blocked'] else '2. Destino principal',font=small,fill=(149,218,204));draw.text((1320,177),'3. Retirar la mano',font=small,fill=(220,235,240))
        labels={'ready':'OBJETIVO: ENTREGAR EL OBJETO','take':'TOMAR EL OBJETO','place_alternate':'REPLANIFICAR · ENTREGAR EN ALTERNATIVA','place_primary':'ENTREGAR EN DESTINO PRINCIPAL','retreat':'OBJETO ENTREGADO · RETIRAR LA MANO','done':'OBJETIVO COMPLETADO','wait':'SIN DESTINO DISPONIBLE'}
        draw.rounded_rectangle((34,980,1886,1054),radius=11,fill=(12,25,33,225));draw.text((54,997),labels[state['phase']],font=bold,fill=(231,240,241));draw.text((1850,1012),'Principal bloqueado' if state['blocked'] else 'Principal disponible',font=small,fill=(245,168,133) if state['blocked'] else (149,218,204),anchor='rm');draw.rectangle((0,1075,int(W*t/planner.DURATION),1079),fill=(83,211,185,255));return im
    return win,frame

def render(source,out,start=0,end=144):
    a=rig.load(source);win,frame=create(a,source);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,42,66,90,119,143):im.save(out.parent/f'planner_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=144);a=p.parse_args();render(a.source,a.output,a.start,a.end)
