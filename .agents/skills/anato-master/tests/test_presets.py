import copy, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import presets as p
import studio as s

PALETTE=dict(texto='#EFF8FF',contorno='#101D30',acento='#79E7F3',foco='#55DDEE',sombra='#000000')

class Presets(unittest.TestCase):
    def test_colors_and_isolation(self):
        layout={'capas':[dict(id='c',tipo='conector',preset='conector_protagonista',puntos=[[100,100],[500,500]],inicio=3,grosor=12)]}
        before=copy.deepcopy(layout); one,applied=p.expand(layout,PALETTE)
        two,_=p.expand(layout,{**PALETTE,'acento':'#BD85FF'})
        self.assertEqual(layout,before); self.assertEqual(one['capas'][0]['grosor'],12)
        self.assertEqual(one['capas'][0]['color_halo'],'#79E7F3'); self.assertEqual(two['capas'][0]['color_halo'],'#BD85FF')
        self.assertEqual(one['capas'][0]['puntos'],before['capas'][0]['puntos']); self.assertEqual(applied,[{'id':'c','preset':'conector_protagonista'}])
        self.assertNotIn('preset',one['capas'][0]); self.assertEqual(one['capas'][0]['inicio'],3)
    def test_word_marks_explicit(self):
        layer=dict(id='t',tipo='texto',preset='rotulo_narrado',texto='Nervio facial',fuente='fixture.ttf',rect=[500,200,800,120],inicio=2,palabras_animadas=dict(frames=[2,8],entrada_frames=3))
        layout={'capas':[layer]}; out,_=p.expand(layout,PALETTE); result=out['capas'][0]
        self.assertEqual(result['palabras_animadas']['frames'],[2,8]); self.assertEqual(result['palabras_animadas']['color_activo'],PALETTE['acento']); self.assertEqual(result['color'],PALETTE['texto'])
        layer['palabras_animadas'].pop('frames')
        with self.assertRaises(ValueError): p.expand(layout,PALETTE)
    def test_bad_catalog_palette_and_planned(self):
        for layer in (dict(tipo='texto',preset='unknown'),dict(tipo='imagen',preset='titulo'),dict(tipo='flujo',preset='flujo_ilustrativo')):
            with self.assertRaises(ValueError): p.expand({'capas':[layer]},PALETTE)
        with self.assertRaises(ValueError): p.expand({'capas':[{}]},dict(acento='#FFFFFF'))
        with self.assertRaises(ValueError): p.expand({'capas':[{}]},dict(PALETTE,acento='blue'))
        with self.assertRaises(ValueError): p.expand({'capas':[{}],'plan_origen':{}},PALETTE)
    def test_catalog_defaults_and_explicit_override(self):
        layers=[dict(id='f',tipo='foco',preset='foco_suave',rect=[100,200,300,300]),dict(id='i',tipo='imagen',preset='profundidad',archivo='fixture.png',rect=[100,200,400,400],entrada_frames=6,sombra=None),dict(id='v',tipo='flujo',preset='flujo_ilustrativo',puntos=[[300,100],[900,300]],sentido=-1,velocidad_px_s=240)]
        out,_=p.expand({'capas':layers},PALETTE)
        self.assertEqual(out['capas'][0]['color'],'#55DDEE35'); self.assertIsNone(out['capas'][1]['sombra']); self.assertEqual(out['capas'][2]['sentido'],-1); self.assertEqual(out['capas'][2]['velocidad_px_s'],240)
        self.assertFalse(s.inspect_layout(out,24)[0])
    def test_unexpanded_rejected(self):
        layer=dict(id='c',tipo='conector',preset='conector_fino',puntos=[[100,100],[500,500]])
        with self.assertRaises(ValueError): s.inspect_layout({'capas':[layer]},24)
        out,_=p.expand({'capas':[layer]},PALETTE); self.assertFalse(s.inspect_layout(out,24)[0])
    def test_existing_layout_unchanged(self):
        layout={'capas':[dict(id='c',tipo='conector',puntos=[[100,100],[500,500]])]}
        self.assertEqual(p.expand(layout,PALETTE),(layout,[]))

if __name__=='__main__': unittest.main()
