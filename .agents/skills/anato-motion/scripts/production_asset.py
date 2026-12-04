"""Render an imported weighted character as a transparent WebM."""
import argparse,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import asset_engine as ae
import composition_engine as motion


def create(asset,size=480):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
    points=vtk.vtkPoints();cells=vtk.vtkCellArray()
    for face in asset['faces']:
        cells.InsertNextCell(3)
        for idx in face:cells.InsertCellPoint(int(idx))
    poly=vtk.vtkPolyData();poly.SetPoints(points);poly.SetPolys(cells)
    colors=numpy_to_vtk(asset['colors'],deep=True);colors.SetName('RGB');poly.GetPointData().SetScalars(colors)
    norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn()
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(norm.GetOutputPort());mapper.SetColorModeToDirectScalars();actor=vtk.vtkActor();actor.SetMapper(mapper)
    ren=vtk.vtkRenderer();ren.SetBackground(0,0,0);ren.SetBackgroundAlpha(0);ren.AddActor(actor)
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetAlphaBitPlanes(1);win.SetMultiSamples(0);win.SetSize(size,size);win.AddRenderer(ren)
    samples=np.concatenate([ae.deform(asset,t) for t in np.linspace(0,10,21)])
    lo=samples.min(0);hi=samples.max(0);center=(lo+hi)/2;extent=max(float(np.linalg.norm(hi-lo)),.1)
    cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetFocalPoint(*center);cam.SetPosition(*(center+extent*np.array([.85,-2.,.25])));cam.SetViewUp(0,0,1);cam.SetParallelScale(extent*.62)
    def frame(t):
        points.SetData(numpy_to_vtk(ae.deform(asset,t),deep=True));points.Modified();poly.Modified();ren.ResetCameraClippingRange();win.Render()
        filt=vtk.vtkWindowToImageFilter();filt.SetInput(win);filt.SetInputBufferTypeToRGBA();filt.ReadFrontBufferOff();filt.Update()
        return vtk_to_numpy(filt.GetOutput().GetPointData().GetScalars()).reshape(size,size,4)[::-1].copy()
    return win,frame


def render(mesh,meta,out,size):
    import bridge
    asset=ae.load(mesh,meta);out=Path(out);out.mkdir(parents=True,exist_ok=False);win,frame=create(asset,size)
    temp=out/'tmp.webm';dest=out/'character.webm';n=int(motion.DURATION*24);p=None
    try:
        p=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{size}x{size}','-r','24','-i','-','-an','-c:v','libvpx-vp9','-threads','3','-pix_fmt','yuva420p','-b:v','0','-crf','20','-deadline','realtime','-cpu-used','4','-auto-alt-ref','0',str(temp)],stdin=subprocess.PIPE)
        for i in range(n):p.stdin.write(frame(i/24).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('Encode failed')
        bridge.check_alpha(temp,bridge.video(temp,n),n);temp.rename(dest)
    finally:
        if p is not None and p.poll() is None:p.kill();p.wait()
        win.Finalize()
    (out/'manifest.json').write_text(json.dumps(dict(version='0.30.0-dev',frames=n,fps=24,size=[size,size],asset_sha256=ae.digest(mesh),provenance=json.loads(Path(meta).read_text()),sha256=ae.digest(dest),alpha_verified=True,limitations=['Vertex colors only, no textures or facial/finger rig.','Retargeted limb directions, not contact physics.']),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mesh');p.add_argument('manifest');p.add_argument('output');p.add_argument('--size',type=int,choices=(480,720,1080),default=480);a=p.parse_args();render(a.mesh,a.manifest,a.output,a.size)
