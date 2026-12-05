import os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import full_human_rig as rig
import appearance_engine as app
@unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'requires pinned MakeHuman source data')
class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=rig.load(os.environ['ANATO_MAKEHUMAN_DATA'])
    def test_layers_and_coverage(self):
        a=self.a;p=app.build(a);self.assertEqual([l['name'] for l in p['layers']],['skin','shirt','pants','shoes','hair']);v=a['vertices'];m=v[a['faces']].mean(1);torso=(abs(m[:,0])<.20)&(m[:,2]>.55)&(m[:,2]<1.4);self.assertTrue(p['cloth'][torso].all());
        for l in p['layers']:
            self.assertEqual(l['rest'].shape,v.shape);self.assertEqual(l['colors'].shape,v.shape);self.assertTrue(np.isfinite(l['mask']).all());self.assertTrue((l['mask']>0).any());self.assertTrue((l['mask']<0).any())
    def test_rig_preservation(self):
        a=self.a;p=app.build(a);before=a['vertices'].copy()
        for t in (0,1.5,3.2,5.4,9.6,12):
            R,d=rig.transforms(a,t);np.testing.assert_allclose(app.deform(a,p['layers'][0]['rest'],R,d),rig.deform(a,t),atol=1e-10)
            for l in p['layers']:self.assertTrue(np.isfinite(app.deform(a,l['rest'],R,d)).all())
        np.testing.assert_array_equal(a['vertices'],before)
    def test_profiles(self):
        a=self.a;x=app.build(a,'studio');y=app.build(a,'warm');self.assertFalse(np.array_equal(x['layers'][0]['colors'],y['layers'][0]['colors']));np.testing.assert_array_equal(x['cloth'],y['cloth']);np.testing.assert_array_equal(x['layers'][1]['rest'],y['layers'][1]['rest'])
    def test_offsets(self):
        a=self.a;p=app.build(a)
        for l in p['layers']:
            self.assertLess(np.linalg.norm(l['rest']-a['vertices'],axis=1).max(),.025)
