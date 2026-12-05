"""Full HD native room preview using the v0.34 character dynamics."""
import sys,argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig, appearance_engine as app, facial_engine as face, dynamics_engine as dyn, room_scene_engine as env
from preview_appearance import mesh,sphere
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
W,H=1920,1080
import dialogue_engine as talk
import scene_orchestrator as orch
import json
import speech_engine as speech
from rig_engine import ease5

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

def create(asset,source,compiled):
    turns=orch.runtime(compiled); plan=compiled['plan']
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);ren=vtk.vtkRenderer();ren.UseFXAAOn();ren.SetBackground(.15,.20,.24);win.AddRenderer(ren);ren.AutomaticLightCreationOff()
    for pos,c,inten in [((-2,-3,3.4),(1,.92,.83),.80),((2,-1,2.8),(.77,.89,1),.48),((1,1.3,2.6),(1,.96,.88),.55)]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.25);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
    for item in env.room():primitive(ren,item)
    slots=[];oral=speech.oral_meshes(source,asset)
    for i,actor_spec in enumerate(plan['actors']):
        profile=orch.PROFILES[actor_spec['profile']]
        app.PROFILES['dialogue_warm']={**app.PROFILES['warm'],'shirt':(56,119,93)};look=app.build(asset,'dialogue_warm' if actor_spec['profile']=='verde' else profile);look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors'])
        layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
        for suffix in ('L','R'):
            k=asset['ix']['eye.'+suffix];c=asset['head'][k]
            for offset,scale,color in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,c+offset,sphere(ren,scale,color)))
        mouth=[(m,mesh(ren,m['faces'],color=m['color'])) for m in oral];slots.append((layers,actors,eyes,mouth));contact_shadow(ren,talk.CENTERS[i][:2],.32,.25)
    cam=ren.GetActiveCamera();cam.ParallelProjectionOff();cam.SetViewUp(0,0,1)
    fd='/usr/share/fonts/truetype/dejavu/';bold=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',31);small=ImageFont.truetype(fd+'DejaVuSans.ttf',23)
    def frame(t):
        for i,(layers,actors,eyes,mouth) in enumerate(slots):
            R,d=orch.pose(asset,turns,t,i)
            for l,(pts,poly,actor) in zip(layers,actors):
                v=app.deform(asset,l['rest'],R,d);pts.SetData(numpy_to_vtk(v,deep=True));pts.Modified();poly.Modified()
            for m,(pts,poly,actor) in mouth:
                xyz=speech.deform_oral(m,R,d);pts.SetData(numpy_to_vtk(xyz,deep=True));pts.Modified();poly.Modified()
            for k,c,a in eyes:
                mat=vtk.vtkMatrix4x4();mat.Identity()
                for j in range(3):
                    for k2 in range(3):mat.SetElement(j,k2,float(R[k,j,k2]))
                    mat.SetElement(j,3,float((R[k]@c+d[k])[j]))
                a.SetUserMatrix(mat)
        p,f,angle,shot=orch.camera(compiled,t);cam.SetPosition(*p);cam.SetFocalPoint(*f);cam.SetViewAngle(angle);ren.ResetCameraClippingRange();win.Render()
        grab=vtk.vtkWindowToImageFilter();grab.SetInput(win);grab.SetInputBufferTypeToRGB();grab.ReadFrontBufferOff();grab.Update();im=Image.fromarray(vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy())
        draw=ImageDraw.Draw(im,'RGBA');draw.rounded_rectangle((35,32,790,117),radius=13,fill=(12,25,33,225));draw.text((55,41),'ANATO MOTION  /  v0.40',font=bold,fill=(245,248,248));draw.text((55,82),'ESCENA COMPILADA  ·  '+shot.upper(),font=small,fill=(149,218,204))
        sp=orch.active(turns,t);label='Pausa' if sp is None else plan['actors'][sp]['id']+' · Habla';txt='' if sp is None else turns[sp]['text'];draw.rounded_rectangle((230,920,1690,1045),radius=18,fill=(12,25,33,220));draw.text((960,946),label,font=small,fill=(149,218,204),anchor='mm');draw.text((960,1002),txt,font=bold,fill=(250,250,250),anchor='mm');draw.rectangle((0,1075,int(W*t/compiled['duration']),1079),fill=(83,211,185,255));return im
    return win,frame

def render(source,out,data,start=0,end=None):
    compiled=json.loads((Path(data)/'compiled.json').read_text());end=compiled['frames'] if end is None else end
    if not 0<=start<end<=compiled['frames']:raise ValueError('Invalid render range')
    a=rig.load(source);win,frame=create(a,source,compiled);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,24,60,end-1):im.save(out.parent/f'scene_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('data');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int);a=p.parse_args();render(a.source,a.output,a.data,a.start,a.end)
