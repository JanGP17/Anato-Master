import contextlib, io, shutil, tempfile, unittest, wave, sys
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import orchestrator as o
import anato as a

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requiere ffmpeg')
class Orchestrator(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)/'project'
        a.init(self.root,'joemi','Fixture'); r=self.root
        (r/'originales/guion.txt').write_text('Prueba de motor.')
        (r/'originales/evidencia.txt').write_text('Fixture, no evidencia real')
        with wave.open(str(r/'originales/voz.wav'),'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b'\x00\x00'*48000)
        p=a.load(r/'proyecto.json'); p.update(guion='originales/guion.txt',narracion='originales/voz.wav',mezcla='originales/voz.wav',fondo='clips/b.mp4',firma='TEST',perfil_estado='APROBADO',aprobacion_identidad='originales/evidencia.txt',total_frames=24); a.dump(r/'proyecto.json',p)
    def invoke(self,**kw):
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()): return o.run(self.root,**kw)
    def test_preparation_and_lock(self):
        self.assertEqual(self.invoke(),2); r=self.root; self.assertEqual(a.load(r/'escenas.json'),[])
        state=a.load(r/o.STATE); self.assertEqual(state['etapa'],'revision_preproduccion'); self.assertEqual(state['etapas']['preparacion']['estado'],'OK')
        t=state['etapas']['preparacion']['fecha']; self.assertEqual(self.invoke(),2); self.assertEqual(a.load(r/o.STATE)['etapas']['preparacion']['fecha'],t)
        with o.lock(r): self.assertRaises(ValueError,self.invoke)
        a.dump(r/'.anato-cerrado.json',{}); self.assertRaises(ValueError,self.invoke)
    def test_resume_real_render_and_archive(self):
        r=self.root; a.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=navy:s=1920x1080:r=24','-frames:v','24','-an','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',r/'clips/b.mp4'])
        a.dump(r/'recursos.json',[dict(id='R',cliente='joemi',archivo='clips/b.mp4',fuente='fixture',localizador='fixture',licencia='propia',atribucion='fixture',derechos='AUTORIZADO')]); a.dump(r/'escenas.json',[dict(id='B',inicio=0,fin=24,clip='clips/b.mp4',recursos=['R'],dependencias=[])]); a.dump(r/'cues.json',[dict(escena='B',frame=0,fin=24,texto='Prueba',tipo='narrado',metodo='ESCUCHA',sfx=None)])
        cues=a.load(r/'cues.json'); cues[0]['metodo']='ESTIMADA'; a.dump(r/'cues.json',cues)
        self.assertEqual(self.invoke(),2)
        self.assertEqual(a.load(r/o.STATE)['etapa'],'quality_gate')
        self.assertEqual(a.load(r/'output/quality_gate.json')['bloqueantes'],1)
        self.assertFalse((r/'output/candidato.mp4').exists())
        cues[0]['metodo']='ESCUCHA'; a.dump(r/'cues.json',cues)
        # A native CLI candidate alone is not proof of orchestration.
        with contextlib.redirect_stdout(io.StringIO()): a.render(r)
        external=a.sha(r/'output/candidato.mp4')
        self.assertEqual(self.invoke(),2)
        self.assertEqual(a.load(r/o.STATE)['etapa'],'revision_anterior')
        self.assertEqual(a.sha(r/'output/candidato.mp4'),external)
        # Remove only synthetic fixture artifacts before starting the real workflow.
        for rel in o.RENDER_OUTPUTS: (r/rel).unlink()
        self.assertEqual(self.invoke(),2); state=a.load(r/o.STATE); self.assertEqual(state['etapa'],'auditoria'); self.assertEqual(state['etapas']['render']['estado'],'OK')
        cand=r/'output/candidato.mp4'; first=a.sha(cand); qa=a.load(r/'qa.json'); qhash=a.sha(r/'qa.json'); render_time=state['etapas']['render']['fecha']
        self.assertEqual(self.invoke(),2); self.assertEqual(a.sha(r/'qa.json'),qhash); self.assertEqual(a.load(r/o.STATE)['etapas']['render']['fecha'],render_time)
        (r/'originales/evidencia_qa.txt').write_text('Fixture QA independiente')
        for c in qa['checks']: c.update(estado='CONFORME',responsable='fixture',metodo='fixture',observacion='fixture específico '+c['id']+str(c['escena']),evidencia=['originales/evidencia_qa.txt'])
        a.dump(r/'qa.json',qa)
        self.assertEqual(self.invoke(),2)
        self.assertEqual(a.load(r/o.STATE)['etapa'],'revision_evidencias')
        # Artificial records test the schema only, never real listening.
        review=a.load(r/'revision_evidencias.json')
        refs={'originales/evidencia_qa.txt':a.sha(r/'originales/evidencia_qa.txt')}
        for row in review['controles']: row.update(estado='REVISADO',evidencia_sha256=refs)
        for row in review['cues']: row.update(estado='ESCUCHADO',voz_frame=0,rotulo_frame=0,responsable='fixture',observacion='fixture sintético',evidencia_sha256=refs)
        for row in review['diagnosticos']: row.update(estado='REVISADO',responsable='fixture',observacion='fixture sintético')
        a.dump(r/'revision_evidencias.json',review)
        real_step=o.Workflow.step
        def fail_compression(w,name,*args,**kwargs):
            if name=='compresion': return w.block(name,'fixture: fallo de codificación')
            return real_step(w,name,*args,**kwargs)
        with patch.object(o.Workflow,'step',fail_compression):
            self.assertEqual(self.invoke(compress=True,mb=.4),2)
        state=a.load(r/o.STATE)
        self.assertEqual(state['etapas']['compresion']['estado'],'BLOQUEADO')
        self.assertNotIn('comprimida',state['entrega'])
        self.assertEqual(o.verify_delivery(r,cand)['sha256'],first)
        self.assertEqual(self.invoke(compress=True,mb=.4),0); self.assertTrue((r/'output/entrega_comprimida.mp4').exists()); self.assertEqual(a.sha(cand),first); self.assertEqual(a.load(r/o.STATE)['estado'],'LISTO_PARA_REVISION_USUARIO'); self.assertFalse((r/'.anato-cerrado.json').exists())
        state=a.load(r/o.STATE); self.assertEqual(state['entrega']['master']['sha256'],first)
        self.assertEqual(state['entrega']['comprimida']['estado'],'PENDIENTE_REVISION_VISUAL')
        self.assertEqual(o.verify_delivery(r,cand)['sha256'],first)
        frame_report=r/'output/frame_quality.json'; original_report=frame_report.read_bytes()
        frame_report.write_bytes(original_report+b' ')
        with self.assertRaises(ValueError): o.verify_delivery(r,cand)
        frame_report.write_bytes(original_report)
        audio_report=r/'output/audio_quality.json'; audio=a.load(audio_report)
        self.assertEqual(audio['candidate_sha256'],first)
        self.assertEqual(len(audio['cues']),1)
        self.assertEqual(audio['cues'][0]['estado'],'ESCUCHA_REQUERIDA')
        self.assertTrue(any(h['codigo']=='INICIO_CUE_SIN_ENERGIA' for h in audio['hallazgos']))
        original_audio_report=audio_report.read_bytes()
        audio_report.write_bytes(original_audio_report+b' ')
        with self.assertRaises(ValueError): o.verify_delivery(r,cand)
        audio_report.write_bytes(original_audio_report)
        copied=r/'copia.mp4'; shutil.copy2(cand,copied)
        self.assertEqual(o.verify_delivery(r,copied)['sha256'],first)
        with self.assertRaises(ValueError): o.verify_delivery(r,r/'output/entrega_comprimida.mp4')
        # Synthetic review exercises the gate only, not visual perception.
        copy=r/'output/entrega_comprimida.mp4'
        diag=a.load(r/'output/delivery_quality.json')
        self.assertEqual(diag['copy_sha256'],a.sha(copy))
        self.assertEqual(diag['fps'],24)
        self.assertTrue(diag['audio_identico'])
        review=a.load(r/'revision_compresion.json')
        for row in review['escenas']:
            row.update(estado='CONFORME',responsable='fixture',observacion='fixture '+row['escena'],evidencia_sha256=refs)
        a.dump(r/'revision_compresion.json',review)
        self.assertEqual(self.invoke(compress=True,mb=.4),0)
        self.assertEqual(o.verify_delivery(r,copy)['sha256'],a.sha(copy))
        original=copy.read_bytes()
        copy.write_bytes(original+b' ')
        with self.assertRaises(ValueError): o.verify_delivery(r,copy)
        self.assertEqual(o.verify_delivery(r,cand)['sha256'],first)
        copy.write_bytes(original)
        report=r/'output/delivery_quality.json'; saved=report.read_bytes()
        report.unlink()
        self.assertEqual(o.verify_delivery(r,cand)['sha256'],first)
        with self.assertRaises((ValueError,OSError)): o.verify_delivery(r,copy)
        report.write_bytes(saved)
        self.assertEqual(self.invoke(compress=True,mb=.5),2)
        self.assertEqual(a.load(r/o.STATE)['etapas']['revision_compresion']['estado'],'BLOQUEADO')
        self.assertEqual(o.verify_delivery(r,cand)['sha256'],first)
        with self.assertRaises(ValueError): o.verify_delivery(r,copy)
        self.assertEqual(copy.read_bytes(),original)
        self.assertEqual(self.invoke(compress=True,mb=.4),0)
        self.assertEqual(o.verify_delivery(r,cand)['sha256'],first)
        with copied.open('ab') as f: f.write(b'alterada')
        with self.assertRaises(ValueError): o.verify_delivery(r,copied)
        receipt=r/'output/render.json'; original=receipt.read_bytes()
        receipt.write_bytes(original+b' ')
        with self.assertRaises(ValueError): o.verify_delivery(r,cand)
        receipt.write_bytes(original)
        (r/'originales/evidencia_qa.txt').write_text('Alterada')
        with self.assertRaises(ValueError): o.verify_delivery(r,cand)
        self.assertEqual(self.invoke(),2); self.assertEqual(a.load(r/o.STATE)['etapa'],'revision_evidencias'); self.assertEqual(a.sha(cand),first)
        (r/'originales/evidencia.txt').write_text('Cambio de insumo'); self.assertEqual(self.invoke(),2); self.assertEqual(a.sha(cand),first); self.assertEqual(a.load(r/o.STATE)['etapa'],'revision_anterior')
        (r/'originales/guion.txt').unlink(); self.assertEqual(self.invoke(archive_stale=True),2); self.assertFalse(cand.exists()); archived=list((r/'revisiones').glob('*/output/candidato.mp4')); self.assertEqual(len(archived),1); self.assertEqual(a.sha(archived[0]),first); self.assertFalse((r/'qa.json').exists())

if __name__=='__main__': unittest.main()
