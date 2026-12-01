import sys,tempfile,unittest,shutil
from pathlib import Path
from PIL import Image, ImageDraw
from test_pipeline import cmd,read,write
BASE=Path(__file__).resolve().parents[1]; CLI=BASE/'scripts/anato.py'; STUDIO=BASE/'scripts/studio.py'
sys.path.insert(0,str(BASE/'scripts'))
from studio import inspect_layout

class Geometry(unittest.TestCase):
    def test_crossings(self):
        a=dict(id='A',tipo='conector',puntos=[[10,10],[100,100]],inicio=0,fin=12)
        b=dict(id='B',tipo='conector',puntos=[[10,100],[100,10]],inicio=0,fin=12)
        self.assertTrue(inspect_layout({'capas':[a,b]},24)[0])
        b.update(inicio=12,fin=24); self.assertFalse(inspect_layout({'capas':[a,b]},24)[0])

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe') and Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf').exists(),'requiere ffmpeg y fuente de prueba local')
class Studio(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'p'
            def cli(c,*x,ok=True): return cmd(sys.executable,CLI,c,root,*x,ok=ok)
            def st(c,*x,ok=True): return cmd(sys.executable,STUDIO,c,root,*x,ok=ok)
            cli('init','--cliente','joemi','--tema','PRUEBA GEOMÉTRICA')
            o=root/'originales'; Image.new('RGB',(1920,1080),'#192536').save(o/'fondo.png')
            im=Image.new('RGBA',(600,500)); d=ImageDraw.Draw(im); d.rounded_rectangle((40,30,540,470),radius=60,fill='#B2C9EA'); d.ellipse((170,120,420,370),fill='#007AFF'); d.point((5,5),fill='#FFFFFF'); im.save(o/'figura.png')
            shutil.copyfile('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',o/'fuente.ttf')
            (o/'guion.md').write_text('Figura de prueba; no anatomía.')
            cmd('ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=1','-c:a','pcm_s16le',o/'voz.wav')
            p=read(root/'proyecto.json'); p.update(guion='originales/guion.md',narracion='originales/voz.wav',mezcla='originales/voz.wav',fondo='originales/fondo.png',total_frames=24); write(root/'proyecto.json',p)
            write(root/'recursos.json',[dict(id='fig',cliente='joemi',archivo='originales/figura.png',fuente='sintética',localizador='fixture',licencia='propia',atribucion='prueba',derechos='AUTORIZADO')])
            l={'capas':[dict(id='fig',tipo='imagen',archivo='originales/figura.png',recurso='fig',rect=[160,200,650,550],entrada='scale',entrada_frames=5,origen=[400,400]),dict(id='zoom',tipo='lupa',archivo='originales/figura.png',recurso='fig',rect=[1010,250,560,560],crop=[160,110,270,270],inicio=5,entrada='fade',entrada_frames=4),dict(id='r',tipo='conector',puntos=[[700,220],[950,220],[1030,330]],inicio=4,entrada_frames=5,grosor=7),dict(id='label',tipo='tarjeta',texto='Prueba de capas',fuente='originales/fuente.ttf',rect=[780,50,620,110],color='#20242B',contorno=0,tamano=50,entrada='slide',entrada_frames=4)]}
            write(o/'capas.json',l); write(root/'escenas.json',[dict(id='B01',inicio=0,fin=24,clip='clips/B01.mp4',recursos=['fig'],dependencias=[],composicion='originales/capas.json')]); write(root/'cues.json',[dict(escena='B01',frame=0,fin=24,texto='Figura',tipo='narrado',metodo='ESTIMADA',sfx=None)])
            st('masks'); m=read(root/'evidencias/mascaras/informe.json')[0]; self.assertGreater(m['componentes_pequenos'],0); self.assertGreater(m['pixeles_irregularidad_5px'],0)
            st('compose'); self.assertFalse(read(root/'output/composiciones.json')['B01']['cache']); st('compose'); self.assertTrue(read(root/'output/composiciones.json')['B01']['cache'])
            cli('render'); st('compress','--mb','0.4'); self.assertEqual(read(root/'output/compresion.json')['estado'],'REVISAR_VISUALMENTE')
            write(o/'words.json',[dict(palabra='Figura',inicio_s=.1,fin_s=.3),dict(palabra='de',inicio_s=.3,fin_s=.4),dict(palabra='prueba',inicio_s=.4,fin_s=.6),dict(palabra='figura',inicio_s=.7,fin_s=.9)])
            write(o/'terms.json',[dict(escena='B01',texto='figura'),dict(escena='B01',texto='figura de prueba')]); st('sync','--palabras','originales/words.json','--terminos','originales/terms.json'); r=read(root/'output/sync_propuestas.json'); self.assertEqual(len(r['ambiguos_o_ausentes']),1); self.assertEqual(r['cues_propuestos'][0]['frame'],2); self.assertEqual(r['cues_propuestos'][0]['metodo'],'ESTIMADA')
            l['capas'][3]['texto']='Cambio'; write(o/'capas.json',l); self.assertNotEqual(cli('render',ok=False).returncode,0); st('compose'); self.assertFalse(read(root/'output/composiciones.json')['B01']['cache']); cli('render')
            l['capas'].append(dict(id='r2',tipo='conector',puntos=[[800,50],[800,700]],inicio=0,entrada_frames=4)); write(o/'capas.json',l); self.assertNotEqual(st('compose',ok=False).returncode,0)
if __name__=='__main__': unittest.main()
