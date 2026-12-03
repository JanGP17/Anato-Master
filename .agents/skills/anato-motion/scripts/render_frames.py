"""Deterministic resumable rendering of a frame interval without overwrite."""
import argparse,json
from pathlib import Path
from PIL import Image
import character

def render_interval(profile,out,start,end):
    c=character.config(json.loads(Path(profile).read_text(encoding='utf-8')))
    if not 0<=start<end<=c['seconds']*24:raise ValueError('Frame interval outside clip')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    marker=out/'profile.json'
    canonical=json.dumps(c,sort_keys=True,ensure_ascii=False)
    if marker.exists():
        if marker.read_text(encoding='utf-8')!=canonical:raise ValueError('Profile mismatch')
    else:
        if any(out.iterdir()):raise ValueError('Output not empty and no profile marker')
        marker.write_text(canonical,encoding='utf-8')
    paths=[out/f'{i:04}.png' for i in range(start,end)]
    if any(p.exists() for p in paths):raise FileExistsError('Frame already exists')
    scene=character.create(c)
    try:
        for i,p in zip(range(start,end),paths):
            tmp=p.with_suffix('.tmp.png');Image.fromarray(scene.frame(i/24)).save(tmp,compress_level=1);tmp.rename(p)
    finally:scene.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile');p.add_argument('output');p.add_argument('start',type=int);p.add_argument('end',type=int);a=p.parse_args();render_interval(a.profile,a.output,a.start,a.end)
