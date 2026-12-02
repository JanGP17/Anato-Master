import sys
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import studio as s

class StudioMotion(unittest.TestCase):
    def test_curved_crossing(self):
        a=dict(id='A',tipo='conector',puntos=[[100,100],[800,100],[800,800]],curva_px=90)
        b=dict(id='B',tipo='conector',puntos=[[400,50],[400,300]])
        self.assertTrue(s.inspect_layout({'capas':[a,b]},24)[0])
        a.update(fin=12); b.update(inicio=12)
        self.assertFalse(s.inspect_layout({'capas':[a,b]},24)[0])

    def test_camera_cache(self):
        bg=Image.new('RGBA',(s.W,s.H),'#18263A')
        ImageDraw.Draw(bg).rectangle((900,450,1120,650),fill='#FFFFFF')
        cam=dict(inicio=2,fin=8,desde=[960,540,1],hasta=[1100,560,1.3])
        layer=dict(id='line',tipo='conector',puntos=[[800,500],[1000,500],[1100,650]],curva_px=30,halo_px=6,entrada_frames=3)
        layers=[(layer,None)]
        r=s.FrameReuse(layers,12,bg,camera=cam)
        frames=[]
        for f in range(12):
            actual=r.render(f)
            self.assertEqual(actual,s.frame(bg,layers,12,f,camera=cam).tobytes())
            frames.append(actual)
        self.assertNotEqual(frames[4],frames[5])
        self.assertEqual(frames[8],frames[11])
        self.assertGreater(r.reused,0)
        self.assertEqual(r.calculated+r.reused,12)

    def test_camera_layout_guard(self):
        layer=dict(id='line',tipo='conector',puntos=[[100,100],[200,200]])
        with self.assertRaises(ValueError):
            s.inspect_layout({'capas':[layer],'camara':dict(inicio=0,fin=5,desde=[960,540,1],hasta=[0,0,2])},24)
        _,warnings=s.inspect_layout({'capas':[layer],'camara':dict(inicio=0,fin=5,desde=[960,540,1],hasta=[960,540,1.2])},24)
        self.assertTrue(any('camara global' in w for w in warnings))

if __name__=='__main__': unittest.main()
