import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import studio as s

class StudioTransitions(unittest.TestCase):
    def test_cache_matches_uncached(self):
        bg=Image.new('RGBA',(s.W,s.H),'#354759')
        layer=dict(id='c',tipo='conector',puntos=[[200,200],[400,500]])
        layers=[(layer,None)]
        for kind in ('fundido','barrido_suave'):
            spec=dict(tipo=kind,entrada_frames=4,salida_frames=4,color='#101820')
            r=s.FrameReuse(layers,16,bg,transition=spec)
            data=[]
            for f in range(16):
                actual=r.render(f)
                self.assertEqual(actual,s.frame(bg,layers,16,f,transition=spec).tobytes())
                data.append(actual)
            self.assertNotEqual(data[1],data[2]); self.assertEqual(data[5],data[10]); self.assertEqual(data[0],data[15])
            self.assertGreater(r.reused,0); self.assertEqual(r.calculated+r.reused,16)
    def test_guard(self):
        layer=dict(id='c',tipo='conector',puntos=[[200,200],[400,500]])
        spec=dict(tipo='fundido',entrada_frames=5,salida_frames=5,color='#101820')
        with self.assertRaises(ValueError): s.inspect_layout({'capas':[layer],'transicion':spec},10)
        _,warnings=s.inspect_layout({'capas':[layer],'transicion':spec},16)
        self.assertTrue(any('transicion:' in w for w in warnings))

if __name__=='__main__': unittest.main()
