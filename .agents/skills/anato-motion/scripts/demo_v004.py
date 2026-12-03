"""Build the synthetic comparison using the Anato Master scene bridge."""
import argparse,json,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import bridge

ACTIONS=[('sit_stand','Sentarse y levantarse','Transferencia de peso y flexión coordinada'),('balance_recovery','Recuperar el equilibrio','Paso de apoyo y gesto de sorpresa'),('knee_discomfort','Molestia de rodilla','Inclinación y aproximación de las manos'),('pain','Dolor','Cejas, ojos y comisuras'),('effort','Esfuerzo','Apertura ocular y tensión facial'),('surprise','Sorpresa','Elevación de cejas y apertura de boca')]

def main(root):
    base=Path(__file__).resolve().parents[1]; root=Path(root).resolve(); folder=root/'integration';folder.mkdir(exist_ok=False)
    paths=[]; frames=0
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    for idx,(name,title,subtitle) in enumerate(ACTIONS):
        out=folder/name;orig=out/'originales';orig.mkdir(parents=True)
        source=root/name;manifest=json.loads((source/'manifest.json').read_text());n=manifest['frames'];frames+=n
        for f in ('personaje.webm','manifest.json'):shutil.copy2(source/f,orig/f)
        for f in ('character_geometry.py','motion_engine.py','expression_engine.py'):shutil.copy2(base/'models'/f,orig/f)
        shutil.copy2(base/'scripts/character.py',orig/'character.py');shutil.copy2(base/'profiles'/(name+'.json'),orig/'perfil.json')
        bg=Image.new('RGB',(1920,1080),'#101b2b');d=ImageDraw.Draw(bg)
        d.rounded_rectangle((970,54,1868,1026),radius=36,fill='#253448',outline='#3C5268',width=2)
        d.text((78,85),'ANATO MOTION  /  V0.4',font=ImageFont.truetype(bold,38),fill='#8DDEDB')
        d.line((78,157,880,157),fill='#465C70',width=2)
        d.text((78,208),f'{idx+1:02d}  /  {"MOVIMIENTO" if idx<3 else "EXPRESIÓN"}',font=ImageFont.truetype(fontpath,33),fill='#9DAFC0')
        words=title.split();lines=[];line='';ft=ImageFont.truetype(bold,75)
        for w in words:
            candidate=(line+' '+w).strip()
            if d.textlength(candidate,font=ft)>820:lines.append(line);line=w
            else:line=candidate
        lines.append(line)
        for j,l in enumerate(lines):d.text((78,302+j*92),l,font=ft,fill='#F3F7FC')
        fs=ImageFont.truetype(fontpath,36);line='';lines2=[]
        for w in subtitle.split():
            cand=(line+' '+w).strip()
            if d.textlength(cand,font=fs)>800:lines2.append(line);line=w
            else:line=cand
        lines2.append(line)
        for j,l in enumerate(lines2):d.text((80,545+j*48),l,font=fs,fill='#C8D8E6')
        d.text((78,925),'3D PROGRAMÁTICO  ·  24 FPS',font=ImageFont.truetype(bold,25),fill='#8DDEDB')
        d.text((78,975),'Prototipo visual cualitativo',font=ImageFont.truetype(fontpath,25),fill='#9DAFC0')
        bg.save(orig/'fondo.png')
        (out/'proyecto.json').write_text(json.dumps(dict(cliente='demo-motion',total_frames=n,fondo='originales/fondo.png')))
        spec=dict(scene_id='M01',resource_id='motion_'+name,client='demo-motion',start=0,end=n,rect=[970,90,900,900],alpha='originales/personaje.webm',background='originales/fondo.png',code='originales/character_geometry.py',source='Modelo 3D procedimental propio',model_version='0.4.0-dev',license='propia',attribution='Anato Motion',rights='AUTORIZADO')
        rep=bridge.compose(out,spec);paths.append(out/rep['escena']['clip'])
        # The report remains a proposal. Extra inputs for native project traceability.
        rep['escena']['dependencias'] += ['originales/'+f for f in ['manifest.json','perfil.json','character.py','motion_engine.py','expression_engine.py']]
        (out/'propuesta_escena.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2))
    concat=folder/'concat.txt';concat.write_text(''.join(f"file '{p.relative_to(folder)}'\n" for p in paths))
    dest=root/'Comparativa_Motion_Expression_v004.mp4';bridge.run('ffmpeg','-v','error','-f','concat','-safe','1','-i',concat,'-c','copy','-movflags','+faststart',dest)
    v=bridge.video(dest,frames);assert (v['width'],v['height'])==(1920,1080)
    bridge.run('ffmpeg','-v','error','-xerror','-i',dest,'-map','0:v:0','-f','null','-')
    (root/'comparativa.json').write_text(json.dumps(dict(frames=frames,fps=24,sha256=bridge.sha(dest),decoded=True,source_size=480,actions=[a[0] for a in ACTIONS]),indent=2))
    print(dest,frames,dest.stat().st_size)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('demo',type=Path);main(parser.parse_args().demo)
