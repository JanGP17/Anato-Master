import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import motion as m

class Motion(unittest.TestCase):
    def test_curve_endpoints(self):
        p=m.validate_connector({'puntos':[[30,30],[150,30],[150,160]],'curva_px':30})
        self.assertEqual(p[0],(30,30)); self.assertEqual(p[-1],(150,160))
        self.assertNotIn((150,30),p); self.assertEqual(m.partial(p,0),[(30,30)])
        self.assertAlmostEqual(m.partial(p,1)[-1][1],160)
    def test_svg_glow(self):
        im=Image.new('RGBA',(320,240),'#101827')
        l={'puntos':[[30,60],[140,60],[240,160]],'curva_px':25,'motor_trazo':'svg','halo_px':8,'grosor':6}
        try: m.validate_connector(l)
        except ValueError as e: self.skipTest(str(e))
        m.draw(im,l,1)
        self.assertEqual(im.getpixel((240,160))[:3],(247,248,252))
        self.assertNotEqual(im.getpixel((60,67)),(16,24,39,255))
        self.assertEqual(im.getpixel((310,230)),(16,24,39,255))
    def test_reject_invalid(self):
        for extra in [{'curva_px':-1},{'halo_px':33},{'color':'bad'},{'motor_trazo':'unknown'}]:
            with self.assertRaises(ValueError): m.validate_connector({'puntos':[[1,1],[2,2]],**extra})
    def test_camera(self):
        cam={'inicio':2,'fin':10,'desde':[960,540,1],'hasta':[1100,560,1.5]}
        m.validate_camera(cam,12,1920,1080)
        self.assertEqual(m.camera_box(cam,0,1920,1080),(0,0,1920,1080))
        self.assertNotEqual(m.camera_box(cam,5,1920,1080),m.camera_box(cam,6,1920,1080))
        self.assertEqual(m.camera_box(cam,10,1920,1080),m.camera_box(cam,11,1920,1080))
        im=Image.new('RGB',(1920,1080),'black'); im.paste('white',(1050,510,1150,610))
        self.assertIs(m.apply_camera(im,cam,0),im)
        self.assertEqual(m.apply_camera(im,cam,10).size,im.size)
        with self.assertRaises(ValueError): m.validate_camera({**cam,'hasta':[0,0,2]},12,1920,1080)

if __name__=='__main__': unittest.main()
