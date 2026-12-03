"""Opt-in procedural character morphs. Artistic variants, not anthropometry."""
from dataclasses import dataclass
from math import exp, sin

@dataclass(frozen=True)
class Morph:
    body: tuple
    head: tuple
    jaw: float
    nose: float
    hair: str
    glasses: bool = False

MORPHS = {
    'standard': Morph((1.,1.,1.),(1.,1.,1.),0.,0.,'swept'),
    'slender': Morph((.84,.88,1.06),(.96,.94,1.03),-.09,-.023,'crop'),
    'athletic': Morph((1.13,1.08,1.04),(1.035,1.,.96),.11,.012,'crop'),
    'older': Morph((1.08,1.12,.94),(.98,1.015,1.035),-.045,.020,'sidepart',True),
}
SUPPORTED_ACTIONS = ('idle','explain','present','walk','limp','point')

def morph(name):
    if not isinstance(name,str) or name not in MORPHS:
        raise ValueError('Unknown morphology')
    return MORPHS[name]

def face_variant(point,a,m):
    x,y,z=point
    x*=1+m.jaw*exp(-((z+.35)/.27)**2)
    y-=m.nose*max(0.,-sin(a))**4*exp(-(x/.16)**2-((z+.025)/.21)**2)
    return x,y,z

def scaled_point(point,m,ground=-.206):
    x,y,z=point; sx,sy,sz=m.body
    return x*sx,y*sy,ground+(z-ground)*sz

def validate(name, detail, action):
    m=morph(name)
    if name!='standard' and (detail!='tailored' or action not in SUPPORTED_ACTIONS):
        raise ValueError('Nonstandard morphs require tailored detail and supported standalone motion')
    return m
