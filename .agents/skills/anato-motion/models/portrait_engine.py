"""Opt-in portrait geometry, independent of textures or generated images."""
import math

HEAD_SCALE=(.91,.94,.91)
EYE_SCALE=(.88,1.,.85)


def face_point(u,a):
    t=math.pi*u; z=.79*math.cos(t); x=.60*math.sin(t)*math.cos(a)
    front=max(0.,-math.sin(a))**4
    x*=.90+.12*math.exp(-((z-.13)/.46)**2)+.075*math.exp(-((z+.38)/.22)**2)
    y=.49*math.sin(t)*math.sin(a)
    g=lambda cx,cz,rx,rz: math.exp(-((x-cx)/rx)**2-((z-cz)/rz)**2)
    y-=front*(.105*g(0,.06,.145,.24)+.070*g(0,-.055,.125,.135)+.022*(g(.08,-.10,.075,.085)+g(-.08,-.10,.075,.085))+.055*g(0,-.33,.21,.22)+.046*(g(.29,-.12,.16,.22)+g(-.29,-.12,.16,.22)))
    y+=front*.020*(g(.235,.16,.15,.13)+g(-.235,.16,.15,.13))
    return x,y,z


def lid_point(side,x,sign,aperture):
    shape=math.sqrt(max(0.,1-(x/.118)**2))
    return side*.235+x*.88,-.485-.025*shape,.16+sign*.100*aperture*shape


def hair_mesh(style="swept"):
    """Closed volumetric cap and swept quiff, blended before surface extraction."""
    import numpy as np
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    if style not in ("swept","crop","sidepart"): raise ValueError("Unknown hairstyle")
    origin=(-.85,-.85,-.80); step=.014; dims=(123,123,145)
    x,y,z=np.meshgrid(*(origin[i]+step*np.arange(dims[i],dtype=np.float32) for i in range(3)),indexing='ij',sparse=True)
    X=x/.636; Y=(y-.025)/.539; Z=(z-.035)/.827
    radial=np.sqrt(X*X+Y*Y); t=np.arctan2(radial,Z); a=np.arctan2(Y,X)
    front=np.maximum(0,-np.sin(a)); side=np.abs(np.cos(a))
    limit=1.95-1.01*front**.8-.18*side
    cap=np.maximum((np.sqrt(X*X+Y*Y+Z*Z)-1)*.53,(t-limit)*.35)
    # Quiff with swept, asymmetric rounded silhouette.
    xx=x-.055; yy=y+.255; zz=z-.735
    co,si=math.cos(.22),math.sin(.22); xx,zz=co*xx+si*zz,-si*xx+co*zz
    co,si=math.cos(-.24),math.sin(-.24); xx,yy=co*xx+si*yy,-si*xx+co*yy
    quiff=(np.sqrt((xx/.50)**2+(yy/.315)**2+(zz/.205)**2)-1)*.205
    quiff+=.0035*np.cos(53*(yy+.29*xx))*np.exp(-((xx/.48)**2+(yy/.32)**2))
    k=.075; h=np.maximum(k-np.abs(cap-quiff),0)/k; d=np.minimum(cap,quiff)-h*h*k*.25
    if style=="crop":
        # Short cap with a shallow, rounded crown; retains closed volume.
        d=cap + .008
    elif style=="sidepart":
        # Offset low sweep, without the tall quiff.
        q=(np.sqrt(((x+.16)/.43)**2+((y+.20)/.32)**2+((z-.70)/.135)**2)-1)*.135
        k=.055; h=np.maximum(k-np.abs(cap-q),0)/k; d=np.minimum(cap,q)-h*h*k*.25
    vol=vtk.vtkImageData();vol.SetDimensions(*dims);vol.SetOrigin(*origin);vol.SetSpacing(step,step,step)
    vol.GetPointData().SetScalars(numpy_to_vtk(d.astype(np.float32).ravel(order='F'),deep=True))
    contour=vtk.vtkFlyingEdges3D();contour.SetInputData(vol);contour.SetValue(0,0);contour.ComputeNormalsOff();contour.Update()
    smooth=vtk.vtkWindowedSincPolyDataFilter();smooth.SetInputConnection(contour.GetOutputPort());smooth.SetNumberOfIterations(12);smooth.SetPassBand(.12);smooth.NormalizeCoordinatesOn();smooth.Update()
    normals=vtk.vtkPolyDataNormals();normals.SetInputConnection(smooth.GetOutputPort());normals.SplittingOff();normals.ConsistencyOn();normals.AutoOrientNormalsOn();normals.Update()
    return normals.GetOutput()
