import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import bridge


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); d=self.root/'originales'; d.mkdir()
        Image.new('RGB',(1920,1080),'navy').save(d/'bg.png')
        im=Image.new('RGBA',(64,64)); ImageDraw.Draw(im).ellipse((12,12,52,52),fill=(240,80,30,255))
        im.save(d/'fg.png'); (d/'code.py').write_text('# fixture')
        bridge.run('ffmpeg','-v','error','-loop','1','-framerate','24','-i',d/'fg.png','-frames:v','4','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-auto-alt-ref','0',d/'fg.webm')
        (self.root/'proyecto.json').write_text(json.dumps(dict(cliente='demo',total_frames=4,fondo='originales/bg.png')))
        self.spec=dict(scene_id='M01',resource_id='MOT',client='demo',start=0,end=4,rect=[64,64,128,128],alpha='originales/fg.webm',background='originales/bg.png',code='originales/code.py',source='test',model_version='fixture',license='propia',attribution='test',rights='AUTORIZADO')

    def test_compose(self):
        p=self.root/'proyecto.json'; before=p.read_bytes()
        report=bridge.compose(self.root,self.spec)
        self.assertEqual(report['frames'],4); self.assertTrue(report['alpha_verified']); self.assertEqual(report['estado'],'REVISAR_ANTES_DE_VINCULAR')
        self.assertEqual(p.read_bytes(),before); self.assertFalse((self.root/'escenas.json').exists())
        self.assertEqual(bridge.video(self.root/report['escena']['clip'],4)['width'],1920)
        with self.assertRaises(FileExistsError): bridge.compose(self.root,self.spec)

    def test_closed(self):
        (self.root/'.anato-cerrado.json').write_text('{}')
        with self.assertRaises(ValueError): bridge.compose(self.root,self.spec)

    def test_guards(self):
        for key,value in [('rights','PENDIENTE'),('client','otro'),('alpha','../fuera.webm'),('end',5),('rect',[0,0,128,64])]:
            with self.subTest(key=key),self.assertRaises(ValueError): bridge.compose(self.root,dict(self.spec,**{key:value}))
        self.assertFalse((self.root/'clips').exists())

    def test_opaque(self):
        d=self.root/'originales'; Image.new('RGBA',(64,64),(255,0,0,255)).save(d/'opaque.png')
        bridge.run('ffmpeg','-v','error','-loop','1','-framerate','24','-i',d/'opaque.png','-frames:v','4','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-auto-alt-ref','0',d/'opaque.webm')
        with self.assertRaises(ValueError): bridge.compose(self.root,dict(self.spec,alpha='originales/opaque.webm'))


if __name__=='__main__': unittest.main()
