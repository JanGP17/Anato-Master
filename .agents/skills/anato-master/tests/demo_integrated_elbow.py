"""Three-scene supervised production diagnostic; no client data, no fake approval."""
import argparse, math, shutil, subprocess, sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import studio as st
import preproduce as pre
import syncav as sync
import animation_production as ap
import quality_gate as q
import visual_quality as v
import frame_quality as fq
import audio_quality as aq
import orchestrator as o
import demo_narrated_heart as tts
import vector_motion as vm

FPS=24; W,H=1920,1080; SIZE=(850,770)
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
REF="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-1-interactions-of-skeletal-muscles-their-fascicle-arrangement-and-their-lever-systems"
REF2="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-5-muscles-of-the-pectoral-girdle-and-upper-limbs"
PARTS=["Al levantar una taza, una persona flexiona el codo y acerca el antebrazo al brazo.",
       "El bíceps braquial se contrae y contribuye a la flexión. Su tendón distal transmite la tensión al radio.",
       "El braquial y el braquiorradial también participan en la flexión del codo."]
SCRIPT=" ".join(PARTS)

def ease(x):
    x=max(0,min(1,x));return x*x*(3-2*x)

def stage(bg,k):
    im=bg.copy();d=ImageDraw.Draw(im)
    # Original editorial 2D staging. Side view with a fixed elbow and a cup attached to the hand.
    def rect(box,c,r=12):d.rounded_rectangle(box,radius=r,fill=c)
    def ellipse(box,c):d.ellipse(box,fill=c)
    def line(p,c,w):d.line(p,fill=c,width=w,joint="curve")
    def text(x,y,t,s,c="#EDF6F6",bold=True):d.text((x,y),t,font=ImageFont.truetype(FONT if bold else REG,s),fill=c)
    rect((110,130,1190,905),"#24404A",30)
    rect((170,178,660,545),"#344F58",20);rect((185,193,645,530),"#8CA8A9",12)
    line([(415,193),(415,530)],"#CBDAD8",8);line([(185,360),(645,360)],"#CBDAD8",8)
    rect((730,717,1135,756),"#B28F65",10);rect((775,756,812,905),"#927451",5);rect((1080,756,1117,905),"#927451",5)
    ellipse((279,285,511,538),"#26313D");ellipse((315,320,508,540),"#C6987C")
    ellipse((302,288,478,417),"#28343F");ellipse((475,406,515,433),"#C6987C")
    ellipse((477,390,487,399),"#24343B");line([(481,462),(503,457)],"#94634E",5)
    rect((376,510,457,595),"#C6987C",22);rect((270,552,522,885),"#528E87",55)
    # Shoulder/elbow stable; forearm bends from a nearly horizontal position upwards.
    shoulder=(475,599);elbow=(590,716);angle=-.12-1.03*k;length=267
    hand=(round(elbow[0]+length*math.cos(angle)),round(elbow[1]+length*math.sin(angle)))
    line([shoulder,elbow],"#356D68",92);ellipse((elbow[0]-38,elbow[1]-38,elbow[0]+38,elbow[1]+38),"#C6987C")
    line([elbow,hand],"#C6987C",71);ellipse((hand[0]-38,hand[1]-38,hand[0]+38,hand[1]+38),"#D3AA8D")
    # Cup follows the hand; upright orientation is authored independently of forearm.
    cx,cy=hand[0]+63,hand[1]-19
    d.ellipse((cx-82,cy-21,cx-22,cy+44),outline="#DCE9E5",width=12)
    rect((cx-47,cy-55,cx+53,cy+51),"#DCE9E5",17);ellipse((cx-45,cy-63,cx+51,cy-37),"#A9C3C1")
    ellipse((cx-40,cy-58,cx+46,cy-42),"#705544")
    text(1250,220,"UNA ACCIÓN COTIDIANA",35,"#86D3C2")
    text(1250,305,"Levantar",72);text(1250,390,"una taza",72)
    text(1250,570,"Flexión del codo",42,"#B6DCD4")
    text(1250,635,"El antebrazo se acerca",30,"#D1E0E0",False);text(1250,675,"al brazo.",30,"#D1E0E0",False)
    return im

