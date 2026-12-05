"""Reusable room primitives, material presets and continuous perspective camera.
Scene coordinates are meters; no collision solver or physical light transport.
"""
import math
import numpy as np
from rig_engine import ease5
DURATION=12.
MATERIALS={'wall':(.73,.76,.74),'accent':(.105,.24,.27),'wood':(.53,.34,.20),'wood2':(.58,.39,.24),'metal':(.13,.17,.19),'white':(.87,.89,.86),'glass':(.48,.69,.77),'screen':(.035,.095,.12),'mint':(.27,.78,.68),'green':(.20,.43,.26),'green2':(.31,.54,.30),'pot':(.82,.73,.61),'rug':(.31,.39,.40),'paper':(.88,.86,.79),'light':(.96,.92,.80)}

def room():
    items=[]
    def add(name,center,size,mat,kind='box',angle=0):items.append(dict(name=name,center=center,size=size,material=mat,kind=kind,angle=angle))
    add('floor',(0,-.6,-.055),(5.8,7.6,.1),'wood')
    for i in range(17):
        add('floorboard_%02d'%i,(-2.72+i*.34,-.6,-.003),(.337,7.6,.006),'wood' if i%3 else 'wood2')
    add('back_wall',(0,2.05,1.45),(5.8,.12,2.9),'wall');add('right_wall',(2.9,-.60,1.45),(.12,5.3,2.9),'accent')
    add('left_wall',(-2.9,-.60,1.45),(.12,5.3,2.9),'wall');add('ceiling',(0,-.60,2.94),(5.8,5.3,.08),'white')
    add('ceiling_light',(0,-.40,2.875),(1.6,.23,.045),'light')
    add('baseboard',(0,1.97,.045),(5.8,.05,.09),'white')
    add('accent_panel',(-1.18,1.96,1.46),(2.55,.08,2.8),'accent')
    for i in range(11):add('wood_slat_%02d'%i,(-2.55+i*.073,1.88,1.45),(.045,.07,2.8),'wood2')
    # Mounted display, layered frame and graphical bars.
    add('display_frame',(-1.12,1.855,1.63),(1.77,.085,1.04),'metal')
    add('display',(-1.12,1.804,1.63),(1.67,.012,.94),'screen')
    add('display_rule',(-1.12,1.794,1.93),(1.39,.008,.012),'mint')
    for j,h in enumerate((.13,.21,.18,.32,.38,.29)):
        add('chart_%s'%j,(-1.66+.20*j,1.792,1.35+h/2),(.10,.009,h),'mint')
    add('chart_axis',(-1.12,1.79,1.34),(1.31,.009,.012),'white')
    # Bright inset window with opaque stylized outdoor backdrop.
    add('window_frame',(1.32,1.966,1.83),(1.83,.07,1.32),'white')
    add('window_glass',(1.32,1.923,1.83),(1.70,.015,1.19),'glass')
    add('window_horizon',(1.32,1.91,1.45),(1.70,.012,.30),'green2')
    add('window_mullion',(1.32,1.894,1.83),(.045,.035,1.22),'white')
    add('window_cross',(1.32,1.892,1.83),(1.72,.035,.045),'white')
    add('sill',(1.32,1.87,1.16),(1.94,.22,.06),'white')
    # Compact side table with tapered-looking black legs; outside gesture area.
    add('console_top',(1.36,.72,.82),(1.08,.49,.065),'wood2')
    for i,(x,y) in enumerate(((.90,.55),(.90,.89),(1.82,.55),(1.82,.89))):add('console_leg_%d'%i,(x,y,.394),(.045,.045,.788),'metal')
    for j in range(3):add('book_%d'%j,(1.54,.70,.872+j*.035),(.28,.20,.034),('accent','paper','mint')[j],angle=(-5,3,-3)[j])
    add('vase',(1.08,.72,.963),(.13,.13,.22),'pot','cylinder')
    add('plant_pot',(-2.1,.65,.24),(.38,.38,.48),'pot','cylinder')
    add('plant_soil',(-2.1,.65,.48),(.34,.34,.025),'wood','cylinder')
    for i in range(12):
        a=i*2.399963; r=.12+.018*(i%4); z=.63+.038*i
        add('leaf_%02d'%i,(-2.1+r*math.cos(a),.65+r*math.sin(a),z),(.095,.18,.29),'green' if i%2 else 'green2','leaf',math.degrees(a))
    add('rug',(0,-.10,.008),(2.65,2.10,.012),'rug')
    add('rug_edge',(0,-.10,.015),(2.49,1.94,.003),'accent')
    add('rug_inner',(0,-.10,.018),(2.43,1.88,.003),'rug')
    return items

def camera(t):
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid scene time')
    keys=[(0,(1.85,-4.65,1.94),(-.15,.38,1.25),39),(4,(-.45,-4.25,1.83),(-.28,.40,1.30),37),(8,(-1.12,-3.25,1.69),(-.08,.05,1.32),34),(12,(.70,-4.25,1.84),(-.10,.40,1.25),37)]
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]:
            q=ease5((t-a[0])/(b[0]-a[0]));p=(1-q)*np.array(a[1])+q*np.array(b[1]);f=(1-q)*np.array(a[2])+q*np.array(b[2]);return p,f,(1-q)*a[3]+q*b[3]
    raise AssertionError('Invalid camera track')

def validate(items):
    seen=set()
    for item in items:
        if item['name'] in seen or item['kind'] not in ('box','cylinder','leaf') or item['material'] not in MATERIALS:raise ValueError('Invalid scene item')
        seen.add(item['name']);a=np.asarray(item['center']);b=np.asarray(item['size'])
        if a.shape!=(3,) or b.shape!=(3,) or not np.isfinite(a).all() or not np.isfinite(b).all() or (b<=0).any():raise ValueError('Invalid geometry')
    return True
