"""Anato Motion 0.1: verified offline alpha scene bridge; no manifest mutation."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

FPS = 24
W, H = 1920, 1080


def run(*args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True).stdout


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def local(root, rel, exists=True):
    if not isinstance(rel, str) or not rel.strip() or Path(rel).is_absolute():
        raise ValueError('Relative local path required')
    p = (root / rel).resolve()
    if not p.is_relative_to(root.resolve()) or (exists and not p.is_file()):
        raise ValueError('Missing or escaping project path: ' + rel)
    return p


def video(path, frames):
    data = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_streams', '-of', 'json', path))
    v = data['streams'][0]
    if int(v['nb_read_frames']) != frames or any(Fraction(v[k]) != FPS for k in ('avg_frame_rate', 'r_frame_rate')):
        raise ValueError('Video must have exact frame count and 24 FPS')
    pts = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames', '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json', path))['frames']
    if len(pts) != frames or any(abs(float(f['best_effort_timestamp_time']) - i / FPS) > .0011 for i, f in enumerate(pts)):
        raise ValueError('Nonuniform timestamps')
    return v


def check_alpha(path, v, frames):
    if v['codec_name'] != 'vp9' or v.get('tags', {}).get('alpha_mode') != '1':
        raise ValueError('VP9 WebM with alpha required')
    size = v['width'] * v['height']
    with tempfile.TemporaryFile() as raw:
        subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-c:v', 'libvpx-vp9', '-i', str(path), '-map', '0:v:0', '-vf', 'alphaextract', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], stdout=raw, check=True)
        if raw.tell() != size * frames:
            raise ValueError('Alpha frame count mismatch')
        raw.seek(0)
        for _ in range(frames):
            b = raw.read(size)
            if min(b) >= 250 or max(b) <= 5:
                raise ValueError('Each frame needs visible foreground and transparency')


def compose(root, spec):
    root = Path(root).resolve()
    if (root / '.anato-cerrado.json').exists() or (root / 'output/candidato.mp4').exists() or (root / 'qa.json').exists():
        raise ValueError('Use a new revision; do not modify closed or reviewed projects')
    sid, rid = spec['scene_id'], spec['resource_id']
    if not all(isinstance(x, str) and re.fullmatch(r'[A-Za-z0-9_-]+', x) for x in (sid, rid)):
        raise ValueError('Invalid identifiers')
    start, end = spec['start'], spec['end']
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        raise ValueError('Invalid frame interval')
    n = end - start
    x, y, w, h = spec['rect']
    if any(type(k) is not int for k in (x, y, w, h)) or min(x, y) < 0 or min(w, h) <= 0 or x+w > W or y+h > H:
        raise ValueError('Rectangle outside FHD')
    p = json.loads(local(root, 'proyecto.json').read_text(encoding='utf-8'))
    if not isinstance(p.get('cliente'), str) or not p['cliente'] or spec['client'] != p['cliente']:
        raise ValueError('Client mismatch')
    if p.get('total_frames', 0) < end:
        raise ValueError('Scene exceeds project timeline')
    if not all(isinstance(spec.get(k), str) and spec[k].strip() for k in ('source', 'license', 'attribution', 'model_version')):
        raise ValueError('Provenance required')
    if spec.get('rights') != 'AUTORIZADO':
        raise ValueError('Resource rights must be explicitly authorized')
    fg = local(root, spec['alpha']); bg = local(root, spec['background']); code = local(root, spec['code'])
    if spec['background'] != p.get('fondo') or bg.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
        raise ValueError('V1 requires the project still-image background')
    v = video(fg, n)
    if v['width'] * h != v['height'] * w:
        raise ValueError('Do not stretch the 3D character')
    check_alpha(fg, v, n)
    cliprel, evidrel = f'clips/{sid}_motion.mp4', f'evidencias/{sid}_motion.json'
    clip, evidence = local(root, cliprel, False), local(root, evidrel, False)
    if clip.exists() or evidence.exists():
        raise FileExistsError('Preserve earlier output; use a new revision')
    clip.parent.mkdir(parents=True, exist_ok=True); evidence.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=clip.parent) as td:
        temp = Path(td) / 'clip.mp4'
        filters = f'[0:v]scale={W}:{H},setsar=1[bg];[1:v]format=rgba,scale={w}:{h},setsar=1[fg];[bg][fg]overlay={x}:{y}:format=auto:shortest=0:repeatlast=0,format=yuv420p[v]'
        run('ffmpeg','-v','error','-xerror','-nostdin','-filter_complex_threads','1','-loop','1','-framerate','24','-i',bg,'-c:v','libvpx-vp9','-i',fg,'-filter_complex',filters,'-map','[v]','-frames:v',n,'-an','-c:v','libx264','-threads','2','-preset','fast','-crf','15','-r','24','-video_track_timescale','24000',temp)
        out = video(temp, n)
        if (out['width'],out['height'],out['codec_name']) != (W,H,'h264'):
            raise ValueError('Output format mismatch')
        run('ffmpeg','-v','error','-xerror','-i',temp,'-map','0:v:0','-f','null','-')
        with clip.open('xb') as dest, temp.open('rb') as src:
            import shutil
            shutil.copyfileobj(src, dest)
    resource = dict(id=rid, cliente=p['cliente'], archivo=spec['alpha'], fuente=spec['source'], localizador=spec['model_version'], licencia=spec['license'], atribucion=spec['attribution'], derechos=spec['rights'])
    scene = dict(id=sid, inicio=start, fin=end, clip=cliprel, recursos=[rid], dependencias=[spec['code'],spec['background'],evidrel])
    report = dict(version='0.1.0-dev', estado='REVISAR_ANTES_DE_VINCULAR', spec=spec, frames=n, fps=FPS, alpha_verified=True, decoded=True, hashes={rel:sha(local(root,rel)) for rel in [spec['alpha'],spec['code'],spec['background'],cliprel]}, recurso=resource, escena=scene)
    with evidence.open('x',encoding='utf-8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('spec',type=Path)
    args = parser.parse_args()
    print(json.dumps(compose(args.project,json.loads(args.spec.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2))
