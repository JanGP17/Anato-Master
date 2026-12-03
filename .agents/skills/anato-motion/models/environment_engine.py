"""Procedural VTK environments sharing the actual character renderer and world coordinates."""
from math import cos, sin, pi, atan2, degrees, hypot

PRESETS = ('clinic', 'home', 'court')
FLOOR = -.23


def build(renderer, preset):
    if preset not in PRESETS:
        raise ValueError('Unknown environment')
    import vtk
    actors = {}
    def shape(name, source, color, position=None, scale=None, rotation=None):
        source.Update(); mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(source.GetOutputPort())
        actor=vtk.vtkActor(); actor.SetMapper(mapper)
        prop=actor.GetProperty(); prop.SetColor(*color); prop.SetAmbient(.32); prop.SetDiffuse(.68); prop.SetSpecular(.10); prop.SetSpecularPower(20)
        if position is not None: actor.SetPosition(*position)
        if scale is not None: actor.SetScale(*scale)
        if rotation is not None: actor.SetOrientation(*rotation)
        renderer.AddActor(actor); actors[name]=actor; return actor
    def box(name, p, d, c):
        s=vtk.vtkCubeSource(); s.SetXLength(d[0]); s.SetYLength(d[1]); s.SetZLength(d[2]); return shape(name,s,c,p)
    def sphere(name,p,d,c):
        s=vtk.vtkSphereSource(); s.SetThetaResolution(32); s.SetPhiResolution(24); return shape(name,s,c,p,d)
    def tube(name, pts, radius, color, closed=False):
        points=vtk.vtkPoints(); lines=vtk.vtkCellArray(); line=vtk.vtkPolyLine(); line.GetPointIds().SetNumberOfIds(len(pts)+int(closed))
        for i,p in enumerate(pts): points.InsertNextPoint(*p); line.GetPointIds().SetId(i,i)
        if closed: line.GetPointIds().SetId(len(pts),0)
        lines.InsertNextCell(line); poly=vtk.vtkPolyData(); poly.SetPoints(points); poly.SetLines(lines)
        f=vtk.vtkTubeFilter(); f.SetInputData(poly); f.SetRadius(radius); f.SetNumberOfSides(12); f.CappingOn(); return shape(name,f,color)
    def floor_line(name,a,b,color):
        dx,dy=b[0]-a[0],b[1]-a[1]
        mark=box(name,((a[0]+b[0])/2,(a[1]+b[1])/2,FLOOR+.004),(hypot(dx,dy),.026,.006),color); mark.SetOrientation(0,0,degrees(atan2(dy,dx))); return mark
    white=(.88,.90,.90); navy=(.15,.24,.32); teal=(.18,.52,.53); wood=(.66,.48,.31); metal=(.42,.48,.51)
    renderer.SetBackground(.14,.20,.27); renderer.SetBackgroundAlpha(1)
    box('floor',(0,0,FLOOR-.09),(16,16,.18),wood if preset=='court' else (.68,.72,.72) if preset=='clinic' else (.64,.51,.39))
    box('back_wall',(0,5.7,2.9),(16,.15,6.3),(.77,.83,.84) if preset=='clinic' else (.82,.78,.71) if preset=='home' else (.23,.32,.40))
    box('left_wall',(-7.8,0,2.9),(.15,11.5,6.3),(.64,.71,.72) if preset=='clinic' else (.69,.65,.59) if preset=='home' else (.20,.27,.34))
    if preset=='clinic':
        box('wall_band',(0,5.59,1.0),(15.8,.04,1.25),(.55,.72,.72))
        # Examination couch, cabinet and sink are static independent meshes.
        box('exam_base',(-3.3,2.5,.43),(1.45,2.8,1.30),metal)
        box('exam_cushion',(-3.3,2.5,1.2),(1.65,3.1,.30),teal)
        box('exam_pillow',(-3.3,3.55,1.4),(1.45,.85,.18),white)
        box('cabinet',(3.4,4.62,1.02),(3.35,1.55,2.45),white)
        box('worktop',(3.4,4.60,2.31),(3.55,1.7,.13),navy)
        for i in range(3):
            x=2.32+1.08*i; box(f'cabinet_panel{i}',(x,3.82,1.1),(1.00,.07,2.1),(.72,.79,.80)); box(f'handle{i}',(x,3.75,1.55),(.36,.10,.05),metal)
        box('sink',(3.4,4.50,2.42),(1.26,.78,.12),(.72,.78,.79)); tube('faucet',[(3.4,4.92,2.39),(3.4,4.92,2.83),(3.4,4.54,2.83),(3.4,4.54,2.65)],.045,metal)
        box('sign',(0,5.55,3.88),(1.5,.06,1.5),white); box('cross_v',(0,5.49,3.88),(.30,.04,.96),teal); box('cross_h',(0,5.48,3.88),(.96,.04,.30),teal)
        for i in range(-5,6): floor_line(f'tile_x{i}',(i*1.4,-6),(i*1.4,5.6),(.57,.63,.63))
        for i in range(-4,5): floor_line(f'tile_y{i}',(-7.7,i*1.4),(7.7,i*1.4),(.57,.63,.63))
    elif preset=='home':
        box('rug',(-3.0,2.0,FLOOR+.008),(4.4,3.4,.016),(.64,.56,.47))
        box('sofa_base',(-3.15,3.55,.48),(3.85,1.7,1.05),teal)
        box('sofa_back',(-3.15,4.28,1.34),(3.85,.38,1.65),teal)
        for i in range(3):box(f'sofa_cushion{i}',(-4.33+1.18*i,3.48,1.02),(1.11,1.35,.24),(.24,.60,.60))
        for i,x in enumerate((-5.0,-1.3)):box(f'sofa_arm{i}',(x,3.54,1.25),(.32,1.75,.67),teal)
        box('side_table',(3.25,3.9,.8),(1.3,1.3,1.9),wood); box('lamp_pole',(3.25,3.9,2.28),(.09,.09,1.1),metal); sphere('lamp_shade',(3.25,3.9,2.95),(.47,.47,.37),(.94,.84,.65))
        box('window_frame',(1.8,5.54,3.9),(3.3,.12,2.15),white); box('window_glass',(1.8,5.45,3.9),(3.05,.04,1.9),(.41,.69,.83)); box('window_bar',(1.8,5.41,3.9),(.09,.04,1.92),white); box('window_bar_h',(1.8,5.41,3.9),(3.05,.04,.09),white)
    else:
        for i in range(-10,11):floor_line(f'plank{i}',(i*.72,-7.7),(i*.72,5.6),(.57,.39,.25))
        for i,(a,b) in enumerate([((-6,-6),(6,-6)),((-6,4.8),(6,4.8)),((-6,-6),(-6,4.8)),((6,-6),(6,4.8)),((-2,0),(2,0)),((-2,0),(-2,4.8)),((2,0),(2,4.8))]):floor_line(f'court_line{i}',a,b,white)
        tube('court_arc',[(2*cos(pi*i/48),-2*sin(pi*i/48),FLOOR+.025) for i in range(49)],.035,white)
        box('hoop_support',(0,5.2,2.5),(.18,.18,5.3),metal); box('backboard',(0,4.9,4.85),(2.2,.15,1.4),white); box('backboard_target',(0,4.81,4.65),(.85,.04,.48),(.19,.33,.43))
        tube('rim',[(.48*cos(2*pi*i/40),4.12+.48*sin(2*pi*i/40),4.42) for i in range(40)],.045,(.95,.31,.12),True)
        for i in range(12):
            a=2*pi*i/12; tube(f'net{i}',[(.48*cos(a),4.12+.48*sin(a),4.42),(.31*cos(a+.18),4.12+.31*sin(a+.18),3.95)],.018,white)
        for i in range(3):box(f'bleacher{i}',(-4.9,4.0+i*.45,.22+i*.42),(3.1,.48,.8+i*.42),navy)
    shadow=sphere('contact_shade',(0,0,FLOOR+.004),(1.5,1.15,.006),(.14,.16,.18)); shadow.GetProperty().SetOpacity(.22); shadow.GetProperty().LightingOff()
    return actors
