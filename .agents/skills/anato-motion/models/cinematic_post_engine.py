"""Shot scheduling, depth-based post processing, grading and bounded temporal blend."""
import math
import numpy as np
import cv2
from rig_engine import ease5
DURATION=6.; FPS=24
RESOLUTIONS={'fhd':(1920,1080),'4k':(3840,2160)}
SHOTS=(('Plano general',0.,2.,(.85,-4.15,1.8),(.2,-3.65,1.72),(0,.12,1.12),37,0.45),('Plano medio',2.,4.,(-.65,-2.75,1.65),(-.38,-2.45,1.60),(0,-.02,1.32),34,1.0),('Primer plano',4.,6.,(.32,-1.65,1.61),(.15,-1.46,1.60),(0,-.055,1.53),26,1.35))

def shot(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid shot time')
    i=min(int(t//2),2);name,a,b,p,q,f,angle,aperture=SHOTS[i];u=float(np.clip(ease5((t-a)/(b-a)),0,1));position=(1-u)*np.array(p)+u*np.array(q);target=np.asarray(f,float)
    return dict(index=i,name=name,position=position,target=target,angle=angle,focus=float(np.linalg.norm(target-position)),aperture=aperture)

def linear_depth(z,near,far):
    if not 0<near<far:raise ValueError('Invalid clipping range')
    z=np.clip(np.asarray(z,np.float32),0,1);return near*far/(far-z*(far-near))

def defocus(rgb,depth,focus,aperture):
    """Depth-weighted blur outside focal plane; image-space approximation, not optical bokeh."""
    if rgb.shape[:2]!=depth.shape or focus<=0 or aperture<0:raise ValueError('Invalid focal data')
    if aperture==0:return rgb.copy()
    h,w=depth.shape;distance=abs(depth-focus)/np.maximum(depth,.1);weight=np.clip((distance-.045)*aperture*2.4,0,1).astype(np.float32)
    size=(max(1,w//3),max(1,h//3));m=cv2.resize(weight,size,interpolation=cv2.INTER_AREA);c=cv2.resize(rgb.astype(np.float32)*weight[...,None],size,interpolation=cv2.INTER_AREA)
    sigma=max(.6,3.6*aperture*w/1920);num=cv2.GaussianBlur(c,(0,0),sigma);den=cv2.GaussianBlur(m,(0,0),sigma);blur=cv2.resize(num/np.maximum(den[...,None],1e-5),(w,h),interpolation=cv2.INTER_LINEAR)
    return np.clip(rgb*(1-weight[...,None])+blur*weight[...,None],0,255).astype(np.uint8)

def grade(rgb):
    """Restrained warm highlights, cooler shadows, film-like contrast."""
    x=np.asarray(rgb,dtype=np.float32)/255.;l=x@np.array([.2126,.7152,.0722],np.float32)
    y=np.clip((x-.5)*1.07+.5,0,1);y=l[...,None]+(y-l[...,None])*.94
    y+=((1-l)**2)[...,None]*np.array([-.010,.007,.022],np.float32);y+=(l**2)[...,None]*np.array([.021,.008,-.012],np.float32)
    return np.rint(np.clip(y,0,1)*255).astype(np.uint8)

class TemporalBlend:
    """Conservative previous-frame blend; resets at shot cuts. Not velocity-vector blur."""
    def __init__(self,amount=.10):
        if not 0<=amount<=.25:raise ValueError('Invalid blend amount')
        self.amount=amount;self.previous=None;self.index=None
    def apply(self,rgb,index):
        if self.previous is None or self.index!=index:out=rgb.copy()
        else:out=cv2.addWeighted(rgb,1-self.amount,self.previous,self.amount,0)
        self.previous=rgb.copy();self.index=index;return out
