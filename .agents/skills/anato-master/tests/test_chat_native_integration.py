import shutil, sys, tempfile, unittest, wave
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import anato as a
import studio as st
import presets

FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe') and FONT.exists(),'requires FFmpeg and local test font')
class ChatNativeIntegration(unittest.TestCase):
    def test_composition_assembly_and_gate(self):
        import cairosvg  # CI installs the optional backend for this test.
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'fixture'; a.init(root,'fixture','Synthetic integration'); o=root/'originales'
            Image.new('RGB',(1920,1080),'#14243A').save(o/'bg.png')
            im=Image.new('RGBA',(300,400)); ImageDraw.Draw(im).rounded_rectangle((50,15,250,380),radius=60,fill='#D2E6F2'); im.save(o/'figure.png')
            shutil.copyfile(FONT,o/'font.ttf'); (o/'script.txt').write_text('Synthetic fixture, not clinical content.')
            with wave.open(str(o/'voice.wav'),'wb') as f:
                f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000); f.writeframes(b'\0\0'*48000*6)
            p=a.load(root/'proyecto.json'); p.update(guion='originales/script.txt',narracion='originales/voice.wav',mezcla='originales/voice.wav',fondo='originales/bg.png',total_frames=144); a.dump(root/'proyecto.json',p)
            a.dump(root/'recursos.json',[dict(id='fig',cliente='fixture',archivo='originales/figure.png',fuente='fixture',localizador='fixture',licencia='propia',atribucion='fixture',derechos='AUTORIZADO')])
            a.dump(root/'identidad/palette.json',dict(texto='#EFF8FF',contorno='#101D30',acento='#79E7F3',foco='#55DDEE',sombra='#000000'))
            base=dict(id='fig',tipo='imagen',archivo='originales/figure.png',recurso='fig',rect=[630,310,300,400],entrada_frames=6,preset='profundidad')
            label=dict(id='label',tipo='texto',texto='Prueba de texto',fuente='originales/font.ttf',rect=[970,430,760,120],preset='rotulo_narrado',inicio=8,entrada='none',palabras_animadas=dict(frames=[8,16,25],entrada_frames=4))
            layouts=[
                dict(capas=[dict(base,movimiento=dict(inicio=13,fin=34,desde=[0,0,0,1],hasta=[0,0,-45,1],pivote=[150,60]),revelado=dict(inicio=6,fin=12,direccion='abajo',suavizado_px=12)),dict(id='line',tipo='conector',preset='conector_protagonista',puntos=[[780,610],[1110,500],[1250,500]],inicio=12,entrada_frames=6,ancla_movil=dict(capa='fig',punto_local=[150,300]))]),
                dict(capas=[dict(base,esquematico=True,deformacion=dict(inicio=8,fin=40,amplitud_px=18)),dict(id='flow',tipo='flujo',preset='flujo_ilustrativo',puntos=[[1050,600],[1400,450],[1650,600]],sentido=1,velocidad_px_s=240,entrada_frames=5)],transicion=dict(tipo='fundido',entrada_frames=5,salida_frames=5,color='#14243A')),
                dict(capas=[dict(base),dict(id='f',tipo='foco',preset='foco_suave',rect=[710,345,130,130],pulso_focal=dict(periodo_frames=24,opacidad_min=.4)),label],camara=dict(inicio=8,fin=35,desde=[960,540,1],hasta=[960,540,1.05]))]
            scenes=[]; cues=[]
            for i,layout in enumerate(layouts):
                sid=f'B{i+1:02}'; draft=f'originales/{sid}_draft.json'; dest=f'originales/{sid}.json'; a.dump(root/draft,dict(layout,duracion_frames=48))
                self.assertEqual(presets.materialize(root,draft,'identidad/palette.json',dest)['estado'],'REVISAR_ANTES_DE_VINCULAR')
                scenes.append(dict(id=sid,inicio=i*48,fin=(i+1)*48,clip=f'clips/{sid}.mp4',recursos=['fig'],dependencias=[],composicion=dest)); cues.append(dict(escena=sid,frame=i*48+12,fin=(i+1)*48,texto='Fixture',tipo='narrado',metodo='ESTIMADA',sfx=None))
            a.dump(root/'escenas.json',scenes); a.dump(root/'cues.json',cues)
            self.assertEqual(a.preflight(root),0); self.assertEqual(st.compose(root),0)
            records=a.load(root/'output/composiciones.json'); self.assertEqual(sum(x['frames'] for x in records.values()),144); self.assertTrue(all(not x['cache'] for x in records.values()))
            self.assertEqual(st.compose(root),0); self.assertTrue(all(x['cache'] for x in a.load(root/'output/composiciones.json').values()))
            self.assertEqual(a.render(root),0); candidate=root/'output/candidato.mp4'; a.video_ok(candidate,144,True); a.decode(candidate)
            self.assertEqual(a.audio_hash(candidate),a.audio_hash(root/'output/mezcla.aac.m4a'))
            self.assertEqual(a.samples(root),0); self.assertEqual(len(a.load(root/'evidencias/muestras/indice.json')['muestras']),9)
            self.assertEqual(a.evidence(root),0); self.assertEqual(a.audit(root),2); self.assertEqual(a.load(root/'output/auditoria.json')['estado'],'BLOQUEADO')
            self.assertTrue(all(c['estado']=='PENDIENTE' for c in a.load(root/'qa.json')['checks']))
            before=a.sha(candidate)
            with self.assertRaises(ValueError): presets.materialize(root,'originales/B01_draft.json','identidad/palette.json','originales/new.json')
            changed=a.load(root/'originales/B03.json'); changed['capas'][-1]['texto']='Otro texto'; a.dump(root/'originales/B03.json',changed)
            self.assertTrue(a.inspect(root,True)[4]); self.assertEqual(a.sha(candidate),before)

if __name__=='__main__': unittest.main()
