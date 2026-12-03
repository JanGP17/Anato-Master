"""Opt-in garment surfaces, pose-driven implicit blending and procedural footwear.
Coordinates are the existing character's local units; not cloth simulation.
"""
import numpy as np
from scipy.interpolate import CubicSpline

JACKET_ORIGIN=(-1.95,-1.35,1.15)
JACKET_DIMS=(131,91,77)
PANTS_ORIGIN=(-.93,-1.30,-.25)
PANTS_DIMS=(63,89,69)
STEP=.03


def grid(origin,dims):
    return np.meshgrid(*(origin[i]+STEP*np.arange(dims[i],dtype=np.float32) for i in range(3)),indexing='ij',sparse=True)


def union(a,b,k=.07):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-.25*k*h*h


def ellipsoid(g,center,r):
    return (np.sqrt(sum(((v-c)/s)**2 for v,c,s in zip(g,center,r)))-1)*min(r)


def tapered(g,a,b,r0,r1):
    a,b=np.asarray(a),np.asarray(b);d=b-a
    denom=np.dot(d,d)
    if denom<1e-8:raise ValueError('Degenerate garment path')
    t=np.clip(sum((v-c)*q for v,c,q in zip(g,a,d))/denom,0,1)
    return np.sqrt(sum((v-c-t*q)**2 for v,c,q in zip(g,a,d)))-(r0+t*(r1-r0))


def limb_field(g,points,radii,blend=.012):
    field=None
    for a,b,r0,r1 in zip(points[:-1],points[1:],radii[:-1],radii[1:]):
        s=tapered(g,a,b,r0,r1)
        field=s if field is None else union(field,s,blend)
    return field


def sleeve_path(shoulder,elbow,wrist,side):
    shoulder,elbow,wrist=map(lambda p:np.asarray(p,float),(shoulder,elbow,wrist))
    direction=wrist-elbow;direction/=np.linalg.norm(direction)
    return np.array([shoulder+[-side*.17,0,.035],.55*shoulder+.45*elbow,elbow,.48*elbow+.52*wrist,wrist-direction*.10])


def jacket_field(arms):
    g=grid(JACKET_ORIGIN,JACKET_DIMS);x,y,z=g
    heights=[1.32,1.43,1.8,2.15,2.55,2.8,3.02,3.12,3.20]
    rx=CubicSpline(heights,[.59,.64,.60,.59,.69,.77,.69,.44,.28])(np.clip(z,heights[0],heights[-1]))
    ry=CubicSpline(heights,[.33,.36,.33,.34,.37,.35,.31,.25,.22])(np.clip(z,heights[0],heights[-1]))
    angle=np.arctan2(y,x)
    # Low amplitude folds, continuous around the torso.
    r=1+.012*np.cos(9*angle+z*4)+.016*np.sin(12*z+3*np.cos(angle))*np.exp(-((z-1.60)/.24)**2)
    d=np.maximum((np.sqrt((x/rx)**2+(y/ry)**2)-r)*ry,np.maximum(1.32-z,z-3.20))
    # Round the garment hem and shoulder junction, not the whole silhouette.
    for side,pose in arms.items():
        p=sleeve_path(*pose,side)
        sleeve=limb_field(g,p,[.245,.235,.193,.169,.141])
        d=union(d,sleeve,.105)
    return d.astype(np.float32)


def pants_field(legs):
    g=grid(PANTS_ORIGIN,PANTS_DIMS)
    hips=np.array([p[0] for p in legs.values()]); center=hips.mean(0)
    d=ellipsoid(g,center+[0,0,.035],(.56,.325,.23))
    for side,(hip,knee,ankle) in legs.items():
        hip,knee,ankle=map(np.asarray,(hip,knee,ankle))
        axis=knee-ankle;axis/=np.linalg.norm(axis)
        p=[hip,.55*hip+.45*knee,knee,.45*knee+.55*ankle,ankle+axis*.095]
        d=union(d,limb_field(g,p,[.285,.260,.218,.185,.155]),.065)
    return d.astype(np.float32)


def surface(field,origin,dims):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    # Explicit guard: extraction must not cut the geometry at the lattice boundary.
    if any(np.min(np.take(field,i,axis=ax))<=0 for ax in range(3) for i in (0,-1)):
        raise ValueError('Garment extends beyond modeling lattice')
    vol=vtk.vtkImageData();vol.SetDimensions(*dims);vol.SetOrigin(*origin);vol.SetSpacing(STEP,STEP,STEP)
    vol.GetPointData().SetScalars(numpy_to_vtk(field.ravel(order='F'),deep=True))
    c=vtk.vtkFlyingEdges3D();c.SetInputData(vol);c.SetValue(0,0);c.ComputeNormalsOff();c.Update()
    smooth=vtk.vtkWindowedSincPolyDataFilter();smooth.SetInputConnection(c.GetOutputPort());smooth.SetNumberOfIterations(12);smooth.SetPassBand(.10);smooth.NormalizeCoordinatesOn();smooth.Update()
    normals=vtk.vtkPolyDataNormals();normals.SetInputConnection(smooth.GetOutputPort());normals.SplittingOff();normals.ConsistencyOn();normals.AutoOrientNormalsOn();normals.Update()
    return normals.GetOutput()


def jacket_mesh(arms):return surface(jacket_field(arms),JACKET_ORIGIN,JACKET_DIMS)
def pants_mesh(legs):return surface(pants_field(legs),PANTS_ORIGIN,PANTS_DIMS)


def shoe_point(u,a,sole=False):
    """Rounded sneaker volume, flattened sole and extended toe (-Y)."""
    t=np.pi*u
    def p(x,e):return np.sign(x)*abs(x)**e
    if sole:
        return (.227*p(np.sin(t)*np.cos(a),.65),-.105+.409*p(np.sin(t)*np.sin(a),.72),-.154+.052*p(np.cos(t),.48))
    x=.215*p(np.sin(t)*np.cos(a),.75);y=-.10+.395*p(np.sin(t)*np.sin(a),.76)
    z=-.065+.136*p(np.cos(t),.72)
    # Lower toe box, raised instep and heel.
    z-=.035*np.exp(-((y+.38)/.16)**2)*max(0,np.cos(t))
    return x,y,z
