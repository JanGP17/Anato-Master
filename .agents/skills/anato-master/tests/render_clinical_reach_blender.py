"""New stylized clinical reach diagnostic; editable mesh geometry and camera envelope."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import clinical_staging as cs
out=Path(sys.argv[sys.argv.index("--")+1])
data=json.loads((out/"poses.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def mat(name,color,rough=.62):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1); bs.inputs["Roughness"].default_value=rough
    return m
skin=mat("Piel",(.53,.30,.20)); shirt=mat("Tejido azul",(.055,.29,.39)); pants=mat("Pantalón",(.12,.16,.22)); shoes=mat("Calzado",(.13,.12,.115)); hair=mat("Cabello",(.07,.04,.025))
floor=mat("Suelo",(.40,.45,.47)); wall=mat("Muro",(.67,.73,.72)); seat=mat("Tapizado",(.18,.30,.32)); wood=mat("Madera",(.39,.24,.13))
def cube(name,pos,scale,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos); ob=bpy.context.object; ob.name=name; ob.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    be=ob.modifiers.new("Bordes","BEVEL"); be.width=.018; be.segments=3
    ob.modifiers.new("Normales","WEIGHTED_NORMAL"); ob.data.materials.append(m); return ob
def ellipsoid(name,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16); o=bpy.context.object; o.name=name; o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def key(o,f,loc,scale,rot=None):
    o.location=loc; o.scale=scale
    if rot is not None:o.rotation_mode="QUATERNION";o.rotation_quaternion=rot
    for field in ("location","scale","rotation_quaternion"):
        if field!="rotation_quaternion" or rot is not None:o.keyframe_insert(field,frame=f)
def limb(o,f,a,b,r1,r2):
    a,b=Vector(a),Vector(b); d=b-a
    key(o,f,(a+b)/2,(r1,r2,d.length/2+.035),d.to_track_quat("Z","Y"))
cube("Suelo",(0,0,-.05),(8,8,.1),floor)
cube("Pared posterior",(0,-2.1,1.6),(6,.1,3.2),wall)
cube("Pared lateral",(-2.6,0,1.6),(.1,4.4,3.2),wall)
table=cube("Mesa alta",(.62,.56,.99),(.65,.58,.06),wood)
for x in (.34,.9):
    for y in (.32,.8):cube("Pata mesa",(x,y,.48),(.055,.055,.96),wood)
cube("Panel de madera",(-.88,-1.96,1.28),(.65,.045,1.75),wood)
accent=mat("Cerámica marfil",(.86,.83,.73),.25)
dark=mat("Pupila",(.04,.03,.025)); white=mat("Ojos",(.76,.72,.65))
# A hollow vessel with a separate closed handle; both follow the cup track.
def mug_mesh():
    rings=[(.0,-.09),(.058,-.09),(.065,-.08),(.065,.075),(.061,.09),(.052,.09),(.051,.072),(.051,-.072),(.0,-.072)]
    segments=48; vertices=[(rad*math.cos(j*2*math.pi/segments),rad*math.sin(j*2*math.pi/segments),z) for rad,z in rings for j in range(segments)]
    faces=[(i*segments+j,i*segments+(j+1)%segments,(i+1)*segments+(j+1)%segments,(i+1)*segments+j) for i in range(len(rings)-1) for j in range(segments)]
    me=bpy.data.meshes.new("Cerámica hueca");me.from_pydata(vertices,[],faces);me.update()
    obj=bpy.data.objects.new("Taza",me);scene.collection.objects.link(obj);obj.data.materials.append(accent)
    for f in me.polygons:f.use_smooth=True
    return obj
mug=mug_mesh()
bpy.ops.mesh.primitive_torus_add(major_radius=.044,minor_radius=.008,major_segments=40,minor_segments=12,rotation=(math.pi/2,0,0))
handle=bpy.context.object;handle.name="Asa";handle.data.materials.append(accent);handle.parent=mug;handle.location=(-.074,0,0)
for f in handle.data.polygons:f.use_smooth=True
pelvis=ellipsoid("Pelvis",pants);torso=ellipsoid("Torso",shirt);head=ellipsoid("Cabeza",skin);cap=ellipsoid("Cabello",hair);neck=ellipsoid("Cuello",skin)
# Facial features remain stylized, deliberately avoiding photorealism.
nose=ellipsoid("Nariz",skin); ears=[ellipsoid("Oreja"+s,skin) for s in ("L","R")]
eyes=[ellipsoid("Ojo"+s,white) for s in ("L","R")]; pupils=[ellipsoid("Pupila"+s,dark) for s in ("L","R")]
parts={}
for s in ("L","R"):
    for name,m in (("hand",skin),("thumb",skin),("shoe",shoes)):
        parts[name+s]=ellipsoid(name+s,m)

# Continuous tapered limb surface, baked as editable absolute mesh shape keys.
# This is a stylized mesh, not anatomically accurate muscle deformation.
RINGS=18; SIDES=20
def surface(a,b,c,radii):
    a,b,c=map(Vector,(a,b,c)); u=(b-a).normalized(); v=(c-b).normalized()
    x=b-u*.065;y=b+v*.065
    def center(t):
        if t<.43:return a.lerp(x,t/.43)
        if t<=.57:
            k=(t-.43)/.14;return x*(1-k)**2+b*(2*k*(1-k))+y*k*k
        return y.lerp(c,(t-.57)/.43)
    vertices=[]
    for i in range(RINGS):
        t=i/(RINGS-1); point=center(t); tangent=(center(min(1,t+.002))-center(max(0,t-.002))).normalized()
        normal=tangent.cross(Vector((1,0,0)))
        if normal.length<.01:normal=tangent.cross(Vector((0,1,0)))
        normal.normalize();other=tangent.cross(normal).normalized()
        j=min(2,int(t*3));k=t*3-j;r=radii[j]*(1-k)+radii[j+1]*k
        for h in range(SIDES):
            angle=h*2*math.pi/SIDES;vertices.append(point+r*(normal*math.cos(angle)+other*math.sin(angle)))
    return vertices
def limb_mesh(name,first,materials,sleeve=False):
    faces=[(i*SIDES+j,i*SIDES+(j+1)%SIDES,(i+1)*SIDES+(j+1)%SIDES,(i+1)*SIDES+j) for i in range(RINGS-1) for j in range(SIDES)]
    faces.extend([tuple(reversed(range(SIDES))),tuple(range((RINGS-1)*SIDES,RINGS*SIDES))])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(first,[],faces);mesh.update();obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
    for m in materials:obj.data.materials.append(m)
    for f in mesh.polygons:
        f.use_smooth=True
        if sleeve and f.index//SIDES>=5:f.material_index=1
    obj.shape_key_add(name="Base",from_mix=False);obj.data.shape_keys.use_relative=False
    return obj
limbs={}
for f,pose in enumerate(data["poses"],1):
    V=lambda name:Vector(pose[name])
    h=(V("hipL")+V("hipR"))/2;sh=(V("shoulderL")+V("shoulderR"))/2
    axis=(sh-h).normalized();orient=axis.to_track_quat("Z","Y")
    key(pelvis,f,h,(.17,.12,.115),orient)
    key(torso,f,(h+sh)/2,(.192,.132,(sh-h).length/2+.075),orient)
    key(neck,f,sh+axis*.065,(.065,.061,.085),orient)
    center=sh+axis*.195
    key(head,f,center,(.102,.101,.136),orient)
    key(cap,f,center+axis*.072,(.105,.104,.077),orient)
    def local(dx,dy,dz):return center+orient@Vector((dx,dy,dz))
    key(nose,f,local(0,.095,-.005),(.023,.026,.03),orient)
    for i,sign in enumerate((-1,1)):
        key(ears[i],f,local(sign*.101,0,-.006),(.022,.035,.042),orient)
        key(eyes[i],f,local(sign*.038,.088,.027),(.022,.015,.014),orient)
        key(pupils[i],f,local(sign*.038,.101,.027),(.009,.006,.009),orient)
    for side in ("L","R"):
        for name,ids,radii,mats,sleeve in (
          ("leg",("hip","knee","ankle"),(.096,.081,.064,.047),[pants],False),
          ("arm",("shoulder","elbow","wrist"),(.062,.052,.044,.029),[shirt,skin],True)):
            name+=side; verts=surface(*(V(t+side) for t in ids),radii)
            if f==1:limbs[name]=limb_mesh(name,verts,mats,sleeve)
            obj=limbs[name];k=obj.shape_key_add(name=f"Pose {f}",from_mix=False)
            k.interpolation="KEY_LINEAR"
            for vert,coord in zip(k.data,verts):vert.co=coord
            obj.data.shape_keys.eval_time=k.frame;obj.data.shape_keys.keyframe_insert("eval_time",frame=f)
        wrist=V("wrist"+side);fore=(wrist-V("elbow"+side)).normalized()
        handrot=fore.to_track_quat("Z","Y")
        key(parts["hand"+side],f,wrist+fore*.029,(.039,.026,.054),handrot)
        key(parts["thumb"+side],f,wrist+Vector((.026,.016,0)),(.017,.021,.030),handrot)
        key(parts["shoe"+side],f,V("ankle"+side)+Vector((0,.055,-.036)),(.071,.135,.054))
    mug.location=V("cup");mug.keyframe_insert("location",frame=f)
def light(name,pos,power,size,color,target):
    bpy.ops.object.light_add(type="AREA",location=pos); o=bpy.context.object; o.name=name; o.data.energy=power; o.data.shape="DISK";o.data.size=size;o.data.color=color
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
light("Principal",(2.5,2.6,4),480,3,(1,.86,.73),(0,0,.9))
light("Relleno",(-2,1.4,2.6),260,2.5,(.70,.84,1),(0,0,.9))
light("Contraluz",(.8,-1.7,3),340,2,(.84,.96,1),(0,0,1))
# Protect actual evaluated meshes across the entire action, not only initial skeleton.
protected=[pelvis,torso,head,cap,neck,nose,*ears,*eyes,*pupils,*parts.values(),*limbs.values(),mug,handle,table]
points=[]
for f in range(1,data["frames"]+1):
    scene.frame_set(f);deps=bpy.context.evaluated_depsgraph_get()
    for obj in protected:
        ev=obj.evaluated_get(deps)
        points.extend([list(ev.matrix_world@Vector(c)) for c in ev.bound_box])
fit=cs.orthographic_fit(points,[-.75,-1,-.24],16/9,.105)
bpy.ops.object.camera_add(location=fit["position"]);cam=bpy.context.object;cam.rotation_euler=(Vector(fit["target"])-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=fit["ortho_scale"];scene.camera=cam

scene.world=bpy.data.worlds.new("Ambiente");scene.world.use_nodes=True;scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.3,.34,.4,1);scene.world.node_tree.nodes["Background"].inputs[1].default_value=.35
scene.render.engine="CYCLES";scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.render.fps=24
scene.frame_start=1;scene.frame_end=data["frames"];scene.render.image_settings.file_format="PNG";scene.render.filepath=str(out/"frames"/"frame_")
# Verify Blender projection rather than relying on the mathematical fit alone.
minx=miny=1.;maxx=maxy=0.
for f in range(1,data["frames"]+1):
    scene.frame_set(f);deps=bpy.context.evaluated_depsgraph_get()
    for obj in protected:
        ev=obj.evaluated_get(deps)
        for c in ev.bound_box:
            p=world_to_camera_view(scene,cam,ev.matrix_world@Vector(c))
            minx=min(minx,p.x);maxx=max(maxx,p.x);miny=min(miny,p.y);maxy=max(maxy,p.y)
            if p.z<=0:raise ValueError("actor detrás de cámara")
if min(minx,miny,1-maxx,1-maxy)<.09:raise ValueError("encuadre fuera del margen")
fit["proyeccion_real"]=[minx,miny,maxx,maxy];fit["estado"]="ENCUADRE_VALIDADO_REVISION_MANUAL"
(out/"encuadre.json").write_text(json.dumps(fit,indent=2))
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"escena_clinica.blend"))
bpy.ops.render.render(animation=True)
