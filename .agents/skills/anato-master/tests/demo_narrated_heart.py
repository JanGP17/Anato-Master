"""Isolated narrated anatomy candidate; no production approval, no reviewed speech claims."""
import argparse, hashlib, math, re, shutil, subprocess, sys, urllib.request, wave
from pathlib import Path
from PIL import Image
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
from demo_anatomical_heart import URL,SOURCE,SHA1,CREDIT,LICENSE

SCRIPT="El corazón presenta una base superior y un ápice inferior. El ventrículo derecho ocupa gran parte de la cara anterior. La sangre sale del ventrículo derecho hacia los pulmones por el tronco pulmonar."
REFERENCE="https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy"

def voice(root,orig,fps):
    binary=root/"cache/tts_marks"
    subprocess.run(["cc",str(Path(__file__).with_name("pilot_tts_marks.c")),"-lespeak-ng","-o",str(binary)],check=True)
    raw=orig/"voz.raw"
    result=subprocess.run([str(binary),str(raw),SCRIPT],check=True,capture_output=True,text=True)
    rate=int(re.search(r"RATE=(\d+)",result.stderr).group(1))
    tokens=pre.words(SCRIPT)
    events=[tuple(map(int,line.split())) for line in result.stdout.splitlines() if line.strip()]
    if len(events)!=len(tokens): raise ValueError(f"marcas TTS no coinciden con palabras: {len(events)} != {len(tokens)}")
    starts=[x[0]/1000 for x in events]
    if any(y<=x for x,y in zip(starts,starts[1:])): raise ValueError("eventos TTS no crecientes")
    raw_duration=raw.stat().st_size/(rate*2)
    n=math.ceil(raw_duration*fps)+12
    dest=orig/"voz.wav"
    a.run(["ffmpeg","-v","error","-y","-f","s16le","-ar",str(rate),"-ac","1","-i",raw,"-af","apad","-t",f"{n/fps:.9f}","-ar","48000",dest])
    marks=[dict(palabra=token,inicio_s=start,fin_s=min(raw_duration,starts[i+1] if i+1<len(starts) else raw_duration)) for i,(token,start) in enumerate(zip(tokens,starts))]
    a.dump(orig/"palabras.json",marks)
    a.dump(orig/"tts_procedencia.json",dict(motor="eSpeak NG",idioma="es",eventos=events,nota="Inicio emitido por el sintetizador; final aproximado al siguiente inicio. No es alineación auditivamente revisada."))
    return n,marks

