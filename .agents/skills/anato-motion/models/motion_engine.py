"""Deterministic procedural motion library. Qualitative, not clinical simulation."""
from math import sin, cos, pi, sqrt, floor

ACTIONS = ('walk', 'limp', 'point', 'knee_discomfort')


def ease(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


def knee(hip, ankle, upper=.69, lower=.69):
    """Two-link sagittal IK; fixed segment lengths, knee points forward (-Y)."""
    _, hy, hz = hip; x, ay, az = ankle
    dy, dz = ay-hy, az-hz
    d = sqrt(dy*dy+dz*dz)
    if not abs(upper-lower)+1e-7 < d < upper+lower:
        raise ValueError('Unreachable ankle')
    q = (upper*upper-lower*lower+d*d)/(2*d)
    b = sqrt(max(0.,upper*upper-q*q))
    uy, uz = dy/d, dz/d
    return (x,hy+q*uy+b*uz,hz+q*uz-b*uy)


def sample(action, seconds, time):
    if action not in ACTIONS or seconds <= 0 or not 0 <= time <= seconds:
        raise ValueError('Invalid action or time')
    t = time
    u = t/seconds
    root_y = 0.; drop = 0.; lean = 0.; head_pitch = 0.; discomfort = 0.; pointing = 0.
    feet = {}; arms = {}; phase_info = {}
    if action in ('walk','limp'):
        period = 1.24 if action == 'walk' else 1.54
        speed = .57 if action == 'walk' else .36
        root_y = -speed*t
        drop = .075+.012*cos(4*pi*t/period)
        lean = 3. if action == 'walk' else 6.
        for side in (-1,1):
            phase = t/period+(0. if side==1 else .5)
            cycle = floor(phase); p = phase-cycle
            stance = .62 if action=='walk' else (.52 if side==1 else .72)
            # World-space foot anchor stays fixed throughout stance.
            anchor = -speed*period*(cycle-(0. if side==1 else .5)+stance/2)
            swing = max(0., (p-stance)/(1-stance))
            y = anchor-speed*period*ease(swing)
            z = .02+(.14 if action=='walk' or side<0 else .085)*sin(pi*swing)**2
            feet[side]=(side*.32,y-root_y,z)
            arm = .17*cos(2*pi*p)
            arms[side] = ((side*.57,.015,2.83),(side*.72,arm*.48,2.33),(side*.77,arm*1.45,1.84))
            phase_info[side] = dict(stance=p<stance,phase=p,world_y=y)
    else:
        envelope = ease(u/.22)*(1-ease((u-.80)/.20))
        drop = .045
        if action=='knee_discomfort':
            discomfort=envelope; drop+=.22*envelope; root_y=.13*envelope; lean=42*envelope; head_pitch=9*envelope
        if action=='point': pointing=envelope; lean=2*envelope
        for side in (-1,1):
            feet[side]=(side*.32,-root_y,.02)
            shoulder=(side*.57,.015,2.83)
            elbow=(side*.79,-.025,2.32); wrist=(side*.84,-.10,1.84)
            if action=='point' and side==1:
                elbow=(side*(.79+.26*envelope),-.025-.22*envelope,2.32+.37*envelope)
                wrist=(side*(.84+.68*envelope),-.10-.33*envelope,1.84+.94*envelope)
            if action=='knee_discomfort':
                elbow=(side*(.79-.20*envelope),-.025-.17*envelope,2.32-.06*envelope)
                wrist=(side*(.84-.49*envelope),-.10-.11*envelope,1.84-.34*envelope)
            arms[side]=(shoulder,elbow,wrist)
    legs={}
    for side,ankle in feet.items():
        hip=(side*.32,0.,1.34-drop)
        legs[side]=(hip,knee(hip,ankle),ankle)
    return dict(root_y=root_y,drop=drop,lean=lean,head_pitch=head_pitch,discomfort=discomfort,pointing=pointing,legs=legs,arms=arms,phase=phase_info)
