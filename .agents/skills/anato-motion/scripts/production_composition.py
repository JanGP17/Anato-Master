"""Opt-in general rig demonstration, using the existing procedural character renderer."""
import argparse,json,sys,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
import character,bridge
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import composition_engine as rig


def create(size=480):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    person=character.create(dict(id='composition_demo',seconds=10,size=size,camera='full',action='point',expression='friendly',detail='portrait',material='studio'))
    def frame(t):
        s=rig.sample(t);person.pose(t,s);person.root.SetPosition(*s['world_root']);person.root.SetOrientation(0,0,np.degrees(s['yaw']));cam=person.renderer.GetActiveCamera();cam.SetFocalPoint(0,-.72,2.10);cam.SetPosition(5,-10,3.2);cam.SetParallelScale(2.8)
        person.window.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(person.window);f.SetInputBufferTypeToRGBA();f.ReadFrontBufferOff();f.Update()
        return vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(size,size,4)[::-1].copy()
    return person,frame


def render(out,size=480):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);person,frame=create(size);tmp=out/'composition.tmp.webm';dest=out/'composition.webm';n=int(rig.DURATION*24)
    p=None
    try:
        p=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{size}x{size}','-r','24','-i','-','-an','-c:v','libvpx-vp9','-threads','3','-pix_fmt','yuva420p','-b:v','0','-crf','20','-deadline','realtime','-cpu-used','4','-auto-alt-ref','0',str(tmp)],stdin=subprocess.PIPE)
        for i in range(n):
            im=frame(i/24);p.stdin.write(im.tobytes())
            if i in (0,24,48,93,120,137,174,239):Image.fromarray(im).save(out/f'frame_{i:03}.png')
        p.stdin.close()
        if p.wait():raise RuntimeError('Encoder failed')
        v=bridge.video(tmp,n);bridge.check_alpha(tmp,v,n);tmp.rename(dest)
    finally:
        if p is not None and p.poll() is None:p.kill();p.wait()
        person.close()
    (out/'manifest.json').write_text(json.dumps(dict(version='0.29.0-dev',frames=n,fps=24,size=[size,size],alpha_verified=True,sha256=bridge.sha(dest),limitations=['Procedural stylized character, not photorealistic.','Ankle anchors and staged turns; no dynamic balance, sole contact or collision physics.']),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--size',type=int,choices=(480,720,1080),default=480);a=p.parse_args();render(a.output,a.size)
