import os,sys,unittest,tempfile,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'models')]
import import_makehuman as mh
import asset_engine as ae

class MakeHumanTests(unittest.TestCase):
    def test_ancestor_mapping(self):
        b={'root':{'parent':None},'lowerarm01.R':{'parent':'root'},'finger.R':{'parent':'lowerarm01.R'},'upperleg02.L':{'parent':'root'}}
        self.assertEqual(mh.group_for('finger.R',b),ae.BONES.index('left_forearm'))
        self.assertEqual(mh.group_for('upperleg02.L',b),ae.BONES.index('right_thigh'))
        self.assertEqual(mh.group_for('root',b),0)
        with self.assertRaises(ValueError):mh.group_for('missing',b)
        with self.assertRaises(ValueError):mh.group_for('cycle',{'cycle':{'parent':'cycle'}})

    @unittest.skipUnless(os.getenv('ANATO_MAKEHUMAN_DATA'),'requires pinned upstream CC0 files')
    def test_official_asset_conversion_and_animation(self):
        p=Path(os.environ['ANATO_MAKEHUMAN_DATA'])
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/'asset'
            a=mh.convert(p/'base.obj',p/'default.mhskel',p/'default_weights.mhw',dest)
            self.assertEqual(a['vertices'].shape,(13380,3))
            self.assertEqual(a['faces'].shape,(26756,3))
            self.assertEqual(a['weights'].shape,(13380,9))
            self.assertTrue(np.all(a['weights'].sum(0)>0))
            np.testing.assert_allclose(a['weights'].sum(1),1,atol=1e-8)
            self.assertAlmostEqual(a['vertices'][:,2].min(),0)
            self.assertTrue(1.4 < np.ptp(a['vertices'][:,2]) < 2.1)
            loaded=ae.load(dest/'mesh.npz',dest/'asset.json')
            np.testing.assert_array_equal(loaded['faces'],a['faces'])
            self.assertEqual(json.loads((dest/'asset.json').read_text())['upstream_revision'],mh.REVISION)
            previous=None
            for t in np.linspace(0,10,241):
                xyz=ae.deform(loaded,float(t))
                self.assertTrue(np.isfinite(xyz).all())
                if previous is not None:self.assertLess(np.linalg.norm(xyz-previous,axis=1).max(),.2)
                previous=xyz
            self.assertGreater(np.linalg.norm(ae.deform(loaded,0)-ae.deform(loaded,7)),.5)
