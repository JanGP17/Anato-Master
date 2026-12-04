"""v0.30: licensed mesh interchange and eight-segment linear blend skinning."""
import hashlib,json
from pathlib import Path
import numpy as np
import rig_engine as rig
import composition_engine as motion

BONES=('core','left_upper_arm','left_forearm','right_upper_arm','right_forearm',
       'left_thigh','left_shin','right_thigh','right_shin')
CHAINS=((1,2,'arms',-1),(3,4,'arms',1),(5,6,'legs',-1),(7,8,'legs',1))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(vertices,faces,weights,rest,colors):
    v,f,w,r,c=map(np.asarray,(vertices,faces,weights,rest,colors));n=len(v)
    if v.shape!=(n,3) or n<3 or not np.isfinite(v).all():raise ValueError('Invalid vertices')
    if f.ndim!=2 or f.shape[1]!=3 or not len(f) or f.dtype.kind not in 'iu' or f.min()<0 or f.max()>=n:raise ValueError('Invalid triangle indices')
    if np.any(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)<1e-10):raise ValueError('Degenerate triangles')
    if w.shape!=(n,9) or not np.isfinite(w).all() or (w<0).any() or not np.allclose(w.sum(1),1,atol=1e-6,rtol=0):raise ValueError('Invalid normalized skin weights')
    if r.shape!=(8,2,3) or not np.isfinite(r).all() or np.any(np.linalg.norm(r[:,1]-r[:,0],axis=1)<1e-5):raise ValueError('Invalid rest bones')
    for a,b,_,_ in CHAINS:
        if not np.allclose(r[a-1,1],r[b-1,0],atol=1e-5,rtol=0):raise ValueError('Disconnected rest chain')
    if c.shape!=(n,3) or c.dtype!=np.uint8:raise ValueError('Expected RGB uint8 vertex colors')
    return dict(vertices=v.astype(float),faces=f.astype(np.int64),weights=w.astype(float),rest=r.astype(float),colors=c.copy())


def load(path,manifest):
    p=Path(path);m=json.loads(Path(manifest).read_text())
    for k in ('source','author','license','sha256'):
        if not isinstance(m.get(k),str) or not m[k].strip():raise ValueError('Missing provenance: '+k)
    if m.get('format')!='anato-motion-mesh-1' or m.get('bones')!=list(BONES) or m.get('axes')!='X-right,Y-back,Z-up':raise ValueError('Unsupported mesh contract')
    if digest(p)!=m['sha256']:raise ValueError('Mesh hash mismatch')
    with np.load(p,allow_pickle=False) as d:
        return validate(*(d[k] for k in ('vertices','faces','weights','rest','colors')))


def swing(a,b):
    """Minimal rotation; axial twist is not represented."""
    a=np.asarray(a,float);b=np.asarray(b,float);a=a/np.linalg.norm(a);b=b/np.linalg.norm(b)
    c=float(np.clip(a@b,-1,1));v=np.cross(a,b)
    sn=float(np.linalg.norm(v))
    if sn<1e-12:
        if c>0:return np.eye(3)
        u=np.cross(a,np.eye(3)[np.argmin(abs(a))]);u/=np.linalg.norm(u);return 2*np.outer(u,u)-np.eye(3)
    x,y,z=v/sn;k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+sn*k+(1-c)*(k@k)


def transforms(asset,t):
    s=motion.sample(t);neutral=motion.sample(0);rest=asset['rest'];rots=[np.eye(3)]*9;offsets=[np.zeros(3)]*9
    scale=np.mean([np.linalg.norm(rest[i,1]-rest[i,0]) for i in (4,5,6,7)])/rig.THIGH
    body=np.array([0,0,-(s['drop']-neutral['drop'])*scale]);offsets[0]=body
    for a,b,kind,side in CHAINS:
        r1,r2=rest[a-1],rest[b-1];p=np.asarray(s[kind][side]);lengths=[np.linalg.norm(r[1]-r[0]) for r in (r1,r2)]
        # Transfer the source segment directions; retain the asset's own proportions.
        start=r1[0]+body;mid=start+(p[1]-p[0])/np.linalg.norm(p[1]-p[0])*lengths[0]
        end=mid+(p[2]-p[1])/np.linalg.norm(p[2]-p[1])*lengths[1]
        for i,r,x,y in ((a,r1,start,mid),(b,r2,mid,end)):
            R=swing(r[1]-r[0],y-x);rots[i]=R;offsets[i]=x-R@r[0]
    return np.asarray(rots),np.asarray(offsets),motion.rotation(s['yaw']),s['world_root']*scale


def deform(asset,t):
    R,d,world,root=transforms(asset,t);v=asset['vertices'];w=asset['weights'];out=np.zeros_like(v)
    for i in range(9):out+=w[:,i,None]*(v@R[i].T+d[i])
    return out@world.T+root
