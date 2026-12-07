"""General 3D kinematic primitives. No fixed human actions or clinical inference."""
import math
import numpy as np

VERSION="0.2.0"

def vec(value):
    a=np.asarray(value,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all(): raise ValueError("vector 3D inválido")
    return a

def unit(v):
    n=np.linalg.norm(v)
    if n<1e-8: raise ValueError("dirección degenerada")
    return v/n

def solve_chain(origin,target,pole,length_a,length_b):
    """Two-link IK: preserve both segment lengths and bend toward an authored pole.
    No extrapolation of unreachable targets or automatic anatomical joint limits.
    """
    a,b,p=map(vec,(origin,target,pole))
    if not all(type(x) in (float,int) and math.isfinite(x) and x>0 for x in (length_a,length_b)):
        raise ValueError("longitudes inválidas")
    delta=b-a; d=float(np.linalg.norm(delta))
    if d<1e-8 or d>length_a+length_b+1e-8 or d<abs(length_a-length_b)-1e-8:
        raise ValueError("objetivo fuera del alcance articular")
    axis=unit(delta)
    projected=p-a-np.dot(p-a,axis)*axis
    along=(length_a**2-length_b**2+d*d)/(2*d)
    height=math.sqrt(max(0,length_a**2-along**2))
    bend=unit(projected) if height>1e-8 else np.zeros(3)
    return a+axis*along+bend*height

def sample(keys,f):
    if not keys: raise ValueError("trayectoria vacía")
    for a,b in zip(keys,keys[1:]):
        if f<=b["frame"]:
            t=max(0,(f-a["frame"])/(b["frame"]-a["frame"])); t=t*t*(3-2*t)
            return vec(a["posicion"])+(vec(b["posicion"])-vec(a["posicion"]))*t
    return vec(keys[-1]["posicion"])

def validate_keys(keys,n):
    if not isinstance(keys,list) or not 2<=len(keys)<=128: raise ValueError("trayectoria requiere 2–128 claves")
    last=-1
    for k in keys:
        if not isinstance(k,dict) or set(k)!={"frame","posicion"} or type(k["frame"]) is not int or not last<k["frame"]<n:
            raise ValueError("clave de trayectoria inválida")
        vec(k["posicion"]); last=k["frame"]
    if keys[0]["frame"]!=0: raise ValueError("trayectoria sin pose inicial")

def evaluate(spec,n):
    """Evaluate authored chains and locked contact windows for every frame."""
    if type(n) is not int or not 2<=n<=36000: raise ValueError("duración fuera de alcance")
    if not isinstance(spec,dict) or not {"trayectorias","cadenas"}<=set(spec) or set(spec)-{"trayectorias","cadenas","contactos","limites_angulares","contactos_moviles","planos"}: raise ValueError("especificación clínica inválida")
    tracks=spec["trayectorias"]; chains=spec["cadenas"]; contacts=spec.get("contactos",[]); limits=spec.get("limites_angulares",[])
    if not isinstance(tracks,dict) or not tracks or not isinstance(chains,list) or not chains: raise ValueError("faltan trayectorias o cadenas")
    for name,keys in tracks.items(): validate_keys(keys,n)
    ids=set(tracks)
    for c in chains:
        if set(c)!={"id","origen","objetivo","polo","longitudes"} or c["id"] in ids or any(c[k] not in tracks for k in ("origen","objetivo","polo")):
            raise ValueError("cadena inválida o dependencias ausentes")
        if not isinstance(c["longitudes"],list) or len(c["longitudes"])!=2: raise ValueError("cadena requiere dos longitudes")
        ids.add(c["id"])
    for c in contacts:
        if set(c)!={"trayectoria","inicio","fin","posicion","tolerancia"} or c["trayectoria"] not in tracks:
            raise ValueError("contacto inválido")
        if type(c["inicio"]) is not int or type(c["fin"]) is not int or not 0<=c["inicio"]<c["fin"]<=n:
            raise ValueError("ventana de contacto inválida")
        vec(c["posicion"])
        if type(c["tolerancia"]) not in (int,float) or not 0<=c["tolerancia"]<=.02: raise ValueError("tolerancia de contacto inválida")
    if not isinstance(contacts,list) or not isinstance(limits,list): raise ValueError("controles clínicos inválidos")
    chain_ids={c["id"]:c for c in chains}
    for limit in limits:
        if set(limit)!={"cadena","minimo","maximo","fuente"} or limit["cadena"] not in chain_ids or not isinstance(limit["fuente"],str) or not limit["fuente"].strip(): raise ValueError("límite angular sin referencia")
        lo,hi=limit["minimo"],limit["maximo"]
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (lo,hi)) or not 0<=lo<=hi<=180: raise ValueError("rango angular inválido")
    poses=[]; max_error=0.; ranges={c["id"]:[180.,0.] for c in chains}
    for f in range(n):
        row={k:sample(v,f) for k,v in tracks.items()}
        for c in chains:
            try: row[c["id"]]=solve_chain(row[c["origen"]],row[c["objetivo"]],row[c["polo"]],*c["longitudes"])
            except ValueError as e: raise ValueError(f"frame {f}, cadena {c['id']}: {e}") from e
        for c in chains:
            joint=row[c["id"]]; u=unit(row[c["origen"]]-joint); v=unit(row[c["objetivo"]]-joint)
            angle=math.degrees(math.acos(float(np.clip(np.dot(u,v),-1,1))))
            ranges[c["id"]]=[min(ranges[c["id"]][0],angle),max(ranges[c["id"]][1],angle)]
            for limit in limits:
                if limit["cadena"]==c["id"] and not limit["minimo"]-1e-6<=angle<=limit["maximo"]+1e-6: raise ValueError(f"frame {f}: ángulo fuera de rango declarado en {c['id']}")
        for c in contacts:
            if c["inicio"]<=f<c["fin"]:
                error=float(np.linalg.norm(row[c["trayectoria"]]-vec(c["posicion"])))
                max_error=max(error,max_error)
                if error>c["tolerancia"]+1e-8: raise ValueError(f"frame {f}: contacto desliza {c['trayectoria']}")
        poses.append({k:v.tolist() for k,v in row.items()})
    import clinical_staging as cs
    moving=cs.review_contacts(poses,spec.get("contactos_moviles",[]))
    planes=cs.review_planes(poses,spec.get("planos",[]))
    return dict(version=VERSION,frames=n,contactos_moviles=moving,planos=planes,contactos=len(contacts),error_contacto_max_m=max_error,rangos_angulares=ranges,poses=poses,
                estado="GEOMETRIA_VALIDADA_REVISION_MANUAL",limite="Cinemática de dos segmentos. No valida equilibrio, colisiones, contacto de la malla, actuación, anatomía ni biomecánica clínica.")
