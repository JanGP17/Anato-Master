"""Procedural, qualitative knee model. No patient data, contact physics or validated mesh."""
import math
import numpy as np

STRUCTURES = ('femur','tibia','fibula','patella','medial_meniscus','lateral_meniscus','acl','pcl','patellar_ligament','quadriceps_tendon')
PIVOT = np.array([0.,0.,.45])


def ease(x):
    x=np.clip(x,0.,1.);return float(x*x*(3-2*x))


def sample(t,seconds=5):
    if not math.isfinite(t) or not math.isfinite(seconds) or seconds<=0 or not 0<=t<=seconds:
        raise ValueError('Invalid timeline')
    u=t/seconds
    bend=ease((u-.23)/.35)*(1-ease((u-.76)/.24))
    reveal=ease((u-.10)/.14)*(1-ease((u-.74)/.17))
    return dict(angle=45*bend,reveal=reveal,orbit=18+38*ease((u-.25)/.48)-28*ease((u-.76)/.24))


def tibial_transform(p,angle):
    p=np.asarray(p,dtype=float);a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    r=np.array([[1,0,0],[0,c,-s],[0,s,c]])
    return (p-PIVOT)@r.T+PIVOT


# +X lateral, -Y anterior, +Z proximal; all dimensions illustrative.
ATTACHMENTS={'acl': ((.40,.14,.68),(-.12,-.35,-.11)),
             'pcl': ((-.40,-.13,.70),(.10,.52,-.15)),
             'patellar_ligament': ((0,-1.02,.25),(0,-.72,-.77))}


def endpoints(name,angle):
    a,b=ATTACHMENTS[name];a=np.asarray(a,float)
    if name=='patellar_ligament': a+=patellar_shift(angle)
    return a,tibial_transform(b,angle)


def patellar_shift(angle):
    q=angle/45
    return np.array([0.,.15*q,-.35*q])


