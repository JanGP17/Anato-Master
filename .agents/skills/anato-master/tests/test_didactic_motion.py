import sys
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import didactic_motion as dm
import studio as st

def key(f,a=0,x=0,y=0,z=1):
    return dict(frame=f,angulo=a,dx=x,dy=y,escala=z)

class MotionTests(unittest.TestCase):
    def setUp(self):
        self.spec=dict(pivote=[100,100],claves=[key(0),key(12,90)])
        self.tile=Image.new("RGBA",(200,200))
        ImageDraw.Draw(self.tile).rectangle((100,95,150,105),fill="white")

    def test_pose_interpolation_and_hold(self):
        dm.validate(self.spec,200,200,20)
        self.assertEqual(dm.pose(self.spec,6),(45,0,0,1))
        self.assertEqual(dm.pose(self.spec,19),(90,0,0,1))

    def test_pivot_rotation(self):
        dm.check_bounds(self.tile,self.spec,20)
        end=dm.render(self.tile,self.spec,12)
        self.assertGreater(end.getpixel((100,65))[3],240)
        self.assertEqual(end.getpixel((135,100))[3],0)

    def test_clipping_rejected_even_between_endpoints(self):
        tile=Image.new("RGBA",(100,100))
        ImageDraw.Draw(tile).rectangle((0,0,99,99),fill="white")
        spec=dict(pivote=[50,50],claves=[key(0),key(12,90)])
        with self.assertRaisesRegex(ValueError,"recorta"): dm.check_bounds(tile,spec,13)

    def test_invalid_keys(self):
        for spec in (dict(pivote=[100,100],claves=[key(1),key(12)]),dict(pivote=[300,100],claves=[key(0),key(12)]),dict(pivote=[100,100],claves=[key(0),key(12,z=0)])):
            with self.assertRaises(ValueError): dm.validate(spec,200,200,20)

    def test_cache_tracks_motion(self):
        bg=Image.new("RGBA",(1920,1080),"black")
        l=dict(id="M",tipo="imagen",rect=[100,100,200,200],rol="apoyo_didactico",movimiento=self.spec,inicio=0,fin=20,entrada="none")
        cache=st.FrameReuse([(l,self.tile)],24,bg)
        frames=[cache.render(f) for f in (0,6,12,13)]
        self.assertNotEqual(frames[0],frames[1])
        self.assertNotEqual(frames[1],frames[2])
        self.assertEqual(frames[2],frames[3])
        self.assertEqual(cache.reused,1)

    def test_motion_requires_secondary_role(self):
        layer=dict(id="M",tipo="imagen",archivo="x.png",rect=[100,100,200,200],movimiento=self.spec)
        with self.assertRaisesRegex(ValueError,"apoyo"): st.inspect_layout(dict(capas=[layer]),20)

class ChainTests(unittest.TestCase):
    def setUp(self):
        shared=dict(tipo="imagen",rol="apoyo_didactico",objetivo_principal="main",rect=[100,100,400,400],inicio=0,fin=25,entrada="fade",entrada_frames=3,salida_frames=3)
        self.parent=dict(shared,id="P",movimiento=dict(pivote=[200,200],claves=[key(0),key(12,45),key(24,0)]))
        self.child=dict(shared,id="C",movimiento=dict(pivote=[200,200],claves=[key(0),key(12,-90),key(24,0)]),articulacion=dict(padre="P",ancla_padre=[260,200]))
        self.tile=Image.new("RGBA",(400,400))
        ImageDraw.Draw(self.tile).rounded_rectangle((194,194,266,206),radius=6,fill="white")

    def test_joint_stays_connected_at_every_frame(self):
        dm.validate_chain([self.parent,self.child],25,st.interval)
        for f in range(25):
            m=dm.scene_matrices([self.child,self.parent],25,f,st.interval)
            p=dm.apply(m["P"],[260,200]); c=dm.apply(m["C"],[200,200])
            self.assertAlmostEqual(p[0],c[0],places=8)
            self.assertAlmostEqual(p[1],c[1],places=8)
            tip=dm.apply(m["C"],[260,200])
            self.assertAlmostEqual(((tip[0]-c[0])**2+(tip[1]-c[1])**2)**.5,60,places=8)
        dm.check_scene_bounds([(self.parent,self.tile),(self.child,self.tile)],25,st.interval)

    def test_child_with_different_rect_origin(self):
        self.child["rect"]=[140,120,400,400]
        m=dm.scene_matrices([self.parent,self.child],25,8,st.interval)
        p=dm.apply(m["P"],[260,200]); c=dm.apply(m["C"],[200,200])
        self.assertAlmostEqual(p[0]+100,c[0]+140,places=8)
        self.assertAlmostEqual(p[1]+100,c[1]+120,places=8)

    def test_cycle_rejected(self):
        self.parent["articulacion"]=dict(padre="C",ancla_padre=[250,200])
        with self.assertRaisesRegex(ValueError,"ciclo"): dm.validate_chain([self.parent,self.child],25,st.interval)

    def test_independent_child_translation_rejected(self):
        self.child["movimiento"]["claves"][1]["dx"]=2
        with self.assertRaisesRegex(ValueError,"traslación"): dm.validate_chain([self.parent,self.child],25,st.interval)

    def test_mismatched_interval_rejected(self):
        self.child["fin"]=24
        with self.assertRaisesRegex(ValueError,"intervalo"): dm.validate_chain([self.parent,self.child],25,st.interval)

    def test_inherited_bounds_rejected(self):
        self.child["rect"]=[0,0,400,400]
        self.child["movimiento"]["pivote"]=[20,20]
        with self.assertRaisesRegex(ValueError,"recorta"): dm.check_scene_bounds([(self.parent,self.tile),(self.child,self.tile)],25,st.interval)

if __name__=="__main__": unittest.main()

