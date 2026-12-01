import shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import studio as s
import anato as a


def fixture(n=48):
    bg=Image.new('RGBA',(s.W,s.H),'#223344')
    tiles=[]
    for i,mode in enumerate(('fade','scale','slide','none')):
        tile=Image.new('RGBA',(400,300)); draw=ImageDraw.Draw(tile)
        draw.ellipse((15,15,385,285),fill=(70+i*40,130,200,160),outline='#FFFFFF',width=3)
        l=dict(id=str(i),tipo='imagen',rect=[100+i*230,120+i*100,400,300],inicio=i*2,fin=n-i*2,entrada=mode,entrada_frames=6,origen=[300,260],dx=-75,dy=30)
        tiles.append((l,tile))
    tiles.append((dict(id='line',tipo='conector',puntos=[[100,100],[800,500],[950,550]],inicio=5,fin=n-4,entrada_frames=8,grosor=7,color='#D0F0FF80',color_contorno='#112233'),None))
    return bg,tiles


class Performance(unittest.TestCase):
    def test_static_pixels(self):
        n=48; bg,layers=fixture(n); original=bg.tobytes(); r=s.FrameReuse(layers,n,bg)
        for f in range(n): self.assertEqual(r.render(f),s.frame(bg,layers,n,f).tobytes(),f'frame {f}')
        self.assertEqual(r.calculated+r.reused,n); self.assertGreater(r.reused,20); self.assertEqual(bg.tobytes(),original)

    def test_dynamic_pixels_and_invalidation(self):
        n=48; _,layers=fixture(n); r=s.FrameReuse(layers,n)
        for f in range(n):
            bg=Image.new('RGB',(s.W,s.H),(f//3,90,120)); raw=bg.tobytes()
            self.assertEqual(r.render(f,raw),s.frame(bg.convert('RGBA'),layers,n,f).tobytes(),f'frame {f}')
        self.assertEqual(r.calculated+r.reused,n); self.assertGreater(r.reused,0)
        self.assertRaises(ValueError,r.render,n,raw); self.assertRaises(ValueError,r.render,0,b'bad')
        # A one-pixel change invalidates the cache even when layers are settled.
        bg=Image.new('RGB',(s.W,s.H),(10,90,120)); r.render(24,bg.tobytes()); bg.putpixel((0,0),(11,90,120)); changed=r.render(25,bg.tobytes()); self.assertEqual(changed[:3],bytes((11,90,120)))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requiere ffmpeg')
    def test_encoded_equivalence(self):
        n=48; bg,layers=fixture(n)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); outputs=[]; r=s.FrameReuse(layers,n,bg)
            for name,frames in [('baseline',(s.frame(bg,layers,n,f).tobytes() for f in range(n))),('optimized',(r.render(f) for f in range(n)))]:
                out=root/(name+'.mp4'); proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{s.W}x{s.H}','-r',str(s.FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','15','-pix_fmt','yuv420p','-video_track_timescale','24000',str(out)],stdin=subprocess.PIPE,stderr=subprocess.PIPE)
                try:
                    for frame in frames: proc.stdin.write(frame)
                    proc.stdin.close(); err=proc.stderr.read(); self.assertEqual(proc.wait(),0,err)
                finally:
                    if proc.poll() is None: proc.kill(); proc.wait()
                    proc.stderr.close()
                a.video_ok(out,n,True)
                outputs.append(a.run(['ffmpeg','-v','error','-i',out,'-map','0:v:0','-f','framehash','-hash','sha256','-']))
            self.assertEqual(outputs[0],outputs[1])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requiere ffmpeg')
    def test_dynamic_compose_integration(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'p'; a.init(root,'joemi','Fixture rendimiento'); orig=root/'originales'
            a.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=1920x1080:r=24','-frames:v','24','-an','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',orig/'fondo.mp4'])
            Image.new('RGBA',(240,200),(30,120,240,140)).save(orig/'fig.png')
            p=a.load(root/'proyecto.json'); p['fondo']='originales/fondo.mp4'; a.dump(root/'proyecto.json',p)
            a.dump(root/'recursos.json',[dict(id='fig',cliente='joemi',archivo='originales/fig.png')]); a.dump(root/'escenas.json',[dict(id='B',inicio=0,fin=24,clip='clips/B.mp4',recursos=['fig'],dependencias=[],composicion='originales/capas.json')]); a.dump(orig/'capas.json',dict(capas=[dict(id='fig',tipo='imagen',recurso='fig',archivo='originales/fig.png',rect=[600,250,600,500],entrada_frames=5)]))
            self.assertEqual(s.compose(root),0); out=root/'clips/B.mp4'; a.video_ok(out,24,True)
            record=a.load(root/'output/composiciones.json')['B']; perf=record['rendimiento']; self.assertEqual(perf['frames_calculados']+perf['frames_reutilizados'],24); self.assertFalse(record['cache'])
            decoded=a.run(['ffmpeg','-v','error','-i',out,'-map','0:v:0','-f','framehash','-hash','sha256','-']).decode(); hashes=[x.split(',')[-1].strip() for x in decoded.splitlines() if x and not x.startswith('#')]; self.assertEqual(len(hashes),24); self.assertGreater(len(set(hashes)),12)
            before=a.sha(out); self.assertEqual(s.compose(root),0); self.assertEqual(a.sha(out),before); self.assertEqual(a.load(root/'output/composiciones.json')['B']['rendimiento']['modo'],'clip_cache')

if __name__=='__main__': unittest.main()
