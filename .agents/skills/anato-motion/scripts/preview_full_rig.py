"""Render the actual full rig and a controlled comparison of its finger controls."""
import sys,subprocess,argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy

def create(asset):
    W,H=960,540;win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0)
    slots=[]
    for rect in [(0,.09,.57,.85),(.58,.47,1,.85),(.58,.09,1,.47)]:
        ren=vtk.vtkRenderer();ren.SetViewport(*rect);ren.SetBackground(.075,.11,.16);ren.SetBackground2(.19,.28,.35);ren.GradientBackgroundOn();win.AddRenderer(ren)
        pts=vtk.vtkPoints();cells=vtk.vtkCellArray();faces=asset['faces']
        cells.SetData(numpy_to_vtk(np.arange(0,3*(len(faces)+1),3,dtype=np.int64),deep=True,array_type=vtk.VTK_ID_TYPE),numpy_to_vtk(faces.ravel().astype(np.int64),deep=True,array_type=vtk.VTK_ID_TYPE))
        poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
        norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn()
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(norm.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mapper);a.GetProperty().SetColor(.54,.71,.79);a.GetProperty().SetAmbient(.28);a.GetProperty().SetDiffuse(.72);a.GetProperty().SetSpecular(.22);a.GetProperty().SetSpecularPower(30);ren.AddActor(a)
        cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(0,0,1);slots.append((ren,pts,poly,cam))
    bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';reg='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    title=ImageFont.truetype(bold,25);label=ImageFont.truetype(bold,15);small=ImageFont.truetype(reg,16)
    def frame(t):
        R,d=rig.transforms(asset,t,True);idx=asset['ix']['wrist.L'];wrist=R[idx]@asset['head'][idx]+d[idx]
        p=rig.deform(asset,t,True);base=rig.deform(asset,t,False)
        hand=asset['ix']['finger3-2.L'];mid=R[hand]@asset['head'][hand]+d[hand];center=wrist*.40+mid*.60
        for i,(ren,pts,poly,cam) in enumerate(slots):
            pts.SetData(numpy_to_vtk(p if i!=1 else base,deep=True));pts.Modified();poly.Modified()
            if i==0:
                target=np.array([0.,-.055,1.32]);cam.SetFocalPoint(*target);cam.SetPosition(*(target+np.array([1.05,-3.,.22])));cam.SetParallelScale(.53)
            else:
                cam.SetFocalPoint(*center);cam.SetPosition(*(center+np.array([.60,-1.1,.38])));cam.SetParallelScale(.115)
            ren.ResetCameraClippingRange()
        win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGB();f.ReadFrontBufferOff();f.Update();im=Image.fromarray(vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy());draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,W,81),fill='#111b28');draw.text((23,9),'ANATO MOTION  /  RIG HUMANO AVANZADO',font=title,fill='#eef5f8');draw.text((24,47),'v0.30.3   ·   Gestos con articulaciones originales',font=small,fill='#a9c2d4')
        draw.rectangle((557,82,959,105),fill='#111b28');draw.text((569,86),'MANO  ·  SIN CONTROL DE DEDOS',font=label,fill='#b7c8d7');draw.rectangle((557,287,959,310),fill='#111b28');draw.text((569,291),'MANO  ·  CONTROL DE DEDOS',font=label,fill='#76e5d1')
        draw.rectangle((0,491,W,H),fill='#111b28');phase='Reposo' if t<1.5 else 'Explicación con ambas manos' if t<4.1 else 'Gesto de señalamiento' if t<7.0 else 'Reapertura y cierre de manos' if t<10.1 else 'Regreso al reposo';draw.text((23,506),phase,font=small,fill='#e3eef5');draw.text((618,506),'163 huesos · 139 grupos de pesos',font=small,fill='#76e5d1');draw.rectangle((0,537,int(W*t/rig.DURATION),539),fill='#76e5d1')
        return im
    return win,frame

def render(source,out,start=0,end=288):
    asset=rig.load(source);win,frame=create(asset);out=Path(out)
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r','24','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    try:
        for n in range(start,end):
            im=frame(n/24);enc.stdin.write(np.asarray(im).tobytes())
            if n in (0,77,128,188,230):im.save(out.parent/f'preview_{n:03}.png')
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Encoder failed')
    finally:
        if enc.poll() is None:enc.kill();enc.wait()
        win.Finalize()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=288);a=p.parse_args();render(a.source,a.output,a.start,a.end)
