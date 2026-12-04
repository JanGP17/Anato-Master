"""Qualitative, reversible layer visibility for the registered v0.24 knee window."""
import math
from collections.abc import Mapping
import numpy as np

DURATION = 12.0
LAYERS = ("skin", "subcutaneous", "muscle", "connective", "bone")
KEYFRAMES = ((0,0),(2.8,0),(3.4,1),(4.0,1),(4.6,2),(5.2,2),
             (5.8,3),(6.4,3),(7.0,4),(8.2,4),(10.5,0),(12,0))
LABELS = dict(zip(LAYERS, ("Piel (esquemática)", "Tejido subcutáneo (esquemático)",
                            "Músculo y fibras", "Tendones, ligamentos y meniscos", "Huesos")))
GROUPS = {"muscle": ("distal_quadriceps",),
          "connective": ("medial_meniscus","lateral_meniscus","acl","pcl",
                         "mcl","lcl","quadriceps_tendon","patellar_ligament"),
          "bone": ("femur","tibia","fibula","patella")}

def _unit(value):
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Opacity must be finite and in [0,1]")
    return value

def smooth(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)

def depth(t):
    if not math.isfinite(t) or not 0 <= t <= DURATION:
        raise ValueError("Time outside layer timeline")
    for (a,x),(b,y) in zip(KEYFRAMES, KEYFRAMES[1:]):
        if t <= b:
            return x + (y-x)*smooth((t-a)/(b-a))
    return 0.

def layer_opacity(t, envelope, overrides=None):
    """Adjacent-layer crossfades; optional independent per-layer opacity.
    All layers vanish when the garment window closes, including overrides.
    """
    d = depth(t)
    envelope = _unit(envelope)
    values = {name:max(0.,1-abs(d-i)) for i,name in enumerate(LAYERS)}
    if overrides is not None:
        if not isinstance(overrides, Mapping):
            raise ValueError("Overrides must be a mapping")
        for name,value in overrides.items():
            if name not in values:
                raise ValueError("Unknown layer: "+str(name))
            values[name] = _unit(value)
    return {name:envelope*value for name,value in values.items()}

def state(t, overrides=None):
    import local_reveal as local
    d=depth(t)
    s=local.state(t/2)
    return dict(s, depth=d, layer_opacity=layer_opacity(t,s["reveal"],overrides))

def surface_proxy(poly, inset):
    """Offset a clipped moving garment patch inward along anterior-posterior Y.
    Open surface only: not a segmented skin or adipose mesh or tissue thickness.
    """
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy, numpy_to_vtk
    if not math.isfinite(inset) or not 0 < inset <= .15:
        raise ValueError("Invalid proxy inset")
    result=vtk.vtkPolyData()
    result.DeepCopy(poly)
    if result.GetNumberOfPoints():
        points=vtk_to_numpy(result.GetPoints().GetData()).copy()
        points[:,1]+=inset
        vtk_points=vtk.vtkPoints()
        vtk_points.SetData(numpy_to_vtk(points,deep=True))
        result.SetPoints(vtk_points)
        result.Modified()
    return result

def apply_visibility(groups, opacities):
    """Apply after pose updates; preserve previously hidden replacement actors."""
    if set(groups)!=set(LAYERS) or set(opacities)!=set(LAYERS):
        raise ValueError("Incomplete layer groups")
    seen=set()
    for name,actors in groups.items():
        for actor in actors:
            key=actor.GetAddressAsString("")
            if key in seen:
                raise ValueError("Actor registered to multiple layers")
            seen.add(key)
            opacity=_unit(opacities[name])
            actor.GetProperty().SetOpacity(opacity)
            actor.SetVisibility(opacity>1e-5)
