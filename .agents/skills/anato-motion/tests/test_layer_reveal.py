import os,sys,math,unittest,importlib.util
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'models'))
import layer_reveal as lr
from anatomy_engine import PIVOT
import functional_tissue as ft

class LayerRevealTests(unittest.TestCase):
    def test_timeline_and_partition(self):
        for t in np.linspace(0,12,289):
            s=lr.state(float(t));p=s['layer_opacity']
            self.assertEqual(set(p),set(lr.LAYERS))
            self.assertTrue(all(0<=v<=1 for v in p.values()))
            self.assertAlmostEqual(sum(p.values()),s['reveal'])
            np.testing.assert_allclose((s['matrix']@np.r_[PIVOT,1])[:3],s['knee'],atol=1e-8)
            self.assertAlmostEqual(s['angle'],ft.state(t/2)['angle'],places=6)
        self.assertEqual(lr.depth(0),0)
        self.assertEqual(lr.depth(7.5),4)
        self.assertEqual(lr.depth(12),0)

    def test_every_layer_isolated(self):
        for i,t in enumerate((2.8,3.8,5.,6.2,7.5)):
            p=lr.layer_opacity(t,1)
            self.assertEqual(p[lr.LAYERS[i]],1)
            self.assertEqual(sum(p.values()),1)

    def test_override_clamped_by_window(self):
        override={'skin':.2,'bone':.7}
        p=lr.layer_opacity(5,.5,override)
        self.assertAlmostEqual(p['skin'],.1)
        self.assertAlmostEqual(p['bone'],.35)
        self.assertEqual(p['muscle'],.5)
        for t in (0,12):
            self.assertFalse(any(lr.state(t,override)['layer_opacity'].values()))

    def test_invalid_inputs(self):
        for t in (-1,13,float('nan'),float('inf')):
            with self.assertRaises(ValueError):lr.depth(t)
        for v in (-.01,1.01,float('nan'),float('inf')):
            with self.assertRaises(ValueError):lr.layer_opacity(3,1,{'bone':v})
            with self.assertRaises(ValueError):lr.layer_opacity(3,v)
        with self.assertRaises(ValueError):lr.layer_opacity(3,1,{'unknown':.2})

    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_proxy_mesh_and_visibility(self):
        import vtk
        from vtk.util.numpy_support import vtk_to_numpy
        source=vtk.vtkSphereSource();source.Update();original=source.GetOutput()
        x=vtk_to_numpy(original.GetPoints().GetData()).copy()
        skin=lr.surface_proxy(original,.025);fat=lr.surface_proxy(original,.065)
        np.testing.assert_allclose(vtk_to_numpy(skin.GetPoints().GetData())-x,np.broadcast_to([0,.025,0],x.shape),atol=1e-6)
        np.testing.assert_allclose(vtk_to_numpy(fat.GetPoints().GetData())-x,np.broadcast_to([0,.065,0],x.shape),atol=1e-6)
        np.testing.assert_array_equal(vtk_to_numpy(original.GetPoints().GetData()),x)
        self.assertEqual(skin.GetNumberOfCells(),original.GetNumberOfCells())
        groups={name:[vtk.vtkActor()] for name in lr.LAYERS}
        lr.apply_visibility(groups,lr.layer_opacity(7.5,1))
        self.assertTrue(groups['bone'][0].GetVisibility())
        self.assertFalse(groups['skin'][0].GetVisibility())
        lr.apply_visibility(groups,lr.layer_opacity(12,0))
        self.assertFalse(any(a.GetVisibility() for aa in groups.values() for a in aa))

    @unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional VTK')
    def test_renderer_smoke(self):
        sys.path.insert(0,str(ROOT/'scripts'))
        import production_layer_reveal as production
        person,frame=production.create(640,360)
        try:
            for t in (0,2.8,3.8,5.,6.2,7.5,12):
                im=frame(t)
                self.assertEqual(im.shape,(360,640,3))
                self.assertGreater(float(im.std()),1.)
        finally:person.close()
