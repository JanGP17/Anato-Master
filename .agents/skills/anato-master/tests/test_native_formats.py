import sys
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import studio as st
import planner
import orchestrator as o
import frame_quality as fq
import delivery_quality as dq

FONT=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

class NativeFormats(unittest.TestCase):
    def test_format_profiles(self):
        self.assertEqual(a.project_canvas({}),(1920,1080))
        self.assertEqual(a.project_canvas({"formato":"9:16"}),(1080,1920))
        self.assertEqual(a.project_canvas({"formato":"9:19.5"}),(1080,2340))
        self.assertEqual(a.project_canvas({"formato":"9:20"}),(1080,2400))
        for fmt in (None,[],True,"auto","invalid"):
            with self.assertRaises(ValueError): a.project_canvas({"formato":fmt})

    def test_portrait_bounds(self):
        canvas=(1080,1920)
        self.assertEqual(st.rect([80,1400,700,400],canvas),(80,1400,700,400))
        self.assertEqual(st.point([500,1700],canvas),(500,1700))
        with self.assertRaises(ValueError): st.rect([80,1400,700,400])
        with self.assertRaises(ValueError): st.point([1080,1700],canvas)

    @unittest.skipUnless(FONT.exists(),"requires local font")
    def test_native_planner(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp); a.dump(r/"proyecto.json",{"formato":"9:16"})
            Image.new("RGBA",(300,300),"#7DAFC8").save(r/"fig.png")
            shutil.copy(FONT,r/"font.ttf"); (r/"anchor.txt").write_text("Synthetic anchor")
            spec=dict(capas=[dict(id="fig",tipo="imagen",archivo="fig.png",auto_rect=True,entrada_frames=4)],
                      rotulos=[dict(id="label",objetivo="fig",ancla_px=[40,150],texto="Figura",fuente="font.ttf",evidencia_ancla="anchor.txt",inicio=4)])
            layout,_=planner.plan(r,spec,48)
            self.assertFalse(st.inspect_layout(layout,48,(1080,1920))[0])
            target,trace,label=layout["capas"]
            self.assertEqual(tuple(trace["puntos"][0]),planner.anchor(r,target,[40,150]))
            self.assertGreater(target["rect"][1]+target["rect"][3],1080)
            self.assertFalse(planner.overlap(target["rect"],label["rect"]))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe") and FONT.exists(),"requires FFmpeg and font")
    def test_native_portrait_render_and_copy(self):
        for fmt,fps in (("9:16",24),("9:20",60)):
            with self.subTest(fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                r=Path(tmp)/"project"; a.init(r,"portrait-fixture","Native portrait fixture",fps,fmt)
                orig=r/"originales"; canvas=a.root_canvas(r)
                Image.new("RGB",canvas,"#18314B").save(orig/"bg.png")
                Image.new("RGBA",(200,200),"#83C6DE").save(orig/"fig.png")
                shutil.copy(FONT,orig/"font.ttf"); (orig/"script.txt").write_text("Figura.")
                with wave.open(str(orig/"voice.wav"),"wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\x00\x00"*48000)
                p=a.load(r/"proyecto.json")
                p.update(guion="originales/script.txt",narracion="originales/voice.wav",mezcla="originales/voice.wav",fondo="originales/bg.png",total_frames=fps)
                a.dump(r/"proyecto.json",p)
                a.dump(r/"recursos.json",[dict(id="R",cliente=p["cliente"],archivo="originales/fig.png",fuente="fixture",localizador="fixture",licencia="propia",atribucion="fixture",derechos="AUTORIZADO")])
                a.dump(r/"escenas.json",[dict(id="B",inicio=0,fin=fps,clip="clips/B.mp4",recursos=["R"],dependencias=[],composicion="originales/layout.json")])
                a.dump(r/"cues.json",[dict(escena="B",frame=fps//2,fin=fps,texto="Figura",tipo="complementario",metodo="NO_APLICA",sfx=None)])
                a.dump(orig/"layout.json",dict(capas=[
                    dict(id="fig",tipo="imagen",recurso="R",archivo="originales/fig.png",rect=[170,500,740,740],entrada="fade",entrada_frames=fps//4),
                    dict(id="line",tipo="conector",puntos=[[540,1000],[540,1370]],inicio=fps//2,entrada_frames=fps//4,ancla_extremo="inicio"),
                    dict(id="label",tipo="texto",texto="Figura",fuente="originales/font.ttf",rect=[290,1380,500,100],tamano=64,inicio=fps//2,entrada_frames=fps//4)]))
                self.assertEqual(o.run(r),2)
                self.assertEqual(a.load(r/o.STATE)["etapa"],"auditoria")
                master=r/"output/candidato.mp4"; a.video_ok(master,fps,True,fps,canvas); a.decode(master)
                with self.assertRaises(ValueError): a.video_ok(master,fps,True,fps)
                self.assertEqual(a.load(r/"output/render.json")["canvas"],list(canvas))
                self.assertEqual(a.load(r/"output/frame_quality.json")["canvas"],list(canvas))
                self.assertEqual(list(fq.decoded_frames(master,[fps-1],canvas))[0][1].shape,(canvas[1],canvas[0],3))
                self.assertEqual(st.compress(r),0)
                copy=r/dq.COPY; a.video_ok(copy,fps,True,fps,canvas)
                self.assertEqual(a.audio_hash(master),a.audio_hash(copy))
                report=dq.evaluate(r)
                self.assertEqual(report["canvas"],list(canvas))
                self.assertTrue(report["audio_identico"])
                self.assertFalse((r/".anato-cerrado.json").exists())

if __name__=="__main__": unittest.main()
