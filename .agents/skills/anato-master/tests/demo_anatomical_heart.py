"""Visual pilot using an authored medical illustration; no production approval or phonetic claims."""
import argparse
import hashlib
import shutil
import sys
import urllib.request
import wave
from pathlib import Path
from PIL import Image
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import orchestrator as o

URL="https://upload.wikimedia.org/wikipedia/commons/a/a0/Heart_anterior_exterior_view.jpg"
SOURCE="https://commons.wikimedia.org/wiki/File:Heart_anterior_exterior_view.jpg"
SHA1="ebf920b7e86d25abe01b0870314826d913bd7344"
CREDIT="Patrick J. Lynch, medical illustrator; C. Carl Jaffe, MD, cardiologist"
LICENSE="https://creativecommons.org/licenses/by/2.5/"

def pilot(root,source=None,formato="16:9"):
    fps=24; n=240
    a.init(root,"heart-pilot","Corazón: vista anterior",fps,formato)
    W,H=a.root_canvas(root)
    orig=root/"originales"; asset=orig/"heart.jpg"
    if source:
        shutil.copyfile(source,asset)
    else:
        req=urllib.request.Request(URL,headers={"User-Agent":"AnatoMasterVisualPilot/1.0 (educational validation; github.com/JanGP17/Anato-Master)"})
        with urllib.request.urlopen(req,timeout=30) as response:
            asset.write_bytes(response.read(2_000_000))
    if hashlib.sha1(asset.read_bytes()).hexdigest()!=SHA1:
        raise ValueError("la imagen no coincide con la revisión licenciada")
    with Image.open(asset) as image:
        if image.size!=(1400,1280): raise ValueError("dimensiones inesperadas")
    # Preserve the original; soften only the outer background edges of this specific image.
    with Image.open(asset) as image:
        rgba=image.convert("RGBA")
    h,w=rgba.height,rgba.width
    yy0,xx0=np.ogrid[0:h,0:w]
    edge=np.minimum(np.minimum(xx0/72,(w-1-xx0)/72),np.minimum(yy0/10,(h-1-yy0)/32))
    edge=np.clip(edge,0,1); edge=edge*edge*(3-2*edge)
    rgba.putalpha(Image.fromarray(np.rint(edge*255).astype(np.uint8)))
    rgba.save(orig/"heart_soft.png")
    shutil.copy("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",orig/"font.ttf")
    yy,xx=np.ogrid[0:H,0:W]
    glow=np.exp(-((xx-W/2)**2/(.44*W)**2+(yy-.46*H)**2/(.60*H)**2))
    bg=np.zeros((H,W,3),dtype=np.uint8)
    for i,(base,scale) in enumerate(((17,38),(11,8),(20,12))): bg[:,:,i]=base+scale*glow
    Image.fromarray(bg).save(orig/"background.png")
    (orig/"guion.txt").write_text("Vista anterior del corazón. Propuesta de rótulos: aorta, ventrículo derecho y ápice. Revisar recorrido visible y detalle antes de incorporar narración.",encoding="utf8")
    (orig/"fuente.txt").write_text(CREDIT+"\n"+SOURCE+"\n"+LICENSE+"\nImagen original conservada; copia derivada con fundido de márgenes, reencuadre, rótulos y ampliación agregados. Anclas propuestas por inspección visual; no certificadas.",encoding="utf8")
    with wave.open(str(orig/"silencio.wav"),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\x00\x00"*48000*10)
    p=a.load(root/"proyecto.json")
    p.update(guion="originales/guion.txt",narracion="originales/silencio.wav",mezcla="originales/silencio.wav",fondo="originales/background.png",total_frames=n,objetivo_mb=None)
    a.dump(root/"proyecto.json",p)
    a.dump(root/"recursos.json",[dict(id="R",cliente=p["cliente"],archivo="originales/heart.jpg",fuente=SOURCE,localizador=SHA1,licencia=LICENSE,atribucion=CREDIT,derechos="AUTORIZADO"),dict(id="R_SOFT",cliente=p["cliente"],archivo="originales/heart_soft.png",fuente=SOURCE,localizador=SHA1+": borde fundido, sin deformación",licencia=LICENSE,atribucion=CREDIT,derechos="AUTORIZADO")])
    a.dump(root/"escenas.json",[dict(id="B",inicio=0,fin=n,clip="clips/B.mp4",recursos=["R","R_SOFT"],dependencias=["originales/heart.jpg","originales/fuente.txt"],composicion="originales/layout.json")])
    # Visual-only pilot. Do not label nonexistent spoken cues as ESCUCHA.
    cues=[dict(escena="B",frame=f,fin=n,texto=t,tipo="complementario",metodo="NO_APLICA",sfx=None) for f,t in [(24,"Aorta"),(65,"Ventrículo derecho"),(108,"Ápice")]]
    a.dump(root/"cues.json",cues)
    common=dict(fuente="originales/font.ttf",tamano=44,color="#FFF5E9",contorno=2,color_contorno="#301419")
    def text(i,t,r,start=0,**kw): return dict(common,id=i,tipo="texto",texto=t,rect=r,inicio=start,entrada="fade",entrada_frames=14,**kw)
    def line(i,points,start,**kw): return dict(id=i,tipo="conector",puntos=points,grosor=6,color="#FFE2AC",color_contorno="#45191D",ancla_extremo="inicio",inicio=start,entrada_frames=18,**kw)
    layers=[
      dict(id="heart",tipo="imagen",archivo="originales/heart_soft.png",recurso="R_SOFT",rect=[500,90,850,777],entrada="fade",entrada_frames=18),
      text("title","Corazón · vista anterior",[40,15,1840,70],tamano=50),
      dict(id="f1",tipo="foco",rect=[847,222,157,160],color="#FFF8D960",inicio=24,fin=64,entrada_frames=12,salida_frames=12),
      line("aorta_line",[[916,285],[1205,180],[1530,180]],24),
      text("aorta","Aorta",[1440,130,330,100],24),
      dict(id="f2",tipo="foco",rect=[794,474,200,200],color="#FFF8D960",inicio=65,fin=106,entrada_frames=12,salida_frames=12),
      line("rv_line",[[840,586],[465,567],[370,567]],65),
      text("rv","Ventrículo\nderecho",[55,493,350,148],65),
      line("apex_line",[[1034,812],[1390,820],[1520,820]],108),
      text("apex","Ápice",[1440,770,310,100],108),
      dict(id="zoom",tipo="lupa",archivo="originales/heart.jpg",recurso="R",crop=[715,600,360,360],rect=[1420,320,420,420],origen=[1043,564],zoom_inicio=.35,entrada="scale",entrada_frames=26,inicio=155),
      dict(id="credit",tipo="texto",texto="Patrick J. Lynch · C. Carl Jaffe | CC BY 2.5",fuente="originales/font.ttf",tamano=40,color="#E6CAD0",contorno=1,rect=[40,1000,1840,65],entrada="none",persistente=True)
    ]
    # Titles and credit use direct, necessary wording; no editor-process notices.
    # The title and credit intentionally avoid decorative separators prohibited by the gate.
    layers[1]["texto"]="Corazón: vista anterior"
    layers[-1]["texto"]="Patrick J. Lynch y C. Carl Jaffe | CC BY 2.5"
    if formato in ("9:16","9:20"):
        # Recompose from source coordinates, never from a cropped horizontal MP4.
        offset=round((H-1920)*.27)
        def rct(x,y,w,h): return [x,y+offset,w,h]
        def pt(x,y): return [x,y+offset]
        def anchor(x,y):
            # Map the prior source-relative point into the new uniformly fitted image.
            return pt(round(135+(x-500)*810/850),round(365+(y-90)*741/777))
        p1=anchor(916,285); p2=anchor(840,586); p3=anchor(1034,812)
        layers=[
            dict(id="heart",tipo="imagen",archivo="originales/heart_soft.png",recurso="R_SOFT",rect=rct(135,365,810,741),entrada="fade",entrada_frames=18),
            text("title","Corazón: vista anterior",rct(60,165,960,86),tamano=58),
            dict(id="f1",tipo="foco",rect=[p1[0]-77,p1[1]-77,154,154],color="#FFF8D960",inicio=24,fin=64,entrada_frames=12,salida_frames=12),
            line("aorta_line",[p1,pt(755,363),pt(755,342)],24),
            text("aorta","Aorta",rct(565,262,380,90),24,tamano=62),
            dict(id="f2",tipo="foco",rect=[p2[0]-92,p2[1]-92,184,184],color="#FFF8D960",inicio=65,fin=106,entrada_frames=12,salida_frames=12),
            line("rv_line",[p2,pt(182,1020),pt(182,1125),pt(318,1125),pt(318,1153)],65),
            text("rv","Ventrículo derecho",rct(58,1138,600,96),65,tamano=53),
            line("apex_line",[p3,pt(854,1120),pt(854,1153)],108),
            text("apex","Ápice",rct(708,1138,292,96),108,tamano=62),
            dict(id="zoom",tipo="lupa",archivo="originales/heart.jpg",recurso="R",crop=[715,600,360,360],rect=rct(340,1245,400,400),zoom_inicio=.72,entrada="scale",entrada_frames=26,inicio=155),
            dict(id="credit",tipo="texto",texto="Patrick J. Lynch y C. Carl Jaffe\nCC BY 2.5",fuente="originales/font.ttf",tamano=46 if H==1920 else 54,color="#E6CAD0",contorno=1,rect=[60,round(.90*H)-112,960,112],entrada="none",persistente=True)
        ]
        # Keep credit clear of the lens and preserve a comfortable lower margin.
        layers[-1]["rect"][1]=max(1652+offset,round(.90*H)-112)
        if formato=="9:20":
            # Use the extra height for a larger detail, not empty separation.
            layers[-2]["rect"]=[290,1415,500,500]
            layers[-1]["rect"]=[60,1955,960,132]
    elif formato!="16:9":
        raise ValueError("este piloto solo tiene composiciones autorizadas 16:9, 9:16 y 9:20")
    a.dump(orig/"layout.json",dict(capas=layers))
    rc=o.run(root)
    state=a.load(root/o.STATE)
    if rc!=2 or state["etapa"]!="auditoria": raise RuntimeError(str(state))
    master=root/"output/candidato.mp4"; a.video_ok(master,n,True,fps,(W,H)); a.decode(master)
    assert not (root/".anato-cerrado.json").exists()
    a.dump(root/"output/piloto_resultado.json",dict(estado="PILOTO_VISUAL_NO_APROBADO",fps=fps,formato=formato,canvas=[W,H],frames=n,duracion=10,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,fuente=SOURCE,licencia=LICENSE,atribucion=CREDIT,revision=state["etapa"],nota="Anclas propuestas; silencio deliberado; no certifica anatomía ni sincronía."))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("root",type=Path); parser.add_argument("--source",type=Path); parser.add_argument("--formato",choices=["16:9","9:16","9:20"],default="16:9"); z=parser.parse_args(); pilot(z.root.resolve(),z.source,z.formato)
