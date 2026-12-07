"""A new authored staging fixture, not a reusable stock action or clinical diagnosis."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import clinical_motion as cm

def build(n=96):
    frames=[0,18,48,78,95]
    def track(points): return [dict(frame=f,posicion=p) for f,p in zip(frames,points)]
    def fixed(p): return track([p]*5)
    tracks={}; chains=[]; contacts=[]
    for side,x in (("L",-.115),("R",.115)):
        tracks["hip"+side]=track([[x,-.21,.51],[x,-.19,.52],[x,-.03,.71],[x,.035,.91],[x,.035,.91]])
        tracks["shoulder"+side]=track([[x*1.65,-.12,.99],[x*1.65,.07,.98],[x*1.65,.15,1.16],[x*1.65,.035,1.40],[x*1.65,.035,1.40]])
        tracks["ankle"+side]=fixed([x,.19,.09])
        tracks["knee_pole"+side]=fixed([x,.95,.52])
        tracks["wrist"+side]=track([[x*1.9,.23,.69],[x*1.9,.27,.70],[x*1.9,.22,.87],[x*1.9,.07,.92],[x*1.9,.07,.92]])
        tracks["elbow_pole"+side]=fixed([x*2.8,-.6,.92])
        chains.extend([dict(id="knee"+side,origen="hip"+side,objetivo="ankle"+side,polo="knee_pole"+side,longitudes=[.44,.44]),
                       dict(id="elbow"+side,origen="shoulder"+side,objetivo="wrist"+side,polo="elbow_pole"+side,longitudes=[.30,.27])])
        contacts.append(dict(trayectoria="ankle"+side,inicio=0,fin=n,posicion=[x,.19,.09],tolerancia=0))
    return dict(trayectorias=tracks,cadenas=chains,contactos=contacts)

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("output",type=Path); args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    spec=build(); result=cm.evaluate(spec,96)
    (args.output/"movimiento.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
    (args.output/"poses.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    (args.output/"direccion.json").write_text(json.dumps(dict(objetivo="Representar el contexto cotidiano de incorporarse de una silla, sin diagnóstico",contexto="Sala de consulta neutra, persona adulta referencial",accion="Inclinar tronco, elevar pelvis, extender extremidades inferiores y estabilizar postura",verificacion="Pies anclados por cinemática; comprobar malla, contacto de asiento, equilibrio, actuación y anatomía mediante revisión manual",limite="Trayectoria authored para este piloto, no captura real ni simulación biomecánica"),ensure_ascii=False,indent=2),encoding="utf8")
