#!/usr/bin/env python3
"""Offline runtime gate for the existing Anato Master orchestrator."""
import argparse
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REQUIRED = ('PIL', 'numpy', 'cv2')
OPTIONAL = ('cairosvg', 'moviepy')


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=30).stdout


def probe(workspace):
    report = {'python': sys.version.split()[0], 'modules': {}, 'tools': {},
              'errors': [], 'smoke': None, 'ready': False}
    if sys.version_info < (3, 10):
        report['errors'].append('Python 3.10+ requerido')
    for name in REQUIRED + OPTIONAL:
        try:
            mod = importlib.import_module(name)
            report['modules'][name] = getattr(mod, '__version__', 'disponible')
        except Exception as exc:
            report['modules'][name] = None
            if name in REQUIRED:
                report['errors'].append(f'{name}: {exc}')
    for name in ('ffmpeg', 'ffprobe'):
        report['tools'][name] = shutil.which(name)
        if not report['tools'][name]:
            report['errors'].append(f'{name} no disponible')
    if report['errors']:
        return report
    try:
        with tempfile.TemporaryDirectory(prefix='am-probe-', dir=workspace) as tmp:
            clip = str(Path(tmp) / 'probe.mp4')
            run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i',
                 'color=c=navy:s=1920x1080:r=24:d=1', '-f', 'lavfi', '-i',
                 'sine=frequency=440:sample_rate=48000:duration=1', '-c:v',
                 'libx264', '-threads', '2', '-pix_fmt', 'yuv420p', '-c:a',
                 'aac', '-shortest', clip])
            meta = json.loads(run(['ffprobe', '-v', 'error', '-count_frames',
                                   '-show_streams', '-of', 'json', clip]))
            v = next(s for s in meta['streams'] if s['codec_type'] == 'video')
            a = next(s for s in meta['streams'] if s['codec_type'] == 'audio')
            result = (v['width'], v['height'], v['r_frame_rate'],
                      int(v['nb_read_frames']), v['codec_name'], a['codec_name'])
            if result != (1920, 1080, '24/1', 24, 'h264', 'aac'):
                raise ValueError(f'Formato de prueba inesperado: {result}')
            run(['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-i', clip,
                 '-map', '0:v', '-map', '0:a', '-f', 'null', '-'])
            report['smoke'] = {'width': 1920, 'height': 1080, 'fps': 24,
                               'frames': 24, 'video': 'h264', 'audio': 'aac',
                               'decoded': True}
    except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as exc:
        report['errors'].append(f'Prueba audiovisual fallida: {exc}')
    report['ready'] = not report['errors'] and report['smoke'] is not None
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path.cwd())
    parser.add_argument('--run-project', type=Path)
    parser.add_argument('orchestrator_args', nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    report = probe(args.workspace)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    if not report['ready']:
        return 2
    if args.run_project is None:
        return 0
    script = Path(__file__).with_name('orchestrator.py')
    if not script.is_file():
        print('Falta el orquestador de Anato Master', file=sys.stderr)
        return 2
    extra = args.orchestrator_args
    if extra[:1] == ['--']:
        extra = extra[1:]
    return subprocess.call([sys.executable, str(script), str(args.run_project), *extra])


if __name__ == '__main__':
    sys.exit(main())
