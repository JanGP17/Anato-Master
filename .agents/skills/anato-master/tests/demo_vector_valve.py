"""Independent narrated diagnostic: agent-authored paths, not a reusable anatomy template."""
import argparse,sys,shutil
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import studio as st
import preproduce as pre
import syncav as sync
import vector_motion as vm
import quality_gate as q
import visual_quality as v
import frame_quality as fq
import audio_quality as aq
import orchestrator as o
import demo_narrated_heart as tts
SCRIPT="Las válvulas venosas se abren para favorecer el flujo hacia el corazón. Se cierran para impedir el retroceso de la sangre."
REFERENCE="https://openstax.org/books/anatomy-and-physiology-2e/pages/20-1-structure-and-function-of-blood-vessels"
FPS=24
SIZE=(800,800)

def polygon(points):
    out=[list(points[0])]
    for x,y in zip(points,points[1:]+points[:1]):
        out.extend([[x[0]+(y[0]-x[0])/3,x[1]+(y[1]-x[1])/3],[x[0]+2*(y[0]-x[0])/3,x[1]+2*(y[1]-x[1])/3],list(y)])
    return out

def shape(id,keys,fill,stroke="#00000000",width=0,closed=True):
    return dict(id=id,cerrada=closed,grosor=width,claves=[dict(frame=f,puntos=p,relleno=fill,trazo=stroke,opacidad=alpha) for f,p,alpha in keys])

