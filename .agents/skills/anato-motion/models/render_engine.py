"""Offline quality presets for VTK cinematic scenes. Does not change meshes or poses."""
import math

VERSION = '0.9.0-dev'
PRESETS = {
    'preview': {'size': (960,540), 'fxaa': False, 'crf': 17},
    'studio': {'size': (1920,1080), 'fxaa': True, 'crf': 15},
}


def preset(name):
    if not isinstance(name,str) or name not in PRESETS:
        raise ValueError('Unknown render preset')
    return dict(PRESETS[name])


def configure(renderer, window, name='studio'):
    """Tune existing actors, keeping their colors, opacity, transforms and geometry."""
    import vtk
    p=preset(name)
    window.SetSize(*p['size'])
    # Depth peeling requires no MSAA; FXAA is a post-process, not a mesh operation.
    window.SetMultiSamples(0)
    renderer.SetUseFXAA(p['fxaa'])
    if name=='preview': return p
    renderer.SetMaximumNumberOfPeels(60)
    renderer.SetOcclusionRatio(.015)
    renderer.AutomaticLightCreationOff()
    renderer.RemoveAllLights()
    for pos, color, intensity in [((-4,-6,9),(1,.95,.90),.82),((5,-3,5),(.82,.91,1),.50),((1,4,7),(1,.96,.87),.75)]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,2.1);light.SetColor(*color);light.SetIntensity(intensity);renderer.AddLight(light)
    actors=renderer.GetActors(); actors.InitTraversal(); visited=set()
    for _ in range(actors.GetNumberOfItems()):
        a=actors.GetNextActor(); key=a.GetAddressAsString('')
        if key in visited: continue
        visited.add(key); prop=a.GetProperty()
        if not prop.GetLighting(): continue
        prop.SetInterpolationToPhong()
        prop.SetAmbient(.20); prop.SetDiffuse(.78)
        # Keep material-specific shininess, avoid hard plastic reflections.
        prop.SetSpecular(min(.24,prop.GetSpecular()*.82));prop.SetSpecularPower(36)
    return p
