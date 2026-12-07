import sys
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import didactic_effects as de
import studio as st

class EffectsTests(unittest.TestCase):
    def setUp(self):
        self.spec=dict(transito_frames=20,intervalo_frames=8,cantidad=3)
        self.points=[[40,80],[140,80],[140,180]]

    def test_route_distance_and_direction(self):
        self.assertEqual(de.path_at(self.points,.25),(90,80))
        self.assertEqual(de.path_at(self.points,.75),(140,130))

    def test_finite_particles(self):
        de.validate_flow(self.spec,48,4,8)
        self.assertEqual(de.particles(self.spec,0,self.points),[])
        self.assertEqual(len(de.particles(self.spec,10,self.points)),2)
        self.assertEqual(de.particles(self.spec,36,self.points),[])
        self.assertEqual(de.particles(self.spec,47,self.points),[])

    def test_flow_invalid_density_duration(self):
        for spec in (dict(transito_frames=20,intervalo_frames=2,cantidad=3),dict(transito_frames=20,intervalo_frames=8,cantidad=9),dict(transito_frames=3,intervalo_frames=8,cantidad=1)):
            with self.assertRaises(ValueError): de.validate_flow(spec,48,4,8)

    def test_flow_positions_in_pixels(self):
        l=dict(flujo=self.spec,puntos=self.points,grosor=5,color="#FFFFFF")
        first=Image.new("RGBA",(200,220)); second=first.copy()
        de.draw_flow(first,l,4); de.draw_flow(second,l,6)
        p=de.particles(self.spec,4,self.points)[0]
        q=de.particles(self.spec,6,self.points)[0]
        self.assertGreater(first.getpixel((round(p[0]),round(p[1])))[3],200)
        self.assertGreater(second.getpixel((round(q[0]),round(q[1])))[3],200)
        self.assertNotEqual(first.tobytes(),second.tobytes())

    def test_state_interpolation_and_limits(self):
        keys=[dict(frame=0,opacidad=0),dict(frame=12,opacidad=1),dict(frame=24,opacidad=0)]
        de.validate_visibility(keys,25)
        self.assertEqual(de.visibility(keys,6),.5)
        self.assertEqual(de.visibility(keys,12),1)
        self.assertEqual(de.visibility(keys,24),0)
        with self.assertRaises(ValueError): de.validate_visibility([dict(frame=0,opacidad=0),dict(frame=1,opacidad=0)],25)

    def test_cache_tracks_effects(self):
        bg=Image.new("RGBA",(1920,1080),"black")
        l=dict(id="F",tipo="conector",puntos=self.points,marcador="flujo",flujo=self.spec,rol="apoyo_didactico",inicio=0,fin=48,entrada_frames=4,salida_frames=8)
        cache=st.FrameReuse([(l,None)],48,bg)
        self.assertNotEqual(cache.render(8),cache.render(9))
        tile=Image.new("RGBA",(80,80),"white")
        state=dict(id="S",tipo="imagen",rect=[100,100,80,80],rol="apoyo_didactico",inicio=0,fin=25,entrada="none",estado_opacidad=[dict(frame=0,opacidad=0),dict(frame=12,opacidad=1),dict(frame=24,opacidad=0)])
        cache=st.FrameReuse([(state,tile)],25,bg)
        self.assertNotEqual(cache.render(0),cache.render(6))
        self.assertNotEqual(cache.render(6),cache.render(12))
        self.assertEqual(cache.render(0),cache.render(24))

    def test_support_required(self):
        layer=dict(id="F",tipo="conector",puntos=self.points,marcador="flujo",flujo=self.spec,entrada_frames=4,salida_frames=8)
        with self.assertRaisesRegex(ValueError,"apoyo"): st.inspect_layout(dict(capas=[layer]),48)

if __name__=="__main__": unittest.main()
