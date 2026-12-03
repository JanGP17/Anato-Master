"""Opt-in deterministic movement refinement, not a physical gait simulation."""
from math import sin, cos, pi, floor, exp, isfinite
from motion_engine import sample, knee
from expression_engine import sample_expression

ACTIONS = ('idle','explain','present','walk','limp','point')

def validate(style, action):
    if style not in ('classic','natural') or (style=='natural' and action not in ACTIONS):
        raise ValueError('Natural style requires a supported standalone action')

def ease5(x):
    x=max(0.,min(1.,x));return x*x*x*(10+x*(-15+6*x))

def sample_motion(action, seconds, t):
    """C2 swing trajectory, fixed leg lengths, articulated pendular arms."""
    if action not in ('walk','limp','point') or not all(isfinite(v) for v in (seconds,t)):
        raise ValueError('Unsupported natural motion')
    s=sample(action,seconds,t)
    if action=='point':
        # Reparameterize the existing gesture, keeping the same end poses.
        return sample(action,seconds,seconds*ease5(t/seconds))
    period=1.24 if action=='walk' else 1.54
    speed=.57 if action=='walk' else .36
    s['drop']=-.015+.010*cos(4*pi*t/period)
    s['lean']=(3. if action=='walk' else 6.)+1.2*sin(4*pi*t/period)
    s['head_pitch']=-1.3*sin(4*pi*t/period+.5)
    for side in (-1,1):
        p=s['phase'][side]['phase']; cycle=floor(t/period+(0. if side==1 else .5))
        stance=.62 if action=='walk' else (.52 if side==1 else .72)
        anchor=-speed*period*(cycle-(0. if side==1 else .5)+stance/2)
        u=max(0.,(p-stance)/(1-stance)); y=anchor-speed*period*ease5(u)
        # sin^4 has zero velocity and acceleration at both ground contacts.
        z=.02+(.14 if action=='walk' or side<0 else .085)*sin(pi*u)**4
        hip=(side*.32,0.,1.34-s['drop']);ank=(side*.32,y-s['root_y'],z)
        s['legs'][side]=(hip,knee(hip,ank),ank);s['phase'][side]['world_y']=y
        # Shoulder and elbow rotate with offset phases; no artificial limb stretch.
        q=2*pi*p; a=.34*cos(q); b=a-.18-.12*cos(q-.55)
        sh=(side*.57,.015,2.83)
        el=(sh[0]+side*.18,sh[1]+.53*sin(a),sh[2]-.53*cos(a))
        wr=(el[0]+side*.055,el[1]+.49*sin(b),el[2]-.49*cos(b))
        s['arms'][side]=(sh,el,wr)
    return s

def secondary(t, action):
    if not isfinite(t):raise ValueError('Invalid time')
    walk=action in ('walk','limp')
    return dict(head_yaw=2.2*sin(2*pi*t/(1.24 if action=='walk' else 1.54)) if walk else 2*sin(1.7*t),
                head_roll=.8*sin(3.1*t),head_pitch=.75*sin(2.4*t),
                finger_relax=.07*sin(2.1*t)+.025*sin(4.3*t))

def expression(name,seconds,t,state=None):
    """Real-time blink instead of stretching blinks with clip duration."""
    e=sample_expression(name,seconds,t,state)
    # Preserve the base expression envelope, replace only the blink component.
    # Recompute aperture from expression channels to avoid division after clamping.
    base=1-.58*e['pain']-.42*e['effort']+.23*e['surprise']
    centers=[.82+2.85*i for i in range(5) if .82+2.85*i<seconds-.10]
    blink=max((exp(-((t-c)/(.065 if t<c else .095))**2) for c in centers),default=0.)
    e['aperture']=max(.035,min(1.23,base*(1-.975*blink)))
    return e
