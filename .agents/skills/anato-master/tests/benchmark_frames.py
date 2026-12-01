"""Measure compositor only, not decode, pipe, FFmpeg encoding or end-to-end time."""
import argparse, json, platform, statistics, time
from PIL import Image, __version__ as pillow_version
from test_performance import fixture, s


def measure(n,dynamic,optimized):
    bg,layers=fixture(n); cache=s.FrameReuse(layers,n,None if dynamic else bg) if optimized else None
    elapsed=0.0
    for f in range(n):
        # A changing background never qualifies for frame reuse. Prepare raw outside timer.
        raw=Image.new('RGB',(s.W,s.H),(f%256,(f//256)%256,120)).tobytes() if dynamic else None
        t=time.perf_counter()
        if optimized: out=cache.render(f,raw)
        else: out=s.frame(Image.frombytes('RGB',(s.W,s.H),raw).convert('RGBA') if dynamic else bg,layers,n,f).tobytes()
        elapsed+=time.perf_counter()-t
        if len(out)!=s.W*s.H*3: raise ValueError('RGB incompleto')
    return elapsed,cache.reused if cache else 0


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--frames',type=int,default=240); p.add_argument('--repeats',type=int,default=3); z=p.parse_args()
    if not 48<=z.frames<=2400 or not 1<=z.repeats<=7: p.error('frames 48–2400; repeticiones 1–7')
    rows=[]
    for dynamic in (False,True):
        base=[]; opt=[]; reused=[]
        for i in range(z.repeats):
            for mode in (False,True) if i%2==0 else (True,False):
                t,h=measure(z.frames,dynamic,mode)
                if mode: opt.append(t); reused.append(h)
                else: base.append(t)
        a,b=statistics.median(base),statistics.median(opt)
        rows.append(dict(fondo='dinamico_cambio_cada_frame' if dynamic else 'estatico',frames=z.frames,baseline_s=round(a,4),optimizado_s=round(b,4),aceleracion=round(a/b,3),reduccion_tiempo_pct=round(100*(1-b/a),2),frames_reutilizados=reused[0],repeticiones=z.repeats))
    print(json.dumps({'alcance':'Solo generación RGB FHD, excluye preparación del fondo dinámico, codificación, lectura/escritura y auditoría; fixture sintético, no episodio real','python':platform.python_version(),'pillow':pillow_version,'resultados':rows},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
