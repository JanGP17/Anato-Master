"""Deterministic PBR parameters and procedural surface textures for native VTK rendering."""
import numpy as np
MATERIALS={'skin':(0.,.66),'shirt':(0.,.88),'pants':(0.,.83),'hair':(0.,.52),'shoes':(0.,.59),'eye':(0.,.28),'wall':(0.,.92),'accent':(0.,.75),'wood':(0.,.53),'wood2':(0.,.60),'metal':(.82,.34),'white':(0.,.78),'glass':(0.,.23),'screen':(0.,.32),'mint':(0.,.68),'green':(0.,.71),'green2':(0.,.76),'pot':(0.,.46),'rug':(0.,.95),'paper':(0.,.93),'light':(0.,.45)}

def texture(kind,size=256):
    if not isinstance(size,int) or not 16<=size<=2048:raise ValueError('Invalid texture size')
    if kind not in ('wood','wood2','rug','wall','accent'):raise ValueError('Unknown texture')
    y,x=np.meshgrid(np.arange(size)/size,np.arange(size)/size,indexing='ij');r=np.random.default_rng(38);noise=r.standard_normal((size,size))
    if kind.startswith('wood'):
        u=2*np.pi*(12*x+.29*np.sin(2*np.pi*y)+.14*np.sin(6*np.pi*y+2*np.pi*x));a=.83+.08*np.sin(u)+.035*np.cos(3*u)+.016*noise
    elif kind=='rug':a=.82+.07*np.sin(2*np.pi*64*x)*np.cos(2*np.pi*64*y)+.03*noise
    else:a=.94+.015*np.sin(2*np.pi*24*x)*np.cos(2*np.pi*21*y)+.015*noise
    return np.repeat(np.rint(np.clip(a,.55,1)*255).astype(np.uint8)[...,None],3,axis=2)

def environment(size=128):
    """Procedural equirectangular linear-light studio map, not a photographed HDRI."""
    h=size//2;y,x=np.meshgrid((np.arange(h)+.5)/h,(np.arange(size)+.5)/size,indexing='ij')
    base=np.broadcast_to(np.array([.19,.21,.24]),(h,size,3)).copy();base*= (.65+.65*np.sin(np.pi*y))[...,None]
    for cx,cy,sx,sy,col in ((.24,.31,.075,.15,(.64,.55,.44)),(.75,.38,.08,.18,(.35,.46,.62))):
        dx=np.minimum(abs(x-cx),1-abs(x-cx));g=np.exp(-.5*((dx/sx)**2+((y-cy)/sy)**2));base+=g[...,None]*col
    return np.clip(base,0,1).astype(np.float32)

def vertex_detail(vertices,colors,kind):
    x,y,z=np.asarray(vertices).T
    if kind=='skin':delta=(1.9*np.sin(391*x+129*z)*np.cos(257*y-185*z)+1.5*np.sin(71*x+97*z))
    elif kind in ('shirt','pants'):delta=3.8*np.cos(335*x)*np.sin(348*z)+2.5*np.sin(31*z+22*y)
    elif kind=='hair':delta=4*np.sin(220*x+55*z+11*np.cos(26*y))
    else:delta=np.zeros(len(x))
    return np.clip(np.asarray(colors,dtype=float)+delta[:,None],0,255).astype(np.uint8)
