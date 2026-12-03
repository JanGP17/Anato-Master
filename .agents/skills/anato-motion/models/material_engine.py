"""Opt-in procedural surface shading for the existing VTK character meshes.
No images, UV assets or new geometry. Coordinates are mesh-local; regenerated
meshes can exhibit texture sliding. This is artistic Phong shading, not PBR.
"""
MATERIALS = {
    'skin': (.39,.69,.11,42), 'hair': (.23,.76,.27,52),
    'fabric': (.27,.76,.035,15), 'knit': (.26,.76,.035,14),
    'shoe': (.24,.77,.16,36), 'rubber': (.26,.74,.035,16),
}

# Local coordinates keep surface detail attached to rigidly transformed actors.
# Derivative-based attenuation reduces aliasing in tiny patterns.
PATTERNS = {
    'skin': 'float pat = 0.005 * amWave(92.0*(p.x+p.z*0.36)) * amWave(81.0*(p.y-p.z*0.21));',
    'hair': 'float pat = 0.105 * amWave(83.0*p.x + 18.0*p.y + 17.0*sin(3.5*p.z+2.1*p.y)) + 0.026*amWave(17.0*p.x+8.0*p.z);',
    'fabric': 'float pat = 0.031 * amWave(112.0*p.x+61.0*p.y)*amWave(126.0*p.z+36.0*p.y) + 0.009*amWave(21.0*p.x-15.0*p.z);',
    'knit': 'float pat = 0.063 * amWave(90.0*p.x+32.0*p.y)* (0.65+0.35*amWave(104.0*p.z));',
    'shoe': 'float pat = 0.047 * amWave(99.0*p.x+41.0*p.y)*amWave(108.0*p.z+53.0*p.y);',
    'rubber': 'float pat = 0.035 * amWave(85.0*p.z+11.0*p.y);',
}


def category(color, palette):
    """Exact palette matches only; preserve eyes, lips, small accents."""
    c=tuple(color)
    for name,kind in [('skin','skin'),('hair','hair'),('jacket','fabric'),('pants','fabric'),('shirt','fabric'),('cuffs','knit')]:
        if c == tuple(palette[name]): return kind
    if c == (.12,.17,.22): return 'shoe'
    if c == (.72,.73,.70): return 'rubber'
    return None


def apply(actor, kind):
    if kind not in MATERIALS: raise ValueError('Unknown material')
    prop=actor.GetProperty()
    amb,diff,spec,power=MATERIALS[kind]
    prop.SetAmbient(amb);prop.SetDiffuse(diff);prop.SetSpecular(spec);prop.SetSpecularPower(power)
    shader=actor.GetShaderProperty()
    shader.AddVertexShaderReplacement('//VTK::PositionVC::Dec',True,'//VTK::PositionVC::Dec\nout vec3 amLocal;\n',False)
    shader.AddVertexShaderReplacement('//VTK::PositionVC::Impl',True,'//VTK::PositionVC::Impl\namLocal = vertexMC.xyz;\n',False)
    shader.AddFragmentShaderReplacement('//VTK::Color::Dec',True,'//VTK::Color::Dec\nin vec3 amLocal;\nfloat amWave(float x) { return sin(x)*(1.0-smoothstep(0.65,2.5,fwidth(x))); }\n',False)
    shader.AddFragmentShaderReplacement('//VTK::Color::Impl',True,'//VTK::Color::Impl\nvec3 p = amLocal;\n'+PATTERNS[kind]+'\ndiffuseColor *= (1.0+pat);\nambientColor *= (1.0+pat);\n',False)


def studio_lights(renderer):
    """Three-point lighting, only for an isolated character renderer."""
    import vtk
    renderer.AutomaticLightCreationOff();renderer.RemoveAllLights()
    for pos,color,intensity in [((-3.5,-6,8.5),(1,.96,.92),.88),((4,-4,5),(.88,.94,1),.48),((1,3.5,7),(1,.95,.88),.82)]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,2.8);light.SetColor(*color);light.SetIntensity(intensity);renderer.AddLight(light)
