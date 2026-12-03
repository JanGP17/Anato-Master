"""Anato Motion bridge against the actual Anato Master candidate."""
import shutil
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from PIL import Image, ImageDraw
HERE=Path(__file__).resolve()
MASTER=HERE.parents[1]/'scripts'
MOTION=HERE.parents[2]/'anato-motion'/'scripts'
sys.path.insert(0,str(MASTER)); sys.path.insert(0,str(MOTION))
import anato as a
import bridge

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
class MotionNativeContract(unittest.TestCase):
    def test_native_assembly(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'fixture'; a.init(root,'motion-fixture','Synthetic 3D contract'); d=root/'originales'
            Image.new('RGB',(1920,1080),'navy').save(d/'bg.png')
            im=Image.new('RGBA',(64,64)); ImageDraw.Draw(im).ellipse((10,10,54,54),fill=(235,120,30,255)); im.save(d/'fg.png')
            bridge.run('ffmpeg','-v','error','-loop','1','-framerate','24','-i',d/'fg.png','-frames:v','24','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-auto-alt-ref','0',d/'fg.webm')
            (d/'code.py').write_text('# synthetic fixture'); (d/'guion.txt').write_text('Synthetic test, not clinical content.')
            with wave.open(str(d/'voice.wav'),'wb') as f:
                f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000); f.writeframes(b'\0\0'*48000)
            p=a.load(root/'proyecto.json'); p.update(guion='originales/guion.txt',narracion='originales/voice.wav',mezcla='originales/voice.wav',fondo='originales/bg.png',total_frames=24); a.dump(root/'proyecto.json',p)
            spec=dict(scene_id='M01',resource_id='MOT',client='motion-fixture',start=0,end=24,rect=[200,200,640,640],alpha='originales/fg.webm',background='originales/bg.png',code='originales/code.py',source='test',model_version='fixture',license='propia',attribution='test',rights='AUTORIZADO')
            report=bridge.compose(root,spec)
            a.dump(root/'recursos.json',[report['recurso']]); a.dump(root/'escenas.json',[report['escena']]); a.dump(root/'cues.json',[dict(escena='M01',frame=0,fin=24,texto='Fixture',tipo='accion',metodo='NO_APLICA',sfx=None)])
            self.assertEqual(a.preflight(root),0); self.assertEqual(a.render(root),0)
            candidate=root/'output/candidato.mp4'; a.video_ok(candidate,24,True); a.decode(candidate)
            self.assertEqual(a.audio_hash(candidate),a.audio_hash(root/'output/mezcla.aac.m4a'))
            self.assertEqual(a.evidence(root),0); self.assertEqual(a.audit(root),2)

if __name__=='__main__': unittest.main()
