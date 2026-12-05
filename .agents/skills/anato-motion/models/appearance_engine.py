"""Procedural surface wardrobe and facial detail, on the existing native human rig.
No claim of scanned textures, dynamic cloth, or strand simulation.
"""
import numpy as np
import full_human_rig as rig

PROFILES={
    'studio':dict(skin=(183,132,104),hair=(43,31,24),shirt=(53,104,143),pants=(37,48,64),iris=(74,54,36)),
    'warm':dict(skin=(136,91,68),hair=(32,24,23),shirt=(117,77,64),pants=(44,53,61),iris=(65,45,31)),
}

def normals(v,f):
    n=np.zeros_like(v);q=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3):np.add.at(n,f[:,i],q)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)

def smooth(x):
    u=np.clip(x,0,1);return u*u*(3-2*u)

def build(a,profile='studio'):
    p=PROFILES[profile];v=a['vertices'];f=a['faces'];x,y,z=v.T;n=normals(v,f);m=v[f].mean(1);mx,my,mz=m.T
    # Forearm projection relative to native elbow/wrist: sleeves stop before the hand.
    along=np.zeros(len(v));arm=np.zeros(len(v),bool)
    for s in ('L','R'):
        elbow=a['head'][a['ix']['lowerarm01.'+s]];wrist=a['head'][a['ix']['wrist.'+s]];d=wrist-elbow
        side=x>0 if s=='L' else x<0
        u=(v-elbow)@d/(d@d);along[side]=u[side];arm|=side&(abs(x)>.20)&(z>.83)&(z<1.42)
    # Continuous rest-space scalar boundaries, clipped on the animated mesh.
    # A soft arm gate keeps the central torso covered even when x is large.
    arm_gate=smooth((abs(x)-.20)/.10)*smooth((z-.82)/.12)*smooth((1.44-z)/.08)
    sleeve_limit=.82-along+(1-arm_gate)*2
    neck=1.423+.020*smooth((y+.08)/.09)
    shirtmask=np.minimum.reduce((z-.91,neck-z,sleeve_limit*.12))
    pantsmask=np.minimum(.91-z,z-.105)
    shoemask=.105-z
    clothmask=np.maximum.reduce((shirtmask,pantsmask,shoemask))
    shirt=shirtmask[f].mean(1)>0;pants=pantsmask[f].mean(1)>0;shoes=shoemask[f].mean(1)>0
    cloth=clothmask[f].mean(1)>0
    torso=(abs(mx)<.20)&(mz>.55)&(mz<1.40);assert np.all(cloth[torso])
    # Smooth hairline: short back and sides, raised at the forehead/ears.
    hairline=1.548+.053*smooth((-y-.025)/.105)+.012*np.sin(x*13)+.015*smooth((abs(x)-.061)/.024)
    hairmask=z-hairline;hair=hairmask[f].mean(1)>0
    phase=110*x+15*z+12*np.sin(20*y)
    # Taper the seam toward the exposed skin, preserving a modest cloth offset.
    garment=v+n*(smooth(clothmask/.018)*(.006+.001*np.sin(120*z)*np.sin(90*x)))[:,None]
    # Loosen the front of the shirt subtly around the chest and waist.
    torsofront=smooth((.21-abs(x))/.075)*smooth((-y-.02)/.12)*smooth(shirtmask/.028)
    garment[:,1]-=.012*torsofront
    hairverts=v+n*(smooth(hairmask/.015)*(.003+.0018*np.cos(phase)+.005*smooth((z-1.60)/.065)))[:,None]
    # Fine procedural colour variation, with lips/eyebrows on native face surface.
    noise=np.sin(171*x+45*z)*np.cos(137*y-23*z)*1.7+np.sin(59*x+113*z)*1.3
    skin=np.tile(np.array(p['skin'],float),(len(v),1))+noise[:,None]
    front=smooth((-y-.10)/.028);cheek=np.exp(-((abs(x)-.044)/.025)**2-((z-1.513)/.026)**2)*front
    skin+=cheek[:,None]*[10,-5,-4]
    lip=np.exp(-(x/.027)**6-((z-1.482)/.0068)**2)*front
    skin=skin*(1-.50*lip[:,None])+np.array([133,66,63])*.50*lip[:,None]
    browline=1.565+.004*np.cos((abs(x)-.033)*95)
    brow=np.exp(-((abs(x)-.035)/.023)**6-((z-browline)/.0027)**2)*front
    skin=skin*(1-.82*brow[:,None])+np.array(p['hair'])*.82*brow[:,None]
    skin=np.clip(skin,0,255).astype('uint8')
    def tinted(base,texture):return np.clip(np.asarray(base,float)+texture[:,None],0,255).astype('uint8')
    fabric=2.6*np.sin(240*x)*np.sin(230*z)+2*np.cos(31*z+8*y)
    shirtcol=tinted(p['shirt'],fabric);pantscol=tinted(p['pants'],fabric*.6);shoecol=tinted((25,27,29),fabric*.3);haircol=tinted(p['hair'],6*np.cos(phase)+3*np.cos(phase*2))
    # Ribbed collar/cuff bands and a restrained hem, embedded in fabric colour.
    band=np.maximum.reduce((1-smooth((neck-z)/.021), (1-smooth(sleeve_limit/.15))*arm_gate,1-smooth((z-.91)/.018)))
    shirtcol=np.clip(shirtcol.astype(float)*(1-.20*band[:,None]),0,255).astype('uint8')
    # Face subsets share the same vertex indices and original skin weights.
    layers=[dict(name='skin',rest=v,faces=f,colors=skin,mask=-clothmask),dict(name='shirt',rest=garment,faces=f,colors=shirtcol,mask=shirtmask),dict(name='pants',rest=garment,faces=f,colors=pantscol,mask=pantsmask),dict(name='shoes',rest=garment,faces=f,colors=shoecol,mask=shoemask),dict(name='hair',rest=hairverts,faces=f,colors=haircol,mask=hairmask)]
    return dict(layers=layers,profile=profile,iris=p['iris'],cloth=cloth,hair=hair,clothmask=clothmask)

def deform(a,v,R,d):
    out=np.zeros_like(v)
    for i,(ids,w) in enumerate(a['sparse']):
        if len(ids):out[ids]+=w[:,None]*(v[ids]@R[i].T+d[i])
    return out
