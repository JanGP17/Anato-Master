import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import selector_fx as s
import presets

class SelectorFX(unittest.TestCase):
    def effects(self,text,intention):
        return [i['efecto'] for i in s.recommend(text,intention)['efectos']]
    def test_neural_requires_mechanism(self):
        self.assertNotIn('trayectoria_animada',self.effects('El nervio facial se localiza en el temporal','orientacion'))
        self.assertIn('trayectoria_animada',self.effects('El nervio transmite impulsos','anatomia'))
    def test_vascular_and_negation(self):
        self.assertIn('trayectoria_animada',self.effects('La sangre fluye por la arteria','anatomia'))
        self.assertNotIn('trayectoria_animada',self.effects('La sangre no fluye por la arteria','clinica'))
    def test_motion_requires_action(self):
        self.assertNotIn('movimiento_independiente',self.effects('La estabilidad depende del ligamento','movimiento'))
        self.assertIn('movimiento_independiente',self.effects('Durante la flexión gira la tibia','movimiento'))
        self.assertNotIn('movimiento_independiente',self.effects('La lesión impide la flexión','clinica'))
    def test_clinical_and_comparison(self):
        self.assertEqual(self.effects('Paciente con dolor durante la flexión','clinica')[0],'secuencia_clinica')
        self.assertEqual(self.effects('Se comparan ambas vistas','comparacion')[0],'comparacion_estable')
    def test_catalog_and_no_inference(self):
        r=s.recommend('El paciente presenta flexión y la sangre fluye','clinica')
        self.assertEqual(r['estado'],'PROPUESTA_NO_APROBADA'); self.assertLessEqual(len(r['efectos']),3)
        for item in r['efectos']:
            self.assertEqual(item['estado'],'POR_REVISAR'); self.assertTrue(item['requisitos'])
            self.assertTrue(set(item['presets'])<=set(presets.CATALOG))
            self.assertFalse(set(item)&{'frames','puntos','pivote','capas','aprobado'})
    def test_invalid(self):
        for text,intent in [('', 'clinica'),('texto','otro'),(None,'anatomia')]:
            with self.assertRaises(ValueError): s.recommend(text,intent)

if __name__=='__main__': unittest.main()
