import json, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import portfolio as p
import anato as a

class Portfolio(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.w=self.root/'work'
        for c in ('alfa','beta'):
            f=self.root/(c+'.json'); a.dump(f,{'id':c,'sfx_aprobados':[]}); p.profile(self.w,c,f)
        self.project=p.new(self.w,'alfa','v01','Tema sintético')

    def test_profile_and_bank(self):
        old=a.load(self.project/'proyecto.json')['perfil_sha256']; f=self.root/'alfa.json'; a.dump(f,{'id':'alfa','sfx_aprobados':['nuevo.wav']}); new=p.profile(self.w,'alfa',f)
        self.assertNotEqual(old,new); self.assertEqual(p.validate(self.project,'alfa')['perfil_sha256'],old); self.assertFalse(p.status(self.w)[0]['perfil_vigente'])
        q=p.new(self.w,'alfa','v02','Otro tema'); self.assertEqual(p.validate(q,'alfa')['sfx_aprobados'],['nuevo.wav'])
        res=self.root/'fig.png'; res.write_bytes(b'fixture'); b=p.bank(self.w,'alfa',res,'sintético'); self.assertFalse(b['duplicado']); self.assertTrue(p.bank(self.w,'alfa',res,'sintético')['duplicado']); self.assertFalse(p.bank(self.w,'beta',res,'sintético')['duplicado'])
        path=p.use(self.w,'alfa','v01',b['sha256']); self.assertEqual((self.project/path).read_bytes(),res.read_bytes()); self.assertEqual(a.load(self.project/'recursos.json'),[])
        res.write_bytes(b'only beta'); key=p.bank(self.w,'beta',res,'sintético')['sha256']; self.assertRaises(FileNotFoundError,p.use,self.w,'alfa','v01',key)
        self.assertRaises(ValueError,p.new,self.w,'alfa','../other','bad')

    def test_transfer_and_tampering(self):
        f=self.project/'originales/fig.txt'; f.write_text('fixture'); z=self.root/'transfer.zip'; p.export(self.w,'alfa','v01',z)
        other=self.root/'other'; p.profile(other,'alfa',self.root/'alfa.json'); p.profile(other,'beta',self.root/'beta.json')
        self.assertRaises(ValueError,p.restore,other,'beta','v01',z)
        dest=p.restore(other,'alfa','v01',z); self.assertEqual(p.inventory(dest),p.inventory(self.project)); self.assertRaises(ValueError,p.restore,other,'alfa','v01',z)
        bad=self.root/'bad.zip'; third=self.root/'third'; p.profile(third,'alfa',self.root/'alfa.json')
        with zipfile.ZipFile(z) as src,zipfile.ZipFile(bad,'w') as out:
            for name in src.namelist(): out.writestr(name,b'altered' if name=='proyecto/originales/fig.txt' else src.read(name))
        self.assertRaises(ValueError,p.restore,third,'alfa','v01',bad); self.assertFalse(p.project(third,'alfa','v01').exists())

    def test_close_guard_and_integrity(self):
        candidate=self.project/'output/candidato.mp4'; candidate.write_bytes(b'fixture not real video'); approval=self.project/'aprobacion.json'; a.dump(approval,{'estado':'APROBADO_USUARIO','candidate_sha256':a.sha(candidate),'constancia':'fixture'})
        with patch.object(a,'audit',return_value=2): self.assertRaises(ValueError,p.close,self.w,'alfa','v01','aprobacion.json')
        self.assertFalse((self.project/p.MARKER).exists())
        with patch.object(a,'audit',return_value=0), patch('orchestrator.verify_delivery',side_effect=ValueError('sin revisión')):
            self.assertRaises(ValueError,p.close,self.w,'alfa','v01','aprobacion.json')
        self.assertFalse((self.project/p.MARKER).exists())
        with patch.object(a,'audit',return_value=0), patch('orchestrator.verify_delivery',return_value={'sha256':a.sha(candidate)}):
            p.close(self.w,'alfa','v01','aprobacion.json')
        self.assertTrue(p.closed(self.project)); self.assertRaises(ValueError,a.guard_open,self.project)
        for script,extra in [('anato.py',['render',str(self.project)]),('studio.py',['compose',str(self.project)]),('preproduce.py',[str(self.project)]),('planner.py',[str(self.project)]),('quality.py',['masks',str(self.project)])]:
            r=subprocess.run([sys.executable,str(a.SKILL/'scripts'/script),*extra],capture_output=True,text=True); self.assertEqual(r.returncode,2); self.assertIn('proyecto cerrado',r.stderr)
        z=self.root/'closed.zip'; p.export(self.w,'alfa','v01',z); other=self.root/'other'; p.profile(other,'alfa',self.root/'alfa.json'); self.assertTrue(p.closed(p.restore(other,'alfa','v01',z)))
        candidate.write_bytes(b'changed'); self.assertRaises(ValueError,p.closed,self.project); self.assertEqual(p.status(self.w)[0]['estado'],'BLOQUEADO')

if __name__=='__main__': unittest.main()
