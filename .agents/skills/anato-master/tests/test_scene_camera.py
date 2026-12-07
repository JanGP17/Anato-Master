import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import scene_camera as sc
import studio as st
import frame_quality as fq

def key(f,z=1,dx=0,dy=0):
    return dict(frame=f,zoom=z,dx=dx,dy=dy)

class CameraTests(unittest.TestCase):
    def setUp(self):
        self.size=(320,240)
        self.spec=dict(motivo="Acercamiento gradual",claves=[key(0),key(12,1.1,3,-2),key(24)])
        self.layer=dict(id="A",tipo="imagen",archivo="fixture.png",rect=[70,50,180,140],entrada="fade",entrada_frames=4)

    def test_pose_and_hold(self):
        sc.validate(self.spec,[self.layer],30,self.size,st.interval)
        z,x,y=sc.pose(self.spec,6)
        self.assertAlmostEqual(z,1.05)
        self.assertEqual((x,y),(1.5,-1))
        self.assertEqual(sc.pose(self.spec,29),(1,0,0))

    def test_no_exposed_background(self):
        self.spec["claves"][1]["dx"]=20
        with self.assertRaisesRegex(ValueError,"borde"): sc.validate(self.spec,[self.layer],30,self.size,st.interval)

    def test_protect_text_and_connector(self):
        label=dict(id="T",tipo="texto",rect=[0,60,100,40])
        with self.assertRaisesRegex(ValueError,"recorta capa T"): sc.validate(self.spec,[self.layer,label],30,self.size,st.interval)
        line=dict(id="C",tipo="conector",puntos=[[15,20],[80,80]],grosor=6)
        with self.assertRaisesRegex(ValueError,"recorta capa C"): sc.validate(self.spec,[self.layer,line],30,self.size,st.interval)

    def test_unsupported_entry_rejected(self):
        self.layer["entrada"]="scale"
        with self.assertRaisesRegex(ValueError,"fade/none"): sc.validate(self.spec,[self.layer],30,self.size,st.interval)

    def test_cache_tracks_camera(self):
        bg=Image.new("RGBA",self.size,"#182638")
        tile=Image.new("RGBA",(180,140))
        ImageDraw.Draw(tile).ellipse((20,20,160,120),fill="white")
        cache=st.FrameReuse([(self.layer,tile)],30,bg,self.size,self.spec)
        a=cache.render(6); b=cache.render(12)
        self.assertNotEqual(a,b)
        self.assertEqual(b,st.frame(bg,[(self.layer,tile)],30,12,camera=self.spec).tobytes())
        self.assertEqual(cache.render(24),cache.render(25))

    def test_probe_follows_camera(self):
        mask=np.ones((20,30),dtype=bool)
        probe=fq.camera_probe((90,60,mask,(255,255,255)),self.spec,12,self.size)
        x,y,m,_=probe
        X,Y=sc.forward(sc.pose(self.spec,12),self.size,90,60)
        self.assertLessEqual(abs(x-X),3)
        self.assertLessEqual(abs(y-Y),3)
        self.assertGreater(m.sum(),mask.sum())

    def test_camera_sampling(self):
        indices=fq.sample_indices(dict(inicio=0,fin=30),[],self.spec)
        self.assertTrue({6,12,18,24}.issubset(indices))

if __name__=="__main__": unittest.main()
