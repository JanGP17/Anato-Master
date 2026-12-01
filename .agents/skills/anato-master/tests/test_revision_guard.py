import unittest,copy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from revision_guard import verify
class Tests(unittest.TestCase):
 def setUp(self):
  self.p=[dict(pts=str(i*512),dts=str(j*512-1024),duration='512',flags='K__' if i in [0,3] else '___',data_hash=str(i)) for j,i in enumerate([0,2,1,3,5,4])]
 def test_reordered(self): self.assertEqual(verify(self.p,copy.deepcopy(self.p),[(3,6)],512),3)
 def test_edit(self):
  q=copy.deepcopy(self.p);q[4]['data_hash']='new';self.assertEqual(verify(self.p,q,[(3,6)],512),3)
 def test_outside(self):
  q=copy.deepcopy(self.p);q[1]['data_hash']='new';self.assertRaises(ValueError,verify,self.p,q,[(3,6)],512)
 def test_extra(self): self.assertRaises(ValueError,verify,self.p,self.p+[self.p[-1]],[(3,6)],512)
 def test_duplicate(self):
  q=copy.deepcopy(self.p);q[1]['pts']=q[2]['pts'];self.assertRaises(ValueError,verify,self.p,q,[(3,6)],512)
 def test_source_duplicate(self):
  q=copy.deepcopy(self.p);q[1]['pts']=q[2]['pts'];self.assertRaises(ValueError,verify,q,self.p,[(3,6)],512)
 def test_missing(self):self.assertRaises(ValueError,verify,self.p,self.p[:-1],[(3,6)],512)
 def test_duration(self):
  q=copy.deepcopy(self.p);q[4]['duration']='256';self.assertRaises(ValueError,verify,self.p,q,[(3,6)],512)
 def test_dts(self):
  q=copy.deepcopy(self.p);q[4]['dts']=q[3]['dts'];self.assertRaises(ValueError,verify,self.p,q,[(3,6)],512)
 def test_source_keyframe(self):
  q=copy.deepcopy(self.p);q[3]['flags']='___';self.assertRaises(ValueError,verify,q,self.p,[(3,6)],512)
 def test_dest_keyframe(self):
  q=copy.deepcopy(self.p);q[3]['flags']='___';self.assertRaises(ValueError,verify,self.p,q,[(3,6)],512)
 def test_overlap(self):self.assertRaises(ValueError,verify,self.p,self.p,[(0,6),(3,6)],512)
 def test_empty(self):self.assertRaises(ValueError,verify,[],[],[],512)
 def test_bool(self):self.assertRaises(ValueError,verify,self.p,self.p,[(False,3)],512)
 def test_step(self):self.assertRaises(ValueError,verify,self.p,self.p,[(3,6)],0)
 def test_no_change(self):self.assertEqual(verify(self.p,self.p,[],512),6)
if __name__=='__main__':unittest.main()
