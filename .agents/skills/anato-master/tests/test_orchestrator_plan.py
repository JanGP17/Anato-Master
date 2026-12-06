import shutil, tempfile, unittest, wave, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import orchestrator as o
import anato as a

FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe') and FONT.exists(),'requiere ffmpeg y fuente local')
class PlannedWorkflow(unittest.TestCase):
    def test_planner_and_dynamic_background(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'p'; a.init(root,'joemi','Prueba dinámica sintética'); orig=root/'originales'
            (orig/'guion.txt').write_text('Figura de prueba.'); (orig/'ancla.txt').write_text('Fixture geométrica')
            Image.new('RGBA',(300,300),'#B2C9EA').save(orig/'fig.png'); shutil.copy(FONT,orig/'font.ttf')
            with wave.open(str(orig/'voz.wav'),'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b'\x00\x00'*48000)
            a.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=1920x1080:r=24','-frames:v','24','-an','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',orig/'fondo.mp4'])
            p=a.load(root/'proyecto.json'); p.update(guion='originales/guion.txt',narracion='originales/voz.wav',mezcla='originales/voz.wav',fondo='originales/fondo.mp4',total_frames=24); a.dump(root/'proyecto.json',p)
            a.dump(root/'recursos.json',[dict(id='R',cliente='joemi',archivo='originales/fig.png',fuente='fixture',localizador='fixture',licencia='propia',atribucion='fixture',derechos='AUTORIZADO')]); a.dump(root/'escenas.json',[dict(id='B',inicio=0,fin=24,clip='clips/B.mp4',recursos=['R'],dependencias=[])]); a.dump(root/'cues.json',[dict(escena='B',frame=3,fin=24,texto='Figura',tipo='narrado',metodo='ESTIMADA',sfx=None)])
            a.dump(root/'planes.json',[dict(escena='B',capas=[dict(id='fig',tipo='imagen',recurso='R',archivo='originales/fig.png',auto_rect=True,entrada_frames=3)],rotulos=[dict(id='label',objetivo='fig',ancla_px=[40,100],texto='Figura',fuente='originales/font.ttf',evidencia_ancla='originales/ancla.txt',inicio=3)])])
            self.assertEqual(o.run(root),2); self.assertEqual(a.load(root/o.STATE)['etapa'],'planificacion'); self.assertFalse((root/'clips/B.mp4').exists())
            self.assertEqual(o.run(root,apply_plans=True),2)
            self.assertEqual(a.load(root/o.STATE)['etapa'],'quality_gate')
            self.assertFalse((root/'clips/B.mp4').exists())
            self.assertFalse((root/'output/candidato.mp4').exists())
            # Synthetic fixture: model an explicit review transition, not real phonetic validation.
            cues=a.load(root/'cues.json'); cues[0]['metodo']='ESCUCHA'; a.dump(root/'cues.json',cues)
            self.assertEqual(o.run(root,apply_plans=True),2); state=a.load(root/o.STATE); self.assertEqual(state['etapa'],'auditoria',state)
            for step in ('planificacion','composicion','render','frame_quality','muestras','evidencia'): self.assertEqual(state['etapas'][step]['estado'],'OK')
            candidate=root/'output/candidato.mp4'; a.video_ok(candidate,24,True); a.decode(candidate); before=a.sha(candidate)
            report=a.load(root/'output/frame_quality.json')
            self.assertEqual(report['candidate_sha256'],before)
            self.assertGreaterEqual(report['muestras'],3)
            self.assertTrue(any(f['capas'] for f in report['fotogramas']))
            self.assertEqual(o.run(root),2); self.assertEqual(a.sha(candidate),before); self.assertEqual(a.load(root/o.STATE)['etapa'],'auditoria')

if __name__=='__main__': unittest.main()
