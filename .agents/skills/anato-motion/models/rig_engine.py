"""General-purpose two-link IK and continuous control tracks; no renderer dependency."""
import math
import numpy as np

DURATION=6.
UPPER_ARM=.56
FOREARM=.50
THIGH=SHIN=.69
SIDES=(-1,1)


def vec(value):
    a=np.asarray(value,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all():
        raise ValueError('Expected finite 3D point')
    return a


def solve_chain(root,target,pole,upper,lower):
    """Solve in 3D with a preferred bend direction; clamp unreachable targets.

    Returns root, joint, end and residual. Pole is a direction, not a point.
    """
    root,target,pole=map(vec,(root,target,pole))
    if not all(math.isfinite(v) and v>1e-6 for v in (upper,lower)):
        raise ValueError('Invalid bone lengths')
    delta=target-root; distance=float(np.linalg.norm(delta))
    axis=delta/distance if distance>1e-9 else np.array([0.,0.,-1.])
    d=float(np.clip(distance,abs(upper-lower)+1e-6,upper+lower-1e-6))
    bend=pole-np.dot(pole,axis)*axis
    if np.linalg.norm(bend)<1e-8:
        fallback=np.eye(3)[int(np.argmin(abs(axis)))];bend=fallback-np.dot(fallback,axis)*axis
    bend/=np.linalg.norm(bend)
    along=(upper**2-lower**2+d*d)/(2*d)
    height=math.sqrt(max(0.,upper**2-along**2))
    joint=root+along*axis+height*bend; end=root+d*axis
    return dict(points=(root,joint,end),residual=float(np.linalg.norm(target-end)))


def ease5(u):
    u=float(np.clip(u,0,1));return u**3*(10+u*(-15+6*u))


def track(keys,t):
    if not math.isfinite(t) or not keys or any(not math.isfinite(k[0]) for k in keys):
        raise ValueError('Invalid track')
    if any(b[0]<=a[0] for a,b in zip(keys,keys[1:])):
        raise ValueError('Track times must increase')
    if not keys[0][0]<=t<=keys[-1][0]:raise ValueError('Time outside track')
    values=[vec(v) for _,v in keys]
    for i,((a,_),(b,_)) in enumerate(zip(keys,keys[1:])):
        if t<=b:
            u=ease5((t-a)/(b-a));return (1-u)*values[i]+u*values[i+1]
    return values[-1].copy()


# Neutral -> present -> emphasis -> rest; independent wrist target tracks.
RIGHT=((0,(.85,-.12,1.88)),(1.4,(.94,-.62,2.70)),(2.4,(1.16,-.58,2.91)),(3.5,(.92,-.68,2.62)),(4.5,(.89,-.44,2.39)),(6,(.85,-.12,1.88)))
LEFT=((0,(-.85,-.12,1.88)),(1.4,(-.81,-.35,2.24)),(2.4,(-.92,-.49,2.45)),(3.5,(-.78,-.55,2.38)),(4.5,(-.84,-.23,2.05)),(6,(-.85,-.12,1.88)))


def sample(t):
    """Adapter to legacy pose contract; feet fixed in world space."""
    if not math.isfinite(t) or not 0<=t<=DURATION:raise ValueError('Invalid rig time')
    breath=math.sin(2*math.pi*t/3)
    root_y=.035*breath;drop=.075+.008*breath
    arms={};legs={};residual={}
    for side,keys in ((-1,LEFT),(1,RIGHT)):
        shoulder=(side*.57,.015,2.83)
        arm=solve_chain(shoulder,track(keys,t),(side,.25,-.8),UPPER_ARM,FOREARM)
        hip=(side*.32,0,1.34-drop);ankle=(side*.32,-root_y,.02)
        leg=solve_chain(hip,ankle,(0,-1,0),THIGH,SHIN)
        arms[side]=arm['points'];legs[side]=leg['points'];residual[side]=(arm['residual'],leg['residual'])
    return dict(root_y=root_y,drop=drop,lean=0.,head_pitch=2*math.sin(2*math.pi*t/3),discomfort=0.,pointing=0.,legs=legs,arms=arms,phase={},seated=0.,effort=0.,surprise=0.,residual=residual)
