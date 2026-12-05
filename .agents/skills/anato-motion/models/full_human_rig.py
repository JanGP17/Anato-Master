"""Hierarchical CC0 MakeHuman rig. All original skin groups retained.
Procedural body/hand preview, not mocap or contact physics.
"""
import json, math
from pathlib import Path
import numpy as np
import rig_engine as ik
from asset_engine import swing
DURATION=12.

def unit(v):
    n=np.linalg.norm(v)
    if n<1e-10: raise ValueError('Zero direction')
    return v/n

def rotation(axis, angle):
    x,y,z=unit(np.asarray(axis,float));K=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    return np.eye(3)+math.sin(angle)*K+(1-math.cos(angle))*(K@K)

def load(folder):
    folder=Path(folder);sk=json.loads((folder/'default.mhskel').read_text());weights=json.loads((folder/'default_weights.mhw').read_text())
    if sk['license']!='CC0' or weights['license']!='CC0':raise ValueError('Unexpected source license')
    v=[];faces=[];group=''
    for line in (folder/'base.obj').read_text().splitlines():
        f=line.split()
        if not f:continue
        if f[0]=='v':v.append(list(map(float,f[1:4])))
        elif f[0]=='g':group=' '.join(f[1:])
        elif f[0]=='f' and group=='body':
            idx=[int(x.split('/')[0])-1 for x in f[1:]];faces.extend((idx[0],idx[i],idx[i+1]) for i in range(1,len(idx)-1))
    raw=np.array(v)[:,[0,2,1]]*.1;raw[:,1]*=-1
    used,faces=np.unique(np.array(faces),return_inverse=True);faces=faces.reshape(-1,3);raw[:,2]-=raw[used,2].min()
    if raw.shape!=(19158,3) or len(used)!=13380 or faces.shape!=(26756,3):raise ValueError('Unexpected topology')
    names=[];pending=dict(sk['bones'])
    while pending:
        before=len(pending)
        for name,b in list(pending.items()):
            if b['parent'] is None or b['parent'] in names:names.append(name);del pending[name]
        if len(pending)==before:raise ValueError('Invalid hierarchy')
    ix={n:i for i,n in enumerate(names)};parents=[];head=[];tail=[]
    for name in names:
        b=sk['bones'][name];parents.append(-1 if b['parent'] is None else ix[b['parent']]);head.append(raw[sk['joints'][b['head']]].mean(0));tail.append(raw[sk['joints'][b['tail']]].mean(0))
    w=np.zeros((len(raw),len(names)))
    for name,entries in weights['weights'].items():
        for j,a in entries:w[j,ix[name]]+=a
    w=w[used];total=w.sum(1)
    if (total<=0).any() or not np.isfinite(w).all() or (w<0).any():raise ValueError('Invalid weights')
    w/=total[:,None];head=np.array(head);tail=np.array(tail)
    # Sparse exact influences; no truncation or nine-group reduction.
    vi,bi=np.nonzero(w);wv=w[vi,bi];sp=[(np.where(w[:,i]>0)[0],w[w[:,i]>0,i]) for i in range(len(names))]
    return dict(vertices=raw[used],faces=faces,names=names,ix=ix,parent=parents,head=head,tail=tail,weights=w,sparse=sp,source_groups=len(weights['weights']))

# Time, wrist targets relative to the rest shoulder, curl per finger, head yaw.
# Thumb, index, middle, ring, little: 0=open, 1=closed.
KEYS=[(0,(0,0,0),(0,0,0),(0,0,0,0,0),(0,0,0,0,0),0),
      (1.5,(.12,-.20,-.19),(-.12,-.19,-.23),(.15,.12,.16,.20,.22),(.15,.12,.16,.20,.22),.10),
      (3.2,(.17,-.28,-.04),(-.15,-.23,-.10),(.12,.06,.12,.16,.2),(.2,.12,.18,.22,.25),-.12),
      (4.7,(.24,-.23,.05),(-.13,-.19,-.23),(.35,.0,.64,.70,.74),(.18,.2,.25,.28,.3),.23),
      (6.3,(.26,-.23,.05),(-.13,-.19,-.23),(.35,0,.64,.70,.74),(.18,.2,.25,.28,.3),.25),
      (8,(.12,-.28,-.08),(-.17,-.27,-.08),(.14,.10,.17,.22,.25),(.12,.08,.15,.2,.25),-.12),
      (9.6,(.13,-.20,-.20),(-.14,-.18,-.19),(.38,.46,.55,.61,.65),(.38,.46,.55,.61,.65),.08),
      (12,(0,0,0),(0,0,0),(0,0,0,0,0),(0,0,0,0,0),0)]

