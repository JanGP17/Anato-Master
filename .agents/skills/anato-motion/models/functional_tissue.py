"""Illustrative extensor animation. No force units, contact physics or validated tissue mechanics."""
import math
import numpy as np
import anatomy_engine as base
import tissue_refinement as tr

DURATION=6
PROXIMAL_Z=3.50

def state(t):
    if not math.isfinite(t) or not 0<=t<=DURATION: raise ValueError('Invalid time')
    a=base.ease((t-.45)/2.35)*(1-base.ease((t-3.65)/1.85))
    return dict(angle=40*(1-a),activation=a)

def deform(points,activation):
    if not 0<=activation<=1: raise ValueError('Invalid activation')
    p=np.array(points,dtype=float,copy=True); axial=1-.12*activation; radial=axial**-.5
    p[...,0]*=radial; p[...,1]=-.55+(p[...,1]+.55)*radial; p[...,2]=PROXIMAL_Z+(p[...,2]-PROXIMAL_Z)*axial
    return p

def tendon_endpoints(name,s):
    a,b,bow=tr.curve(name,s['angle'])
    if name=='quadriceps_tendon': a=deform(a,s['activation'])
    return a,b,bow

def tendon_rings(name,s,n=28,m=20):
    a,b,bow=tendon_endpoints(name,s); axis=np.array([1.,0,0]); width=.30 if name=='quadriceps_tendon' else .275
    rows=[]
    for u in np.linspace(0,1,n):
        c=a*(1-u)+b*u+bow*np.sin(np.pi*u); tangent=b-a+bow*np.pi*np.cos(np.pi*u); normal=np.cross(axis,tangent);normal/=np.linalg.norm(normal)
        rows.append([c+axis*width*(.83+.17*np.sin(np.pi*u))*np.cos(v)+normal*.060*(.85+.15*np.sin(np.pi*u))*np.sin(v) for v in np.linspace(0,2*np.pi,m,endpoint=False)])
    return np.asarray(rows)

def attach_muscle(actor):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy,numpy_to_vtk
    poly=vtk.vtkPolyData();poly.DeepCopy(actor.GetMapper().GetInput());original=vtk_to_numpy(poly.GetPoints().GetData()).copy();points=vtk.vtkPoints();poly.SetPoints(points)
    norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();actor.GetMapper().SetInputConnection(norm.GetOutputPort())
    def update(s):
        points.SetData(numpy_to_vtk(deform(original,s['activation']),deep=True));points.Modified();poly.Modified();norm.Update()
    update(state(0));return update

def attach_tendon(renderer,name):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    n,m=28,20;points=vtk.vtkPoints();cells=vtk.vtkCellArray()
    def face(ids):
        cells.InsertNextCell(len(ids))
        for i in ids: cells.InsertCellPoint(i)
    for i in range(n-1):
        for j in range(m):face([i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j])
    face(list(range(m-1,-1,-1)));face(list(range((n-1)*m,n*m)))
    poly=vtk.vtkPolyData();poly.SetPoints(points);poly.SetPolys(cells);norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn()
    actor=base._actor(norm.GetOutput(),(.94,.82,.65));actor.GetMapper().SetInputConnection(norm.GetOutputPort());renderer.AddActor(actor)
    def update(s):
        points.SetData(numpy_to_vtk(tendon_rings(name,s,n,m).reshape(-1,3),deep=True));points.Modified();poly.Modified();norm.Update()
    update(state(0));return actor,update
