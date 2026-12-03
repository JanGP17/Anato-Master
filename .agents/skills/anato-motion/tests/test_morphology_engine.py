import importlib.util, os, sys, unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'models'),str(ROOT/'scripts')]
import character
from morphology_engine import MORPHS,morph,face_variant,scaled_point

class MorphTests(unittest.TestCase):
    def test_opt_in_and_guards(self):
        self.assertEqual(character.config({})['morphology'],'standard')
        for name in ('slender','athletic','older'):
            self.assertEqual(character.config({'morphology':name,'detail':'tailored'})['morphology'],name)
            for spec in ({'morphology':name},{'morphology':name,'detail':'tailored','action':'sit','camera':'full'}):
                with self.assertRaises(ValueError): character.config(spec)
        with self.assertRaises(ValueError): character.config({'morphology':'other'})
    def test_morphs_ground_and_identity(self):
        base=morph('standard'); p=(.3,-.4,-.35)
        self.assertEqual(face_variant(p,-1,base),p)
        self.assertEqual(len({m.body for m in MORPHS.values()}),4)
        self.assertEqual(len({face_variant(p,-1,m) for m in MORPHS.values()}),4)
        for m in MORPHS.values(): self.assertAlmostEqual(scaled_point((0,0,-.206),m)[2],-.206)

@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
class MorphVTKTests(unittest.TestCase):
    def test_hair_meshes_closed(self):
        import vtk
        from portrait_engine import hair_mesh
        for style in ('swept','crop','sidepart'):
            p=hair_mesh(style);f=vtk.vtkFeatureEdges();f.SetInputData(p);f.BoundaryEdgesOn();f.NonManifoldEdgesOn();f.FeatureEdgesOff();f.ManifoldEdgesOff();f.Update()
            self.assertGreater(p.GetNumberOfPoints(),100);self.assertEqual(f.GetOutput().GetNumberOfCells(),0)
            c=vtk.vtkPolyDataConnectivityFilter();c.SetInputData(p);c.SetExtractionModeToAllRegions();c.Update();self.assertEqual(c.GetNumberOfExtractedRegions(),1)
    def test_render_distinct(self):
        a=character.create(dict(detail='tailored',size=480,seconds=2,camera='full',action='walk',morphology='slender'))
        b=character.create(dict(detail='tailored',size=480,seconds=2,camera='full',action='walk',morphology='athletic'))
        try:
            x=a.frame(.5);y=b.frame(.5)
            self.assertEqual(x.shape,(480,480,4));self.assertEqual(y.shape,x.shape)
            self.assertGreater(np.count_nonzero(x[:,:,3]!=y[:,:,3]),1000)
            for f in (x,y): self.assertEqual(f[:,:,3].min(),0);self.assertGreater(f[:,:,3].max(),250)
            with self.assertRaises(ValueError):
                from character_geometry import build
                build(character.config(dict(detail='tailored',morphology='older')),shared=(a.renderer,a.window))
        finally:a.close();b.close()