def demo(root):
    fps=24; a.init(root,"heart-narrated-pilot","Corazón: vista anterior",fps)
    orig=root/"originales"; asset=orig/"heart.jpg"
    req=urllib.request.Request(URL,headers={"User-Agent":"AnatoMasterNarratedPilot/1.0 (educational; github.com/JanGP17/Anato-Master)"})
    with urllib.request.urlopen(req,timeout=30) as response: asset.write_bytes(response.read(2_000_000))
    if hashlib.sha1(asset.read_bytes()).hexdigest()!=SHA1: raise ValueError("fuente alterada")
    with Image.open(asset) as im: rgba=im.convert("RGBA")
    h,w=rgba.height,rgba.width
    yy,xx=np.ogrid[0:h,0:w]; edge=np.clip(np.minimum(np.minimum(xx/72,(w-1-xx)/72),np.minimum(yy/10,(h-1-yy)/32)),0,1)
    rgba.putalpha(Image.fromarray(np.rint(edge*edge*(3-2*edge)*255).astype(np.uint8))); rgba.save(orig/"heart_soft.png")
    shutil.copy("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",orig/"font.ttf")
    yy,xx=np.ogrid[0:1080,0:1920]; glow=np.exp(-((xx-750)**2/950**2+(yy-470)**2/620**2))
    bg=np.zeros((1080,1920,3),dtype=np.uint8)
    for i,(base,scale) in enumerate(((13,20),(24,20),(39,24))): bg[:,:,i]=base+scale*glow
    Image.fromarray(bg).save(orig/"background.png")
    (orig/"guion.txt").write_text(SCRIPT,encoding="utf8")
    (orig/"fuente.txt").write_text(CREDIT+"\n"+SOURCE+"\n"+LICENSE+"\n"+REFERENCE+"\nOriginal conservado; bordes fundidos. Anclas propuestas, revisión anatómica pendiente. Flujo conceptual fuera de la ilustración, no trayectoria vascular literal.",encoding="utf8")
    n,raw_marks=voice(root,orig,fps)
    marks=pre.timestamps(root,"originales/palabras.json",pre.words(SCRIPT),n/fps)
    scene=dict(id="A",inicio=0,fin=n,clip="clips/A.mp4",recursos=["R","RS"],dependencias=["originales/heart.jpg","originales/fuente.txt","originales/tts_procedencia.json"],composicion="originales/layout.json")
    def start(phrase,number=None): return sync.occurrence(marks,phrase,scene,number,fps=fps)[0]
    apex=start("ápice"); rv=start("ventrículo derecho",1); flow=start("la sangre sale"); stop=sync.occurrence(marks,"tronco pulmonar",scene,fps=fps)[1]
    p=a.load(root/"proyecto.json"); p.update(guion="originales/guion.txt",narracion="originales/voz.wav",mezcla="originales/voz.wav",fondo="originales/background.png",total_frames=n)
    a.dump(root/"proyecto.json",p)
    a.dump(root/"recursos.json",[dict(id=ident,cliente=p["cliente"],archivo=path,fuente=SOURCE,localizador=SHA1,licencia=LICENSE,atribucion=CREDIT,derechos="AUTORIZADO") for ident,path in [("R","originales/heart.jpg"),("RS","originales/heart_soft.png")]])
    a.dump(root/"escenas.json",[scene])
    cues=[dict(escena="A",frame=f,fin=n,texto=t,tipo="narrado",metodo="ESTIMADA",sfx=None) for f,t in [(apex,"Ápice"),(rv,"Ventrículo derecho")]]
    a.dump(root/"cues.json",cues)
    common=dict(fuente="originales/font.ttf",tamano=48,color="#F6FBFF",contorno=2,color_contorno="#102436")
    def label(i,t,r,f=0,**kw): return dict(common,id=i,tipo="texto",texto=t,rect=r,inicio=f,entrada="fade",entrada_frames=10,**kw)
    def line(i,pts,f): return dict(id=i,tipo="conector",puntos=pts,grosor=6,color="#8EE9F6",color_contorno="#102436",ancla_extremo="inicio",inicio=f,entrada_frames=12)
    end=min(n,stop+12); transit=24; interval=12; count=max(1,min(12,1+(end-flow-8-transit)//interval))
    if end-flow<32: raise ValueError("ventana de flujo demasiado breve")
    fragment="La sangre sale del ventrículo derecho hacia los pulmones por el tronco pulmonar."
    layers=[
       dict(id="heart",tipo="imagen",archivo="originales/heart_soft.png",recurso="RS",rect=[240,125,900,823],entrada="fade",entrada_frames=18),
       label("title","Corazón: vista anterior",[80,20,1760,90],tamano=60),
       line("apex_line",[[805,890],[1050,915],[1250,915]],apex),
       label("apex","Ápice",[1250,870,260,90],apex),
       line("rv_line",[[600,650],[175,650],[145,585]],rv),
       label("rv","Ventrículo\nderecho",[15,470,260,116],rv,tamano=39),
       dict(id="flow",tipo="conector",puntos=[[1260,490],[1490,490],[1490,650],[1710,650]],marcador="flujo",flujo=dict(transito_frames=transit,intervalo_frames=interval,cantidad=count),grosor=9,color="#A4E9FF",color_contorno="#16344A",rol="apoyo_didactico",objetivo_principal="heart",motivo_didactico="Explicar el sentido de la circulación pulmonar mediante ruta conceptual independiente",fragmento_narrado=fragment,evidencia_didactica="originales/fuente.txt",inicio=flow,fin=end,entrada_frames=4,salida_frames=8),
       label("flow_title","Circulación pulmonar",[1180,290,670,90],flow,tamano=52),
       label("flow_start","Ventrículo derecho",[1160,392,600,82],flow,tamano=42),
       label("flow_end","Pulmones",[1450,680,380,82],flow,tamano=48),
       label("credit","Patrick J. Lynch y C. Carl Jaffe | CC BY 2.5",[70,990,1780,70],tamano=39,persistente=True)
    ]
    a.dump(orig/"layout.json",dict(capas=layers))
    a.dump(root/sync.SPEC,dict(palabras="originales/palabras.json",vinculos=[dict(cue=0,rotulo="apex",conector="apex_line",objetivo="heart"),dict(cue=1,rotulo="rv",conector="rv_line",objetivo="heart",ocurrencia=1)],intervenciones=[dict(escena="A",evento="entrada",capa="flow",frase="la sangre sale",referencia="inicio")],sonidos=[]))
    assert sync.check(root)==0
    gate=q.evaluate(root); a.dump(root/q.REPORT,gate)
    blockers=[x for x in gate["hallazgos"] if x["estado"]=="BLOQUEANTE"]
    if len(blockers)!=2 or any(x["codigo"]!="SYNC_DECLARADA" for x in blockers): raise RuntimeError(str(gate))
    # Deliberately isolated diagnostic render. Never call the delivery orchestrator
    # or represent these unreviewed marks as approved production input.
    st.compose(root); a.render(root)
    for mod in (v,fq,aq): a.dump(root/mod.REPORT,mod.evaluate(root))
    a.samples(root); a.evidence(root); assert a.audit(root)!=0
    master=root/"output/candidato.mp4"; a.video_ok(master,n,True,fps); a.decode(master)
    assert not (root/".anato-cerrado.json").exists()
    a.dump(root/"output/piloto_resultado.json",dict(estado="PILOTO_NARRADO_NO_APROBADO",frames=n,fps=fps,duracion=n/fps,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,fuente=SOURCE,referencia=REFERENCE,nota="Voz sintética, marcas de inicio del motor y finales aproximados; dos cues no revisados bloquean producción. Sin SFX. Anclas provisionales."))
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("root",type=Path); args=parser.parse_args(); demo(args.root.resolve())
