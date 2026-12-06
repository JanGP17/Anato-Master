"""Audio signal diagnostics; neither speech recognition nor phonetic certification."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import anato as a

VERSION = "0.1.0"
REPORT = "output/audio_quality.json"
RATE = 16000
MAX_SECONDS = 1800
QUIET_DB = -50.0


def decode_pcm(path):
    duration = a.audio_duration(path)
    if not math.isfinite(duration) or not 0 < duration <= MAX_SECONDS:
        raise ValueError("duración fuera del alcance de análisis (30 min)")
    raw = a.run(["ffmpeg", "-v", "error", "-xerror", "-i", path, "-map", "0:a:0",
                 "-vn", "-ac", "1", "-ar", str(RATE), "-t", str(MAX_SECONDS+1),
                 "-f", "f32le", "-"])
    x = np.frombuffer(raw, dtype="<f4")
    if not len(x) or len(x) > RATE*(MAX_SECONDS+1) or not np.isfinite(x).all():
        raise ValueError("PCM decodificado inválido")
    return x


def db(value):
    return round(20*math.log10(max(float(value), 1e-9)), 3)


def rms(x):
    if not len(x):
        raise ValueError("intervalo PCM vacío")
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))


def quiet_intervals(x, rate=RATE, threshold=QUIET_DB, min_seconds=.5):
    block = max(1, rate//10)
    quiet = []
    start = None
    for i in range(0, len(x), block):
        silent = db(rms(x[i:i+block])) <= threshold
        if silent and start is None:
            start = i
        if not silent and start is not None:
            if (i-start)/rate >= min_seconds:
                quiet.append([round(start/rate,3),round(i/rate,3)])
            start = None
    if start is not None and (len(x)-start)/rate >= min_seconds:
        quiet.append([round(start/rate,3),round(len(x)/rate,3)])
    return quiet


def metrics(x, rate=RATE):
    return dict(muestras=len(x),duracion_s=round(len(x)/rate,4),
                rms_dbfs=db(rms(x)),pico_dbfs=db(np.max(np.abs(x))),
                fraccion_cerca_saturacion=round(float(np.mean(np.abs(x)>=.99)),6),
                silencios=quiet_intervals(x,rate))


def lag_probe(reference, target, rate=RATE):
    """Sample active 0.5s windows, compare at +/- 200ms in 10ms steps.
    Positive lag = target delayed. No reliable result for quiet or ambiguous windows.
    """
    n=min(len(reference),len(target))
    width=rate//2
    margin=rate//5
    if n < width+2*margin:
        return []
    starts=np.unique(np.linspace(margin,n-width-margin,min(12,max(1,n//rate)),dtype=int))
    rows=[]
    for start in starts:
        base=reference[start:start+width:4].astype(np.float64)
        if db(rms(base)) <= -35:
            continue
        base-=base.mean()
        norm=np.linalg.norm(base)
        if norm<1e-9:
            continue
        candidates=[]
        for shift in range(-margin,margin+1,max(1,rate//100)):
            x=target[start+shift:start+shift+width:4].astype(np.float64)
            x-=x.mean()
            den=norm*np.linalg.norm(x)
            corr=float(np.dot(base,x)/den) if den>1e-9 else 0.
            candidates.append((corr,shift))
        score,shift=max(candidates,key=lambda z:(z[0],-abs(z[1])))
        alternatives=[s for s,k in candidates if abs(k-shift)>rate//50]
        ambiguous=bool(alternatives and score-max(alternatives)<.035)
        rows.append(dict(inicio_s=round(start/rate,3),desfase_ms=round(1000*shift/rate,2),
                         correlacion=round(score,4),medible=bool(score>=.65 and not ambiguous)))
    return rows


def evaluate(root):
    p,resources,scenes,cues=[a.load(root/f) for f in a.MANIFESTS]
    fps=a.project_fps(p)
    paths={"narracion":p["narracion"],"mezcla":p["mezcla"],"master":"output/candidato.mp4",
           "referencia_aac":"output/mezcla.aac.m4a"}
    files={k:a.path(root,v) for k,v in paths.items()}
    hashes={k:a.sha(v) for k,v in files.items()}
    receipt=a.load(root/"output/render.json")
    if receipt["candidate_sha256"]!=hashes["master"] or receipt["audio_sha256"]!=hashes["referencia_aac"]:
        raise ValueError("audio o máster no corresponde al render registrado")
    if a.audio_hash(files["master"])!=a.audio_hash(files["referencia_aac"]):
        raise ValueError("pista AAC del máster no coincide con referencia")
    signals={k:decode_pcm(files[k]) for k in ("narracion","mezcla","master")}
    measures={k:metrics(x) for k,x in signals.items()}
    findings=[]
    def flag(code,detail,scene=None,cue=None):
        findings.append(dict(codigo=code,estado="REVISION_MANUAL",detalle=detail,escena=scene,cue=cue))
    for k,m in measures.items():
        if m["rms_dbfs"] <= QUIET_DB:
            flag("AUDIO_MUY_BAJO",k+": nivel global muy bajo; escuchar")
        if m["fraccion_cerca_saturacion"]>.001:
            flag("PICOS_ALTOS",k+": muestras próximas a escala completa; revisar distorsión")
        for lo,hi in m["silencios"]:
            flag("SILENCIO",f"{k}: intervalo bajo umbral {lo:.2f}–{hi:.2f} s; comprobar intención")
    comparisons={}
    for src,dst in (("narracion","mezcla"),("mezcla","master")):
        rows=lag_probe(signals[src],signals[dst])
        comparisons[src+"_a_"+dst]=rows
        reliable=[r for r in rows if r["medible"]]
        if not reliable:
            flag("DESFASE_NO_MEDIBLE",src+" / "+dst+": sin ventanas con correlación inequívoca")
        elif any(abs(r["desfase_ms"])>100 for r in reliable):
            flag("DESFASE_CANDIDATO",src+" / "+dst+": ventanas con desfase estimado superior a 100 ms")
    cue_rows=[]
    for i,c in enumerate(cues):
        if c.get("tipo")!="narrado":
            continue
        start=int(c["frame"])*RATE//fps
        # Check only the first half-second of the declared onset, not the entire persistent label interval.
        stop=min(len(signals["narracion"]),start+RATE//2,int(c["fin"])*RATE//fps)
        level=db(rms(signals["narracion"][start:stop])) if 0<=start<stop else None
        cue_rows.append(dict(cue=i,escena=c["escena"],texto=c["texto"],inicio_frame=c["frame"],
                             rms_inicio_dbfs=level,metodo_declarado=c.get("metodo"),
                             estado="ESCUCHA_REQUERIDA"))
        if level is None or level<=QUIET_DB:
            flag("INICIO_CUE_SIN_ENERGIA","Inicio declarado sin energía suficiente; no identifica palabras",c["escena"],i)
    if any(a.sha(files[k])!=h for k,h in hashes.items()):
        raise ValueError("insumos de audio cambiaron durante análisis")
    return dict(version=VERSION,candidate_sha256=hashes["master"],archivos_sha256=hashes,
                estado="REVISION_MANUAL",fps=fps,metricas=measures,comparaciones=comparisons,
                cues=cue_rows,hallazgos=findings,
                limite="PCM mono remuestreado a 16 kHz; niveles y correlación orientativos, no LUFS ni true peak. No reconoce palabras, certifica fonemas, evalúa inteligibilidad ni valida anclas. Silencios pueden ser intencionales. Escucha y QA obligatorias.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto",type=Path)
    args=parser.parse_args()
    try:
        root=args.proyecto.resolve()
        a.guard_open(root)
        result=evaluate(root)
        a.dump(root/REPORT,result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as exc:
        print("BLOQUEADO:",exc,file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
