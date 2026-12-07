"""Synthetic visual fixture rendered by the actual orchestrator; never anatomy or clinical approval."""
import argparse
import shutil
import sys
import wave
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import orchestrator as o

def demo(root):
    fps=24; n=144
    a.init(root,"visual-fixture","Demostración técnica",fps)
    orig=root/"originales"
    shutil.copy("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",orig/"font.ttf")
    yy,xx=np.ogrid[0:1080,0:1920]
    glow=np.exp(-((xx-920)**2/900**2+(yy-470)**2/650**2))
    bg=np.zeros((1080,1920,3),dtype=np.uint8)
    for i,(base,scale) in enumerate(((9,17),(18,31),(31,39))): bg[:,:,i]=base+scale*glow
    Image.fromarray(bg).save(orig/"background.png")
    # Authored abstract geometry, not a depiction of a named anatomical structure.
    fig=Image.new("RGBA",(600,600)); d=ImageDraw.Draw(fig)
    d.rounded_rectangle((110,50,490,550),radius=150,fill="#8EA9BA",outline="#C5D9E2",width=5)
    d.rounded_rectangle((140,83,460,517),radius=125,fill="#46667F",outline="#7296AA",width=4)
    route=[(245,460),(270,380),(330,315),(295,235),(345,140)]
    d.line(route,fill="#D8E4E8",width=34,joint="curve")
    for x,y in route: d.ellipse((x-17,y-17,x+17,y+17),fill="#D8E4E8")
    fig.save(orig/"figure.png")
    (orig/"script.txt").write_text("Demostración de trazado, enfoque y ampliación. El apoyo cambia de posición.",encoding="utf8")
    with wave.open(str(orig/"voice.wav"),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\x00\x00"*48000*6)
    p=a.load(root/"proyecto.json")
    p.update(guion="originales/script.txt",narracion="originales/voice.wav",mezcla="originales/voice.wav",fondo="originales/background.png",total_frames=n)
    a.dump(root/"proyecto.json",p)
    a.dump(root/"recursos.json",[dict(id="R",cliente=p["cliente"],archivo="originales/figure.png",fuente="geometría sintética propia",localizador="demo_visual_finish.py",licencia="propia",atribucion="fixture técnica",derechos="AUTORIZADO")])
    a.dump(root/"escenas.json",[dict(id="B",inicio=0,fin=n,clip="clips/B.mp4",recursos=["R"],dependencias=[],composicion="originales/layout.json")])
    a.dump(root/"cues.json",[dict(escena="B",frame=18,fin=n,texto="Trayectoria",tipo="complementario",metodo="NO_APLICA",sfx=None)])
    common=dict(fuente="originales/font.ttf",tamano=48,color="#F6FBFF",contorno=2,color_contorno="#0D1F34")
    layers=[
      dict(id="main",tipo="imagen",archivo="originales/figure.png",recurso="R",rect=[180,210,720,720],entrada="fade",entrada_frames=18),
      dict(id="focus",tipo="foco",rect=[448,447,225,220],color="#52D7FF80",inicio=20,entrada="fade",entrada_frames=18),
      dict(id="route",tipo="conector",puntos=[[474,762],[504,666],[576,588],[534,492],[594,378]],grosor=7,color="#65E1F7",color_contorno="#153044",marcador="flecha",inicio=24,entrada_frames=24,salida_frames=12),
      dict(id="label",tipo="texto",texto="Trayectoria",rect=[945,240,430,110],inicio=30,entrada="fade",entrada_frames=12,**common),
      dict(id="callout",tipo="conector",puntos=[[594,378],[790,295],[1000,295]],grosor=6,color="#65E1F7",ancla_extremo="inicio",inicio=73,entrada_frames=18),
      dict(id="zoom",tipo="lupa",archivo="originales/figure.png",recurso="R",crop=[190,180,240,240],rect=[1140,415,470,470],origen=[570,560],zoom_inicio=.35,entrada="scale",entrada_frames=24,inicio=91),
      dict(id="detail",tipo="texto",texto="Ampliación",rect=[1140,890,470,92],inicio=115,entrada="fade",entrada_frames=12,**common)
    ]
    # Trace and callout intentionally share a geometric anchor but are never simultaneous.
    # Preserve the route for the first part, then transition to the callout.
    layers[2]["fin"]=73
    (orig/"ruta.txt").write_text("Geometría sintética propia: pulso demostrativo; no representa una vía anatómica.",encoding="utf8")
    layers[2].update(marcador="flujo",flujo=dict(transito_frames=24,intervalo_frames=6,cantidad=3),rol="apoyo_didactico",objetivo_principal="main",motivo_didactico="Mostrar progresión localizada sin cubrir la figura",fragmento_narrado="Demostración de trazado, enfoque y ampliación.",evidencia_didactica="originales/ruta.txt",entrada_frames=6)
    # The moving arm is authored abstract geometry. No anatomical motion is inferred.
    arm=Image.new("RGBA",(460,460)); draw=ImageDraw.Draw(arm)
    draw.rounded_rectangle((217,209,338,251),radius=20,fill="#D2E4EE",outline="#65E1F7",width=4)
    draw.ellipse((210,210,250,250),fill="#426C86",outline="#D6F7FF",width=4)
    arm.save(orig/"arm.png")
    fore=Image.new("RGBA",(460,460)); d2=ImageDraw.Draw(fore)
    d2.rounded_rectangle((226,217,335,243),radius=13,fill="#99C5D6",outline="#F2FBFF",width=3)
    d2.ellipse((218,218,242,242),fill="#6C96AB",outline="#E5F4FA",width=3)
    fore.save(orig/"fore.png")
    resources=a.load(root/"recursos.json")
    resources.append(dict(id="R2",cliente=p["cliente"],archivo="originales/arm.png",fuente="geometría sintética propia",localizador="demo_didactic_motion.py",licencia="propia",atribucion="fixture técnica",derechos="AUTORIZADO"))
    resources.append(dict(id="R3",cliente=p["cliente"],archivo="originales/fore.png",fuente="geometría sintética propia",localizador="demo_didactic_motion.py",licencia="propia",atribucion="fixture técnica",derechos="AUTORIZADO"))
    a.dump(root/"recursos.json",resources)
    scenes=a.load(root/"escenas.json"); scenes[0]["recursos"].extend(["R2","R3"]); a.dump(root/"escenas.json",scenes)
    (orig/"movimiento.txt").write_text("Dos segmentos geométricos de prueba; pivote [230,230], ancla padre [325,230]. No representan una articulación real.",encoding="utf8")
    layers=layers[:5]+[
        dict(id="arm",tipo="imagen",archivo="originales/arm.png",recurso="R2",rect=[1210,375,460,460],rol="apoyo_didactico",objetivo_principal="main",motivo_didactico="Comparar posiciones conservando pivote y proporciones",fragmento_narrado="El apoyo cambia de posición.",evidencia_didactica="originales/movimiento.txt",inicio=80,fin=144,entrada="fade",entrada_frames=10,salida_frames=12,
             movimiento=dict(pivote=[230,230],claves=[dict(frame=0,angulo=-35,dx=0,dy=0,escala=1),dict(frame=30,angulo=50,dx=0,dy=0,escala=1),dict(frame=50,angulo=50,dx=0,dy=0,escala=1)])),
        dict(id="fore",tipo="imagen",archivo="originales/fore.png",recurso="R3",rect=[1210,375,460,460],rol="apoyo_didactico",objetivo_principal="main",motivo_didactico="Mantener la unión entre segmentos durante el giro",fragmento_narrado="El apoyo cambia de posición.",evidencia_didactica="originales/movimiento.txt",inicio=80,fin=144,entrada="fade",entrada_frames=10,salida_frames=12,articulacion=dict(padre="arm",ancla_padre=[325,230]),movimiento=dict(pivote=[230,230],claves=[dict(frame=0,angulo=40,dx=0,dy=0,escala=1),dict(frame=30,angulo=-75,dx=0,dy=0,escala=1),dict(frame=50,angulo=-75,dx=0,dy=0,escala=1)])),
        dict(id="motion_label",tipo="texto",texto="Cambio de posición",rect=[1110,850,660,90],inicio=80,entrada="fade",entrada_frames=12,**common)
    ]
    # Brief authored state emphasis inside the secondary panel. Not a physiological measurement.
    layers.append(dict(id="state_glow",tipo="foco",rect=[1420,560,140,140],color="#E5C87758",rol="apoyo_didactico",objetivo_principal="main",motivo_didactico="Mostrar cambio de estado con énfasis gradual",fragmento_narrado="El apoyo cambia de posición.",evidencia_didactica="originales/movimiento.txt",inicio=88,fin=134,entrada="none",estado_opacidad=[dict(frame=0,opacidad=0),dict(frame=16,opacidad=1),dict(frame=32,opacidad=1),dict(frame=45,opacidad=0)]))
    a.dump(orig/"layout.json",dict(capas=layers))
    rc=o.run(root)
    state=a.load(root/o.STATE)
    if rc!=2 or state["etapa"]!="auditoria": raise RuntimeError(str(state))
    master=root/"output/candidato.mp4"
    a.video_ok(master,n,True,fps); a.decode(master)
    assert state["etapas"]["render"]["estado"]=="OK"
    assert not (root/".anato-cerrado.json").exists()
    a.dump(root/"output/demo_resultado.json",dict(estado="MUESTRA_TECNICA_NO_APROBADA",fps=fps,frames=n,duracion=6,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,revision=state["etapa"],nota="Sin voz real ni anatomía certificada. QA pendiente de forma deliberada."))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("root",type=Path); z=p.parse_args(); demo(z.root.resolve())
