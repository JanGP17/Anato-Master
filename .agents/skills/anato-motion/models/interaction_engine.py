"""Two-character choreography in a shared 3D world, not a clinical examination protocol."""
import numpy as np
from math import sin, cos, radians
from motion_engine import sample, ease, knee

# Both actors have their own geometry, pose and transform. Units match R07.
PATIENT_ORIGIN = np.array([-1.02, .34, 0.])
CLINICIAN_ORIGIN = np.array([1.19, -.45, 0.])
CLINICIAN_YAW = -90.


def rotation(degrees, axis):
    a=radians(degrees); c,s=cos(a),sin(a)
    if axis=='x':return np.array([[1,0,0],[0,c,-s],[0,s,c]])
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])


def body_world(p,state,origin,yaw):
    pivot=np.array([0.,0.,1.34]); shift=np.array([0,state['root_y'],-state['drop']])
    return origin+rotation(yaw,'z')@(rotation(state['lean'],'x')@(np.asarray(p)-pivot)+pivot+shift)


def body_local(p,state,origin,yaw):
    pivot=np.array([0.,0.,1.34]); shift=np.array([0,state['root_y'],-state['drop']])
    return pivot+rotation(state['lean'],'x').T@(rotation(yaw,'z').T@(np.asarray(p)-origin)-pivot-shift)


def elbow_ik(shoulder,wrist,upper=.60,lower=.57,pole=(0,-1,0)):
    shoulder,wrist=np.asarray(shoulder,float),np.asarray(wrist,float)
    v=wrist-shoulder; d=np.linalg.norm(v)
    if not abs(upper-lower)+1e-6<d<upper+lower:raise ValueError('Unreachable wrist')
    u=v/d; p=np.asarray(pole,float); p=p-u*np.dot(p,u)
    if np.linalg.norm(p)<1e-6:raise ValueError('Degenerate elbow pole')
    a=(upper**2-lower**2+d**2)/(2*d); h=np.sqrt(max(0,upper**2-a**2))
    return shoulder+a*u+h*p/np.linalg.norm(p)


def choreography(seconds,t):
    if seconds<=0 or not 0<=t<=seconds:raise ValueError('Invalid time')
    u=t/seconds; approach=ease((u-.08)/.36)*(1-ease((u-.72)/.28))
    # Patient remains seated; one knee region is the focus of the interaction.
    patient=sample('sit',seconds,seconds)
    patient['head_pitch']=6*approach
    patient['discomfort']=.40*approach
    # Keep the near hand out of the examination corridor.
    sh,el,wr=map(np.array,patient['arms'][1])
    lift=ease(u/.22)*(1-ease((u-.80)/.20))
    patient['arms'][1]=(tuple(sh),tuple(el*(1-lift)+np.array([.72,-.18,2.30])*lift),tuple(wr*(1-lift)+np.array([.23,-.50,2.54])*lift))
    clinician=sample('point',seconds,0)
    clinician.update(drop=.045+.54*approach,lean=25*approach,head_pitch=14*approach,pointing=0.)
    for side in (-1,1):
        hip=(side*.32,0,1.34-clinician['drop']); ankle=(side*.32,0,.02)
        clinician['legs'][side]=(hip,knee(hip,ankle),ankle)
    # Target the exterior of the near knee, not its interior. No claim of physical contact.
    k=np.array(patient['legs'][1][1])+np.array([0,patient['root_y'],0])+PATIENT_ORIGIN
    target=k+np.array([.31,-.08,.13])
    side=-1; shoulder=np.array(clinician['arms'][side][0]); neutral=np.array(clinician['arms'][side][2])
    local=body_local(target,clinician,CLINICIAN_ORIGIN,CLINICIAN_YAW)
    v=local-shoulder; dist=np.linalg.norm(v); direction=v/dist
    desired=local-direction*.34
    wrist=neutral*(1-approach)+desired*approach
    # Limit reach rather than stretching the arm or forcing contact.
    delta=wrist-shoulder; length=np.linalg.norm(delta)
    wrist=shoulder+delta/length*min(1.16,max(.08,length))
    elbow=elbow_ik(shoulder,wrist,pole=(1,-.3,-.5))
    clinician['arms'][side]=(tuple(shoulder),tuple(elbow),tuple(wrist))
    return patient,clinician,dict(target=target,approach=approach,wrist_world=body_world(wrist,clinician,CLINICIAN_ORIGIN,CLINICIAN_YAW))
