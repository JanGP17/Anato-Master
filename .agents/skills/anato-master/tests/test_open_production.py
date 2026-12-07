"""End-to-end synthetic regression, not an anatomical production approval."""
import sys,shutil,tempfile,unittest,wave
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import orchestrator as o

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
class OpenProduction(unittest.TestCase):
    def test_open_v2_native_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp)/"project"; a.init(r,"open-fixture","Regression")
            orig=r/"originales"; canvas=a.root_canvas(r); n=48
            Image.new("RGB",canvas,"#18314B").save(orig/"bg.png")
            tile=Image.new("RGBA",(240,240)); ImageDraw.Draw(tile).ellipse((20,20,220,220),fill="#83C6DE")
            tile.save(orig/"figure.png")
            script="La figura se desplaza."
            (orig/"script.txt").write_text(script,encoding="utf8")
            with wave.open(str(orig/"voice.wav"),"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\x00\x00"*96000)
            p=a.load(r/"proyecto.json"); p.update(guion="originales/script.txt",narracion="originales/voice.wav",mezcla="originales/voice.wav",fondo="originales/bg.png",total_frames=n,protocolo_animacion="abierto-v2",produccion_animacion="trazable-v1")
            a.dump(r/"proyecto.json",p)
            a.dump(r/"recursos.json",[dict(id="R",cliente=p["cliente"],archivo="originales/figure.png",fuente="fixture",localizador="fixture",licencia="propia",atribucion="fixture",derechos="AUTORIZADO")])
            design=dict(fragmento=script,objetivo="Ver desplazamiento",decision="ANIMAR",justificacion="Regresión técnica",intervenciones=[dict(inicio=0,fin=n,accion="Trasladar la figura",resultado="Observar el desplazamiento",recursos=["R"],verificacion="Comparar muestras")],necesidades=[dict(fragmento=script,inicio=0,fin=n,nivel="IMPRESCINDIBLE",razon="Mostrar cambio de posición",intervenciones=[0])])
            scene=dict(id="B",inicio=0,fin=n,clip="clips/B.mp4",recursos=["R"],dependencias=[],composicion="originales/layout.json",direccion_animacion=design)
            a.dump(r/"escenas.json",[scene])
            a.dump(r/"cues.json",[dict(escena="B",frame=0,fin=n,texto="Desplazamiento",tipo="complementario",metodo="NO_APLICA",sfx=None)])
            move=dict(grupo="figure",motivo="Demostrar desplazamiento",claves=[dict(frame=0,dx=0,dy=0),dict(frame=47,dx=300,dy=0)])
            a.dump(orig/"layout.json",dict(capas=[dict(id="fig",tipo="imagen",recurso="R",archivo="originales/figure.png",rect=[420,250,520,520],entrada="none",persistente=True,redistribucion=move)]))
            self.assertFalse(a.inspect(r)[4])
            self.assertEqual(o.run(r),2)
            self.assertEqual(a.load(r/o.STATE)["etapa"],"realizacion_animaciones")
            self.assertFalse((r/"output/candidato.mp4").exists())
            scene["realizaciones"]=[dict(intervencion=0,capas=["fig"])]
            a.dump(r/"escenas.json",[scene])
            self.assertEqual(o.run(r),2)
            self.assertEqual(a.load(r/o.STATE)["etapa"],"auditoria")
            contrast=a.load(r/"output/contraste_contextual.json")
            self.assertEqual(contrast["fragmentos"],1)
            self.assertEqual(contrast["decisiones"][0]["decisiones"][0]["nivel"],"IMPRESCINDIBLE")
            master=r/"output/candidato.mp4"; a.video_ok(master,n,True,24,canvas); a.decode(master)
            report=a.load(r/"output/frame_quality.json")
            self.assertEqual(len(report["momentos_imprescindibles"]),1)
            self.assertEqual(report["momentos_imprescindibles"][0]["estado"],"CAMBIO_VISUAL_OBSERVADO")
            realized=a.load(r/"output/produccion_animaciones_render.json")
            self.assertEqual(realized["candidate_sha256"],a.sha(master))
            self.assertEqual(realized["pendientes"],0)
            self.assertEqual(realized["momentos"][0]["capas"],["fig"])
            self.assertEqual(realized["momentos"][0]["cambio_visual"],"CAMBIO_VISUAL_OBSERVADO")
            review=a.load(r/"revision_evidencias.json")
            self.assertIn("output/produccion_animaciones_render.json",[x["archivo"] for x in review["diagnosticos"]])
            self.assertFalse((r/".anato-cerrado.json").exists())

if __name__=="__main__": unittest.main()
