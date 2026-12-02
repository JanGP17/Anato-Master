import sys, unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import studio as s

class StudioLayerFX(unittest.TestCase):
    def layer(self):
        return dict(id='arm',tipo='imagen',archivo='synthetic.png',rect=[800,380,180,280],entrada_frames=3,movimiento=dict(inicio=3,fin=9,desde=[0,0,0,1],hasta=[0,0,-45,1],pivote=[90,40]))
    def test_guard_connectors(self):
        l=self.layer(); c=dict(id='line',tipo='conector',puntos=[[800,380],[600,380]])
        errors,_=s.inspect_layout({'capas':[l,c]},16)
        self.assertTrue(any('conector estatico' in e for e in errors))
    def test_cache_and_legacy(self):
        l=self.layer(); tile=Image.new('RGBA',(180,280)); ImageDraw.Draw(tile).rounded_rectangle((40,10,140,265),radius=35,fill='#CDD9ED')
        bg=Image.new('RGBA',(s.W,s.H),'#102239'); layers=[(l,tile)]
        r=s.FrameReuse(layers,16,bg); data=[]
        for f in range(16):
            actual=r.render(f); self.assertEqual(actual,s.frame(bg,layers,16,f).tobytes()); data.append(actual)
        self.assertNotEqual(data[5],data[6]); self.assertEqual(data[9],data[15]); self.assertGreater(r.reused,0)
        plain={k:v for k,v in l.items() if k!='movimiento'}
        self.assertEqual(data[3],s.frame(bg,[(plain,tile)],16,3).tobytes())
    def test_focal_cache(self):
        l=dict(id='f',tipo='foco',rect=[800,380,180,280],pulso_focal=dict(periodo_frames=12,opacidad_min=.3))
        tile=Image.new('RGBA',(180,280),'#65AADD'); bg=Image.new('RGBA',(s.W,s.H),'#102239'); r=s.FrameReuse([(l,tile)],24,bg)
        first=r.render(0); self.assertNotEqual(first,r.render(6)); self.assertEqual(first,r.render(12))

if __name__=='__main__': unittest.main()
