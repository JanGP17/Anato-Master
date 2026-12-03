"""Configurable offline 3D character renderer (experimental)."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import bridge

MODEL_DIR = Path(__file__).resolve().parents[1] / 'models'
VERSION = '0.15.0-dev'
DEFAULT_PALETTE = dict(skin='#D47A4D', hair='#1B0E09', jacket='#637580', trim='#404F5C', cuffs='#244A3D', shirt='#D9DBCF', pants='#243042')
DEFAULT = dict(id='character', seconds=6, size=720, camera='waist', action='explain', expression='friendly', palette=DEFAULT_PALETTE, detail='classic', material='original', morphology='standard', motion_style='classic')


def config(raw):
    if not isinstance(raw, dict) or set(raw)-set(DEFAULT):
        raise ValueError('Unknown character configuration fields')
    c = dict(DEFAULT, **raw)
    if not isinstance(c['id'], str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}',c['id']):
        raise ValueError('Invalid character ID')
    if type(c['seconds']) is not int or not 2 <= c['seconds'] <= 12:
        raise ValueError('Duration: integer 2–12 seconds')
    if type(c['size']) is not int or c['size'] not in (480,540,720,900,1080):
        raise ValueError('Unsupported square resolution')
    for key, values in [('material',('original','studio')),('detail',('classic','refined','portrait','tailored')),('camera',('waist','full')),('action',('idle','explain','present','walk','limp','point','knee_discomfort','sit','stand','sit_stand','balance_recovery')),('expression',('neutral','friendly','pain','effort','surprise'))]:
        if c[key] not in values:
            raise ValueError('Unknown '+key)
    if c['action'] in ('walk','limp','knee_discomfort','sit','stand','sit_stand','balance_recovery') and c['camera']!='full':
        raise ValueError('Full body camera required for clinical motion')
    if str(MODEL_DIR) not in sys.path: sys.path.insert(0,str(MODEL_DIR))
    from natural_motion import validate as validate_motion
    validate_motion(c['motion_style'],c['action'])
    from morphology_engine import validate
    validate(c['morphology'],c['detail'],c['action'])
    p = c['palette']
    if not isinstance(p,dict) or set(p)-set(DEFAULT_PALETTE):
        raise ValueError('Unknown palette fields')
    c['palette'] = dict(DEFAULT_PALETTE,**p)
    if not all(isinstance(v,str) and re.fullmatch('#[0-9a-fA-F]{6}',v) for v in c['palette'].values()):
        raise ValueError('Palette requires #RRGGBB')
    return c


def create(raw):
    c = config(raw)
    if str(MODEL_DIR) not in sys.path:
        sys.path.insert(0,str(MODEL_DIR))
    from character_geometry import build
    return build(c)


def render(raw, out):
    c = config(raw)
    from PIL import Image
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    scene = create(c)
    frames = c['seconds'] * bridge.FPS
    path = out/'personaje.webm'
    tmp = out/'render.tmp.webm'
    size = c['size']
    cmd = ['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgba','-s',f'{size}x{size}','-r','24','-i','-','-an','-c:v','libvpx-vp9','-threads','4','-pix_fmt','yuva420p','-b:v','0','-crf','24','-deadline','realtime','-cpu-used','5','-auto-alt-ref','0',str(tmp)]
    proc = None
    try:
        proc = subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for i in range(frames):
            frame = scene.frame(i/bridge.FPS)
            proc.stdin.write(frame.tobytes())
            if i in (0,frames//2,frames-1):
                Image.fromarray(frame).save(out/f'frame_{i:03}.png')
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Encoder failed')
        v = bridge.video(tmp,frames)
        if (v['width'],v['height']) != (size,size):
            raise ValueError('Unexpected render size')
        bridge.check_alpha(tmp,v,frames)
        tmp.rename(path)
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill(); proc.wait()
        scene.close()
    report = dict(version=VERSION, config=c, frames=frames, fps=24, alpha_verified=True, hashes={f.name:bridge.sha(f) for f in [path,Path(__file__),MODEL_DIR/'character_geometry.py',MODEL_DIR/'motion_engine.py',MODEL_DIR/'expression_engine.py',MODEL_DIR/'visual_engine.py',MODEL_DIR/'portrait_engine.py',MODEL_DIR/'body_engine.py',MODEL_DIR/'material_engine.py',MODEL_DIR/'morphology_engine.py',MODEL_DIR/'natural_motion.py']})
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    print(json.dumps(render(json.loads(args.profile.read_text(encoding='utf-8')),args.output),indent=2))
