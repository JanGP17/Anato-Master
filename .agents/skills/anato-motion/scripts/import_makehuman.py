"""Import the official CC0 MakeHuman hm08 body and default skin weights.
No Blender dependency. The nine-group reduction is an experimental preview rig.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'models'))
import asset_engine as ae

REVISION='a8bc2d54ff0ac92e78ff71431b1023eda42bf482'
SOURCE='https://github.com/makehumancommunity/makehuman/tree/'+REVISION
# Legacy rig names use negative/positive X, not anatomical left/right.
MAPPING={}
for suffix,side in (('R','left'),('L','right')):
    for prefix,canonical in (('upperarm','upper_arm'),('lowerarm','forearm'),('upperleg','thigh'),('lowerleg','shin')):
        for number in ('01','02'):
            MAPPING[prefix+number+'.'+suffix]=side+'_'+canonical

def read_obj(path):
    v=[];f=[];group=''
    with Path(path).open() as src:
        for line in src:
            fields=line.split()
            if not fields:continue
            if fields[0]=='v':v.append([float(x) for x in fields[1:4]])
            elif fields[0]=='g':group=' '.join(fields[1:])
            elif fields[0]=='f' and group=='body':
                inds=[int(x.split('/')[0]) for x in fields[1:]]
                if len(inds)<3 or any(i<=0 or i>len(v) for i in inds):raise ValueError('Invalid body face')
                f.extend([[inds[0]-1,inds[k]-1,inds[k+1]-1] for k in range(1,len(inds)-1)])
    vertices=np.asarray(v,dtype=float);faces=np.asarray(f,dtype=np.int64)
    if vertices.shape!=(19158,3) or faces.shape!=(26756,3):raise ValueError('Unexpected hm08 topology')
    return vertices,faces

def group_for(name,bones):
    seen=set()
    while name is not None:
        if name in seen or name not in bones:raise ValueError('Invalid skeleton ancestry')
        seen.add(name)
        if name in MAPPING:return ae.BONES.index(MAPPING[name])
        name=bones[name].get('parent')
    return 0

def build(obj,skeleton,weightfile):
    raw,faces=read_obj(obj);sk=json.loads(Path(skeleton).read_text());wf=json.loads(Path(weightfile).read_text())
    if sk.get('license')!='CC0' or wf.get('license')!='CC0':raise ValueError('Expected CC0 rig and weights')
    bones=sk['bones'];joints=sk['joints'];used,remap=np.unique(faces,return_inverse=True)
    if len(used)!=13380:raise ValueError('Unexpected visible body vertex count')
    # MakeHuman coordinates are X, up Y, front Z, in decimeters.
    points=raw[:,[0,2,1]].copy();points[:,1]*=-1;points*=.1
    origin=np.array([0.,0.,points[used,2].min()]);points-=origin
    def head(name):
        ids=np.asarray(joints[bones[name]['head']],dtype=int)
        if not len(ids) or ids.min()<0 or ids.max()>=len(points):raise ValueError('Invalid joint indices')
        return points[ids].mean(0)
    rest=[]
    for suffix in ('R','L'):
        a,b,c=[head(n+'.'+suffix) for n in ('upperarm01','lowerarm01','wrist')]
        rest.extend(((a,b),(b,c)))
    for suffix in ('R','L'):
        a,b,c=[head(n+'.'+suffix) for n in ('upperleg01','lowerleg01','foot')]
        rest.extend(((a,b),(b,c)))
    weights=np.zeros((len(points),len(ae.BONES)))
    for name,entries in wf['weights'].items():
        target=group_for(name,bones)
        for idx,value in entries:
            if not isinstance(idx,int) or not 0<=idx<len(points) or not np.isfinite(value) or value<0:raise ValueError('Invalid source weight')
            weights[idx,target]+=value
    weights=weights[used];totals=weights.sum(axis=1)
    if (totals<=0).any():raise ValueError('Unweighted body vertex')
    weights/=totals[:,None]
    # Neutral opaque training-suit tint only; no skin textures or garments.
    # Uniform coverage avoids displaying the base mesh as an unclothed person.
    colors=np.tile(np.array([72,102,125],dtype=np.uint8),(len(used),1))
    return ae.validate(points[used],remap.reshape(faces.shape),weights,np.array(rest),colors)

def convert(obj,skeleton,weightfile,out):
    asset=build(obj,skeleton,weightfile);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    p=out/'mesh.npz';np.savez_compressed(p,**asset)
    metadata=dict(format='anato-motion-mesh-1',bones=list(ae.BONES),axes='X-right,Y-back,Z-up',
                  source=SOURCE,author='MakeHuman Community / Data Collection AB, Joel Palmius, Jonas Hauquier',
                  license='CC0-1.0',sha256=ae.digest(p),upstream_revision=REVISION,
                  source_sha256={Path(x).name:ae.digest(x) for x in (obj,skeleton,weightfile)},
                  limitations=['Body mesh only; helper eyes, hair and clothing omitted.',
                               'Uniform preview tint, not textured skin or modeled clothing.',
                               'Reduced nine-group skinning; hand, face, feet and spine articulation not retained.'])
    (out/'asset.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return asset

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('obj');p.add_argument('skeleton');p.add_argument('weights');p.add_argument('output');a=p.parse_args()
    x=convert(a.obj,a.skeleton,a.weights,a.output);print('Body vertices:',len(x['vertices']),'triangles:',len(x['faces']))
