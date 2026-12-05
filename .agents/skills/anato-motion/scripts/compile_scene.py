import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'models'))
import scene_orchestrator as orch
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();f=Path(a.input);plan=orch.validate(json.loads(f.read_text())) if f.suffix=='.json' else orch.parse(f.read_text());c=orch.compile_scene(plan,a.output);print(f"{c['frames']} frames, {c['duration']:.3f} s")