def encode(root,rel,n,render):
    dest=root/rel;cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-preset","fast","-threads","2","-crf","17","-pix_fmt","yuv420p",str(dest)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for f in range(n):proc.stdin.write(render(f).tobytes())
        proc.stdin.close()
        if proc.wait():raise ValueError("falló composición externa")
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    a.video_ok(dest,n,True,FPS,(W,H))

def ellipse_points(x,y,rx,ry):
    k=.55228475
    return [[x+rx,y],[x+rx,y+k*ry],[x+k*rx,y+ry],[x,y+ry],[x-k*rx,y+ry],[x-rx,y+k*ry],[x-rx,y],[x-rx,y-k*ry],[x-k*rx,y-ry],[x,y-ry],[x+k*rx,y-ry],[x+rx,y-k*ry],[x+rx,y]]

def path(points):
    out=[list(points[0])]
    for x,y in zip(points,points[1:]+points[:1]):
        out += [[x[0]+(y[0]-x[0])/3,x[1]+(y[1]-x[1])/3],[x[0]+2*(y[0]-x[0])/3,x[1]+2*(y[1]-x[1])/3],list(y)]
    return out

def make_vector(n,begin,end):
    # Conceptual longitudinal side view; same elbow pivot and moving radius/ulna.
    ex,ey=310,550
    def rotate(points,theta):
        return [[ex+(x-ex)*math.cos(theta)-(y-ey)*math.sin(theta),ey+(x-ex)*math.sin(theta)+(y-ey)*math.cos(theta)] for x,y in points]
    def shape(id,keys,fill,stroke,width=3,closed=True):
        return dict(id=id,cerrada=closed,grosor=width,claves=[dict(frame=f,puntos=ps,relleno=fill,trazo=stroke,opacidad=1) for f,ps in keys])
    def keyed(fn):
        return [(0,fn(0)),(begin,fn(0)),(end,fn(1))] if begin else [(0,fn(0)),(end,fn(1))]
    forms=[shape("humerus",[(0,path([(280,105),(331,105),(335,505),(350,540),(336,568),(291,573),(275,545),(285,505)]))],"#C8C4AD","#F5E9CD",4),
      shape("head",[(0,ellipse_points(305,103,47,47))],"#D9D2B8","#F5E9CD",4)]
    for name,offset in (("radius",-20),("ulna",22)):
        points=path([(340,ey+offset-14),(650,ey+offset-12),(670,ey+offset),(650,ey+offset+14),(340,ey+offset+14)])
        forms.append(shape(name,keyed(lambda k,p=points:rotate(p,-1.10*k)),"#D4C9AC","#F4E7CA",3))
    def belly(k):
        # The belly thickens and its distal end rises; no claimed quantitative anatomy.
        y=330-35*k;ry=168-35*k;rx=54+15*k
        return ellipse_points(390,y,rx,ry)
    forms.append(shape("biceps",keyed(belly),"#B85D60","#F6A6A0",4))
    for dx in (-20,20):
        forms.append(shape("prox"+str(dx),[(0,[[390+dx,163],[385+dx,130],[350+dx,100],[325+dx,77]])],"#00000000","#DBBB9B",9,False))
    def tendon(k):
        target=rotate([[365,ey-20]],-1.10*k)[0];y=330-35*k+168-35*k
        return [[390,y-7],[390,y+17],[target[0]+12,target[1]-22],target]
    forms.append(shape("tendon",keyed(tendon),"#00000000","#F2D4AF",13,False))
    forms.append(shape("pivot",[(0,ellipse_points(ex,ey,20,20))],"#9CCDC7","#D8F2EE",3))
    return dict(formas=forms)