def _mesh_union(parts,spacing=.055):
    """Smooth implicit union of ellipsoids; extract genuine triangle surface."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    centers=np.array([x[0] for x in parts]); radii=np.array([x[1] for x in parts]); lo=(centers-radii).min(0)-.2; hi=(centers+radii).max(0)+.2
    axes=[np.linspace(lo[i],hi[i],int(np.ceil((hi[i]-lo[i])/spacing))+1) for i in range(3)]
    x,y,z=np.meshgrid(*axes,indexing='ij',sparse=True);field=None
    for center,rad in parts:
        cx,cy,cz=center;rx,ry,rz=rad
        f=(np.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)-1)*min(rad)
        if field is None:field=f
        else:
            k=.15;h=np.maximum(k-np.abs(field-f),0)/k;field=np.minimum(field,f)-h*h*k*.25
    img=vtk.vtkImageData();img.SetDimensions(*(len(a) for a in axes));img.SetOrigin(*lo);img.SetSpacing(*(a[1]-a[0] for a in axes));img.GetPointData().SetScalars(numpy_to_vtk(field.astype(np.float32).ravel(order='F'),deep=True))
    contour=vtk.vtkFlyingEdges3D();contour.SetInputData(img);contour.SetValue(0,0);contour.Update()
    normals=vtk.vtkPolyDataNormals();normals.SetInputConnection(contour.GetOutputPort());normals.SplittingOff();normals.ConsistencyOn();normals.AutoOrientNormalsOn();normals.Update()
    poly=vtk.vtkPolyData();poly.DeepCopy(normals.GetOutput());return poly


def _actor(poly,color):
    import vtk
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(poly);mapper.ScalarVisibilityOff();a=vtk.vtkActor();a.SetMapper(mapper);p=a.GetProperty();p.SetColor(*color);p.SetInterpolationToPhong();p.SetAmbient(.23);p.SetDiffuse(.77);p.SetSpecular(.22);p.SetSpecularPower(28);return a


def _band(center,rx,ry,start,end):
    """C-shaped fibrocartilage wedge, open toward intercondylar region."""
    import vtk
    pts=vtk.vtkPoints();faces=vtk.vtkCellArray();n=65
    for t in np.linspace(start,end,n):
        # Outer rim thick; inner edge tapered. Taper ends.
        q=(t-start)/(end-start);s=.38+.62*math.sin(math.pi*q)**.4
        for r,z in [(1,-.17),(1,-.17+.16*s),(.62,-.17+.025*s),(.62,-.17)]:
            pts.InsertNextPoint(center[0]+rx*r*math.cos(t),center[1]+ry*r*math.sin(t),z)
    for i in range(n-1):
        for j in range(4):
            face=vtk.vtkQuad()
            for k,v in enumerate([i*4+j,i*4+(j+1)%4,(i+1)*4+(j+1)%4,(i+1)*4+j]):face.GetPointIds().SetId(k,v)
            faces.InsertNextCell(face)
    for seq in [[3,2,1,0],list(range((n-1)*4,n*4))]:
        face=vtk.vtkQuad()
        for k,v in enumerate(seq):face.GetPointIds().SetId(k,v)
        faces.InsertNextCell(face)
    poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetPolys(faces);norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update();out=vtk.vtkPolyData();out.DeepCopy(norm.GetOutput());return out


def _strand(a,b,radius,color,bow=(0,0,0)):
    import vtk
    pts=vtk.vtkPoints();line=vtk.vtkPolyLine();line.GetPointIds().SetNumberOfIds(16)
    for i,u in enumerate(np.linspace(0,1,16)):
        pts.InsertNextPoint(*(a*(1-u)+b*u+np.asarray(bow)*math.sin(math.pi*u)));line.GetPointIds().SetId(i,i)
    cells=vtk.vtkCellArray();cells.InsertNextCell(line);poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetLines(cells);tube=vtk.vtkTubeFilter();tube.SetInputData(poly);tube.SetRadius(radius);tube.SetNumberOfSides(12);tube.CappingOn();tube.Update();actor=_actor(tube.GetOutput(),color)
    return actor,pts,poly,tube


def _update_strand(strand,a,b,bow):
    _,pts,poly,tube=strand
    for i,u in enumerate(np.linspace(0,1,16)):pts.SetPoint(i,*(a*(1-u)+b*u+np.asarray(bow)*math.sin(math.pi*u)))
    pts.Modified();poly.Modified();tube.Update()


def build(renderer):
    import vtk
    ivory=(.91,.83,.69);cart=(.29,.73,.72);acl=(.98,.68,.25);pcl=(.40,.66,.98);tendon=(.92,.75,.53)
    shapes={
      'femur':[((0,0,2.04),(.46,.48,1.70)),((0,0,1.11),(.69,.64,.66)),((-.53,.06,.54),(.45,.72,.66)),((.53,.07,.54),(.45,.72,.66)),((0,-.38,.97),(.64,.44,.51))],
      'tibia':[((0,0,-1.78),(.37,.38,1.45)),((0,.01,-.60),(.73,.59,.49)),((-.38,.02,-.43),(.55,.65,.28)),((.38,.02,-.43),(.55,.62,.28)),((0,-.51,-.74),(.27,.24,.38)),((0,.07,-.27),(.21,.24,.25))],
      'fibula':[((1.05,.24,-.78),(.22,.28,.37)),((1.03,.27,-1.86),(.16,.18,1.15))],
      'patella':[((0,-1.02,.60),(.43,.22,.45)),((0,-.99,.37),(.30,.19,.33))]}
    actors={k:_actor(_mesh_union(v),ivory) for k,v in shapes.items()}
    actors['medial_meniscus']=_actor(_band((-.49,0),.48,.61,math.pi*.34,math.pi*1.66),cart)
    actors['lateral_meniscus']=_actor(_band((.49,0),.46,.58,-math.pi*.70,math.pi*.70),cart)
    for a in actors.values():renderer.AddActor(a)
    # Fixed local tibial geometry rotates around one illustrative axis.
    tibial=['tibia','fibula','medial_meniscus','lateral_meniscus']
    bundles={}
    for name,col,count,radius,spread in [('acl',acl,6,.055,.18),('pcl',pcl,6,.062,.19),('patellar_ligament',tendon,7,.044,.26),('quadriceps_tendon',tendon,7,.048,.28)]:
        strands=[]
        for offset in np.linspace(-spread,spread,count):
            a,b=(np.array([0.,-.65,1.75]),np.array([0.,-1.02,.96])) if name=='quadriceps_tendon' else endpoints(name,0)
            d=np.array([offset,0,0]);s=_strand(a+d,b+d,radius,col);renderer.AddActor(s[0]);strands.append((offset,s))
        bundles[name]=strands
    def pose(state):
        angle=state['angle'];reveal=state['reveal'];transform=vtk.vtkTransform();transform.Translate(*PIVOT);transform.RotateX(angle);transform.Translate(*(-PIVOT))
        for k in tibial:actors[k].SetUserTransform(transform)
        actors['patella'].SetPosition(*patellar_shift(angle));actors['patella'].GetProperty().SetOpacity(1-.92*reveal)
        actors['femur'].GetProperty().SetOpacity(1-.46*reveal)
        for name,strands in bundles.items():
            if name=='quadriceps_tendon':a=np.array([0.,-.65,1.75]);b=np.array([0.,-1.02,.96])+patellar_shift(angle)
            else:a,b=endpoints(name,angle)
            for offset,s in strands:
                d=np.array([offset,0,0]);bow=(0,.08*math.sin(math.radians(angle)),0);_update_strand(s,a+d,b+d,bow)
                s[0].GetProperty().SetOpacity(1-.85*reveal if name in ('patellar_ligament','quadriceps_tendon') else 1.)
    return actors,bundles,pose
