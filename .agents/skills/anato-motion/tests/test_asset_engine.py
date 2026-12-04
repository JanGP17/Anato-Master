import sys,tempfile,json,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import asset_engine as ae
import composition_engine as motion


def fixture():
    s=motion.sample(0);rest=[]
    for _,_,kind,side in ae.CHAINS:
        a,b,c=s[kind][side];rest.extend(((a,b),(b,c)))
    r=np.asarray(rest);v=np.array([r[0,0],r[0,1],r[0,0]+[.02,0,0]]);w=np.zeros((3,9));w[:,1]=1
    return ae.validate(v,np.array([[0,1,2]]),w,r,np.full((3,3),190,np.uint8))

class AssetTests(unittest.TestCase):
    def test_rotation(self):
        for b in ([0,1,0],[-1,0,0],[1,0,0],[1,1,1]):
            R=ae.swing([1,0,0],b);np.testing.assert_allclose(R@[1,0,0],np.asarray(b)/np.linalg.norm(b),atol=1e-8);np.testing.assert_allclose(R.T@R,np.eye(3),atol=1e-8);self.assertAlmostEqual(np.linalg.det(R),1)
    def test_rigid_segments_and_continuity(self):
        a=fixture();r=a['rest'];original=a['vertices'].copy()
        for t in np.linspace(0,10,241):
            R,d,W,root=ae.transforms(a,float(t));self.assertTrue(np.isfinite(ae.deform(a,float(t))).all())
            for i,j,_,_ in ae.CHAINS:
                np.testing.assert_allclose(R[i]@r[i-1,1]+d[i],R[j]@r[j-1,0]+d[j],atol=1e-8)
                self.assertAlmostEqual(np.linalg.det(R[i]),1)
        np.testing.assert_array_equal(a['vertices'],original)
    def test_weight_blending(self):
        a=fixture();a['weights'][0]=0;a['weights'][0,0]=.25;a['weights'][0,1]=.75
        R,d,W,root=ae.transforms(a,7);v=a['vertices'][0];expected=W@(.25*(R[0]@v+d[0])+.75*(R[1]@v+d[1]))+root
        np.testing.assert_allclose(ae.deform(a,7)[0],expected)
    def test_provenance_and_validation(self):
        a=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'mesh.npz';m=Path(tmp)/'asset.json';np.savez(p,**a)
            meta=dict(format='anato-motion-mesh-1',bones=list(ae.BONES),axes='X-right,Y-back,Z-up',source='synthetic',author='test',license='test only',sha256=ae.digest(p));m.write_text(json.dumps(meta));np.testing.assert_allclose(ae.load(p,m)['vertices'],a['vertices'])
            meta['sha256']='bad';m.write_text(json.dumps(meta))
            with self.assertRaises(ValueError):ae.load(p,m)
        a['weights'][0]*=.5
        with self.assertRaises(ValueError):ae.validate(*(a[k] for k in ('vertices','faces','weights','rest','colors')))
