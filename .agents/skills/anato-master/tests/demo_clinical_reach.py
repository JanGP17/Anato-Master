"""New staging diagnostic: reach and lift a cup, no inferred medical condition."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import clinical_motion as cm
import clinical_staging as cs

def build():
    n=84; frames=[0,12,32,56,83]
    def track(points):return [dict(frame=f,posicion=p) for f,p in zip(frames,points)]
    def fixed(p):return track([p]*5)
    tracks={};chains=[];contacts=[]
    for side,x in (("L",-.115),("R",.115)):
        tracks["hip"+side]=fixed([x,0,.91])
        tracks["ankle"+side]=fixed([x,.04,.09])
        tracks["knee_pole"+side]=fixed([x,.9,.5])
        tracks["shoulder"+side]=track([[x*1.65,0,1.40],[x*1.65,.025,1.39],[x*1.65,.04,1.39],[x*1.65,0,1.40],[x*1.65,0,1.40]])
        tracks["elbow_pole"+side]=fixed([x*3,-.5,1.0])
        tracks["wrist"+side]=track([[.25,.05,.93],[.25,.10,.96],[.24,.40,1.11],[.15,.25,1.27],[.15,.25,1.27]]) if side=="R" else fixed([-.25,.06,.93])
        chains.extend([dict(id="knee"+side,origen="hip"+side,objetivo="ankle"+side,polo="knee_pole"+side,longitudes=[.44,.44]),
          dict(id="elbow"+side,origen="shoulder"+side,objetivo="wrist"+side,polo="elbow_pole"+side,longitudes=[.30,.27])])
        contacts.append(dict(trayectoria="ankle"+side,inicio=0,fin=n,posicion=[x,.04,.09],tolerancia=0))
    tracks["cup"]=track([[.35,.40,1.11],[.35,.40,1.11],[.35,.40,1.11],[.26,.25,1.27],[.26,.25,1.27]])
    spec=dict(trayectorias=tracks,cadenas=chains,contactos=contacts)
    result=cm.evaluate(spec,n)
    moving=[dict(origen="wristR",objetivo="cup",offset=[-.11,0,0],inicio=32,fin=n,tolerancia=.001)]
    planes=[dict(trayectoria="cup",normal=[0,0,1],distancia=1.02,radio=.09,inicio=0,fin=n,tolerancia=.001)]
    for side in ("L","R"):
        planes.append(dict(trayectoria="ankle"+side,normal=[0,0,1],distancia=0,radio=.09,inicio=0,fin=n,tolerancia=.001))
    result["contactos_moviles"]=cs.review_contacts(result["poses"],moving)
    result["planos"]=cs.review_planes(result["poses"],planes)
    return spec,result,moving,planes

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    spec,result,moving,planes=build()
    for name,data in (("movimiento",spec),("poses",result),("contactos",dict(moviles=moving,planos=planes)),("direccion",dict(objetivo="Mostrar alcance y manipulación de un objeto cotidiano",accion="Extender brazo, contactar taza y levantarla",contexto="Espacio cotidiano, persona adulta referencial",limites="No atribuir diagnóstico, fuerza, rango clínico ni dolor. Contactos de puntos y esfera proxy, no malla."))):
        (args.output/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
