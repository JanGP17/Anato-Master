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
    fps=24; n=192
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
    (orig/"script.txt").write_text("Demostración de trazado, enfoque y ampliación. El apoyo cambia de forma.",encoding="utf8")
    with wave.open(str(orig/"voice.wav"),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\x00\x00"*48000*8)
    p=a.load(root/"proyecto.json")
    p.update(guion="originales/script.txt",narracion="originales/voice.wav",mezcla="originales/voice.wav",fondo="originales/background.png",total_frames=n)
    p["direccion_artistica"]=dict(paleta=dict(texto=["#F6FBFF"],contorno=["#0D1F34","#153044","#20242B"],acento=["#65E1F7","#52D7FF"],superficie=["#142537"]),tipografia=["originales/font.ttf"],jerarquia=dict(titulo=[60,88],termino=[48,68],secundario=[42,54],credito=[36,46]))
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
    shape=Image.new("RGBA",(460,460)); draw=ImageDraw.Draw(shape)
    draw.ellipse((52,166,408,294),fill="#B95662",outline="#F0B2A3",width=4)
    for y in range(182,283,15):
        dy=(y-230)/64; half=round(174*(1-dy*dy)**.5)
        draw.line((230-half+12,y,230+half-12,y),fill="#E5A09A",width=3)
    draw.ellipse((50,218,72,242),fill="#E9D9BB")
    draw.ellipse((388,218,410,242),fill="#E9D9BB")
    shape.save(orig/"shape.png")
    resources=a.load(root/"recursos.json")
    resources.append(dict(id="R2",cliente=p["cliente"],archivo="originales/shape.png",fuente="geometría sintética propia",localizador="demo_didactic_deform.py",licencia="propia",atribucion="fixture técnica",derechos="AUTORIZADO"))
    a.dump(root/"recursos.json",resources)
    scenes=a.load(root/"escenas.json"); scenes[0]["recursos"].append("R2"); a.dump(root/"escenas.json",scenes)
    (orig/"deformacion.txt").write_text("Geometría sintética: rejilla 5x5 y desplazamientos explícitos. No representa un músculo ni una medición fisiológica.",encoding="utf8")
    zero=[[0,0] for _ in range(25)]
    move=[[0,0] for _ in range(25)]
    for y in range(1,4):
        for x in range(1,4): move[y*5+x]=[32*(2-x),24*(y-2)]
    layers=layers[:5]+[
        dict(id="shape",tipo="imagen",archivo="originales/shape.png",recurso="R2",rect=[1180,370,460,460],rol="apoyo_didactico",objetivo_principal="main",motivo_didactico="Comparar dos estados de forma sin sustituir el recurso principal",fragmento_narrado="El apoyo cambia de forma.",evidencia_didactica="originales/deformacion.txt",inicio=80,fin=144,entrada="fade",entrada_frames=8,salida_frames=10,
             deformacion=dict(rejilla=[5,5],claves=[dict(frame=0,desplazamientos=zero),dict(frame=24,desplazamientos=move),dict(frame=38,desplazamientos=move),dict(frame=53,desplazamientos=zero)])),
        dict(id="shape_label",tipo="texto",texto="Cambio de forma",rect=[1110,850,660,90],inicio=80,entrada="fade",entrada_frames=12,**common)
    ]
    for layer in layers:
        if layer["tipo"]=="texto": layer["jerarquia_visual"]="termino" if layer["id"]=="label" else "secundario"
    camera=dict(motivo="Acercamiento suave al recurso principal y retorno para el apoyo",claves=[dict(frame=0,zoom=1,dx=0,dy=0),dict(frame=48,zoom=1.06,dx=14,dy=0),dict(frame=72,zoom=1.06,dx=14,dy=0),dict(frame=112,zoom=1,dx=0,dy=0)])
    # A decorative translucent plane, separate from all educational content.
    ambient=Image.new("RGBA",(600,300)); ad=ImageDraw.Draw(ambient)
    for i in range(4):
        ad.arc((12+i*17,12+i*17,588-i*17,288-i*17),190,345,fill=(85,164,194,25-i*5),width=2)
    ambient.save(orig/"ambient.png")
    resources=a.load(root/"recursos.json")
    resources.append(dict(id="RA",cliente=p["cliente"],archivo="originales/ambient.png",fuente="geometría ambiental propia",localizador="demo_didactic_deform.py",licencia="propia",atribucion="fixture técnica",derechos="AUTORIZADO"))
    a.dump(root/"recursos.json",resources)
    scenes=a.load(root/"escenas.json"); scenes[0]["recursos"].append("RA"); a.dump(root/"escenas.json",scenes)
    layers.insert(0,dict(id="ambient",tipo="imagen",archivo="originales/ambient.png",recurso="RA",rect=[1050,120,600,300],rol="ambiental",entrada="none",persistente=True))
    camera["profundidad"]=dict(fondo=.25,ambiental=.6)
    # Two scenes with a local group translated after the matched boundary.
    import copy
    import scene_reflow as sr
    a_layers=[copy.deepcopy(x) for x in layers if x["id"] in ("ambient","main","focus","route","label","callout")]
    # The source layers were trimmed before callout; create a persistent connector.
    a_layers=[x for x in a_layers if x["id"]!="callout"]
    a_layers.append(dict(id="callout",tipo="conector",puntos=[[594,378],[790,295],[1000,295]],grosor=6,color="#65E1F7",ancla_extremo="inicio",inicio=60,entrada_frames=8))
    for l in a_layers:
        if l["id"]!="ambient":
            if "rect" in l: l["rect"][0]+=220
            if "puntos" in l: l["puntos"]=[[x+220,y] for x,y in l["puntos"]]
        if l["id"]=="route":
            l.update(inicio=18,fin=60,salida_frames=8,flujo=dict(transito_frames=18,intervalo_frames=5,cantidad=2))
    preserved=("ambient","main","focus","label","callout")
    b_layers=[copy.deepcopy(x) for x in a_layers if x["id"] in preserved]
    for l in b_layers:
        l.update(inicio=0,entrada="none",entrada_frames=0,persistente=True)
    extra=[copy.deepcopy(x) for x in layers if x["id"] in ("shape","shape_label")]
    for l in extra:
        l.update(inicio=44,fin=120)
        if l["id"]=="shape": l["rect"]=[1320,370,460,460]
        else: l["rect"]=[1220,850,660,90]
    b_layers.extend(extra)
    group=[l for l in b_layers if l["id"] in ("main","focus","label","callout")]
    reservation=dict(capas=[l["id"] for l in group],rect=[1320,370,460,460])
    proposal=sr.propose_shift(group,reservation["rect"],(1920,1080),margin=24)
    assert proposal["estado"]=="PROPUESTA" and proposal["desplazamiento"][0]<0
    dx,dy=proposal["desplazamiento"]
    move=dict(grupo="anatomia",motivo="Liberar espacio al apoyo sin reducir anatomía",claves=[dict(frame=0,dx=0,dy=0),dict(frame=40,dx=dx,dy=dy)])
    for l in group: l["redistribucion"]=move
    camera_a=dict(motivo="Acercamiento al recurso principal",claves=[dict(frame=0,zoom=1,dx=0,dy=0),dict(frame=48,zoom=1.06,dx=14,dy=0)],profundidad=dict(fondo=.25,ambiental=.6))
    camera_b=dict(motivo="Retorno para mostrar el apoyo",claves=[dict(frame=0,zoom=1.06,dx=14,dy=0),dict(frame=40,zoom=1,dx=0,dy=0)],profundidad=dict(fondo=.25,ambiental=.6))
    a.dump(orig/"layout.json",dict(capas=a_layers,camara=camera_a))
    a.dump(orig/"layout_b.json",dict(capas=b_layers,camara=camera_b,reserva_composicion=reservation,continuidad=dict(desde="A",motivo="Conservar anatomía, ambiente y rótulo durante la explicación",conservar=[dict(anterior=x,actual=x) for x in preserved])))
    a.dump(root/"escenas.json",[
        dict(id="A",inicio=0,fin=72,clip="clips/A.mp4",recursos=["R","RA"],dependencias=[],composicion="originales/layout.json"),
        dict(id="B",inicio=72,fin=192,clip="clips/B.mp4",recursos=["R","R2","RA"],dependencias=[],composicion="originales/layout_b.json")])
    a.dump(root/"cues.json",[dict(escena="A",frame=18,fin=72,texto="Trayectoria",tipo="complementario",metodo="NO_APLICA",sfx=None),
        dict(escena="B",frame=116,fin=192,texto="Cambio de forma",tipo="complementario",metodo="NO_APLICA",sfx=None)])
    rc=o.run(root)
    state=a.load(root/o.STATE)
    if rc!=2 or state["etapa"]!="auditoria": raise RuntimeError(str(state))
    master=root/"output/candidato.mp4"
    a.video_ok(master,n,True,fps); a.decode(master)
    assert state["etapas"]["render"]["estado"]=="OK"
    reports=a.load(root/"output/quality_gate.json")["continuidad"]
    assert reports[1]["estado"]=="LIMITE_CAPAS_IDENTICO"
    assert not (root/".anato-cerrado.json").exists()
    a.dump(root/"output/demo_resultado.json",dict(estado="MUESTRA_TECNICA_NO_APROBADA",fps=fps,frames=n,duracion=8,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,revision=state["etapa"],nota="Sin voz real ni anatomía certificada. QA pendiente de forma deliberada."))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("root",type=Path); z=p.parse_args(); demo(z.root.resolve())
