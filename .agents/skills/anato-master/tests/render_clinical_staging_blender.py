"""Blender technical staging proxy; not a realistic skinned actor. Run with -- output-dir."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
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
cube("Asiento",(0,-.31,.42),(.48,.45,.10),seat)
cube("Respaldo",(0,-.53,.72),(.48,.08,.49),seat)
for x in (-.19,.19):
    for y in (-.48,-.14):cube("Pata",(x,y,.20),(.045,.045,.40),wood)
cube("Mesa auxiliar",(-1.05,-.95,.70),(.75,.45,.06),wood)
for x in (-1.35,-.75):
    for y in (-1.1,-.8):cube("Pata mesa",(x,y,.34),(.05,.05,.68),wood)
cube("Libro",(-1.02,-.94,.76),(.22,.16,.05),shirt)
pelvis=ellipsoid("Pelvis",pants); torso=ellipsoid("Torso",shirt); head=ellipsoid("Cabeza",skin); cap=ellipsoid("Cabello",hair); neck=ellipsoid("Cuello",skin)
parts={}
for s in ("L","R"):
    for name,m in (("thigh",pants),("shin",pants),("arm",shirt),("forearm",skin),("hand",skin),("shoe",shoes)):
        parts[name+s]=ellipsoid(name+s,m)
for f,pose in enumerate(data["poses"],1):
    V=lambda name:Vector(pose[name])
    h=(V("hipL")+V("hipR"))/2; sh=(V("shoulderL")+V("shoulderR"))/2
    axis=(sh-h).normalized(); orient=axis.to_track_quat("Z","Y")
    key(pelvis,f,h,(.17,.125,.12),orient)
    key(torso,f,(h+sh)/2,(.205,.135,(sh-h).length/2+.07),orient)
    key(neck,f,sh+axis*.065,(.065,.065,.085),orient)
    center=sh+axis*.195
    key(head,f,center,(.102,.108,.139),orient)
    key(cap,f,center+axis*.071,(.106,.111,.081),orient)
    for s in ("L","R"):
        limb(parts["thigh"+s],f,V("hip"+s),V("knee"+s),.084,.093)
        limb(parts["shin"+s],f,V("knee"+s),V("ankle"+s),.059,.072)
        limb(parts["arm"+s],f,V("shoulder"+s),V("elbow"+s),.056,.061)
        limb(parts["forearm"+s],f,V("elbow"+s),V("wrist"+s),.044,.050)
        key(parts["hand"+s],f,V("wrist"+s)-Vector((0,0,.034)),(.044,.030,.068),orient)
        key(parts["shoe"+s],f,V("ankle"+s)+Vector((0,.065,-.036)),(.075,.145,.054))
def light(name,pos,power,size,color,target):
    bpy.ops.object.light_add(type="AREA",location=pos); o=bpy.context.object; o.name=name; o.data.energy=power; o.data.shape="DISK";o.data.size=size;o.data.color=color
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
light("Principal",(2.5,2.6,4),480,3,(1,.86,.73),(0,0,.9))
light("Relleno",(-2,1.4,2.6),260,2.5,(.70,.84,1),(0,0,.9))
light("Contraluz",(.8,-1.7,3),340,2,(.84,.96,1),(0,0,1))
bpy.ops.object.camera_add(location=(3.4,4.5,2.15)); cam=bpy.context.object; cam.rotation_euler=(Vector((0,-.05,.86))-cam.location).to_track_quat("-Z","Y").to_euler(); cam.data.type="ORTHO";cam.data.ortho_scale=2.7;scene.camera=cam
scene.world=bpy.data.worlds.new("Ambiente");scene.world.use_nodes=True;scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.3,.34,.4,1);scene.world.node_tree.nodes["Background"].inputs[1].default_value=.35
scene.render.engine="CYCLES";scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.render.fps=24
scene.frame_start=1;scene.frame_end=data["frames"];scene.render.image_settings.file_format="PNG";scene.render.filepath=str(out/"frames"/"frame_")
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"escena_clinica.blend"))
bpy.ops.render.render(animation=True)
