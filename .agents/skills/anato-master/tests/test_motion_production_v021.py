"""Run the actual Master orchestrator, not a substitute, on a synthetic Motion clip."""
import json, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
from PIL import Image
MASTER=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(MASTER))
import anato as a
import orchestrator

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
class ProductionMotionGate(unittest.TestCase):
    def test_full_orchestration_blocks_unapproved_motion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'trial';a.init(p,'motion-demo-test','Synthetic Motion orchestration contract');o=p/'originales'
            Image.new('RGB',(1920,1080),'#142439').save(o/'bg.png')
            a.run(['ffmpeg','-v','error','-loop','1','-framerate','24','-i',o/'bg.png','-frames:v','24','-c:v','libx264','-pix_fmt','yuv420p','-video_track_timescale','24000',o/'motion.mp4'])
            shutil.copy2(o/'motion.mp4',p/'clips/C01.mp4');(o/'guion.md').write_text('Prueba sintética de integración, no material clínico.',encoding='utf8')
            with wave.open(str(o/'voice.wav'),'wb') as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(48000);f.writeframes(b'\0\0'*48000)
            a.dump(o/'manifest.json',{'kind':'synthetic fixture','sha256':a.sha(o/'motion.mp4'),'frames':24})
            project=a.load(p/'proyecto.json');project.update(guion='originales/guion.md',narracion='originales/voice.wav',mezcla='originales/voice.wav',fondo='originales/bg.png',total_frames=24);a.dump(p/'proyecto.json',project)
            a.dump(p/'recursos.json',[dict(id='motion',cliente='motion-demo-test',archivo='originales/motion.mp4',fuente='synthetic fixture',localizador='test',licencia='own',atribucion='test',derechos='AUTORIZADO')])
            a.dump(p/'escenas.json',[dict(id='C01',inicio=0,fin=24,clip='clips/C01.mp4',recursos=['motion'],dependencias=['originales/manifest.json'])]);a.dump(p/'cues.json',[dict(escena='C01',frame=0,fin=24,texto='Rodilla',tipo='narrado',metodo='ESTIMADA')])
            self.assertEqual(orchestrator.run(p),2)
            state=a.load(p/'output/orquestador.json');self.assertEqual(state['etapa'],'auditoria');self.assertEqual(state['estado'],'BLOQUEADO')
            for stage in ('preflight','mascaras','mascaras_detalle','render','muestras','evidencia'):
                self.assertIn(stage,state['etapas'])
            self.assertEqual(a.load(p/'output/auditoria.json')['estado'],'BLOQUEADO');self.assertFalse((p/'.anato-cerrado.json').exists())
            candidate=p/'output/candidato.mp4';a.video_ok(candidate,24,True);a.decode(candidate);original=a.sha(candidate);qa=a.sha(p/'qa.json')
            self.assertEqual(orchestrator.run(p),2);self.assertEqual(a.sha(candidate),original);self.assertEqual(a.sha(p/'qa.json'),qa)
