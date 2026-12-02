import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import transitions as t

class Transitions(unittest.TestCase):
    def spec(self, kind='fundido'):
        return dict(tipo=kind,entrada_frames=4,salida_frames=4,color='#101820')

    def test_endpoints_and_hold(self):
        im=Image.new('RGB',(320,180),'white')
        for kind in ('fundido','barrido_suave'):
            s=self.spec(kind); t.validate(s,16)
            self.assertEqual(t.apply(im,s,16,0).getpixel((0,0)),(16,24,32))
            self.assertEqual(t.apply(im,s,16,15).tobytes(),t.apply(im,s,16,0).tobytes())
            self.assertIs(t.apply(im,s,16,3),im)
            self.assertIs(t.apply(im,s,16,12),im)
            self.assertNotEqual(t.apply(im,s,16,1).tobytes(),t.apply(im,s,16,2).tobytes())
            self.assertEqual(t.apply(im,s,16,1).size,im.size)

    def test_wipe_direction(self):
        im=Image.new('RGB',(320,180),'white'); s=self.spec('barrido_suave')
        out=t.apply(im,s,16,2)
        self.assertEqual(out.getpixel((0,90)),(255,255,255))
        self.assertEqual(out.getpixel((319,90)),(16,24,32))

    def test_validation(self):
        for change in ({'entrada_frames':True},{'entrada_frames':1},{'salida_frames':49},{'color':'invalid'},{'tipo':'other'},{'entrada_frames':12}):
            with self.assertRaises(ValueError): t.validate({**self.spec(),**change},16)
        t.validate(None,1)

    def test_no_transition_is_identity(self):
        im=Image.new('RGB',(320,180),'white')
        self.assertIs(t.apply(im,None,1,0),im)

if __name__=='__main__': unittest.main()
