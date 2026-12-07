"""New contextual production diagnostic. Authored by the agent from the script, not a stock animation."""
import argparse, math, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import preproduce as pre
import syncav as sync
import animation_design as ad
import frame_quality as fq
import quality_gate as q
import visual_quality as v
import audio_quality as aq
import orchestrator as o
import demo_narrated_heart as tts

SCRIPT="Durante la inspiración, el diafragma se contrae y desciende. Así aumenta el volumen torácico. Durante la espiración tranquila, el diafragma se relaja y asciende."
REFERENCE="https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing"
FPS=24
W,H=1920,1080
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def ease(x):
    x=max(0.,min(1.,x)); return x*x*(3-2*x)

def bez(p0,p1,p2,p3,n=36):
    return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for a,b,c,d in zip(p0,p1,p2,p3)) for t in (i/n for i in range(n+1))]

def draw_frame(bg,amount,phase):
    # Original explanatory geometry in a frontal plane. No clinical measurements.
    im=bg.copy(); d=ImageDraw.Draw(im)
    def pts(ps): return [(round(2*x),round(2*y)) for x,y in ps]
    def line(ps,fill,width): d.line(pts(ps),fill=fill,width=round(2*width),joint="curve")
    def poly(ps,fill,stroke=None,width=1):
        d.polygon(pts(ps),fill=fill)
        if stroke: line(ps+[ps[0]],stroke,width)
    def ellipse(box,fill,outline=None,width=1): d.ellipse(tuple(round(2*x) for x in box),fill=fill,outline=outline,width=round(width*2))
    def text(x,y,s,size,fill="#F1F7F8",bold=True): d.text((int(2*x),int(2*y)),s,font=ImageFont.truetype(FONT if bold else REGULAR,round(2*size)),fill=fill)
    def arrow(x,y,end,fill):
        line([(x,y),(x,end)],fill,3)
        sign=1 if end>y else -1
        poly([(x,end),(x-6,end-sign*10),(x+6,end-sign*10)],fill)
    text(42,28,"MECÁNICA RESPIRATORIA",29)
    line([(44,72),(918,72)],"#365764",1)
    # Frontal thoracic silhouette expands subtly; keep label anchors outside.
    cx=320; expand=1+.07*amount; base=413+34*amount; apex=342+81*amount
    def tr(p): return (cx+(p[0]-cx)*expand,p[1])
    shell=bez((320,106),(220,83),(132,149),(129,256))+bez((129,256),(122,335),(141,412),(174,438))+bez((174,438),(264,469),(376,469),(466,438))+bez((466,438),(499,412),(518,335),(511,256))+bez((511,256),(508,149),(420,83),(320,106))
    poly([tr(p) for p in shell],"#193A43","#577981",2)
    for k in range(5):
        yy=174+k*44
        for side in (-1,1):
            a0=(320+side*22,yy-18); b0=(320+side*100,yy-40); c0=(320+side*166,yy-8); d0=(320+side*172,yy+20)
            line([tr(p) for p in bez(a0,b0,c0,d0)],"#30525B",3)
    # Lungs anchored at the upper airways; lower contours follow diaphragm.
    for side in (-1,1):
        x=lambda z:cx+side*z*expand
        top=(x(29),150); outer=(x(154),239)
        shape=bez(top,(x(105),112),(x(157),165),outer)+bez(outer,(x(176),303),(x(171),base-12),(x(135),base-6))+bez((x(135),base-6),(x(92),apex-24),(x(62),apex-16),(x(30),apex-8))+bez((x(30),apex-8),(x(15),260),(x(20),183),top)
        poly(shape,"#C47C87","#F2B5BA",2)
        for frac in (.40,.60,.80):
            y=154+(apex-154)*frac
            line([(x(35),y-12),(x(67),y),(x(103),y+11)],"#A65969",1.6)
    line([(320,112),(320,188)],"#B9D8D9",15)
    line([(320,184),(281,214),(263,250)],"#B9D8D9",9)
    line([(320,184),(359,214),(377,250)],"#B9D8D9",9)
    # Smooth dome flattens downward during inspiration, rises on relaxation.
    dome=bez((160,base),(230,apex-30),(410,apex-30),(480,base),64)
    poly([tr(p) for p in dome]+[tr((480,base+14)),tr((160,base+14))],"#AD6565")
    line([tr(p) for p in dome],"#FFD0A3",6)
    ay=dome[len(dome)//2][1]
    arrow(320,ay-40 if phase!="ESPIRACIÓN" else ay+31,ay+11 if phase!="ESPIRACIÓN" else ay-17,"#FCD38C")
    line([(490,ay),(545,ay),(576,ay)],"#FCD38C",2)
    ellipse((486,ay-3,492,ay+3),"#FCD38C")
    text(590,ay-12,"Diafragma",20,"#FCD38C")
    text(590,116,phase,27,"#93E0DC")
    text(590,169,"Contracción" if phase=="INSPIRACIÓN" else "Relajación",22)
    text(590,201,"Desciende" if phase=="INSPIRACIÓN" else "Asciende",19,"#D7E5E7",False)
    text(590,256,"Volumen torácico",18,"#D7E5E7",False)
    text(590,285,"Aumenta" if phase=="INSPIRACIÓN" else "Disminuye",26,"#F1F7F8")
    text(42,508,"OpenStax · Anatomy and Physiology 2e, 22.3",13,"#B4CED1",False)
    return im

def demo(root):
    a.init(root,"contextual-breathing-fixture","Mecánica respiratoria",FPS)
    orig=root/"originales"
    (orig/"guion.txt").write_text(SCRIPT,encoding="utf8")
    (orig/"fuente.txt").write_text(REFERENCE+"\nGeometría didáctica original; no representa magnitudes fisiológicas ni un corte anatómico exacto. Voz técnica y tiempos del sintetizador sin escucha validada.",encoding="utf8")
    tts.SCRIPT=SCRIPT; n,_=tts.voice(root,orig,FPS)
    bg=Image.new("RGB",(W,H)); d=ImageDraw.Draw(bg)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=(round(13+8*t),round(29+11*t),round(40+11*t)))
    bg.save(orig/"background.png")
    p=a.load(root/"proyecto.json"); p.update(guion="originales/guion.txt",narracion="originales/voz.wav",mezcla="originales/voz.wav",fondo="originales/background.png",total_frames=n,protocolo_animacion="abierto-v2")
    a.dump(root/"proyecto.json",p)
    # Run the automatic scan before the agent-authored design is recorded.
    assert pre.run(root,"originales/palabras.json",seconds=30)==0
    report=a.load(root/"output/necesidades_animacion.json")
    assert report["fragmentos"]
    marks=pre.timestamps(root,"originales/palabras.json",pre.words(SCRIPT),n/FPS)
    scene=dict(id="A",inicio=0,fin=n,clip="clips/A.mp4",recursos=["R"],dependencias=["originales/fuente.txt","originales/tts_procedencia.json","originales/palabras.json"])
    def start(phrase): return sync.occurrence(marks,phrase,scene,fps=FPS)[0]
    first=start("se contrae"); second=start("así aumenta"); third=start("durante la espiración"); release=start("se relaja")
    assert 0<first<second<third<release<n-3
    begin_inhale=first; end_inhale=min(third-1,second+8); end_exhale=n-3
    parts=[
       dict(fragmento="Durante la inspiración, el diafragma se contrae y desciende.",inicio=0,fin=second,nivel="IMPRESCINDIBLE",razon="El descenso y cambio de forma no se comprenden plenamente con una vista fija.",intervenciones=[0]),
       dict(fragmento="Así aumenta el volumen torácico.",inicio=second,fin=third,nivel="COMPLEMENTARIA",razon="Mantener el estado expandido y el final del movimiento.",intervenciones=[0]),
       dict(fragmento="Durante la espiración tranquila, el diafragma se relaja y asciende.",inicio=third,fin=n,nivel="IMPRESCINDIBLE",razon="El retorno del diafragma y la reducción de volumen deben verse.",intervenciones=[1])]
    scene["direccion_animacion"]=dict(fragmento=SCRIPT,objetivo="Comprender el papel del diafragma en la ventilación tranquila",decision="ANIMAR",justificacion="Dos estados conectados por movimiento explican el mecanismo",necesidades=parts,intervenciones=[
       dict(inicio=begin_inhale,fin=end_inhale+1,accion="Aplanar y bajar la cúpula del diafragma y expandir la cavidad",resultado="Relacionar la contracción con el aumento de volumen",recursos=["R"],verificacion="Inspección de descenso y expansión en movimiento"),
       dict(inicio=release,fin=end_exhale+1,accion="Elevar la cúpula y reducir el volumen visual en continuidad",resultado="Distinguir la espiración tranquila",recursos=["R"],verificacion="Inspección de retorno sin salto")])
    # Generate the bespoke scene, not a pre-existing animation. Keep an editable authored source.
    source=orig/"render_fuente.py"; shutil.copy(Path(__file__),source)
    scene["dependencias"].append("originales/render_fuente.py")
    clip=root/scene["clip"]
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",str(clip)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for f in range(n):
            amount=ease((f-begin_inhale)/max(1,end_inhale-begin_inhale)) if f<release else 1-ease((f-release)/max(1,end_exhale-release))
            phase="INSPIRACIÓN" if f<third else "ESPIRACIÓN"
            proc.stdin.write(draw_frame(bg,amount,phase).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError("falló render de animación")
    finally:
        if proc.poll() is None: proc.kill(); proc.wait()
    a.video_ok(clip,n,True,FPS,(W,H))
    a.dump(root/"recursos.json",[dict(id="R",cliente=p["cliente"],archivo=scene["clip"],fuente=REFERENCE,localizador="22.3; geometría original",licencia="propia",atribucion="Anato Master; referencia OpenStax",derechos="AUTORIZADO")])
    a.dump(root/"escenas.json",[scene])
    a.dump(root/"cues.json",[dict(escena="A",frame=first,fin=third,texto="Diafragma",tipo="narrado",metodo="ESTIMADA",sfx=None)])
    assert len(ad.verify_coverage([scene],SCRIPT,(W,H)))==2
    # No fake reviewed narration: standard production must stop at the gate.
    assert o.run(root)==2
    assert a.load(root/o.STATE)["etapa"]=="quality_gate"
    # Diagnostic-only render to inspect the unapproved motion; not an approved delivery.
    a.render(root)
    for mod in (v,fq,aq): a.dump(root/mod.REPORT,mod.evaluate(root))
    motion=a.load(root/fq.REPORT)["momentos_imprescindibles"]
    assert len(motion)==2 and all(row["estado"]=="CAMBIO_VISUAL_OBSERVADO" for row in motion),motion
    a.samples(root); a.evidence(root); assert a.audit(root)!=0
    master=root/"output/candidato.mp4"; a.video_ok(master,n,True,FPS,(W,H)); a.decode(master)
    assert not (root/".anato-cerrado.json").exists()
    a.dump(root/"output/piloto_resultado.json",dict(estado="DIAGNOSTICO_CONTEXTO_NO_APROBADO",frames=n,fps=FPS,duracion=n/FPS,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,momentos=motion,referencia=REFERENCE))
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("root",type=Path); args=parser.parse_args(); demo(args.root.resolve())
