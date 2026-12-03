"""Illustrative continuous extensor tendon surfaces and staggered reveal."""
import math
import numpy as np
from anatomy_engine import endpoints,patellar_shift
from motion_engine import ease

NAMES=('quadriceps_tendon','patellar_ligament')

def curve(name,angle):
    if name not in NAMES or not 0<=angle<=45:raise ValueError('unsupported tendon or flexion')
    a,b=(np.array([0.,-.65,1.75]),np.array([0.,-1.02,.96])+patellar_shift(angle)) if name==NAMES[0] else endpoints(name,angle)
    return a,b,np.array([0,.08*math.sin(math.radians(angle)),0])

def rings(name,angle,n=28,m=20):
    a,b,bow=curve(name,angle);rows=[];axis=np.array([1.,0,0]);width=.30 if name==NAMES[0] else .275
    for u in np.linspace(0,1,n):
        c=a*(1-u)+b*u+bow*np.sin(np.pi*u);t=b-a+bow*np.pi*np.cos(np.pi*u);normal=np.cross(axis,t);normal/=np.linalg.norm(normal)
        w=width*(.83+.17*np.sin(np.pi*u));depth=.060*(.85+.15*np.sin(np.pi*u))
        rows.append([c+axis*w*np.cos(v)+normal*depth*np.sin(v) for v in np.linspace(0,2*np.pi,m,endpoint=False)])
    return np.asarray(rows)

def center(name,angle):
    a,b,bow=curve(name,angle);return (a+b)/2+bow

def visibility(q):
    if not 0<=q<=1:raise ValueError('invalid reveal')
    # Separate environment from outer character and deeper anatomical layers.
    return dict(environment=1-ease(q/.65),body=1-ease((q-.12)/.82),anatomy=ease((q-.20)/.80))

def highlight(rgb,active):
    return tuple(.76*a+.24*b for a,b in zip(rgb,(1.,.80,.45))) if active else tuple(rgb)

def build(renderer,name):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    from anatomy_engine import _actor
    n,m=28,20;points=vtk.vtkPoints();points.SetData(numpy_to_vtk(rings(name,0,n,m).reshape(-1,3),deep=True));cells=vtk.vtkCellArray()
    def cell(ids):
        cells.InsertNextCell(len(ids))
        for i in ids:cells.InsertCellPoint(i)
    for i in range(n-1):
        for j in range(m):cell([i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j])
    cell(list(range(m-1,-1,-1)));cell(list(range((n-1)*m,n*m)))
    poly=vtk.vtkPolyData();poly.SetPoints(points);poly.SetPolys(cells)
    norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update()
    actor=_actor(norm.GetOutput(),(.90,.81,.66));actor.GetMapper().SetInputConnection(norm.GetOutputPort());renderer.AddActor(actor)
    def update(angle):
        points.SetData(numpy_to_vtk(rings(name,angle,n,m).reshape(-1,3),deep=True));points.Modified();poly.Modified();norm.Update()
    return actor,update
