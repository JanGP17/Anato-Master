"""Independent vertical anatomical pilot; diagnostic only, never approved delivery."""
import argparse, hashlib, sys, urllib.request, shutil
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import studio as st
import syncav as sync
import preproduce as pre
import quality_gate as q
import visual_quality as v
import frame_quality as fq
import audio_quality as aq
import demo_narrated_heart as tts

SOURCE="https://commons.wikimedia.org/wiki/File:Elbow_-_Lateral_view_--_Smart-Servier.png"
URL="https://upload.wikimedia.org/wikipedia/commons/0/01/Elbow_-_Lateral_view_--_Smart-Servier.png"
LICENSE="https://creativecommons.org/licenses/by-sa/3.0/"
REFERENCE="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-5-types-of-body-movements"
SCRIPT="La articulación del codo permite doblar y enderezar el antebrazo. Durante la flexión disminuye el ángulo entre el brazo y el antebrazo. En la extensión aumenta."

def demo(root):
    fps=24; a.init(root,"elbow-narrated-pilot","Flexión y extensión del codo",fps,"9:16")
    W,H=a.root_canvas(root); orig=root/"originales"
    asset=orig/"elbow.png"
    req=urllib.request.Request(URL,headers={"User-Agent":"AnatoMasterElbowPilot/1.0 (educational; github.com/JanGP17/Anato-Master)"})
    with urllib.request.urlopen(req,timeout=30) as r: asset.write_bytes(r.read(3_000_000))
    with Image.open(asset) as im:
        if im.size!=(2186,2762): raise ValueError("revisión de imagen inesperada")
        # Remove the printed French view caption only; preserve the anatomy.
        im.convert("RGBA").crop((0,0,2186,2500)).save(orig/"elbow_clean.png")
    sha=hashlib.sha256(asset.read_bytes()).hexdigest()
    shutil.copy("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",orig/"font.ttf")
    yy,xx=np.ogrid[0:H,0:W]; glow=np.exp(-((xx-W*.48)**2/(W*.66)**2+(yy-H*.37)**2/(H*.54)**2))
    bg=np.zeros((H,W,3),dtype=np.uint8)
    for i,(base,scale) in enumerate(((18,24),(13,11),(31,39))): bg[:,:,i]=base+scale*glow
    Image.fromarray(bg).save(orig/"background.png")
    (orig/"guion.txt").write_text(SCRIPT,encoding="utf8")
    (orig/"fuente.txt").write_text("Servier Medical Art, CC BY-SA 3.0.\n"+SOURCE+"\n"+LICENSE+"\n"+REFERENCE+"\nOriginal conservado; se recorta exclusivamente el texto de la vista. Apoyo de movimiento propio, conceptual, sin simulación articular. Anclas pendientes de revisión. Piloto derivado distribuible bajo CC BY-SA 3.0.",encoding="utf8")
    tts.SCRIPT=SCRIPT
    n,_=tts.voice(root,orig,fps)
    marks=pre.timestamps(root,"originales/palabras.json",pre.words(SCRIPT),n/fps)
    scene=dict(id="A",inicio=0,fin=n,clip="clips/A.mp4",recursos=["R","RC","H","F"],dependencias=["originales/elbow.png","originales/fuente.txt","originales/tts_procedencia.json"],composicion="originales/layout.json")
    def start(s): return sync.occurrence(marks,s,scene,fps=fps)[0]
    codo=start("codo"); flex=start("flexión"); ext=start("extensión")
    if codo<12 or not flex+24<ext or ext+16>=n: raise ValueError("ventanas narradas insuficientes")
    # Transparent educational schematic with distinct fixed and mobile pieces.
    # A vertical upper segment, lower segment rotates around the same local pivot.
    size=540; pivot=[270,270]
    arm=Image.new("RGBA",(size,size)); draw=ImageDraw.Draw(arm)
    draw.rounded_rectangle((238,55,302,286),radius=30,fill="#C7B8AB",outline="#FFF3DB",width=5)
    draw.ellipse((235,235,305,305),fill="#A493BF",outline="#E9DFFF",width=4)
    arm.save(orig/"upper.png")
    fore=Image.new("RGBA",(size,size)); draw=ImageDraw.Draw(fore)
    draw.rounded_rectangle((242,270,298,474),radius=26,fill="#B8D8CD",outline="#E5FFF4",width=5)
    draw.line((270,303,270,450),fill="#739B8E",width=4)
    draw.ellipse((246,246,294,294),fill="#A493BF",outline="#E9DFFF",width=4)
    fore.save(orig/"fore.png")
    p=a.load(root/"proyecto.json"); p.update(guion="originales/guion.txt",narracion="originales/voz.wav",mezcla="originales/voz.wav",fondo="originales/background.png",total_frames=n)
    a.dump(root/"proyecto.json",p)
    resources=[]
    for ident,file in [("R","elbow.png"),("RC","elbow_clean.png"),("H","upper.png"),("F","fore.png")]:
        licensed=ident in ("R","RC")
        resources.append(dict(id=ident,cliente=p["cliente"],archivo="originales/"+file,fuente=SOURCE if licensed else REFERENCE,localizador=sha if licensed else "movimiento conceptual propio",licencia=LICENSE if licensed else "propia; piloto CC BY-SA 3.0",atribucion="Servier Medical Art" if licensed else "Ilustración didáctica propia",derechos="AUTORIZADO"))
    a.dump(root/"recursos.json",resources); a.dump(root/"escenas.json",[scene])
    a.dump(root/"cues.json",[dict(escena="A",frame=codo,fin=n,texto="Codo",tipo="narrado",metodo="ESTIMADA",sfx=None)])
    common=dict(fuente="originales/font.ttf",color="#F4EDFF",contorno=2,color_contorno="#20182E")
    def label(i,t,r,f=0,size=52,**kw): return dict(common,id=i,tipo="texto",texto=t,rect=r,tamano=size,inicio=f,entrada="fade",entrada_frames=10,**kw)
    fragment="Durante la flexión disminuye el ángulo entre el brazo y el antebrazo. En la extensión aumenta."
    support=dict(rol="apoyo_didactico",objetivo_principal="elbow",grupo_didactico="flexion_extension",motivo_didactico="Mostrar el cambio de ángulo en un modelo geométrico complementario",fragmento_narrado=fragment,evidencia_didactica="originales/fuente.txt",inicio=flex,fin=n,entrada="fade",entrada_frames=10,rect=[270,1020,540,540])
    def key(frame,angle): return dict(frame=frame,angulo=angle,dx=0,dy=0,escala=1)
    layers=[
        label("title","Flexión y extensión",[48,90,984,92],size=64),
        dict(id="elbow",tipo="imagen",archivo="originales/elbow_clean.png",recurso="RC",rect=[110,250,635,726],entrada="fade",entrada_frames=12),
        dict(id="line",tipo="conector",puntos=[[265,660],[750,510],[830,510]],grosor=7,color="#C9AAFA",color_contorno="#281B40",inicio=codo,entrada_frames=12,ancla_extremo="inicio"),
        label("codo","Codo",[800,458,240,98],codo,size=52),
        dict(id="upper",tipo="imagen",archivo="originales/upper.png",recurso="H",**support),
        dict(id="fore",tipo="imagen",archivo="originales/fore.png",recurso="F",movimiento=dict(pivote=pivot,claves=[key(0,0),key(24,80),key(ext-flex,80),key(min(ext-flex+16,n-flex-1),0)]),**support),
        label("flex","Flexión",[80,1560,920,98],flex,size=64,fin=ext),
        label("ext","Extensión",[80,1560,920,98],ext,size=64),
        label("credit","Servier Medical Art | CC BY-SA 3.0",[40,1740,1000,110],size=38,persistente=True)]
    a.dump(orig/"layout.json",dict(capas=layers))
    a.dump(root/sync.SPEC,dict(palabras="originales/palabras.json",vinculos=[dict(cue=0,rotulo="codo",conector="line",objetivo="elbow")],intervenciones=[dict(escena="A",evento="entrada",capa="fore",frase="flexión",referencia="inicio"),dict(escena="A",evento="movimiento",capa="fore",clave=2,frase="extensión",referencia="inicio")],sonidos=[]))
    assert sync.check(root)==0
    gate=q.evaluate(root); a.dump(root/q.REPORT,gate)
    blockers=[x for x in gate["hallazgos"] if x["estado"]=="BLOQUEANTE"]
    if len(blockers)!=1 or blockers[0]["codigo"]!="SYNC_DECLARADA": raise RuntimeError(str(gate))
    st.compose(root); a.render(root)
    for mod in (v,fq,aq): a.dump(root/mod.REPORT,mod.evaluate(root))
    a.samples(root); a.evidence(root); assert a.audit(root)!=0
    master=root/"output/candidato.mp4"; a.video_ok(master,n,True,fps,(W,H)); a.decode(master)
    assert not (root/".anato-cerrado.json").exists()
    a.dump(root/"output/piloto_resultado.json",dict(estado="PILOTO_NARRADO_NO_APROBADO",frames=n,fps=fps,canvas=[W,H],duracion=n/fps,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,fuente=SOURCE,licencia=LICENSE,referencia=REFERENCE,nota="Voz sintética, marcas no revisadas; apoyo geométrico conceptual y ancla pendiente. Sin SFX."))
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("root",type=Path); args=parser.parse_args(); demo(args.root.resolve())
