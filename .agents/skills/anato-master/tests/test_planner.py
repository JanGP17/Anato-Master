import sys, tempfile, unittest, shutil
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import planner as p
import anato as a
import studio as s

FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')

class Planner(unittest.TestCase):
    def test_route_obstacles_and_crossing(self):
        boxes=[[300,300,200,200]]; lines=[[(600,200),(600,700)]]
        path=p.route((100,400),(900,400),boxes,lines)
        self.assertIsNotNone(path)
        for u,v in p.segments(path):
            self.assertFalse(p.hit(u,v,boxes[0],8))
            self.assertFalse(s.seg_cross(u,v,*lines[0]))
        self.assertIsNone(p.route((100,400),(900,400),[],[[(600,0),(600,1079)]]))

    @unittest.skipUnless(FONT.exists(),'fuente de pruebas no instalada')
    def test_planning_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); o=root/'originales'; o.mkdir(); shutil.copy(FONT,o/'font.ttf')
            Image.new('RGBA',(400,400),'#999999').save(o/'fig.png'); (o/'evidence.txt').write_text('fixture, no anatomía')
            base={'id':'fig','tipo':'imagen','recurso':'fig','archivo':'originales/fig.png','auto_rect':True,'entrada_frames':3}
            labels=[dict(id='l1',objetivo='fig',ancla_px=[40,100],texto='Ligamento anterior',fuente='originales/font.ttf',evidencia_ancla='originales/evidence.txt',inicio=3),dict(id='l2',objetivo='fig',ancla_px=[360,290],texto='Menisco medial',fuente='originales/font.ttf',evidencia_ancla='originales/evidence.txt',inicio=3,jerarquia='complementario')]
            spec=dict(escena='B01',capas=[base],rotulos=labels); scene=dict(id='B01',inicio=0,fin=48,clip='clips/B01.mp4')
            a.dump(root/'planes.json',[spec]); a.dump(root/'escenas.json',[scene]); self.assertEqual(p.run_plan(root),0); self.assertNotIn('composicion',a.load(root/'escenas.json')[0]); self.assertEqual(p.run_plan(root,True),0)
            scene=a.load(root/'escenas.json')[0]; layout=a.load(root/scene['composicion']); self.assertFalse(s.inspect_layout(layout,48)[0]); self.assertEqual(len(layout['capas']),5); p.verify(root,scene,layout)
            self.assertEqual(layout['capas'][2]['tamano'],56); self.assertEqual(layout['capas'][4]['tamano'],42)
            # Same anchors; contrast selection and text fit actually render via Studio.
            for l in layout['capas']: s.prep(root,l)
            labels[0]['texto']='Cambio'; a.dump(root/'planes.json',[spec]); self.assertRaises(ValueError,p.verify,root,scene,layout)
            labels[0]['inicio']=0; a.dump(root/'planes.json',[spec]); self.assertEqual(p.run_plan(root,True),2); self.assertEqual(a.load(root/scene['composicion']),layout)
            labels[0]['inicio']=3; labels[0]['ancla_px']=[999,999]; self.assertRaises(ValueError,p.plan,root,spec,48)
            labels[0]['ancla_px']=[40,100]; labels[0].pop('evidencia_ancla'); self.assertRaises(ValueError,p.plan,root,spec,48)
            scene['composicion']='originales/manual.json'; a.dump(root/'escenas.json',[scene]); self.assertEqual(p.run_plan(root,True),2)

if __name__=='__main__': unittest.main()
