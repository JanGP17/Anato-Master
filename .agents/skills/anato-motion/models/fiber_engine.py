"""Qualitative surface fibre traces and shared knee angle, not histology or dynamics."""
import math
import numpy as np
import functional_tissue as ft
from motion_engine import sample


def person_state(t):
    """Symmetric shallow knee bend, fixed feet and exact 0.69-unit segments."""
    s=ft.state(t); theta=math.radians(s['angle']/2)
    hip_z=.02+1.38*math.cos(theta); ky=-.69*math.sin(theta)
    p=sample('point',6,0); p.update(drop=1.34-hip_z,root_y=0.,lean=5+8*s['angle']/40,head_pitch=-2,effort=.65*s['activation'],pointing=0.)
    p['legs']={side:((side*.32,0.,hip_z),(side*.32,ky,.02+.69*math.cos(theta)),(side*.32,0.,.02)) for side in (-1,1)}
    return p


def fibre_paths(poly, count=17, samples=42):
    """Project fan-shaped paths onto the actual anterior muscle mesh via ray intersections."""
    import vtk
    if count<3 or samples<8:raise ValueError('insufficient samples')
    tree=vtk.vtkOBBTree();tree.SetDataSet(poly);tree.BuildLocator();paths=[]
    for lateral in np.linspace(-.61,.61,count):
        path=[]
        for u in np.linspace(0,1,samples):
            z=3.10-1.30*u; x=lateral*(1-.66*u)
            pts=vtk.vtkPoints();tree.IntersectWithLine((x,-3,z),(x,1.5,z),pts,None)
            if pts.GetNumberOfPoints():
                q=np.array(min((pts.GetPoint(i) for i in range(pts.GetNumberOfPoints())),key=lambda p:p[1]));q[1]-=.007;path.append(q)
        if len(path)>=samples*.8:paths.append(np.array(path))
    if len(paths)<count*.7:raise ValueError('insufficient surface intersections')
    return paths


def attach_paths(renderer,paths,radius=.012,color=(.82,.39,.30)):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    import anatomy_engine as base
    actors=[];updates=[]
    for path in paths:
        pts=vtk.vtkPoints();line=vtk.vtkPolyLine();line.GetPointIds().SetNumberOfIds(len(path))
        for i in range(len(path)):line.GetPointIds().SetId(i,i)
        cells=vtk.vtkCellArray();cells.InsertNextCell(line);poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetLines(cells)
        tube=vtk.vtkTubeFilter();tube.SetInputData(poly);tube.SetRadius(radius);tube.SetNumberOfSides(8);tube.CappingOn()
        a=base._actor(tube.GetOutput(),color);a.GetMapper().SetInputConnection(tube.GetOutputPort());a.GetProperty().SetAmbient(.45);renderer.AddActor(a)
        def update(p,pts=pts,poly=poly,tube=tube):
            pts.SetData(numpy_to_vtk(np.asarray(p,dtype=float),deep=True));pts.Modified();poly.Modified();tube.Update()
        update(path);actors.append(a);updates.append(update)
    return actors,updates


def tendon_paths(name,s,count=7):
    """Longitudinal tracks on anterior half of same moving tendon surface."""
    rings=ft.tendon_rings(name,s,n=28,m=20);center=rings.mean(axis=1)
    paths=[]
    # determine front-facing samples from actual ring geometry, not assumed normal sign
    front=np.argmin(rings[0,:,1]);indices=[(front+i)%20 for i in range(-(count//2),count//2+1)]
    for idx in indices:
        p=rings[:,idx,:];v=p-center;v/=np.linalg.norm(v,axis=1)[:,None];paths.append(p+.014*v)
    return paths
