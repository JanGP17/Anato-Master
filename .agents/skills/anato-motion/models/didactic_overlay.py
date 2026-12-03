"""Progressive callouts for a registered 3D teaching scene."""
import math

def schedule(cues,total):
    if not cues or type(total) is not int: raise ValueError('empty timeline')
    last=0; names=set()
    for c in cues:
        if type(c['frame']) is not int or type(c['end']) is not int or not last<=c['frame']<c['end']<=total or c['structure'] in names: raise ValueError('invalid cues')
        last=c['end']; names.add(c['structure'])
    return tuple(cues)

def status(cues,frame):
    visible=[c for c in cues if frame>=c['frame']]
    active=next((c for c in visible if frame<c['end']),None)
    x=max(0.,min(1.,(frame-active['frame']+1)/8)) if active else 0.
    return visible,active,x*x*(3-2*x)

def prefix(points,fraction):
    if len(points)<2 or not 0<=fraction<=1: raise ValueError('invalid path')
    lengths=[math.dist(a,b) for a,b in zip(points,points[1:])];left=sum(lengths)*fraction;out=[points[0]]
    for a,b,length in zip(points,points[1:],lengths):
        if length==0:continue
        if left>=length:out.append(b);left-=length
        else:
            q=left/length;out.append(tuple(x+(y-x)*q for x,y in zip(a,b)));break
    return out
