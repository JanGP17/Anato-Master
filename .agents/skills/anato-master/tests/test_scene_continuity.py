import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import scene_continuity as c
import studio as st
from unittest.mock import patch

class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.size=(320,240)
        self.old_scene=dict(id="A",inicio=0,fin=24)
        self.new_scene=dict(id="B",inicio=24,fin=48)
        self.old=dict(id="main",tipo="imagen",archivo="a.png",recurso="R",rect=[80,50,120,120],entrada="fade",entrada_frames=8)
        self.new=dict(self.old,id="main2",entrada="none",entrada_frames=0)
        self.a=dict(capas=[self.old])
        self.b=dict(capas=[self.new],continuidad=dict(desde="A",motivo="Conservar la estructura",conservar=[dict(anterior="main",actual="main2")]))
        self.tile=Image.new("RGBA",(120,120)); ImageDraw.Draw(self.tile).ellipse((10,10,110,110),fill="#FA8072")

    def check(self):
        with patch.object(st,"prep",return_value=self.tile):
            return c.boundary(Path("."),self.old_scene,self.a,self.new_scene,self.b,self.size,st)

    def test_identical_carryover(self):
        report=self.check()
        self.assertEqual(report["estado"],"LIMITE_CAPAS_IDENTICO")
        self.assertEqual(len(report["sha256_rgba"]),64)

    def test_detect_position_jump(self):
        self.new["rect"]=[90,50,120,120]
        with self.assertRaisesRegex(ValueError,"salto"): self.check()

    def test_detect_reentry_fade(self):
        self.new.update(entrada="fade",entrada_frames=8)
        with self.assertRaisesRegex(ValueError,"salto"): self.check()

    def test_reused_resource_suggestion(self):
        del self.b["continuidad"]
        report=self.check()
        self.assertEqual(report["estado"],"SIN_CONTRATO")
        self.assertEqual(report["candidatos"][0]["recurso"],"R")

    def test_nonadjacent_scene_rejected(self):
        self.new_scene["inicio"]=25
        with self.assertRaisesRegex(ValueError,"contiguas"): self.check()

    def test_camera_must_match_boundary(self):
        self.a["camara"]=dict(claves=[dict(frame=0,zoom=1,dx=0,dy=0),dict(frame=23,zoom=1.1,dx=0,dy=0)])
        self.b["camara"]=dict(claves=[dict(frame=0,zoom=1.1,dx=0,dy=0),dict(frame=23,zoom=1,dx=0,dy=0)])
        self.assertEqual(self.check()["estado"],"LIMITE_CAPAS_IDENTICO")
        del self.b["camara"]
        with self.assertRaisesRegex(ValueError,"salto"): self.check()

    def test_articulated_parent_required(self):
        self.old["articulacion"]={"padre":"other","ancla_padre":[0,0]}
        with self.assertRaisesRegex(ValueError,"padre"): self.check()

if __name__=="__main__": unittest.main()
