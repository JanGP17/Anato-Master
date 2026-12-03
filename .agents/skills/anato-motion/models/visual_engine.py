"""Procedural refinement of character surfaces. No external meshes or images."""
import numpy as np

# Fixed local sampling lattice (palm + five articulated digit paths).
ORIGIN=(-.37,-.32,-.08)
STEP=.012
DIMS=(63,46,57)
X,Y,Z=np.meshgrid(*(ORIGIN[i]+STEP*np.arange(DIMS[i],dtype=np.float32) for i in range(3)),indexing='ij',sparse=True)


def smooth_union(a,b,k=.025):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*.25


def ellipsoid(center,radii):
    x,y,z=center;rx,ry,rz=radii
    q=np.sqrt(((X-x)/rx)**2+((Y-y)/ry)**2+((Z-z)/rz)**2)
    return (q-1)*min(radii)


def segment(a,b,r0,r1):
    a=np.asarray(a);b=np.asarray(b);d=b-a
    t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/max(1e-9,np.dot(d,d)),0,1)
    return np.sqrt((X-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(r0+t*(r1-r0))


def digit_paths(side,flex,lift,point=0.):
    """Five digit centerlines; segment lengths stay fixed as curl changes."""
    paths=[]
    mirror=1 if side>0 else -1
    for j,length in enumerate((.174,.216,.202,.159)):
        base=np.array([mirror*(-.099+j*.065),0.,.225-(.016 if j==3 else 0.)]); pts=[base]
        curl=(.20+.78*flex+.13*(j==3)-.18*lift)*(1-point)+(0.035 if j==0 else 1.12)*point
        spread=mirror*(j-1.5)*.15*lift
        for i,ratio in enumerate((.45,.32,.23)):
            a=curl*(.48+i*.44);v=np.array([np.sin(spread)*np.cos(a),-np.sin(a),np.cos(spread)*np.cos(a)])
            pts.append(pts[-1]+length*ratio*v)
        paths.append((np.array(pts),(.035,.032,.027,.022)))
    sign=-1 if side>0 else 1
    pts=[np.array([sign*.085,-.018,.095])]
    for i,(length,angle) in enumerate(zip((.083,.061,.043),(.87,.72,.48))):
        a=angle+.18*lift;curl=.18+.18*flex+.07*i
        v=np.array([sign*np.sin(a)*np.cos(curl),-np.sin(curl),np.cos(a)*np.cos(curl)])
        pts.append(pts[-1]+length*v)
    pts=np.array(pts)
    paths.append((pts,(.052,.043,.034,.025)))
    return paths


def hand_field(side,paths):
    """Smooth union forms one skin surface instead of separate palm/fingers."""
    sign=-1 if side>0 else 1
    d=ellipsoid((0,0,.125),(.127,.070,.139))
    d=smooth_union(d,ellipsoid((0,0,.028),(.092,.061,.073)),.040)
    d=smooth_union(d,ellipsoid((sign*.064,-.018,.13),(.077,.060,.105)),.025)
    for j,(pts,radii) in enumerate(paths):
        for a,b,r0,r1 in zip(pts[:-1],pts[1:],radii[:-1],radii[1:]):
            d=smooth_union(d,segment(a,b,r0,r1),.018 if j<4 else .028)
    return d.astype(np.float32)


def hand_mesh(side,paths):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    vol=vtk.vtkImageData();vol.SetDimensions(*DIMS);vol.SetOrigin(*ORIGIN);vol.SetSpacing(STEP,STEP,STEP)
    vol.GetPointData().SetScalars(numpy_to_vtk(hand_field(side,paths).ravel(order='F'),deep=True))
    contour=vtk.vtkFlyingEdges3D();contour.SetInputData(vol);contour.SetValue(0,0);contour.ComputeNormalsOff();contour.Update()
    smooth=vtk.vtkWindowedSincPolyDataFilter();smooth.SetInputConnection(contour.GetOutputPort());smooth.SetNumberOfIterations(8);smooth.SetPassBand(.12);smooth.NormalizeCoordinatesOn();smooth.FeatureEdgeSmoothingOff();smooth.BoundarySmoothingOff();smooth.Update()
    normals=vtk.vtkPolyDataNormals();normals.SetInputConnection(smooth.GetOutputPort());normals.SplittingOff();normals.ConsistencyOn();normals.AutoOrientNormalsOn();normals.Update()
    return normals.GetOutput()


def nail_pose(points,radius):
    """Local dorsal nail frame, attached to the distal segment."""
    z=points[-1]-points[-2];z=z/np.linalg.norm(z)
    y=np.array([0.,1.,0.]);y-=z*np.dot(y,z);y/=max(1e-8,np.linalg.norm(y))
    x=np.cross(y,z)
    center=points[-1]-.019*z+(radius-.002)*y
    m=np.eye(4);m[:3,:3]=np.column_stack((x,y,z));m[:3,3]=center
    return m
