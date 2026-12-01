import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import quality as q
import anato as a

class Quality(unittest.TestCase):
    def test_mask_candidates(self):
        alpha=np.zeros((80,80),np.uint8); alpha[10:70,10:70]=255; alpha[10:14,30:33]=0; alpha[3,3]=255
        before=alpha.copy(); m,marked=q.metrics(alpha)
        self.assertGreater(m['islas_pequenas'],0); self.assertGreater(m['escalas_px']['9']['entrantes_candidatos'],0); self.assertTrue(marked.any()); self.assertTrue(np.array_equal(alpha,before))
    def test_record(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'e.txt').write_text('synthetic evidence'); item=dict(id='C01',fecha='2026-11-30',defecto='Cruce',causa='ruta',correccion='desviar',regla_propuesta='cero cruces',alcance='transversal',estado='OBSERVADA',evidencias=['e.txt']); a.dump(root/'f.json',item)
            self.assertEqual(q.record(root,'f.json'),0); self.assertEqual(q.record(root,'f.json'),0); rows=a.load(root/'aprendizajes.json'); self.assertEqual(len(rows),1); self.assertEqual(rows[0]['promocion'],'PENDIENTE_REVISION_Y_REGRESION')
            item['estado']='APROBADA_USUARIO'; a.dump(root/'f.json',item); self.assertRaises(KeyError,q.record,root,'f.json'); self.assertEqual(a.load(root/'aprendizajes.json'),rows)

if __name__=='__main__': unittest.main()