def demo(root):
    a.init(root,"integrated-context-fixture","Flexión del codo: acción y mecanismo",FPS);orig=root/"originales"
    (orig/"guion.txt").write_text(SCRIPT,encoding="utf8")
    (orig/"fuente.txt").write_text(REF+"\n"+REF2+"\nEscena y diagramas originales; geometría conceptual, sin datos clínicos ni mediciones. Voz eSpeak y marcas aproximadas sin escucha revisada.",encoding="utf8")
    source=orig/"produccion_fuente.py";shutil.copy(__file__,source)
    tts.SCRIPT=SCRIPT;n,_=tts.voice(root,orig,FPS)
    bg=Image.new("RGB",(W,H));d=ImageDraw.Draw(bg)
    for y in range(H):
        k=y/H;d.line([(0,y),(W,y)],fill=(round(14+7*k),round(28+14*k),round(38+13*k)))
    bg.save(orig/"background.png");shutil.copy(FONT,orig/"font.ttf")
    p=a.load(root/"proyecto.json");p.update(guion="originales/guion.txt",narracion="originales/voz.wav",mezcla="originales/voz.wav",fondo="originales/background.png",total_frames=n,protocolo_animacion="abierto-v2",produccion_animacion="trazable-v1");a.dump(root/"proyecto.json",p)
    assert pre.run(root,"originales/palabras.json",seconds=30)==0
    marks=pre.timestamps(root,"originales/palabras.json",pre.words(SCRIPT),n/FPS)
    whole=dict(inicio=0,fin=n)
    def onset(phrase):return sync.occurrence(marks,phrase,whole,fps=FPS)[0]
    cut1=onset("El bíceps braquial");cut2=onset("El braquial y el braquiorradial")
    lift=onset("levantar una taza");flex=onset("flexiona el codo")
    contract=onset("se contrae")-cut1;tendon=onset("Su tendón distal")-cut1
    assert 0<lift<flex<cut1<cut2<n and 0<contract<tendon<cut2-cut1
    dep=["originales/fuente.txt","originales/produccion_fuente.py","originales/tts_procedencia.json","originales/palabras.json"]
    def design(fragment,n,action,result,resource,start,end):
        return dict(fragmento=fragment,objetivo=result,decision="ANIMAR",justificacion="La imagen fija no muestra la transición de estado",necesidades=[dict(fragmento=fragment,inicio=0,fin=n,nivel="IMPRESCINDIBLE",razon="Comprender la acción o mecanismo en movimiento",intervenciones=[0])],intervenciones=[dict(inicio=start,fin=end,accion=action,resultado=result,recursos=[resource],verificacion="Revisar movimiento completo, correspondencia y sincronía")])
    # Scene A: original external authored 2D staging.
    s1=dict(id="A",inicio=0,fin=cut1,clip="clips/A.mp4",recursos=["RA"],dependencias=dep,realizaciones=[dict(intervencion=0,clip="clips/A.mp4",procedencia="originales/produccion_fuente.py")],
       direccion_animacion=design(PARTS[0],cut1,"Elevar taza mientras flexiona el antebrazo","Relacionar acción cotidiana con flexión","RA",lift,cut1))
    s1["direccion_animacion"]["escenificacion"]=dict(contexto="Persona adulta levanta una taza en un entorno cotidiano",personajes=["Adulto estilizado"],puesta_en_escena="Plano lateral y taza solidaria con mano",continuidad="Mismo personaje y objeto durante plano",limites_clinicos="Sin dolor ni diagnóstico atribuidos",transicion_anatomica="Corte desde codo flexionado al dibujo explicativo")
    encode(root,s1["clip"],cut1,lambda f:stage(bg,ease((f-lift)/max(1,flex+20-lift))))
    # Scene B: native vector paths and synchronized label states.
    n2=cut2-cut1;end=min(n2-2,max(contract+2,tendon));spec=make_vector(n2,contract,end)
    vm.validate(spec,SIZE,n2);a.dump(orig/"vector.json",spec);vm.render(spec,SIZE,0).save(orig/"arm.png")
    common=dict(fuente="originales/font.ttf",color="#F0F7F6",contorno=2,color_contorno="#162D38",entrada="fade",entrada_frames=8)
    def label(i,t,rect,f=0,**kw):return dict(common,id=i,tipo="texto",texto=t,rect=rect,inicio=f,**kw)
    a.dump(orig/"layoutB.json",dict(capas=[dict(id="arm",tipo="imagen",archivo="originales/arm.png",recurso="RB",rect=[90,170,*SIZE],entrada="none",persistente=True,vector_animado=spec),
      label("title","FLEXIÓN DEL CODO",[90,26,1740,100],tamano=58),
      label("biceps","Bíceps braquial",[970,288,830,100],0,tamano=62),
      label("contraction","Contracción muscular",[970,412,830,100],contract,tamano=43),
      label("tendon","Tendón distal → radio",[970,575,830,100],tendon,tamano=43),
      label("credit","OpenStax - Anatomy and Physiology 2e - 11.1 / 11.5",[90,984,1740,70],tamano=34,persistente=True)]))
    s2=dict(id="B",inicio=cut1,fin=cut2,clip="clips/B.mp4",recursos=["RB"],dependencias=dep+["originales/vector.json"],composicion="originales/layoutB.json",realizaciones=[dict(intervencion=0,capas=["arm"])],
       direccion_animacion=design(PARTS[1],n2,"Rotar radio y ulna sobre el codo y modificar vientre y tendón","Comprender la transmisión de tensión durante flexión","RB",contract,end+1))
    # Scene C: deliberately static summary, not a forced animation.
    vm.render(spec,SIZE,end).save(orig/"arm_final.png")
    a.dump(orig/"layoutC.json",dict(capas=[dict(id="arm",tipo="imagen",archivo="originales/arm_final.png",recurso="RC",rect=[90,170,*SIZE],entrada="none",persistente=True),
      label("title","MÚSCULOS FLEXORES",[90,26,1740,100],tamano=58),
      label("one","Bíceps braquial",[960,250,850,100],tamano=52),
      label("two","Braquial",[960,400,850,100],tamano=52),
      label("three","Braquiorradial",[960,550,850,100],tamano=52),
      label("credit","OpenStax - Anatomy and Physiology 2e - 11.5",[90,984,1740,70],tamano=34,persistente=True)]))
    s3=dict(id="C",inicio=cut2,fin=n,clip="clips/C.mp4",recursos=["RC"],dependencias=dep,composicion="originales/layoutC.json",direccion_animacion=dict(fragmento=PARTS[2],objetivo="Recordar otros músculos participantes",decision="ESTATICO",justificacion="Lista de participantes; no se necesita otro movimiento",intervenciones=[],necesidades=[dict(fragmento=PARTS[2],inicio=0,fin=n-cut2,nivel="ESTATICA",razon="Síntesis visual sin animación adicional",intervenciones=[])]))
    a.dump(root/"recursos.json",[dict(id=i,cliente=p["cliente"],archivo=f,fuente=REF2,localizador="Dibujo original; OpenStax 11.1 y 11.5",licencia="propia",atribucion="Anato Master",derechos="AUTORIZADO") for i,f in [("RA","clips/A.mp4"),("RB","originales/arm.png"),("RC","originales/arm_final.png")]])
    a.dump(root/"escenas.json",[s1,s2,s3])
    a.dump(root/"cues.json",[dict(escena="A",frame=flex,fin=cut1,texto="Flexión del codo",tipo="narrado",metodo="ESTIMADA",sfx=None),dict(escena="B",frame=cut1,fin=cut2,texto="Bíceps braquial",tipo="narrado",metodo="ESTIMADA",sfx=None),dict(escena="C",frame=cut2,fin=n,texto="Braquial",tipo="narrado",metodo="ESTIMADA",sfx=None)])
    assert ap.evaluate(root)["pendientes"]==0
    assert o.run(root)==2
    assert a.load(root/o.STATE)["etapa"]=="quality_gate",a.load(root/o.STATE)
    gate=a.load(root/q.REPORT); assert gate["bloqueantes"]==3 and all(x["codigo"]=="SYNC_DECLARADA" for x in gate["hallazgos"] if x["estado"]=="BLOQUEANTE"),gate
    # Isolated technical diagnostic only. Production gate remains blocked by unreviewed cues.
    st.compose(root);a.render(root)
    for mod in (v,fq,aq):a.dump(root/mod.REPORT,mod.evaluate(root))
    report=ap.rendered(root);a.dump(root/ap.FINAL,report)
    assert len(report["momentos"])==2 and report["sin_cambio"]==0,report
    a.samples(root);a.evidence(root);assert a.audit(root)!=0
    master=root/"output/candidato.mp4";a.video_ok(master,n,True,FPS);a.decode(master)
    a.dump(root/"output/piloto_resultado.json",dict(estado="DIAGNOSTICO_INTEGRAL_NO_APROBADO",frames=n,fps=FPS,duracion=n/FPS,sha256=a.sha(master),size_mb=master.stat().st_size/1e6,escenas=3,momentos=report["momentos"],referencias=[REF,REF2]))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("root",type=Path);args=parser.parse_args();demo(args.root.resolve())
