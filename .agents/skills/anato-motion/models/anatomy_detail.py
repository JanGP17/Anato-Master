"""Opt-in qualitative knee geometry. Coordinates are illustrative, not patient-derived."""
import math
import numpy as np
import anatomy_engine as base

EXTRA=('mcl','lcl','distal_quadriceps')
STRUCTURES=base.STRUCTURES+EXTRA
# +X lateral, -Y anterior, +Z proximal. Attachment footprints in model units.
COLLATERAL={'mcl':((-.88,.06,.85),(-.65,-.06,-1.12)),
            'lcl':((.88,.14,.83),(1.14,.25,-.72))}

def footprint(name,angle,u):
    if name not in COLLATERAL or not 0<=u<=1 or not 0<=angle<=45:
        raise ValueError('Invalid attachment sample')
    a,b=map(lambda x:np.array(x,dtype=float),COLLATERAL[name]);q=u-.5
    # MCL is broad and flattened, LCL is narrower and cord-like.
    spread=.38 if name=='mcl' else .10
    a[1]+=q*spread*.75;b[1]+=q*spread
    return a,base.tibial_transform(b,angle)

def meniscus(center,rx,ry,start,end):
    """Closed wedge, rounded rim and tapered horns; independent local mesh."""
    import vtk
    pts=vtk.vtkPoints();cells=vtk.vtkCellArray();n=100;m=20
    for i,t in enumerate(np.linspace(start,end,n)):
        q=i/(n-1); taper=.08+.92*math.sin(math.pi*q)**.45
        for phi in np.linspace(0,2*math.pi,m,endpoint=False):
            # Radial cross section: thick exterior, thin interior.
            r=.79+.21*math.cos(phi)*taper
            thick=(.055+.055*math.cos(phi))*taper
            z=-.105+thick*math.sin(phi)
            pts.InsertNextPoint(center[0]+rx*r*math.cos(t),center[1]+ry*r*math.sin(t),z)
    def face(ids):
        cell=vtk.vtkPolygon();cell.GetPointIds().SetNumberOfIds(len(ids))
        for k,v in enumerate(ids):cell.GetPointIds().SetId(k,v)
        cells.InsertNextCell(cell)
    for i in range(n-1):
        for j in range(m):face([i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j])
    face(list(range(m-1,-1,-1)));face(list(range((n-1)*m,n*m)))
    p=vtk.vtkPolyData();p.SetPoints(pts);p.SetPolys(cells)
    norm=vtk.vtkPolyDataNormals();norm.SetInputData(p);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update()
    out=vtk.vtkPolyData();out.DeepCopy(norm.GetOutput());return out

BONES={
'femur':[((0,0,2.45),(.43,.44,1.28)),((-.02,.01,1.67),(.43,.46,.95)),((0,.02,1.10),(.62,.57,.63)),((-.50,.08,.53),(.46,.70,.63)),((.51,.08,.54),(.46,.69,.64)),((0,-.42,1.02),(.59,.40,.44)),((-.76,.08,.87),(.25,.35,.33)),((.76,.12,.88),(.25,.34,.31))],
 'tibia':[((-.03,.02,-1.94),(.36,.37,1.33)),((0,.03,-1.04),(.43,.42,.73)),((0,.02,-.60),(.71,.57,.46)),((-.39,.02,-.43),(.55,.64,.27)),((.38,.02,-.43),(.54,.61,.27)),((0,-.53,-.76),(.25,.24,.35)),((0,.07,-.27),(.19,.23,.22))],
 'fibula':[((1.05,.25,-.77),(.24,.28,.34)),((1.03,.27,-1.19),(.14,.15,.48)),((1.02,.27,-1.98),(.15,.17,1.08))],
 'patella':[((0,-1.02,.63),(.43,.23,.38)),((0,-1.03,.37),(.26,.18,.25))]}

def build(renderer):
    import vtk
    actors,bundles,old_pose=base.build(renderer)
    for name,parts in BONES.items():
        a=actors[name];a.GetMapper().SetInputData(base._mesh_union(parts,.033));p=a.GetProperty();p.SetColor(.88,.82,.70);p.SetSpecular(.14);p.SetSpecularPower(36)
    for name,args in [('medial_meniscus',((-.49,0),.48,.61,math.pi*.34,math.pi*1.66)),('lateral_meniscus',((.49,0),.46,.58,-math.pi*.79,math.pi*.79))]:
        actors[name].GetMapper().SetInputData(meniscus(*args));actors[name].GetProperty().SetColor(.32,.70,.68)
    # Only distal muscle bellies, not a complete quadriceps model.
    muscle=base._actor(base._mesh_union([((-.38,-.49,2.45),(.38,.39,.96)),((.36,-.48,2.51),(.39,.42,1.0)),((0,-.64,2.48),(.37,.28,1.05)),((-.23,-.58,1.86),(.24,.24,.40)),((.22,-.58,1.88),(.24,.24,.41))],.039),(.62,.25,.22))
    renderer.AddActor(muscle);actors['distal_quadriceps']=muscle
    for name,number,radius,color in [('mcl',9,.035,(.86,.76,.57)),('lcl',5,.033,(.86,.76,.57))]:
        strands=[]
        for u in np.linspace(0,1,number):
            a,b=footprint(name,0,float(u));s=base._strand(a,b,radius,color);renderer.AddActor(s[0]);strands.append((float(u),s))
        bundles[name]=strands
    def pose(state):
        # Delegate original ten structures without changing their contract.
        # The original closure references the same dictionaries, so temporarily
        # omit our added bundles from the original update loop.
        extra={k:bundles.pop(k) for k in COLLATERAL}
        try:old_pose(state)
        finally:bundles.update(extra)
        angle=state['angle'];reveal=state['reveal']
        muscle.GetProperty().SetOpacity(max(.0,1-1.3*reveal))
        actors['femur'].GetProperty().SetOpacity(1-.38*reveal)
        for name in COLLATERAL:
            for u,s in bundles[name]:
                a,b=footprint(name,angle,u);bow=((-.10 if name=='mcl' else .09),.025,0)
                base._update_strand(s,a,b,bow)
    return actors,bundles,pose
