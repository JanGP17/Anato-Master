"""Registered qualitative knee window; no segmented skin or patient-specific geometry."""
import numpy as np
import functional_tissue as ft
import fiber_engine as fe
from cinematic_engine import registration
from anatomy_engine import ease,PIVOT

def state(t):
    s=ft.state(t); p=fe.person_state(t)
    h,k,a=map(np.asarray,p['legs'][1]); m,bend=registration(h,k,a)
    # Fit longitudinal extent to the stylized limb, preserve anatomical pivot.
    m[:3,:3]*=.84; m[:3,3]=k-m[:3,:3]@PIVOT
    q=ease((t-.5)/1.1)*(1-ease((t-4.7)/1.1))
    zoom=ease((t-.25)/1.5)*(1-ease((t-4.8)/1.1))
    return dict(pose=p,matrix=m,knee=k,angle=bend,activation=s['activation'],reveal=q,zoom=zoom)

def split_mesh(poly,knee):
    import vtk
    # Elliptical anterior window in leg-local coordinates. The posterior shell stays opaque.
    x,y,z=knee+np.array([0,-.22,.055]);r=(.39,.39,.64)
    a,b,c=[1/v**2 for v in r];quad=vtk.vtkQuadric();quad.SetCoefficients(a,b,c,0,0,0,-2*a*x,-2*b*y,-2*c*z,a*x*x+b*y*y+c*z*z-1)
    clip=vtk.vtkClipPolyData();clip.SetInputData(poly);clip.SetClipFunction(quad);clip.GenerateClippedOutputOn();clip.Update()
    out=[]
    for v in (clip.GetOutput(),clip.GetClippedOutput()):
        clean=vtk.vtkCleanPolyData();clean.SetInputData(v);clean.Update();p=vtk.vtkPolyData();p.DeepCopy(clean.GetOutput());out.append(p)
    return out
