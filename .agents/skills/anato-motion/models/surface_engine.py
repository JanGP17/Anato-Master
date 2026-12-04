"""v0.26: schematic finite-thickness moving tissue shells; not segmented anatomy."""
import math
import numpy as np
import layer_reveal as previous
import local_reveal

DURATION=14.
LAYERS=('skin','subcutaneous','fascia','muscle','connective','bone')
LABELS=dict(previous.LABELS,fascia='Fascia (esquemática)')
GROUPS=previous.GROUPS
KEYFRAMES=((0,0),(3.1,0),(3.7,1),(4.5,1),(5.1,2),(5.9,2),(6.5,3),(7.2,3),(7.8,4),(8.5,4),(9.1,5),(10,5),(12.4,0),(14,0))
# Model units, not physical tissue thickness. Intervals do not overlap.
DEPTHS={'skin':(.012,.024),'subcutaneous':(.028,.071),'fascia':(.075,.085)}

def depth(t):
    if not math.isfinite(t) or not 0<=t<=DURATION: raise ValueError('Invalid time')
    for (a,x),(b,y) in zip(KEYFRAMES,KEYFRAMES[1:]):
        if t<=b:return x+(y-x)*previous.smooth((t-a)/(b-a))
    return 0.

def layer_opacity(t,envelope,overrides=None):
    d=depth(t); envelope=previous._unit(envelope)
    values={n:max(0.,1-abs(d-i)) for i,n in enumerate(LAYERS)}
    if overrides is not None:
        if not isinstance(overrides,previous.Mapping):raise ValueError('Overrides must be a mapping')
        for n,v in overrides.items():
            if n not in values:raise ValueError('Unknown layer: '+str(n))
            values[n]=previous._unit(v)
    return {n:envelope*v for n,v in values.items()}

def state(t,overrides=None):
    d=depth(t);s=local_reveal.state(t*6/DURATION)
    return dict(s,depth=d,layer_opacity=layer_opacity(t,s['reveal'],overrides))

def apply_visibility(groups,opacities):
    if set(groups)!=set(LAYERS) or set(opacities)!=set(LAYERS):raise ValueError('Incomplete layers')
    seen=set()
    for n,actors in groups.items():
        for a in actors:
            key=a.GetAddressAsString('')
            if key in seen:raise ValueError('Duplicate actor')
            seen.add(key);v=previous._unit(opacities[n]);a.GetProperty().SetOpacity(v);a.SetVisibility(v>1e-5)

def prepare_patch(poly):
    """Triangulate, orient normals consistently and enumerate boundary edges."""
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    clean=vtk.vtkCleanPolyData();clean.SetInputData(poly)
    tri=vtk.vtkTriangleFilter();tri.SetInputConnection(clean.GetOutputPort());tri.PassLinesOff();tri.PassVertsOff()
    norm=vtk.vtkPolyDataNormals();norm.SetInputConnection(tri.GetOutputPort());norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOff();norm.ComputePointNormalsOn();norm.Update()
    p=norm.GetOutput();n=p.GetNumberOfPoints()
    if not n:return None
    xyz=vtk_to_numpy(p.GetPoints().GetData()).astype(float,copy=True)
    normals=vtk_to_numpy(p.GetPointData().GetNormals()).astype(float,copy=True)
    faces=vtk_to_numpy(p.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
    # The open window faces anterior (-Y); orient the entire patch accordingly.
    if normals[:,1].mean()>0:normals=-normals;faces=faces[:,::-1]
    edges={}
    for a,b,c in faces:
        for x,y in ((a,b),(b,c),(c,a)):
            key=tuple(sorted((int(x),int(y))))
            edges.setdefault(key,[]).append((int(x),int(y)))
    if any(len(v)>2 for v in edges.values()):raise ValueError('Nonmanifold input patch')
    boundary=[v[0] for v in edges.values() if len(v)==1]
    if not boundary:raise ValueError('Expected open anterior patch')
    return xyz,normals,faces,boundary

def tissue_shell(prepared,name):
    """Two offset surfaces connected at the cut rim. No topology claims about living tissue."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    if name not in DEPTHS:raise ValueError('Unknown superficial tissue')
    if prepared is None:return vtk.vtkPolyData()
    xyz,normals,faces,boundary=prepared;n=len(xyz);outer,inner=DEPTHS[name]
    # Locally varying subcutaneous depth, continuous in surface coordinates.
    # Small amplitude preserves disjoint nominal depth intervals.
    if name=='subcutaneous':
        ripple=(1+np.cos(34*xyz[:,0])*np.cos(27*xyz[:,2]))/2
        outer=outer+.002*ripple;inner=inner-.004*ripple
    a=xyz-normals*np.broadcast_to(outer,(n,))[:,None];b=xyz-normals*np.broadcast_to(inner,(n,))[:,None]
    points=vtk.vtkPoints();points.SetData(numpy_to_vtk(np.vstack((a,b)),deep=True))
    cells=vtk.vtkCellArray()
    for f in faces:
        for ids in (f,f[::-1]+n):
            cells.InsertNextCell(3)
            for j in ids:cells.InsertCellPoint(int(j))
    for x,y in boundary:
        for ids in ((y,x,x+n),(y,x+n,y+n)):
            cells.InsertNextCell(3)
            for j in ids:cells.InsertCellPoint(int(j))
    poly=vtk.vtkPolyData();poly.SetPoints(points);poly.SetPolys(cells)
    norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update()
    out=vtk.vtkPolyData();out.DeepCopy(norm.GetOutput());return out
