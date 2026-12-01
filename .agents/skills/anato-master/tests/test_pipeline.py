import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
CLI=Path(__file__).resolve().parents[1]/'scripts/anato.py'
def cmd(*args,ok=True):
    r=subprocess.run([str(x) for x in args],capture_output=True,text=True)
    if ok and r.returncode: raise AssertionError(r.stdout+'\n'+r.stderr)
    return r

def read(p): return json.loads(p.read_text())
def write(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requiere ffmpeg')
class Pipeline(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'proyecto'
            def cli(sub,*extra,ok=True): return cmd(sys.executable,CLI,sub,root,*extra,ok=ok)
            cli('init','--cliente','joemi','--tema','PRUEBA SINTÉTICA')
            self.assertNotEqual(cli('preflight',ok=False).returncode,0)
            self.assertEqual(len(list((root/'identidad/sonidos').glob('*.wav'))),4)
            self.assertNotEqual(cli('init','--cliente','joemi','--tema','overwrite',ok=False).returncode,0)
            (root/'originales/guion.md').write_text('Prueba de motor, no narración anatómica.')
            (root/'originales/evidencia.txt').write_text('Fixture sintética de prueba del gate, no evidencia anatómica real.')
            for i,col in enumerate(['navy','teal']):
                cmd('ffmpeg','-v','error','-f','lavfi','-i',f'color=c={col}:s=1920x1080:r=24','-frames:v','12','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','2',root/f'clips/b{i}.mp4')
            cmd('ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=1','-c:a','pcm_s16le',root/'originales/voz.wav')
            p=read(root/'proyecto.json'); p.update(guion='originales/guion.md',narracion='originales/voz.wav',mezcla='originales/voz.wav',fondo='clips/b0.mp4',firma='TEST',perfil_estado='APROBADO',aprobacion_identidad='originales/evidencia.txt',total_frames=24); write(root/'proyecto.json',p)
            write(root/'recursos.json',[dict(id='r1',cliente='joemi',archivo='clips/b0.mp4',fuente='sintética local',localizador='prueba',licencia='propia de prueba',atribucion='prueba',derechos='AUTORIZADO')])
            write(root/'escenas.json',[dict(id=f'b{i}',inicio=i*12,fin=(i+1)*12,clip=f'clips/b{i}.mp4',recursos=['r1'],dependencias=[]) for i in range(2)])
            cues=[dict(escena=f'b{i}',frame=i*12,fin=(i+1)*12,texto='Prueba',tipo='narrado',metodo='ESCUCHA',sfx=None) for i in range(2)]; write(root/'cues.json',cues)
            cli('preflight'); cues[0]['sfx']='03_Desplazamiento.wav'; write(root/'cues.json',cues); self.assertNotEqual(cli('preflight',ok=False).returncode,0)
            cues[0]['sfx']=None; write(root/'cues.json',cues)
            cli('render'); self.assertEqual(sum(b['reutilizado'] for b in read(root/'output/render.json')['bloques']),0)
            cli('render'); self.assertEqual(sum(b['reutilizado'] for b in read(root/'output/render.json')['bloques']),2)
            cli('samples'); self.assertEqual(len(list((root/'evidencias/muestras').glob('*.png'))),6)
            cli('evidence'); self.assertNotEqual(cli('audit',ok=False).returncode,0)
            q=read(root/'qa.json'); self.assertTrue(all(c['estado']=='PENDIENTE' for c in q['checks']))
            for c in q['checks']: c.update(estado='CONFORME',responsable='fixture sintética',metodo='prueba de esquema',observacion='registro artificial para probar el gate',evidencia=['originales/evidencia.txt'])
            write(root/'qa.json',q); cli('audit'); self.assertEqual(read(root/'output/auditoria.json')['estado'],'LISTO_PARA_REVISION_USUARIO')
            (root/'originales/guion.md').write_text('Cambio posterior al render.')
            self.assertNotEqual(cli('audit',ok=False).returncode,0)
if __name__=='__main__': unittest.main()
