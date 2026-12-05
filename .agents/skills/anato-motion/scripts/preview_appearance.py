import sys, argparse,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig
import appearance_engine as app
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
W,H=960,540

def mesh(ren,faces,colors=None,color=None,mask=None):
    pts=vtk.vtkPoints();cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtk(np.arange(0,3*(len(faces)+1),3,dtype=np.int64),deep=True,array_type=vtk.VTK_ID_TYPE),numpy_to_vtk(faces.ravel().astype(np.int64),deep=True,array_type=vtk.VTK_ID_TYPE))
    poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
    norm=vtk.vtkPolyDataNormals();
    if mask is not None:
        a= numpy_to_vtk(mask,deep=True);a.SetName("mask");poly.GetPointData().SetScalars(a);clip=vtk.vtkClipPolyData();clip.SetInputData(poly);clip.SetValue(0);clip.InsideOutOff();norm.SetInputConnection(clip.GetOutputPort())
    else:norm.SetInputData(poly)
    norm.SplittingOff();norm.ConsistencyOn()
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(norm.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mapper)
    if colors is not None:
        c=numpy_to_vtk(colors,deep=True);c.SetName("RGB");poly.GetPointData().AddArray(c);mapper.SetScalarModeToUsePointFieldData();mapper.SelectColorArray("RGB");mapper.SetColorModeToDirectScalars()
    else:mapper.ScalarVisibilityOff();a.GetProperty().SetColor(*color)
    a.GetProperty().SetAmbient(.27);a.GetProperty().SetDiffuse(.73);a.GetProperty().SetSpecular(.12);a.GetProperty().SetSpecularPower(22);ren.AddActor(a)
    return pts,poly,a

def sphere(ren,scale,color):
    s=vtk.vtkSphereSource();s.SetThetaResolution(24);s.SetPhiResolution(20);s.SetRadius(1)
    mp=vtk.vtkPolyDataMapper();mp.SetInputConnection(s.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mp);a.GetProperty().SetColor(*color);a.GetProperty().SetSpecular(.2);a.GetProperty().SetSpecularPower(30);a.SetScale(*scale);ren.AddActor(a);return a

def create(asset,profile='studio'):
    look=app.build(asset,profile);win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);slots=[]
    for i,rect in enumerate([(0,.09,.37,.86),(.375,.09,.74,.86),(.745,.09,1,.86)]):
        ren=vtk.vtkRenderer();ren.SetViewport(*rect);ren.SetBackground(.09,.135,.185);ren.SetBackground2(.28,.36,.43);ren.GradientBackgroundOn();win.AddRenderer(ren)
        ren.AutomaticLightCreationOff()
        for pos,c,inten in [((-.8,-2,2.7),(1,.91,.82),.85),((1.5,-1,1.8),(.77,.87,1),.43),((0,1.4,2.4),(.9,.94,1),.65)]:
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,1.3);light.SetColor(*c);light.SetIntensity(inten);ren.AddLight(light)
        if i==0:
            # Same rig and framing, neutral mannequin with uniform modest wardrobe coverage.
            layers=[dict(name='neutral',rest=asset['vertices'],faces=asset['faces'],mask=-look['clothmask']),dict(name='neutral_cloth',rest=look['layers'][1]['rest'],faces=asset['faces'],mask=look['clothmask'])]
            actors=[mesh(ren,l['faces'],color=(.46,.64,.70) if j==0 else (.32,.43,.49),mask=l['mask']) for j,l in enumerate(layers)];eyes=[]
        else:
            layers=look['layers'];actors=[mesh(ren,l['faces'],l['colors'],mask=l['mask']) for l in layers];eyes=[]
            for suffix in ('L','R'):
                k=asset['ix']['eye.'+suffix];center=asset['head'][k]
                for offset,scale,c in [((0,-.001,0),(.0137,.014,.0137),(.84,.82,.76)),((0,-.014,0),(.0056,.0017,.0056),tuple(np.array(look['iris'])/255)),((0,-.0154,0),(.0025,.001,.0025),(.025,.021,.019))]:
                    eyes.append((k,center+offset,sphere(ren,scale,c)))
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(0,0,1);slots.append((ren,layers,actors,eyes,cam))
    bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';reg='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';title=ImageFont.truetype(bold,23);label=ImageFont.truetype(bold,14);small=ImageFont.truetype(reg,14)
    def frame(t):
        R,d=rig.transforms(asset,t);cache={}
        for i,(ren,layers,actors,eyes,cam) in enumerate(slots):
            for l,(pts,poly,actor) in zip(layers,actors):
                key=id(l['rest']);p=cache.get(key)
                if p is None:p=app.deform(asset,l['rest'],R,d);cache[key]=p
                pts.SetData(numpy_to_vtk(p,deep=True));pts.Modified();poly.Modified()
            for k,c,actor in eyes:
                # apply native bone rotation to each eye, including its ellipsoid orientation
                mat=vtk.vtkMatrix4x4();mat.Identity()
                for a in range(3):
                    for b in range(3):mat.SetElement(a,b,float(R[k,a,b]))
                    mat.SetElement(a,3,float((R[k]@c+d[k])[a]))
                actor.SetUserMatrix(mat)
            if i<2:
                center=np.array([0.,-.06,1.28]);cam.SetFocalPoint(*center);cam.SetPosition(*(center+[.37,-3,.13]));cam.SetParallelScale(.68)
            else:
                k=asset['ix']['head'];center=R[k]@np.array([0.,-.06,1.551])+d[k];cam.SetFocalPoint(*center);cam.SetPosition(*(center+[.18,-1.3,.06]));cam.SetParallelScale(.198)
            ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy());draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,W,75),fill='#101b29');draw.text((20,9),'ANATO MOTION  /  APARIENCIA HUMANA',font=title,fill='#f0f5fa');draw.text((20,44),'v0.30.4  ·  Mismo esqueleto, movimiento y cámara',font=small,fill='#b9cddc')
        for x,tit in [(12,'BASE NEUTRA'),(372,'NUEVA APARIENCIA'),(727,'DETALLE FACIAL')]:draw.text((x,78),tit,font=label,fill='#e7f4fb')
        draw.rectangle((0,490,W,H),fill='#101b29');draw.text((20,506),'Vestuario por capas  ·  cabello  ·  ojos  ·  materiales',font=small,fill='#e4edf6');draw.text((690,506),'Prototipo procedural',font=small,fill='#8ce2cf');draw.rectangle((0,537,int(W*t/12),539),fill='#8ce2cf');return im
    return win,frame

def render(source,out,start=0,end=288,profile='studio'):
    a=rig.load(source);win,frame=create(a,profile);out=Path(out)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);p.stdin.write(np.asarray(im).tobytes())
            if n in (0,77,128,188,230):im.save(out.parent/f'preview_{n:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encoder failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=288);p.add_argument('--profile',choices=app.PROFILES,default='studio');a=p.parse_args();render(a.source,a.output,a.start,a.end,a.profile)