def demo(root):
    a.init(root,"vector-valve-fixture","Válvulas venosas",FPS); orig=root/"originales"
    (orig/"guion.txt").write_text(SCRIPT,encoding="utf8")
    (orig/"fuente.txt").write_text(REFERENCE+"\nGeometría vectorial original, sección longitudinal conceptual; no representa dimensiones, presión, caudal ni anatomía exacta. Narración técnica sin escucha revisada.",encoding="utf8")
    tts.SCRIPT=SCRIPT; n,_=tts.voice(root,orig,FPS)
    bg=Image.new("RGB",(1920,1080)); d=ImageDraw.Draw(bg)
    for y in range(1080):
        k=y/1080; d.line([(0,y),(1920,y)],fill=(round(12+9*k),round(25+12*k),round(40+14*k)))
    bg.save(orig/"background.png")
    shutil.copy("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",orig/"font.ttf")
    p=a.load(root/"proyecto.json");p.update(guion="originales/guion.txt",narracion="originales/voz.wav",mezcla="originales/voz.wav",fondo="originales/background.png",total_frames=n,protocolo_animacion="abierto-v2");a.dump(root/"proyecto.json",p)
    pre.run(root,"originales/palabras.json",seconds=30)
    scene=dict(id="A",inicio=0,fin=n,clip="clips/A.mp4",recursos=["R"],dependencias=["originales/fuente.txt","originales/palabras.json","originales/tts_procedencia.json","originales/vector.json"],composicion="originales/layout.json")
    marks=pre.timestamps(root,"originales/palabras.json",pre.words(SCRIPT),n/FPS)
    def start(phrase):return sync.occurrence(marks,phrase,scene,fps=FPS)[0]
    opening=start("se abren");flow=start("el flujo");closing=start("se cierran")
    open_end=min(opening+22,flow);close_end=min(closing+22,n-2)
    assert 0<opening<open_end<closing<close_end<n
    # Vein walls and lumen are static. Valve leaflets use independent cubic paths;
    # their attachment points remain fixed. The arrow rises only while the valve is open.
    forms=[
      shape("wall",[(0,polygon([(170,42),(630,42),(630,758),(170,758)]),1)],"#28496C","#6A9FC5",5),
      shape("lumen",[(0,polygon([(212,55),(588,55),(588,745),(212,745)]),1)],"#19374F"),
      shape("wall_highlight",[(0,[[193,65],[193,260],[193,530],[193,735]],1)],"#00000000","#88B5D6",4,False)]
    closed=[[215,450],[268,385],[332,365],[400,382],[370,418],[290,469],[215,450]]
    opened=[[215,450],[240,385],[252,315],[267,262],[282,336],[270,420],[215,450]]
    for side in (0,1):
        transform=lambda pts:[[800-x,y] if side else [x,y] for x,y in pts]
        forms.append(shape("leaf"+str(side),[(f,transform(pts),1) for f,pts in [(0,closed),(opening,closed),(open_end,opened),(closing,opened),(close_end,closed)]],"#76C8D9","#C8F2F1",5))
    def arrow(y):
        return polygon([(384,y+85),(416,y+85),(416,y+12),(446,y+12),(400,y-40),(354,y+12),(384,y+12)])
    arrow_start=max(open_end,flow)
    arrow_stop=closing-1
    assert arrow_start+4<arrow_stop
    forms.append(shape("direction",[(0,arrow(590),0),(arrow_start,arrow(590),0),(arrow_start+3,arrow(585),1),(arrow_stop-2,arrow(170),1),(arrow_stop,arrow(165),0)],"#91E8D5"))
    spec=dict(formas=forms);vm.validate(spec,SIZE,n);a.dump(orig/"vector.json",spec);vm.render(spec,SIZE,0).save(orig/"valve.png")
    a.dump(root/"recursos.json",[dict(id="R",cliente=p["cliente"],archivo="originales/valve.png",fuente=REFERENCE,localizador="20.1; dibujo original",licencia="propia",atribucion="Referencia OpenStax",derechos="AUTORIZADO")])
    common=dict(fuente="originales/font.ttf",color="#F1F7FA",contorno=2,color_contorno="#102436",entrada="fade",entrada_frames=8)
    def label(i,t,r,f=0,**kw):return dict(common,id=i,tipo="texto",texto=t,rect=r,inicio=f,**kw)
    layout=dict(capas=[
        dict(id="valve",tipo="imagen",archivo="originales/valve.png",recurso="R",rect=[90,160,800,800],entrada="none",persistente=True,vector_animado=spec),
        label("title","VÁLVULAS VENOSAS",[80,30,1760,100],tamano=62),
        label("open","Válvula abierta",[900,310,940,105],opening,tamano=66,fin=closing),
        label("flow","Flujo hacia el corazón",[900,450,940,100],flow,tamano=48,fin=closing),
        label("closed","Válvula cerrada",[900,310,940,105],closing,tamano=66),
        label("prevent","Impide el retroceso",[900,450,940,100],closing,tamano=48),
        label("credit","OpenStax · Anatomy and Physiology 2e · 20.1",[80,990,1760,70],tamano=38,persistente=True)])
    a.dump(orig/"layout.json",layout)
    first,second=SCRIPT.split(". ",1);first+="."
    scene["direccion_animacion"]=dict(fragmento=SCRIPT,objetivo="Comprender el funcionamiento unidireccional de una válvula venosa",decision="ANIMAR",justificacion="Mostrar apertura, flujo y cierre en una misma geometría",necesidades=[
        dict(fragmento=first,inicio=0,fin=closing,nivel="IMPRESCINDIBLE",razon="Mostrar apertura y flujo",intervenciones=[0]),
        dict(fragmento=second,inicio=closing,fin=n,nivel="IMPRESCINDIBLE",razon="Mostrar cierre y prevención de retroceso",intervenciones=[1])],intervenciones=[
        dict(inicio=opening,fin=closing,accion="Separar valvas y mostrar dirección ascendente",resultado="Distinguir estado abierto",recursos=["R"],verificacion="Revisar puntos de inserción y flecha"),
        dict(inicio=closing,fin=close_end+1,accion="Cerrar las valvas sin mostrar retroceso",resultado="Distinguir estado cerrado",recursos=["R"],verificacion="Revisar coaptación conceptual")])
    a.dump(root/"escenas.json",[scene]);a.dump(root/"cues.json",[dict(escena="A",frame=opening,fin=closing,texto="Válvula abierta",tipo="narrado",metodo="ESTIMADA",sfx=None)])
    assert o.run(root)==2
    assert a.load(root/o.STATE)["etapa"]=="quality_gate"
    st.compose(root);a.render(root)
    for mod in (v,fq,aq):a.dump(root/mod.REPORT,mod.evaluate(root))
    moments=a.load(root/fq.REPORT)["momentos_imprescindibles"]
    assert len(moments)==2 and all(x["estado"]=="CAMBIO_VISUAL_OBSERVADO" for x in moments),moments
    a.samples(root);a.evidence(root);assert a.audit(root)!=0
    master=root/"output/candidato.mp4";a.video_ok(master,n,True,FPS);a.decode(master)
    a.dump(root/"output/piloto_resultado.json",dict(estado="DIAGNOSTICO_VECTORIAL_NO_APROBADO",frames=n,fps=FPS,duracion=n/FPS,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,momentos=moments,referencia=REFERENCE))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("root",type=Path);args=parser.parse_args();demo(args.root.resolve())
