import importlib.util
import os
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import character


class ConfigTests(unittest.TestCase):
    def test_defaults_are_independent(self):
        a=character.config({'palette':{'jacket':'#326D75'}})
        b=character.config({})
        self.assertNotEqual(a['palette']['jacket'],b['palette']['jacket'])
        self.assertEqual(a['palette']['hair'],b['palette']['hair'])
        a['palette']['hair']='#000000'
        self.assertNotEqual(a['palette']['hair'],character.config({})['palette']['hair'])

    def test_reject_invalid(self):
        for raw in [{'seconds':0},{'size':100},{'action':'walk'},{'expression':'unknown'},{'camera':'side'},{'id':'../test'},{'palette':{'hair':'green'}},{'palette':{'other':'#000000'}},{'unknown':True}]:
            with self.subTest(raw=raw),self.assertRaises(ValueError): character.config(raw)

    def test_preserve_outputs(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError): character.render({},d)


@unittest.skipUnless(os.getenv('ANATO_TEST_VTK')=='1' and importlib.util.find_spec('vtk'),'optional real VTK rendering')
class ModelTests(unittest.TestCase):
    def test_distinct_scenes(self):
        import numpy as np
        a=character.create({'size':480,'action':'idle'})
        b=character.create({'size':480,'action':'present','camera':'full','palette':{'jacket':'#CC2222'}})
        try:
            first=a.frame(2)
            second=b.frame(2)
            later=a.frame(2)
            self.assertEqual(first.shape,(480,480,4))
            self.assertEqual(second.shape,first.shape)
            self.assertTrue(np.array_equal(first,later))
            self.assertGreater(np.mean(np.abs(first.astype(float)-second.astype(float))),3)
            for f in (first,second): self.assertEqual(int(f[:,:,3].min()),0); self.assertGreater(int(f[:,:,3].max()),250)
        finally:
            a.close(); b.close()


if __name__=='__main__': unittest.main()
