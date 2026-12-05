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
import pbr_material_engine as mat
from rig_engine import ease5
import cinematic_post_engine as cine
import cv2
cv2.setNumThreads(2)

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

def vtktex(arr,srgb=False):
    h,w,_=arr.shape;im=vtk.vtkImageData();im.SetDimensions(w,h,1);im.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(arr[::-1]).reshape(-1,3),deep=True));tex=vtk.vtkTexture();tex.SetInputData(im);tex.InterpolateOn();tex.MipmapOn();tex.SetUseSRGBColorSpace(srgb);return tex

def pbr(actor,kind):
    p=actor.GetProperty();p.SetInterpolationToPBR();p.SetMetallic(mat.MATERIALS[kind][0]);p.SetRoughness(mat.MATERIALS[kind][1]);p.SetColor(*p.GetColor());return p

def create(asset,enhanced=True,ssao=False):
    look=app.build(asset,'studio');look['layers'][0]['colors']=face.oral_material(asset,look['layers'][0]['colors']);engine=dyn.Dynamics(asset,look)
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);ren=vtk.vtkRenderer();ren.SetBackground(.15,.20,.24);win.AddRenderer(ren);ren.AutomaticLightCreationOff();ren.UseFXAAOn()
    if enhanced:
        ren.SetEnvironmentTexture(vtktex(mat.environment()*.62));ren.UseImageBasedLightingOn();ren.UseSphericalHarmonicsOn()
        if ssao:
            ren.UseSSAOOn();ren.SetSSAORadius(.16);ren.SetSSAOBias(.009);ren.SetSSAOKernelSize(16);ren.SSAOBlurOn()
    for pos,c,inten in ([((-2,-3,3.4),(1,.87,.73),1.4),((2,-1,2.8),(.70,.85,1),.40),((1,1.3,2.6),(1,.94,.81),.42)] if enhanced else [((-2,-3,3.4),(1,.92,.83),.80),((2,-1,2.8),(.77,.89,1),.48),((1,1.3,2.6),(1,.96,.88),.55)]):
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.25);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
    items=env.room();env.validate(items)
    textures={k:vtktex(mat.texture(k),True) for k in ('wood','wood2','rug','wall','accent')} if enhanced else {}
    for item in items:
        a=primitive(ren,item);kind=item['material']
        if enhanced:
            p=pbr(a,kind)
            if kind in textures:p.SetBaseColorTexture(textures[kind])
            if kind in ('screen','mint','light','glass'):
                p.SetInterpolationToPhong();p.SetAmbient(.90);p.SetDiffuse(.10);p.SetSpecular(0)
    # Character is raised by rug thickness, with matching grounded contact ellipses.
    contact_shadow(ren,(0,-.035),.42,.24);contact_shadow(ren,(1.36,.72),.53,.25,.002);contact_shadow(ren,(-2.1,.65),.23,.22,.002)
    layers=look['layers'];actors=[mesh(ren,l['faces'],mat.vertex_detail(l['rest'],l['colors'],l['name']) if enhanced else l['colors'],mask=l['mask']) for l in layers];eyes=[]
    if enhanced:
        for l,(_,_,a) in zip(layers,actors):pbr(a,l['name'])
    for suffix in ('L','R'):
        k=asset['ix']['eye.'+suffix];c=asset['head'][k]
        for offset,scale,color in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:eyes.append((k,c+offset,sphere(ren,scale,color)))
    if enhanced:
        for _,_,a in eyes:pbr(a,'eye')
    cam=ren.GetActiveCamera();cam.ParallelProjectionOff();cam.SetViewUp(0,0,1)
    fd='/usr/share/fonts/truetype/dejavu/';bold=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',31);small=ImageFont.truetype(fd+'DejaVuSans.ttf',23)
    temporal=cine.TemporalBlend(.10)
    def frame(t):
        R,d=engine.pose(t);d=d+np.array([0,0,.024]);cache={}
        for l,(pts,poly,actor) in zip(layers,actors):
            v=app.deform(asset,engine.layer(l['name'],l['rest'],t),R,d);pts.SetData(numpy_to_vtk(v,deep=True));pts.Modified();poly.Modified()
        for k,c,a in eyes:
            mat=vtk.vtkMatrix4x4();mat.Identity()
            for i in range(3):
                for j in range(3):mat.SetElement(i,j,float(R[k,i,j]))
                mat.SetElement(i,3,float((R[k]@c+d[k])[i]))
            a.SetUserMatrix(mat)
        s=cine.shot(t);cam.SetPosition(*s['position']);cam.SetFocalPoint(*s['target']);cam.SetViewAngle(s['angle']);ren.ResetCameraClippingRange();win.Render()
        grab=vtk.vtkWindowToImageFilter();grab.SetInput(win);grab.SetInputBufferTypeToRGB();grab.ReadFrontBufferOff();grab.ShouldRerenderOff();grab.Update();rgb=vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()
        zbuf=vtk.vtkWindowToImageFilter();zbuf.SetInput(win);zbuf.SetInputBufferTypeToZBuffer();zbuf.ReadFrontBufferOff();zbuf.ShouldRerenderOff();zbuf.Update();z=vtk_to_numpy(zbuf.GetOutput().GetPointData().GetScalars()).reshape(H,W)[::-1].copy()
        depth=cine.linear_depth(z,*cam.GetClippingRange());rgb=cine.defocus(rgb,depth,s['focus'],s['aperture']);rgb=cine.grade(rgb);rgb=temporal.apply(rgb,s['index'])
        im=Image.fromarray(rgb);draw=ImageDraw.Draw(im,'RGBA');k=W/1920;bold=ImageFont.truetype(fd+'DejaVuSans-Bold.ttf',round(31*k));small=ImageFont.truetype(fd+'DejaVuSans.ttf',round(23*k))
        def box(coords):return tuple(round(v*k) for v in coords)
        draw.rounded_rectangle(box((32,32,670,128)),radius=round(14*k),fill=(13,25,34,220));draw.text(box((54,42)),'ANATO MOTION  /  v0.39',font=bold,fill=(248,250,250));draw.text(box((55,87)),s['name'].upper()+'  ·  ENFOQUE SELECTIVO',font=small,fill=(149,218,204));return im
    return win,frame

def render(source,out,resolution="fhd",start=0,end=144,ssao=False):
    global W,H
    W,H=cine.RESOLUTIONS[resolution]
    a=rig.load(source);win,frame=create(a,True,ssao);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,47,48,95,96,143):im.save(out.parent/f'cinematic_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('--resolution',choices=cine.RESOLUTIONS,default='fhd');p.add_argument('--ssao',action='store_true');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=144);a=p.parse_args();render(a.source,a.output,a.resolution,a.start,a.end,a.ssao)
