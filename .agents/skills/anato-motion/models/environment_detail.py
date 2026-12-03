"""Procedural studio environments. Static furnishings, artistic contact shading.
No imported meshes, images, physical shadow tracing or collision simulation.
"""
from math import sin,cos,pi
import numpy as np

STYLES=('classic','studio')
FLOOR=-.23


def rounded_points(dimensions,radius,steps=12):
    """Six gridded faces of a rounded box, projected onto a bevel surface."""
    d=np.asarray(dimensions,dtype=float)
    if d.shape!=(3,) or not np.isfinite(d).all() or min(d)<=0 or not 0<radius<min(d)/2 or type(steps)!=int or not 4<=steps<=40:
        raise ValueError('Invalid rounded furniture dimensions')
    half=d/2; inner=half-radius
    points=[]; faces=[]
    # Cluster samples at the bevel so large flat panels retain flat interiors.
    axes=[np.unique(np.r_[np.linspace(-h,-i,steps//2+1),np.linspace(-i,i,3),np.linspace(i,h,steps//2+1)]) for h,i in zip(half,inner)]
    for fixed in range(3):
        u,v=(fixed+1)%3,(fixed+2)%3
        for sign in (-1,1):
            start=len(points); nu,nv=len(axes[u]),len(axes[v])
            for a in axes[u]:
                for b in axes[v]:
                    p=np.zeros(3);p[fixed]=sign*half[fixed];p[u]=a;p[v]=b
                    q=np.clip(p,-inner,inner);delta=p-q;points.append(q+radius*delta/np.linalg.norm(delta))
            for i in range(nu-1):
                for j in range(nv-1):
                    k=start+i*nv+j;quad=(k,k+nv,k+nv+1,k+1);faces.append(quad if sign>0 else quad[::-1])
    return np.asarray(points),faces


def rounded_mesh(dimensions,radius):
    import vtk
    pts,faces=rounded_points(dimensions,radius);p=vtk.vtkPoints();p.SetDataTypeToDouble()
    for point in pts:p.InsertNextPoint(*point)
    cells=vtk.vtkCellArray()
    for face in faces:
        cells.InsertNextCell(4)
        for i in face:cells.InsertCellPoint(i)
    poly=vtk.vtkPolyData();poly.SetPoints(p);poly.SetPolys(cells)
    clean=vtk.vtkCleanPolyData();clean.SetInputData(poly);clean.SetTolerance(1e-8)
    norm=vtk.vtkPolyDataNormals();norm.SetInputConnection(clean.GetOutputPort());norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update()
    result=vtk.vtkPolyData();result.DeepCopy(norm.GetOutput());return result


def decorate(renderer,actors,preset):
    import vtk
    if preset not in ('clinic','home','court'):raise ValueError('Unknown environment')
    if 'studio_marker' in actors:raise ValueError('Already decorated')
    def mesh_actor(name,mesh,pos,color,spec=.08):
        if name in actors:raise ValueError('Duplicate prop '+name)
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(mesh);a=vtk.vtkActor();a.SetMapper(mapper);a.SetPosition(*pos);renderer.AddActor(a);actors[name]=a;material(a,color,spec);return a
    def material(a,color,spec=.08):
        p=a.GetProperty();p.SetColor(*color);p.SetInterpolationToPhong();p.SetAmbient(.32);p.SetDiffuse(.67);p.SetSpecular(spec);p.SetSpecularPower(35)
    def rounded(name,pos,d,c,r=.07,spec=.08):return mesh_actor(name,rounded_mesh(d,min(r,min(d)*.45)),pos,c,spec)
    def bevel(name,r,color=None,spec=.08):
        a=actors[name];b=a.GetBounds();d=tuple(b[i+1]-b[i] for i in (0,2,4));pos=tuple((b[i+1]+b[i])/2 for i in (0,2,4));c=color or a.GetProperty().GetColor();renderer.RemoveActor(a);del actors[name];return rounded(name,pos,d,c,r,spec)
    def ball(name,pos,scale,color):
        s=vtk.vtkSphereSource();s.SetRadius(1);s.SetThetaResolution(32);s.SetPhiResolution(20);s.Update();a=mesh_actor(name,s.GetOutput(),pos,color);a.SetScale(*scale);return a
    def shade(name,x,y,rx,ry):
        # Layered elliptical contact shading, not cast shadows. Fixed objects only.
        for i in range(4):
            a=ball(f'{name}_{i}',(x,y,FLOOR+.007+i*.001),(rx*(1-i*.14),ry*(1-i*.14),.0015),(.12,.16,.19));a.GetProperty().LightingOff();a.GetProperty().SetOpacity(.045+i*.017)
    ivory=(.87,.88,.83); silver=(.56,.61,.64); ink=(.14,.25,.30); teal=(.18,.49,.49); wood=(.62,.43,.26)
    # Make the floor markings flush and subtler, never alter the floor plane.
    for name,a in actors.items():
        if name.startswith(('tile_','plank')):
            a.GetProperty().SetColor(*((.61,.66,.65) if preset=='clinic' else (.60,.43,.29)))
    rounded('studio_marker',(0,5.51,.05),(15.6,.06,.17),(.40,.48,.49),.02)
    if preset=='clinic':
        for name,r,c in [('exam_base',.14,(.53,.62,.64)),('exam_cushion',.12,teal),('exam_pillow',.075,ivory),('cabinet',.09,ivory),('worktop',.05,ink),('sink',.045,(.72,.79,.80))]:bevel(name,r,c)
        for i in range(3):bevel(f'cabinet_panel{i}',.028,(.78,.84,.82));bevel(f'handle{i}',.022,silver,.24)
        # Inset plinth and visible frame below the examination couch.
        actors['exam_base'].SetScale(.75,.82,.75);actors['exam_base'].SetPosition(-3.3,2.5,.61)
        rounded('exam_lower_rail',(-3.3,2.5,.17),(1.23,2.5,.12),silver,.045,.22)
        shade('exam_ao',-3.3,2.5,1.25,1.9);shade('cabinet_ao',3.4,4.5,2.0,1.0)
        for x in (-3.86,-2.74):
            for y in (1.5,3.5):
                rounded(f'leg_{x}_{y}',(x,y,.19),(.19,.19,.78),silver,.04,.28)
        # Recessed basin with visible dark interior and raised rim.
        old=actors.pop('sink');renderer.RemoveActor(old)
        rounded('sink',(3.4,4.50,2.38),(1.26,.78,.07),(.41,.53,.55),.025,.18)
        for j in (-1,1):
            rounded(f'sink_long{j}',(3.4,4.50+j*.34,2.44),(1.26,.12,.13),(.72,.79,.80),.04,.20)
            rounded(f'sink_short{j}',(3.4+j*.57,4.50,2.44),(.12,.68,.13),(.72,.79,.80),.04,.20)
        # A window and layered glass panes; no image textures.
        rounded('window_recess',(-3.4,5.54,3.83),(3.4,.15,2.05),(.32,.44,.47),.06)
        for i in range(2):rounded(f'window_pane{i}',(-4.18+1.56*i,5.43,3.83),(1.48,.06,1.88),(.52,.76,.84),.025,.22)
        rounded('window_sill',(-3.4,5.32,2.78),(3.55,.40,.12),ivory,.05)
        for i in range(3):
            x=2.25+i*.32;rounded(f'supply{i}',(x,4.48,2.61),(.23,.25,.38),(.84,.89,.84),.05);rounded(f'supply_cap{i}',(x,4.48,2.84),(.18,.19,.08),teal,.025)
        rounded('dispenser',(5.35,5.47,3.17),(.49,.24,.68),ivory,.07)
        rounded('dispenser_slot',(5.35,5.32,3.05),(.31,.04,.11),ink,.02)
        for i in range(2):rounded(f'upper_cabinet{i}',(2.45+1.25*i,5.40,4.02),(1.15,.43,1.10),ivory,.06);rounded(f'upper_handle{i}',(2.45+1.25*i,5.14,3.73),(.31,.09,.07),silver,.027)
    elif preset=='home':
        for name in ['sofa_base','sofa_back',*[f'sofa_cushion{i}' for i in range(3)],'sofa_arm0','sofa_arm1']:bevel(name,.10)
        bevel('side_table',.10,wood);shade('sofa_ao',-3.15,3.5,2.1,1.15)
        for i in range(2):rounded(f'throw_pillow{i}',(-4.4+2.35*i,3.96,1.67),(.77,.31,.72),(.81,.67,.43) if i==0 else ivory,.13)
        for i in range(3):rounded(f'book{i}',(3.25,3.9,1.79+i*.075),(.64,.44,.065),[ink,teal,ivory][i],.015)
        for i in range(2):rounded(f'picture_frame{i}',(-4.5+1.55*i,5.54,3.85),(1.22,.08,.96),wood,.028);rounded(f'picture_panel{i}',(-4.5+1.55*i,5.48,3.85),(1.08,.035,.82),(.73,.80,.77),.012)
    else:
        # Replace the legacy raised arc tube with a flat painted annular strip.
        old=actors.pop('court_arc');renderer.RemoveActor(old)
        points=vtk.vtkPoints();polys=vtk.vtkCellArray()
        for j in range(65):
            angle=pi*j/64
            for r in (1.965,2.035):points.InsertNextPoint(r*cos(angle),-r*sin(angle),FLOOR+.009)
        for j in range(64):
            polys.InsertNextCell(4)
            for k in (2*j,2*j+2,2*j+3,2*j+1):polys.InsertCellPoint(k)
        strip=vtk.vtkPolyData();strip.SetPoints(points);strip.SetPolys(polys);mesh_actor('court_arc',strip,(0,0,0),ivory).GetProperty().LightingOff()
        bevel('backboard',.06,ivory);bevel('hoop_support',.055,silver,.28)
        for i in range(3):bevel(f'bleacher{i}',.06,ink)
        for i in range(4):rounded(f'wall_pad{i}',(-5.4+i*1.35,5.49,1.12),(1.27,.19,1.85),(.25,.40,.48),.08)
        rounded('pole_padding',(0,5.15,.78),(.55,.55,2.0),(.18,.39,.49),.13)
        for i in range(3):rounded(f'light_panel{i}',(-4.2+4.2*i,5.47,5.22),(2.4,.10,.35),(.90,.92,.87),.04)
    renderer.AutomaticLightCreationOff();renderer.RemoveAllLights()
    for pos,c,intensity in [((-4,-6,9),(1,.97,.92),.76),((5,-4,6),(.86,.94,1),.47),((0,4,7),(1,.96,.87),.61)]:
        l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,1,1.8);l.SetColor(*c);l.SetIntensity(intensity);renderer.AddLight(l)
    return actors
