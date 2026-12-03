import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import didactic_overlay as d
class DidacticTest(unittest.TestCase):
    def setUp(self):self.c=[dict(structure='a',frame=5,end=20),dict(structure='b',frame=20,end=40)]
    def test_persistence(self):
        d.schedule(self.c,40);self.assertEqual(d.status(self.c,4)[0],[]);self.assertEqual(len(d.status(self.c,25)[0]),2);self.assertEqual(d.status(self.c,25)[1]['structure'],'b')
    def test_origin_and_length(self):
        p=[(0,0),(3,0),(3,4)];self.assertEqual(d.prefix(p,0)[-1],(0,0));self.assertEqual(d.prefix(p,1),p);self.assertEqual(d.prefix(p,0.5)[-1],(3,0.5))
    def test_bad_cues(self):
        with self.assertRaises(ValueError):d.schedule([self.c[1],self.c[0]],40)
    def test_animation(self):
        self.assertTrue(0<d.status(self.c,5)[2]<1);self.assertEqual(d.status(self.c,12)[2],1)
if __name__=='__main__':unittest.main()
