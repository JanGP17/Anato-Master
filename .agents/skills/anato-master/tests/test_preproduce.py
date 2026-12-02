import sys, tempfile, unittest, wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import preproduce as p
import anato as a

class Preproduce(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        a.init(self.root,'joemi','Prueba sintética'); o=self.root/'originales'
        self.text='Tracto iliotibial. El ligamento cruzado anterior estabiliza la rodilla. Durante la flexión, el menisco medial acompaña el movimiento. El ligamento cruzado anterior se relaciona con la lesión.'
        (o/'guion.md').write_text('# '+self.text,encoding='utf-8')
        with wave.open(str(o/'voz.wav'),'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\0\0'*8000*24)
        project=a.load(self.root/'proyecto.json'); project.update(guion='originales/guion.md',narracion='originales/voz.wav'); a.dump(self.root/'proyecto.json',project)
        (o/'fixture.txt').write_text('synthetic')
        a.dump(self.root/'recursos.json',[dict(id='R1',cliente='joemi',derechos='AUTORIZADO',archivo='originales/fixture.txt',terminos=['lca']),dict(id='R2',cliente='otro',derechos='AUTORIZADO',archivo='originales/fixture.txt',terminos=['lca']),dict(id='R3',cliente='joemi',derechos='PENDIENTE',archivo='originales/fixture.txt',terminos=['lca'])])
        a.dump(o/'catalogo.json',[dict(id='lca',texto='Ligamento cruzado anterior',alias=['ligamento cruzado']),dict(id='menisco',texto='Menisco medial')])
    def test_proposal_and_apply(self):
        r=p.prepare(self.root,termfile='originales/catalogo.json',seconds=7)
        self.assertTrue(all(f['recomendaciones_efectos']['estado']=='PROPUESTA_NO_APROBADA' and 1<=len(f['recomendaciones_efectos']['efectos'])<=3 for f in r['fichas']))
        self.assertTrue(all('recomendaciones_efectos' not in scene for scene in r['escenas']))
        self.assertEqual(r['total_frames'],576); self.assertEqual(' '.join(x['texto_narrado'] for x in r['fichas']),self.text)
        self.assertEqual(r['escenas'][0]['inicio'],0); self.assertEqual(r['escenas'][-1]['fin'],576)
        self.assertTrue(all(x['fin']==y['inicio'] for x,y in zip(r['escenas'],r['escenas'][1:])))
        self.assertEqual(sum(c['texto']=='Ligamento cruzado anterior' for c in r['cues']),2)
        self.assertTrue(all(c['metodo']=='ESTIMADA' for c in r['cues'])); self.assertEqual({z for f in r['fichas'] for z in f['candidatos_banco']},{'R1'})
        self.assertIn('ligamento cruzado anterior',{z for f in r['fichas'] for z in f['terminos_por_revisar']})
        p.run(self.root,termfile='originales/catalogo.json',seconds=7); self.assertEqual(a.load(self.root/'escenas.json'),[])
        p.run(self.root,termfile='originales/catalogo.json',seconds=7,apply=True); before=a.load(self.root/'escenas.json'); self.assertTrue(all(not x['recursos'] for x in before)); self.assertRaises(ValueError,p.run,self.root,apply=True); self.assertEqual(a.load(self.root/'escenas.json'),before)
    def test_external_timestamps(self):
        ts=p.words(self.text); rows=[dict(palabra=t,inicio_s=.2+i*.5,fin_s=.4+i*.5) for i,t in enumerate(ts)]; a.dump(self.root/'originales/words.json',rows)
        r=p.prepare(self.root,'originales/words.json','originales/catalogo.json',7); self.assertEqual(r['metodo_temporal'],'PALABRAS_EXTERNAS_POR_REVISAR'); self.assertEqual(r['cues'][0]['frame'],round(rows[3]['inicio_s']*24)); self.assertTrue(all(x['metodo']=='ESTIMADA' for x in r['cues']))
        rows[0]['palabra']='diferente'; a.dump(self.root/'originales/words.json',rows); self.assertRaises(ValueError,p.prepare,self.root,'originales/words.json')
    def test_validation(self):
        self.assertRaises(ValueError,p.clean,'# Título\n- lista'); self.assertRaises(ValueError,p.prepare,self.root,seconds=0)
        project=a.load(self.root/'proyecto.json'); project['total_frames']=1; a.dump(self.root/'proyecto.json',project); self.assertRaises(ValueError,p.prepare,self.root)

if __name__=='__main__': unittest.main()
