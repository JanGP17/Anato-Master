"""v0.27: reversible exploded-view teaching window, not surgical dissection."""
import math
import numpy as np
import surface_engine as surface
import local_reveal
from layer_reveal import smooth, _unit

DURATION=16.
LAYERS=surface.LAYERS
LABELS=surface.LABELS
GROUPS=surface.GROUPS
DEPTHS=surface.DEPTHS
SUPERFICIAL=('skin','subcutaneous','fascia')
KEYFRAMES=((0,0),(2,0),(5,3),(9,5),(11,5),(14,0),(16,0))

def depth(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid time')
    for (a,x),(b,y) in zip(KEYFRAMES,KEYFRAMES[1:]):
        if t<=b:return x+(y-x)*smooth((t-a)/(b-a))
    return 0.

def state(t,overrides=None):
    d=depth(t);s=local_reveal.state(t*6/DURATION);q=s['reveal']
    separation={n:smooth(d-i) for i,n in enumerate(SUPERFICIAL)}
    # Staggered whole-shell offsets in world coordinates, preserving the original patch.
    offsets={n:np.array([(.92-.29*i)*v,-.18*v,.12*v]) for i,(n,v) in enumerate(separation.items())}
    opacity={n:q*(1-.18*v) for n,v in separation.items()}
    opacity.update(muscle=q*smooth(d-2)*(1-.75*smooth(d-4)),
                   connective=q*smooth(d-3)*(1-.42*smooth(d-4)),
                   bone=q*smooth(d-4))
    if overrides is not None:
        for n,v in overrides.items():
            if n not in opacity:raise ValueError('Unknown layer: '+str(n))
            opacity[n]=q*_unit(v)
    return dict(s,depth=d,layer_opacity=opacity,offsets=offsets,window=.65+.35*smooth(d/3))

def split_mesh(poly,knee,aperture):
    """Ellipsoid cut grows continuously; the surrounding garment stays in place."""
    import vtk
    aperture=_unit(aperture)
    if aperture<.6:raise ValueError('Aperture too small')
    x,y,z=np.asarray(knee)+np.array([0,-.22,.055]);a,b,c=[1/v**2 for v in (.39*aperture,.39,.64*aperture)]
    quad=vtk.vtkQuadric();quad.SetCoefficients(a,b,c,0,0,0,-2*a*x,-2*b*y,-2*c*z,a*x*x+b*y*y+c*z*z-1)
    clip=vtk.vtkClipPolyData();clip.SetInputData(poly);clip.SetClipFunction(quad);clip.GenerateClippedOutputOn();clip.Update()
    result=[]
    for mesh in (clip.GetOutput(),clip.GetClippedOutput()):
        clean=vtk.vtkCleanPolyData();clean.SetInputData(mesh);clean.Update();out=vtk.vtkPolyData();out.DeepCopy(clean.GetOutput());result.append(out)
    return result

prepare_patch=surface.prepare_patch
tissue_shell=surface.tissue_shell
apply_visibility=surface.apply_visibility
