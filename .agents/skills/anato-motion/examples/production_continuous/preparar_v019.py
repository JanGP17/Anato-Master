"""Register the new single-world source in a fresh Anato Master trial project."""
import hashlib,json,shutil,zipfile
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent;P=R/'produccion';O=P/'originales';A=R/'audio';V=R/'render'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,obj):(P/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert not (P/'output/candidato.mp4').exists() and not (P/'qa.json').exists()
m=json.loads((V/'manifest.json').read_text());assert sha(V/'cinematic.mp4')==m['hashes']['cinematic.mp4']
for f in ('profile.json','word_events.json','guion.md','narracion.wav'):shutil.copy2(A/f,O/f)
for f in ('cinematic.mp4','manifest.json'):shutil.copy2(V/f,O/f)
shutil.copy2(V/'cinematic.mp4',P/'clips/C01.mp4')
Image.new('RGB',(1920,1080),'#0B1724').save(O/'fondo.png')
with zipfile.ZipFile(O/'codigo_motion.zip','w',zipfile.ZIP_DEFLATED) as z:
    for d in ('models','scripts'):
        for p in sorted((R/'source'/d).glob('*.py')):z.write(p,p.relative_to(R/'source'))
    z.write(R/'preparar_v019.py','preparar_v019.py')
p=json.loads((P/'proyecto.json').read_text());p.update(guion='originales/guion.md',narracion='originales/narracion.wav',mezcla='originales/narracion.wav',fondo='originales/fondo.png',firma='Anato Motion · demostración',total_frames=m['frames'],perfil_estado='PROVISIONAL',sfx_aprobados=[])
dump('proyecto.json',p);dump('recursos.json',[dict(id='MOTION_CONTINUOUS',cliente='motion-demo',archivo='originales/cinematic.mp4',fuente='Anato Motion · geometría programática propia',localizador='v0.19 experimental',licencia='Recurso propio de demostración del proyecto',atribucion='Anato Motion',derechos='AUTORIZADO')])
dump('escenas.json',[dict(id='C01',inicio=0,fin=m['frames'],clip='clips/C01.mp4',recursos=['MOTION_CONTINUOUS'],dependencias=['originales/'+x for x in ('profile.json','word_events.json','manifest.json','codigo_motion.zip')])]);prof=json.loads((A/'profile.json').read_text());dump('cues.json',[dict(escena='C01',frame=0,fin=prof['cues'][0]['frame'],tipo='accion',texto='Flexión y acercamiento continuo',metodo='NO_APLICA')]+[dict(escena='C01',frame=c['frame'],fin=c['end'],tipo='narrado',texto=c['term'],metodo='ESTIMADA') for c in prof['cues']])
print('Prepared',m['frames'])
