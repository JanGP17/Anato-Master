import sys, unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import anchors as a
import studio as s

class Anchors(unittest.TestCase):
    def fixture(self):
        image=dict(id='bone',tipo='imagen',archivo='fixture.png',rect=[600,300,200,300],entrada_frames=3,movimiento=dict(inicio=3,fin=12,desde=[0,0,0,1],hasta=[100,0,0,1],pivote=[100,100]))
        line=dict(id='line',tipo='conector',puntos=[[700,400],[1000,250]],inicio=3,ancla_movil=dict(capa='bone',punto_local=[100,100]),grosor=8)
        return image,line
    def test_anchor_and_hold(self):
        image,line=self.fixture(); target=a.bound_target(line,{'bone':image},s.interval,16)
        self.assertEqual(a.position(line,target,3)['puntos'][0],[700,400]); self.assertEqual(a.position(line,target,12)['puntos'][0],[800,400]); self.assertEqual(a.position(line,target,15)['puntos'][1],[1000,250]); self.assertEqual(line['puntos'][0],[700,400]); self.assertFalse(s.inspect_layout({'capas':[image,line]},16)[0])
    def test_bad_binding(self):
        for change in (dict(capa='unknown',punto_local=[100,100]),dict(capa='bone',punto_local=[-1,100]),dict(capa='bone',punto_local=[99,100])):
            image,line=self.fixture(); line['ancla_movil']=change
            with self.assertRaises(ValueError): s.inspect_layout({'capas':[image,line]},16)
        image,line=self.fixture(); line['inicio']=0
        with self.assertRaises(ValueError): s.inspect_layout({'capas':[image,line]},16)
        image,line=self.fixture()
        with self.assertRaises(ValueError): s.inspect_layout({'capas':[line,image]},16)
    def test_crossing_during_motion(self):
        image,line=self.fixture(); line['puntos'][1]=[700,100]
        other=dict(id='other',tipo='imagen',archivo='f.png',rect=[730,200,100,100],movimiento=dict(inicio=3,fin=12,desde=[0,0,0,1],hasta=[0,0,0,1],pivote=[0,0]))
        second=dict(id='line2',tipo='conector',puntos=[[750,220],[750,500]],inicio=3,ancla_movil=dict(capa='other',punto_local=[20,20]))
        errors,_=s.inspect_layout({'capas':[image,other,line,second]},16)
        self.assertTrue(any('cruce/contacto' in e for e in errors),errors)
    def test_reveal_preserves_alpha_and_original(self):
        tile=Image.new('RGBA',(100,40),'#FF000080'); tile.putpixel((5,5),(255,0,0,0)); orig=tile.tobytes()
        for direction,near,far in [('derecha',(0,20),(99,20)),('izquierda',(99,20),(0,20)),('abajo',(50,0),(50,39)),('arriba',(50,39),(50,0))]:
            r=dict(inicio=0,fin=8,direccion=direction,suavizado_px=5)
            self.assertIsNone(a.reveal(tile,r,0).getbbox()); mid=a.reveal(tile,r,4); self.assertEqual(mid.getpixel(near)[3],128); self.assertEqual(mid.getpixel(far)[3],0); self.assertIs(a.reveal(tile,r,8),tile)
        self.assertEqual(tile.tobytes(),orig)
    def test_reveal_guard(self):
        image,line=self.fixture(); image['revelado']=dict(inicio=2,fin=8,direccion='derecha',suavizado_px=8)
        with self.assertRaises(ValueError): s.inspect_layout({'capas':[image,line]},16)
        line['inicio']=8; self.assertFalse(s.inspect_layout({'capas':[image,line]},16)[0])
        image['revelado']['suavizado_px']=121
        with self.assertRaises(ValueError): s.inspect_layout({'capas':[image,line]},16)
    def test_cache_bound_motion_and_reveal(self):
        image,line=self.fixture(); image['revelado']=dict(inicio=2,fin=6,direccion='abajo',suavizado_px=8); line['inicio']=6
        tile=Image.new('RGBA',(200,300),'#8CD4EC'); bg=Image.new('RGBA',(s.W,s.H),'#102030'); layers=[(image,tile),(line,None)]
        r=s.FrameReuse(layers,16,bg); data=[]
        for f in range(16):
            actual=r.render(f); self.assertEqual(actual,s.frame(bg,layers,16,f).tobytes()); data.append(actual)
        self.assertNotEqual(data[4],data[5]); self.assertNotEqual(data[9],data[10]); self.assertEqual(data[12],data[15]); self.assertGreater(r.reused,0)

if __name__=='__main__': unittest.main()
