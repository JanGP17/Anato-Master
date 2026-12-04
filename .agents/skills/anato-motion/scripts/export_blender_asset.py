"""Blender-side exporter. Run with a trusted local .blend and explicit bone map."""
import sys,json
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import asset_engine as ae

def export(config,out):
    out=Path(out);cfg=json.loads(Path(config).read_text())
    if out.exists():raise FileExistsError(out)
    for k in ('source','author','license'):
        if not isinstance(cfg.get(k),str) or not cfg[k].strip():raise ValueError('Missing '+k)
    mesh=bpy.data.objects[cfg['mesh']];arm=bpy.data.objects[cfg['armature']]
    if mesh.type!='MESH' or arm.type!='ARMATURE':raise ValueError('Wrong object type')
    mapping=cfg['bones'];groups=cfg['groups']
    if set(mapping)!=set(ae.BONES[1:]) or len(set(mapping.values()))!=8:raise ValueError('Map eight distinct rest bones')
    if any(v not in ae.BONES for v in groups.values()):raise ValueError('Unknown target group')
    if any(groups.get(src)!=dst for dst,src in mapping.items()):raise ValueError('Rest bone and weight mapping disagree')
    # Input world coordinates must already be X-right, Y-back, Z-up, origin at feet.
    origin=np.asarray(cfg.get('origin',[0,0,0]),float);scale=float(cfg.get('scale',1))
    if origin.shape!=(3,) or not np.isfinite(origin).all() or not np.isfinite(scale) or scale<=0:raise ValueError('Invalid normalization')
    def point(p):return (np.asarray(p,float)-origin)*scale
    rest=np.asarray([[point(arm.matrix_world@arm.data.bones[mapping[n]].head_local),point(arm.matrix_world@arm.data.bones[mapping[n]].tail_local)] for n in ae.BONES[1:]])
    data=mesh.data;data.calc_loop_triangles()
    vertices=np.asarray([point(mesh.matrix_world@v.co) for v in data.vertices])
    faces=np.asarray([list(t.vertices) for t in data.loop_triangles],np.int64)
    weights=np.zeros((len(vertices),9))
    for v in data.vertices:
        for g in v.groups:
            if g.weight<=0:continue
            name=mesh.vertex_groups[g.group].name
            if name not in groups:raise ValueError('Unmapped nonzero weight: '+name)
            weights[v.index,ae.BONES.index(groups[name])]+=g.weight
    totals=weights.sum(1)
    if (totals<=0).any():raise ValueError('Unweighted vertex')
    weights/=totals[:,None]
    # Single RGB preview tint; this format intentionally does not transfer PBR or UVs.
    rgb=np.asarray(cfg.get('preview_rgb',[180,180,180]))
    if rgb.shape!=(3,) or not np.isfinite(rgb).all() or (rgb<0).any() or (rgb>255).any():raise ValueError('Invalid RGB')
    colors=np.tile(rgb.astype(np.uint8),(len(vertices),1))
    asset=ae.validate(vertices,faces,weights,rest,colors)
    out.mkdir(parents=True,exist_ok=False);p=out/'mesh.npz';np.savez_compressed(p,**asset)
    meta=dict(format='anato-motion-mesh-1',bones=list(ae.BONES),axes='X-right,Y-back,Z-up',source=cfg['source'],author=cfg['author'],license=cfg['license'],sha256=ae.digest(p))
    (out/'asset.json').write_text(json.dumps(meta,indent=2)+'\n')

if __name__=='__main__':
    if '--' not in sys.argv or len(sys.argv[sys.argv.index('--')+1:])!=2:raise SystemExit('Usage: blender -b character.blend -P export_blender_asset.py -- mapping.json NEW_OUTPUT')
    export(*sys.argv[sys.argv.index('--')+1:])
