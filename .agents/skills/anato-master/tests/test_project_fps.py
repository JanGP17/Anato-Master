import shutil
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from PIL import Image
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import studio
import syncav
import preproduce
import evidence_review
import frame_quality


class ProjectFPS(unittest.TestCase):
    def test_default_and_validation(self):
        self.assertEqual(a.project_fps({}),24)
        for fps in (24,30,60):
            self.assertEqual(a.project_fps({"fps":fps}),fps)
        for value in (None,True,25,60.0,"60",0):
            with self.assertRaises(ValueError):
                a.project_fps({"fps":value})

    def test_temporal_units(self):
        for fps,half,limit in [(24,12,3),(30,15,3),(60,30,7)]:
            with self.subTest(fps=fps):
                self.assertEqual(a.frames_at(fps,12),half)
                self.assertEqual(evidence_review.tolerance({"fps":fps}),limit)
                self.assertEqual(syncav.occurrence([("figura",.5,.75)],"figura",{"inicio":0,"fin":fps},fps=fps),(half,int(np.ceil(.75*fps))))
                _,bounds=preproduce.groups("uno dos",fps,[("uno",0,.1),("dos",.5,.75)],fps,fps=fps)
                self.assertEqual(bounds,[0,half,fps])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
    def test_native_fhd_render_and_compression(self):
        for fps in (30,60):
            with self.subTest(fps=fps), tempfile.TemporaryDirectory() as temp:
                r=Path(temp)/"project"
                a.init(r,"joemi","Fixture FPS",fps)
                orig=r/"originales"
                Image.new("RGB",(1920,1080),"#18314B").save(orig/"bg.png")
                Image.new("RGBA",(180,180),"#84DAE8").save(orig/"fig.png")
                (orig/"script.txt").write_text("Figura.")
                (orig/"identity.txt").write_text("Synthetic fixture only")
                with wave.open(str(orig/"voice.wav"),"wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\x00\x00"*48000)
                p=a.load(r/"proyecto.json")
                p.update(guion="originales/script.txt",narracion="originales/voice.wav",mezcla="originales/voice.wav",fondo="originales/bg.png",total_frames=fps,firma="FIXTURE",perfil_estado="APROBADO",aprobacion_identidad="originales/identity.txt")
                a.dump(r/"proyecto.json",p)
                a.dump(r/"recursos.json",[dict(id="R",cliente="joemi",archivo="originales/fig.png",fuente="fixture",localizador="fixture",licencia="propia",atribucion="fixture",derechos="AUTORIZADO")])
                a.dump(r/"escenas.json",[dict(id="B",inicio=0,fin=fps,clip="clips/B.mp4",recursos=["R"],dependencias=[],composicion="originales/layout.json")])
                a.dump(r/"cues.json",[dict(escena="B",frame=fps//2,fin=fps,texto="Figura",tipo="narrado",metodo="ESCUCHA",sfx=None)])
                a.dump(orig/"layout.json",dict(capas=[dict(id="fig",tipo="imagen",recurso="R",archivo="originales/fig.png",rect=[500,220,600,600],entrada="fade",entrada_frames=fps//2)]))
                self.assertEqual(studio.compose(r),0)
                clip=r/"clips/B.mp4"
                a.video_ok(clip,fps,True,fps)
                with self.assertRaises(ValueError): a.video_ok(clip,fps,True,24)
                comp=a.load(r/"output/composiciones.json")["B"]
                self.assertEqual(comp["fps"],fps)
                self.assertGreaterEqual(comp["rendimiento"]["frames_calculados"],fps//2)
                self.assertEqual(a.render(r),0)
                master=r/"output/candidato.mp4"
                a.video_ok(master,fps,True,fps)
                samples=list(frame_quality.decoded_frames(master,[0,fps//10,fps//5,fps//2]))
                self.assertTrue(all(not np.array_equal(x[1],y[1]) for x,y in zip(samples,samples[1:])))
                self.assertEqual(a.load(r/"output/render.json")["fps"],fps)
                self.assertEqual(a.samples(r),0)
                self.assertEqual(a.evidence(r),0)
                self.assertEqual(a.audit(r),2) # review remains pending
                self.assertEqual(a.load(r/"output/auditoria.json")["tecnico"]["fps"],fps)
                if fps==60:
                    self.assertEqual(studio.compress(r),0)
                    copy=r/"output/entrega_comprimida.mp4"
                    a.video_ok(copy,60,True,60)
                    self.assertEqual(a.audio_hash(copy),a.audio_hash(master))
                    report=a.load(r/"output/compresion.json")
                    self.assertEqual(report["fps"],60)
                    self.assertIsNone(report["objetivo_mb"])
                    self.assertEqual(report["politica"],"CALIDAD_PRIORITARIA")
                    self.assertTrue(report["intentos"][-1]["umbral_automatico"])


if __name__=="__main__":
    unittest.main()
