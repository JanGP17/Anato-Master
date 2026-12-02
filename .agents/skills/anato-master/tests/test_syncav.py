import sys, tempfile, unittest, wave, shutil
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import syncav as m
import anato as a

FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requiere ffmpeg')
class SyncAV(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)/'p'; r=self.root; a.init(r,'joemi','Fixture'); o=r/'originales'
        (o/'guion.txt').write_text('Menisco medial. Menisco medial.',encoding='utf-8')
        with wave.open(str(o/'voz.wav'),'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.sin(np.arange(96000)*2*np.pi*220/48000)*5000).astype('<i2').tobytes())
        Image.new('RGBA',(300,300),'#A9C9DD').save(o/'fig.png'); Image.new('RGB',(1920,1080),'#102030').save(o/'fondo.png');
        if FONT.exists(): shutil.copy(FONT,o/'font.ttf')
        p=a.load(r/'proyecto.json'); p.update(guion='originales/guion.txt',narracion='originales/voz.wav',mezcla='originales/voz.wav',fondo='originales/fondo.png',total_frames=48); a.dump(r/'proyecto.json',p)
        a.dump(r/'escenas.json',[dict(id='B',inicio=0,fin=48,clip='clips/B.mp4',recursos=['R'],dependencias=[],composicion='originales/capas.json')]); a.dump(r/'recursos.json',[dict(id='R',cliente='joemi',archivo='originales/fig.png',fuente='fixture',localizador='fixture',licencia='propia',atribucion='fixture',derechos='AUTORIZADO')]);
        a.dump(r/'cues.json',[dict(escena='B',frame=10,fin=24,texto='Menisco medial',tipo='narrado',metodo='ESCUCHA',sfx='02_Toque.wav'),dict(escena='B',frame=30,fin=48,texto='Menisco medial',tipo='narrado',metodo='ESTIMADA',sfx=None)])
        a.dump(o/'capas.json',dict(capas=[dict(id='fig',tipo='imagen',archivo='originales/fig.png',recurso='R',rect=[600,200,600,600],entrada_frames=3),dict(id='label',tipo='texto',texto='Menisco medial',fuente='originales/font.ttf',rect=[80,200,460,110],inicio=10,fin=24,entrada_frames=8),dict(id='line',tipo='conector',puntos=[[540,255],[700,400]],inicio=10,fin=24,entrada_frames=12)]))
        self.marks=[dict(palabra=x,inicio_s=t,fin_s=t+.15) for x,t in [('Menisco',.25),('medial',.5),('Menisco',1.125),('medial',1.4)]]; a.dump(o/'palabras.json',self.marks)
        self.spec=dict(palabras='originales/palabras.json',vinculos=[dict(cue=i,rotulo='label',conector='line',objetivo='fig',ocurrencia=i+1) for i in range(2)],sonidos=[dict(cue=0,archivo='02_Toque.wav',ganancia_db=-22)]); a.dump(r/m.SPEC,self.spec)
    def test_retime_and_mix(self):
        r=self.root; before=a.sha(r/'originales/capas.json'); self.assertEqual(m.check(r),2); self.assertEqual(a.sha(r/'originales/capas.json'),before)
        self.assertEqual(m.check(r,apply=True),0); cues=a.load(r/'cues.json'); self.assertEqual([x['frame'] for x in cues],[6,27]); self.assertEqual(cues[0]['metodo'],'ESTIMADA'); self.assertEqual(cues[0]['fin'],48)
        layers=a.load(r/'originales/capas.json')['capas']; self.assertEqual([(x['inicio'],x['fin']) for x in layers[1:]],[(6,48),(6,48)])
        self.assertEqual(m.mix(r),0); self.assertEqual(m.check(r),0); report=a.load(r/m.MIX_REPORT); self.assertEqual(report['samples'],96000); self.assertEqual(report['eventos'][0]['muestra_inicio'],12000)
        voice=m.pcm(r,'originales/voz.wav',1); mixed=m.pcm(r,m.MIX,1); stop=report['eventos'][0]['muestra_fin']; self.assertTrue(np.allclose(voice[:12000],mixed[:12000],atol=2e-6)); self.assertTrue(np.allclose(voice[stop:],mixed[stop:],atol=2e-6)); self.assertGreater(float(np.max(np.abs(mixed[12000:stop]-voice[12000:stop]))),.0001)
        self.assertIn(m.SPEC,m.verify(r)); self.spec['sonidos'][0]['ganancia_db']=-25; a.dump(r/m.SPEC,self.spec); self.assertRaises(ValueError,m.verify,r)
    def test_animated_word_retime(self):
        r=self.root; path=r/'originales/capas.json'; layout=a.load(path)
        layout['capas'][1]['palabras_animadas']=dict(frames=[10,16],entrada_frames=3,color_activo='#65DAFF'); a.dump(path,layout)
        self.assertEqual(m.check(r),2)
        self.assertEqual(m.check(r,apply=True),0)
        layout=a.load(path); label=layout['capas'][1]
        self.assertEqual(label['palabras_animadas']['frames'],[6,12]); self.assertEqual(label['inicio'],6)
        label['palabras_animadas']['frames'][1]=14; a.dump(path,layout)
        report,_,_=m.analyze(r)
        self.assertEqual(report['estado'],'AJUSTES_PENDIENTES'); self.assertTrue(any(x.get('campo')=='palabras_animadas.frames' for x in report['cambios']))
        self.assertEqual(m.check(r,apply=True),0); self.assertEqual(a.load(path)['capas'][1]['palabras_animadas']['frames'],[6,12])
    def test_ambiguity_and_protection(self):
        r=self.root; self.spec['vinculos'][0].pop('ocurrencia'); a.dump(r/m.SPEC,self.spec); self.assertRaises(ValueError,m.analyze,r)
        self.spec['vinculos'][0]['ocurrencia']=1; self.spec['sonidos'][0]['archivo']='03_Desplazamiento.wav'; a.dump(r/m.SPEC,self.spec); self.assertRaises(ValueError,m.analyze,r)
        self.spec['sonidos'][0]['archivo']='02_Toque.wav'; a.dump(r/m.SPEC,self.spec); layers=a.load(r/'originales/capas.json'); layers['capas'][0]['fin']=30; a.dump(r/'originales/capas.json',layers); self.assertEqual(m.check(r,apply=True),2)
        layers['capas'][0]['fin']=48; a.dump(r/'originales/capas.json',layers); (r/'output/candidato.mp4').write_bytes(b'protected'); self.assertRaises(ValueError,m.check,r,True); self.assertRaises(ValueError,m.mix,r)
    @unittest.skipUnless(FONT.exists(),'fuente de prueba no instalada')
    def test_render_dependency_gate(self):
        r=self.root; self.assertEqual(m.check(r,apply=True),0); self.assertEqual(m.mix(r),0)
        import studio
        studio.compose(r); a.render(r); a.video_ok(r/'output/candidato.mp4',48,True); a.decode(r/'output/candidato.mp4'); self.assertIn(m.SPEC,a.inspect(r,True)[-1]); self.assertFalse(a.inspect(r,True)[4])
        self.marks[0]['inicio_s']=.35; a.dump(r/'originales/palabras.json',self.marks); self.assertTrue(any('sincronización' in x for x in a.inspect(r,True)[4]))

if __name__=='__main__': unittest.main()