def controls(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
    for a,b in zip(KEYS,KEYS[1:]):
        if t<=b[0]:
            q=ik.ease5((t-a[0])/(b[0]-a[0]));return [(1-q)*np.asarray(x)+q*np.asarray(y) for x,y in zip(a[1:],b[1:])]
    return [np.asarray(v) for v in KEYS[-1][1:]]

def transforms(asset,t,fingers=True):
    targetL,targetR,curlL,curlR,look=controls(t);ix=asset['ix'];h=asset['head'];names=asset['names'];n=len(names);R=np.repeat(np.eye(3)[None],n,axis=0);d=np.zeros((n,3));local={};aim={};wrist_aim={};shoulder_frame={}
    env=ik.ease5(t/1.2)*ik.ease5((DURATION-t)/1.2)
    for name,factor in [('spine04',.25),('spine03',.3),('spine02',.25),('spine01',.2)]:
        local[name]=rotation([0,0,1],float(look)*factor*.55)@rotation([0,1,0],.024*env*math.sin(t*1.3)*factor)
    for name in ('neck01','neck02','neck03','head'):
        local[name]=rotation([0,0,1],float(look)*.22)@rotation([1,0,0],.045*env*math.sin(t*2)*.25)
    # Shoulder motion precedes arm targets; upper and lower arm lengths use native joints.
    for suffix,sign,offset,curl in [('L',1,targetL,curlL),('R',-1,targetR,curlR)]:
        A='upperarm01.'+suffix;B='lowerarm01.'+suffix;C='wrist.'+suffix
        a,b,c=[h[ix[k]] for k in (A,B,C)];local['clavicle.'+suffix]=rotation([0,1,0],-sign*.035*env)
        pointing=ik.ease5((t-3.8)/.9)*ik.ease5((7.2-t)/.9) if suffix=='L' else 0.
        amount=ik.ease5(t/1.5)*ik.ease5((DURATION-t)/2.4)
        goal=(1-amount)*(c-a)+amount*offset
        pole=b-a-(c-a)*np.dot(b-a,c-a)/np.dot(c-a,c-a)
        # A modest outward/downward bias keeps elbows out of the torso.
        pole=unit(pole)+amount*np.array([sign*.25,.15,-.4])
        points=ik.solve_chain(a,a+goal,pole,np.linalg.norm(b-a),np.linalg.norm(c-b))['points']
        aim[A]=(b-a,points[1]-points[0]);aim[B]=(c-b,points[2]-points[1])
        # Palm curl axis is defined by the original knuckle plane, mirrored per hand.
        index=h[ix['finger2-1.'+suffix]];little=h[ix['finger5-1.'+suffix]];forward=unit((index+little)/2-c)
        normal=-unit(np.cross(forward,little-index))*sign
        if pointing>0:
            first=ix['finger2-1.'+suffix]; direction=unit(asset['tail'][first]-h[first]);wrist_aim[C]=(direction,unit(np.array([.78,-.60,.12])),pointing*.48)
        if fingers:
            for f in range(1,6):
                for j,ratio in ((1,.78),(2,1.05),(3,.75)):
                    name=f'finger{f}-{j}.{suffix}';k=ix[name];direction=unit(asset['tail'][k]-h[k]);axis=np.cross(direction,normal)
                    if np.linalg.norm(axis)>1e-7:local[name]=rotation(axis,float(curl[f-1])*ratio)
                    if f==2 and j>1 and pointing>0:
                        parent=ix[f'finger2-{j-1}.{suffix}'];prior=unit(asset['tail'][parent]-h[parent]);local[name]=swing(direction,unit((1-pointing)*direction+pointing*prior))
        local[C]=rotation(unit(c-b),sign*.12*env*math.sin(t*1.2))
    for i,name in enumerate(names):
        p=asset['parent'][i];P=np.eye(3) if p<0 else R[p];q=np.zeros(3) if p<0 else d[p]
        L=local.get(name,np.eye(3))
        if name in aim:
            a,b=aim[name];suffix=name[-1]
            if name.startswith('upper'):
                shoulder_frame[suffix]=P;G=P@swing(a,b)
            else:G=swing(P@a,shoulder_frame[suffix]@b)@P
        elif name in wrist_aim:
            a,b,qw=wrist_aim[name];old=P@a;desired=unit((1-qw)*old+qw*b);G=swing(old,desired)@P
        else:G=P@L
        pivot=P@h[i]+q;R[i]=G;d[i]=pivot-G@h[i]
    return R,d

def deform(asset,t,fingers=True):
    R,d=transforms(asset,t,fingers);v=asset['vertices'];out=np.zeros_like(v)
    for i,(ids,w) in enumerate(asset['sparse']):
        if len(ids):out[ids]+=w[:,None]*(v[ids]@R[i].T+d[i])
    return out
