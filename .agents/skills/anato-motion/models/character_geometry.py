"""R07 geometry refactored into an isolated procedural scene factory."""
from types import SimpleNamespace


def rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))


def shade(c,*factors):
    return tuple(x*f for x,f in zip(c,factors))


def tint(c,amount):
    return tuple(x+(1-x)*amount for x in c)


def build(config, shared=None):
    import vtk
    import numpy as np
    from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy,numpy_to_vtkIdTypeArray
    from scipy.interpolate import CubicSpline
    from motion_engine import ACTIONS, sample
    from expression_engine import sample_expression
    from natural_motion import validate as validate_motion, sample_motion, secondary, expression as natural_expression
    natural=config.get('motion_style','classic')=='natural'
    validate_motion(config.get('motion_style','classic'),config['action'])
    if natural and shared is not None: raise ValueError('Natural motion not registered for shared-world scenes')
    from morphology_engine import validate, face_variant, scaled_point
    morph_name=config.get('morphology','standard'); morph=validate(morph_name,config.get('detail','classic'),config['action'])
    diverse=morph_name!='standard'
    if diverse and shared is not None: raise ValueError('Nonstandard morphs are not registered for shared-world scenes')
    N=config['size']; active=config['action'] in ACTIONS
    studio_material=config.get('material','original')=='studio'
    if studio_material: from material_engine import apply, category, studio_lights
    tailored=config.get('detail')=='tailored'
    portrait=config.get('detail') in ('portrait','tailored')
    if tailored: from body_engine import jacket_mesh, pants_mesh, shoe_point
    detail=config.get('detail','classic') in ('refined','portrait','tailored')
    if portrait: from portrait_engine import HEAD_SCALE, EYE_SCALE, face_point, hair_mesh, lid_point
    if detail: from visual_engine import digit_paths, hand_mesh, nail_pose
    if shared is None:
     ren=vtk.vtkRenderer();ren.SetBackground(.10,.14,.20);ren.SetBackgroundAlpha(0)
     win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetAlphaBitPlanes(1);win.SetMultiSamples(4);win.SetSize(N,N);win.AddRenderer(ren)
     ren.AutomaticLightCreationOff()
     for pos,col,intensity in [(( -4,-6,9),(1,.90,.83),.85),((5,-3,5),(.78,.88,1),.48),((1,4,7),(1,.91,.77),.65)]:
      l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,3);l.SetColor(*col);l.SetIntensity(intensity);ren.AddLight(l)
     if studio_material:studio_lights(ren)
    else:
     ren,win=shared
    root=vtk.vtkAssembly();ren.AddActor(root)
    if diverse: root.SetOrigin(0,0,-.206);root.SetScale(*morph.body)
    SK, HAIR, J, DARK, GREEN, WHITE, PANTS = (rgb(config['palette'][k]) for k in ('skin','hair','jacket','trim','cuffs','shirt','pants')); LIP=shade(SK,.48,.31,.32)
    actors=[]
    material_palette=dict(skin=SK,hair=HAIR,jacket=J,pants=PANTS,shirt=WHITE,cuffs=GREEN)
    def actor(poly,c,group=None,spec=.18):
     m=vtk.vtkPolyDataMapper();m.SetInputData(poly);a=vtk.vtkActor();a.SetMapper(m);p=a.GetProperty();p.SetColor(*c);p.SetInterpolationToPhong();p.SetAmbient(.26);p.SetDiffuse(.76);p.SetSpecular(spec);p.SetSpecularPower(25);(group if group is not None else root).AddPart(a);actors.append(a)
     if studio_material:
      kind=category(c,material_palette)
      if kind:apply(a,kind)
     return a

    topology_cache={}
    def topology(nu,nv):
     key=(nu,nv)
     if key not in topology_cache:
      i=np.arange(nu-1)[:,None];j=np.arange(nv)[None,:];k=(j+1)%nv
      quads=np.stack([i*nv+j,i*nv+k,(i+1)*nv+k,(i+1)*nv+j],axis=-1).reshape(-1,4)
      indices=np.concatenate([quads.ravel(),np.arange(nv-1,-1,-1),np.arange((nu-1)*nv,nu*nv)])
      lengths=np.concatenate([np.full(len(quads),4),[nv,nv]])
      offsets=np.concatenate([[0],np.cumsum(lengths)])
      cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(offsets.astype(np.int64),deep=True),numpy_to_vtkIdTypeArray(indices.astype(np.int64),deep=True));topology_cache[key]=cells
     return topology_cache[key]

    def mesh(P,nu,nv):
     p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.asarray(P,dtype=np.float32),deep=True));poly=vtk.vtkPolyData();poly.SetPoints(p);poly.SetPolys(topology(nu,nv));norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SplittingOff();norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update();return norm.GetOutput()

    def surf(fn,nu=56,nv=40):
     P=[fn(i/(nu-1),2*np.pi*j/nv) for i in range(nu) for j in range(nv)];return mesh(P,nu,nv)

    def ell(center,r,c,group=None,rot=None,spec=.17):
     s=vtk.vtkSphereSource();s.SetRadius(1);s.SetThetaResolution(40);s.SetPhiResolution(30);s.Update();a=actor(s.GetOutput(),c,group,spec);a.SetPosition(*center);a.SetScale(*r)
     if rot:a.SetOrientation(*rot)
     return a

    def sweep_poly(pts,rads,nu=25,nv=20,depth=1.,folds=0.):
     pts=np.array(pts,float);rads=np.array(rads,float);u=np.linspace(0,1,len(pts));t=np.linspace(0,1,nu);p=CubicSpline(u,pts,axis=0,bc_type='natural')(t);r=np.maximum(.001,CubicSpline(u,rads,bc_type='natural')(t))
     i=np.arange(nu);v=p[np.minimum(i+1,nu-1)]-p[np.maximum(i-1,0)];v/=np.maximum(1e-8,np.linalg.norm(v,axis=1,keepdims=True));b=np.cross(v,[0.,1.,0.]);mask=np.linalg.norm(b,axis=1)<.08;b[mask]=np.cross(v[mask],[1.,0.,0.]);b/=np.maximum(1e-8,np.linalg.norm(b,axis=1,keepdims=True));q=np.cross(v,b);a=np.arange(nv)*2*np.pi/nv
     radius=r[:,None]*(1+folds*np.sin(33*t[:,None]+3*np.cos(a)[None,:])*np.exp(-((t[:,None]-.56)/.25)**2));P=p[:,None,:]+radius[:,:,None]*(np.cos(a)[None,:,None]*b[:,None,:]+depth*np.sin(a)[None,:,None]*q[:,None,:]);return mesh(P.reshape(-1,3),nu,nv)

    def tube(pts,r,c,g=None):return actor(sweep_poly(pts,[r]*len(pts),max(20,len(pts)*5),12),c,g)
    def update(a,pts,r,nu=25,nv=20,depth=1.,folds=0.):a.GetMapper().SetInputData(sweep_poly(pts,r,nu,nv,depth,folds))
    def assembly():a=vtk.vtkAssembly();root.AddPart(a);return a
    body=assembly();head=assembly();legs_group=assembly();legs=[]
    if portrait: head.SetScale(*(a*b for a,b in zip(HEAD_SCALE,morph.head)))
    if config['action'] in ('sit','stand','sit_stand'):
     chair=(.43,.49,.54)
     def box(center,dim,color):
      c=vtk.vtkCubeSource();c.SetCenter(*center);c.SetXLength(dim[0]);c.SetYLength(dim[1]);c.SetZLength(dim[2]);c.Update();actor(c.GetOutput(),color)
     box((0,.54,.48),(1.22,.93,.10),chair)
     box((0,.96,1.16),(1.22,.11,.94),chair)
     for x in (-.51,.51):
      for y in (.15,.91):box((x,y,.11),(.09,.09,.68),chair)
      box((x,.96,.74),(.09,.09,.55),chair)
    # Torso with continuous curved garment surface; front faces negative y.
    zv=np.array([1.30,1.43,1.8,2.15,2.55,2.8,3.02,3.12,3.20]); rx=np.array([.60,.66,.62,.61,.71,.79,.71,.46,.28]); ry=np.array([.34,.37,.34,.35,.38,.36,.32,.26,.22]);sx=CubicSpline(zv,rx);sy=CubicSpline(zv,ry)
    def torso(u,a):
     z=zv[0]+u*(zv[-1]-zv[0]);r=1+.008*np.cos(9*a+z*4)+.009*np.sin(5*a-z*8)
     if detail:r+=.022*np.sin(12*z+3*np.cos(a))*np.exp(-((z-1.60)/.25)**2)+.013*np.cos(10*a+7*z)*np.exp(-((z-2.23)/.55)**2)
     return (sx(z)*np.cos(a)*r,sy(z)*np.sin(a)*r,z)
    jacket=actor(surf(torso,76,64) if detail else surf(torso),J,body,.09 if detail else .18)
    if tailored:jacket.GetMapper().ScalarVisibilityOff()
    # Shirt visible in central opening as continuous sculpted inset surface.
    def panel(u,a):
     z=1.41+u*1.69; w=.15+.095*u; x=w*np.cos(a); y=-sy(z)*np.sqrt(max(.01,1-(x/sx(z))**2))-.018+.045*np.sin(a);return x,y,z
    actor(surf(panel,40,36),WHITE,body)
    for side in [-1,1]:
     pts=[(side*(.15+.095*u),-sy(1.42+1.64*u)-.028,1.42+1.64*u) for u in np.linspace(0,1,12)];tube(pts,.018,DARK,body)
     # collar softly folded
     P=[(side*.20,-.23,3.19),(side*.39,-.20,3.10),(side*.43,-.33,2.94),(side*.29,-.40,2.83),(side*.22,-.39,2.98),(side*.14,-.27,3.13)]
     # thick rounded collar with a smooth tapered sweep
     actor(sweep_poly([(side*.20,-.22,3.17),(side*.32,-.29,3.06),(side*.37,-.35,2.89)],[.12,.115,.055],28,24,.45),DARK,body)
     tube([(side*.34,-.32,1.76),(side*.43,-.31,1.86),(side*.50,-.28,1.97)],.022,DARK,body)
    if detail:
     for side in (-1,1):
      tube([(side*.19,-sy(z)*np.sqrt(1-(.19/sx(z))**2)-.016,z) for z in np.linspace(1.45,2.77,18)],.006,tint(J,.17),body)
      for i in range(8):
       u=i/8; x=side*(.34+.14*u);z=1.76+.19*u;y=-sy(z)*np.sqrt(max(.01,1-(x/sx(z))**2))-.022
       tube([(x,y,z),(x+side*.011,y-.002,z+.012)],.004,tint(J,.24),body)
    # waist and trousers
    pelvis=ell((0,0,1.33),(.59,.34,.25),PANTS,body);ell((0,-.01,1.26),(.59,.35,.09),(.09,.075,.065),body);ell((0,-.357,1.26),(.09,.024,.055),(.57,.60,.59),body)
    pants_actor=None; shoes=[]
    if tailored:
     pelvis.SetVisibility(0)
     pants_actor=actor(vtk.vtkPolyData(),PANTS,legs_group if active else body,.08);pants_actor.GetMapper().ScalarVisibilityOff()
    for s in [-1,1]:
     leg=actor(sweep_poly([(s*.31,0,1.34),(s*.33,.015,.77),(s*.35,-.015,.20),(s*.36,-.02,.02)],[.31,.26,.20,.17],32,32,.98),PANTS,legs_group if active else body)
     shoe=ell((s*.36,-.10,-.07),(.22,.40,.13),(.12,.17,.22),legs_group if active else body);sole=ell((s*.36,-.12,-.14),(.23,.41,.06),(.72,.73,.70),legs_group if active else body);legs.append((leg,shoe,sole))
     if tailored:
      for a in (leg,shoe,sole):a.SetVisibility(0)
      sh=vtk.vtkAssembly();(legs_group if active else body).AddPart(sh);sh.SetPosition(s*.36,0,.02);shoes.append(sh)
      actor(surf(lambda u,a:shoe_point(u,a),48,48),(.12,.17,.22),sh,.12)
      actor(surf(lambda u,a:shoe_point(u,a,True),44,48),(.72,.73,.70),sh,.08)
      # Toe panel and five laces placed on the instep surface.
      for j in range(5):
       yy=-.025-j*.052;zz=.080-.008*j/4
       tube([(-.092,yy,zz-.009),(0,yy-.013,zz),(.092,yy,zz-.009)],.009,(.75,.77,.76),sh)
      tube([(-.14,-.31,-.03),(0,-.43,-.035),(.14,-.31,-.03)],.009,(.36,.43,.47),sh)

    ell((0,0,3.26),(.24,.22,.37),SK,body)
    # head in local coords z=0 around center. Sculpted front via gaussian nose and cheeks.
    head.SetOrigin(0,0,0)
    def face(u,a):
     t=np.pi*u; z=.79*np.cos(t);x=.60*np.sin(t)*np.cos(a);y=.49*np.sin(t)*np.sin(a);front=max(0.,-np.sin(a))**8
     # jaw slightly narrower, forehead broad
     x*=.88+.14*np.exp(-((z-.13)/.46)**2); y-=front*(.15*np.exp(-(x/.13)**2-((z+.01)/.20)**2)+.075*np.exp(-(x/.20)**2-((z+.33)/.20)**2)+.042*np.exp(-((abs(x)-.30)/.14)**2-((z+.10)/.19)**2))
     if detail:
      x*=1+.10*np.exp(-((z+.39)/.20)**2)
      y-=front*(.068*np.exp(-(x/.115)**2-((z+.062)/.095)**2)+.037*np.exp(-((abs(x)-.09)/.055)**2-((z+.09)/.065)**2))
      y+=front*.026*np.exp(-((abs(x)-.235)/.14)**2-((z-.16)/.125)**2)
     return x,y,z
    face_actor=actor(surf(lambda u,a:face_variant(face_point(u,a),a,morph) if diverse else face_point(u,a),120,112) if portrait else (surf(face,100,96) if detail else surf(face,75,72)),SK,head,.10 if portrait else (.13 if detail else .23))
    if portrait and not studio_material:face_actor.GetProperty().SetAmbient(.44);face_actor.GetProperty().SetDiffuse(.66)
    # ears, inner cartilage and nasal tip integrated visually
    for s in [-1,1]:
     ell((s*.55,-.015,-.02),(.14,.105,.20),SK,head,rot=(0,s*12,0));ell((s*.61,-.079,-.025),(.073,.034,.125),shade(SK,.72,.58,.57),head)
    if not detail:ell((0,-.548,-.055),(.125,.104,.104),SK,head)
    for s in [-1,1]:
     if not detail:ell((s*.072,-.604,-.102),(.023,.013,.013),shade(SK,.30,.21,.23),head)
    # hair cap with asymmetric hairline, raised quiff
    # angular a=-pi/2 front. cap t varies with direction
    def hair(u,a):
     front=max(0.,-np.sin(a)); side=abs(np.cos(a)); limit=1.92-.89*front**3-.29*side; t=.002+u*limit; x=.626*np.sin(t)*np.cos(a);y=.525*np.sin(t)*np.sin(a)+.035;z=.81*np.cos(t)+.035;z+=.16*np.exp(-((x-.15)/.42)**2-((y+.21)/.35)**2)*np.sin(t+.35)
     if detail:
      qf=np.exp(-((x-.13)/.43)**2-((y+.30)/.25)**2);z+=.22*qf*np.sin(t+.25);y-=.13*qf;z+=.012*np.cos(42*x+12*y)*qf; x+=.095*qf
     return x,y,z
    hair_actor=actor(hair_mesh(morph.hair) if portrait else (surf(hair,84,92) if detail else surf(hair,60,72)),HAIR,head,.18 if portrait else (.21 if detail else .29))
    if portrait:hair_actor.GetMapper().ScalarVisibilityOff()
    if not detail:ell((.12,-.24,.68),(.48,.30,.20),HAIR,head,rot=(3,-15,-10),spec=.28)
    # strands as broad sculpted ribbons (subtle)
    for i in range(0 if detail else 5):
     x=-.26+i*.105;tube([(x,-.41,.63),(x+.11,-.47,.73),(x+.24,-.35,.81),(x+.29,-.19,.79)],.018,tint(HAIR,.045),head)
    # eyes: globes, iris, pupil, highlights in local groups, independent blink
    E=[];B=[]; lids=[]
    for s in [-1,1]:
     g=vtk.vtkAssembly();head.AddPart(g);g.SetPosition(s*.235,-.451,.16)
     ell((0,0,0),(.117,.040,.124) if detail else (.117,.053,.142),(.95,.94,.87),g)
     if detail:
      ell((-.008,-.037,.003),(.069,.019,.090),(.24,.14,.075),g);ell((-.008,-.054,.003),(.046,.010,.065),(.023,.018,.017),g);ell((-.028,-.064,.035),(.014,.004,.017),(1,1,.98),g);ell((.008,-.064,-.019),(.006,.003,.008),(.9,.9,.87),g)
     else:ell((-.013,-.049,.003),(.067,.021,.092),(.22,.12,.065),g);ell((-.013,-.067,.003),(.043,.012,.064),(.023,.018,.017),g);ell((-.034,-.079,.039),(.017,.006,.020),(1,1,.98),g);ell((.005,-.079,-.022),(.008,.004,.010),(.9,.9,.87),g)
     E.append(g)
     # lids follow curved eye socket; upper dark lash rim
     if detail:
      lids.append(tuple(tube([(s*.235-.12,-.485,.16),(s*.235,-.515,.16+sign*.12),(s*.235+.12,-.485,.16)],.014,shade(SK,.78,.61,.54) if sign>0 else shade(SK,.98,.90,.82),head) for sign in (1,-1)))
     else:tube([(s*.235+x,-.485-.022*np.cos(x/.12),.16+.135*np.sqrt(max(0,1-(x/.125)**2))) for x in np.linspace(-.122,.122,10)],.014,shade(SK,.44,.31,.30),head)
     b=tube([(s*.235+x,-.44-.037*np.cos(x/.14),.37+.045*np.cos(x/.15*1.57)+s*x*.06) for x in np.linspace(-.15,.15,12)],.033,HAIR,head);B.append(b)
    if diverse and morph.glasses:
     frames=(.16,.18,.20)
     for side in (-1,1):
      pts=[(side*.235+.147*np.cos(a),-.553,.16+.122*np.sin(a)) for a in np.linspace(0,2*np.pi,37)]
      tube(pts,.012,frames,head)
      tube([(side*.382,-.553,.16),(side*.51,-.36,.17),(side*.56,-.08,.15)],.012,frames,head)
     tube([(-.09,-.553,.18),(0,-.583,.21),(.09,-.553,.18)],.012,frames,head)
    # cheek dimples, lips; animated smile via dynamic curve
    mouth_cavity=ell((0,-.544,-.352),(.135,.012,.001),shade(SK,.23,.13,.15),head)
    mouth=tube([(-.16,-.48,-.32),(0,-.525,-.35),(.16,-.48,-.32)],.021,LIP,head)
    lower=tube([(-.13,-.48,-.35),(0,-.53,-.38),(.13,-.48,-.35)],.022,shade(SK,.81,.60,.63),head)
    # continuous arm geometry and hands. hand axes local: x across palm, y depth, z toward fingertips.
    arms=[]; fused=[]
    for s in [-1,1]:
     a=actor(sweep_poly([(s*.65,0,2.86),(s*.90,0,2.34),(s*.95,-.05,1.84)],[.26,.20,.15]),J,body)
     cuff=actor(sweep_poly([(s*.95,-.05,1.84),(s*.95,-.06,1.70)],[.16,.15]),GREEN,body)
     h=vtk.vtkAssembly();body.AddPart(h)
     if detail:
      fused.append(actor(hand_mesh(s,digit_paths(s,.4,0)),SK,h,.12));fused[-1].GetMapper().ScalarVisibilityOff()
     else:ell((0,0,.12),(.137,.081,.18),SK,h);ell((s*.072,-.015,.13),(.073,.070,.115),SK,h)
     fingers=[];nails=[]
     for j in range(4):
      f=None if detail else actor(sweep_poly([(0,0,0),(0,0,.1),(0,0,.2)],[.044,.037,.025]),SK,h);fingers.append(f)
      nail=ell((0,0,.2),(.020,.006,.026) if detail else (.026,.008,.043),tint(SK,.28 if detail else .48),h,spec=.22 if detail else .35);nails.append(nail)
     thumb=None if detail else actor(sweep_poly([(0,0,0),(.1,0,.1),(.15,0,.2)],[.061,.05,.033]),SK,h)
     tn=ell((0,0,.2),(.023,.007,.024) if detail else (.027,.009,.037),tint(SK,.28 if detail else .48),h)
     arms.append((a,cuff,h,fingers,nails,thumb,tn))
     if tailored:a.SetVisibility(0)
    # Camera: waist-up, close enough to inspect fingers and face, 3/4 view
    cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(1.92);cam.SetFocalPoint(0,0,2.91);cam.SetPosition(2.9,-10,4.05);cam.SetViewUp(0,0,1)

    def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
    def pose(t, override=None):
     state=override if override is not None else ((sample_motion if natural else sample)(config['action'],config['seconds'],t) if active else None)
     if override is not None and not active:raise ValueError("State override requires active motion geometry")
     real_t=t; t=t*6/config['seconds']
     extra=secondary(real_t,config['action']) if natural else None
     breath=.012*np.sin(2*np.pi*t/3.4);body.SetPosition(0,0,breath);body.SetOrientation(0,1.2*np.sin(t*1.1),2*np.sin(t*.7));head.SetPosition(0,0,3.79+breath);head.SetOrientation(1.5*np.sin(t*1.8),-3.2*np.sin(t*1.1),-8+6*smooth(t/1.8)-4*smooth((t-4.4)/1.1))
     if tailored: leg_poses={s:((s*.32,0,1.34),(s*.33,.015,.77),(s*.36,-.02,.02)) for s in (-1,1)};arm_poses={}
     if state:
      y=state['root_y'];drop=state['drop'];angle=state['lean'];rad=np.radians(angle);body.SetOrigin(0,0,1.34);body.SetPosition(0,y,-drop);body.SetOrientation(angle,0,0);legs_group.SetPosition(0,y,0);head.SetPosition(0,y-2.45*np.sin(rad),1.34-drop+2.45*np.cos(rad));head.SetOrientation(angle+state['head_pitch'],0,-5)
      for i,side in enumerate((-1,1)):
       leg,shoe,sole=legs[i];hip,kn,ank=map(np.array,state['legs'][side]);update(leg,[hip,hip*.55+kn*.45,kn,kn*.45+ank*.55,ank],[.30,.27,.235,.20,.17],32,30,.98);shoe.SetPosition(*(ank+[0,-.08,-.09]));sole.SetPosition(*(ank+[0,-.10,-.16]))
       if tailored:leg_poses[side]=(hip,kn,ank);shoes[i].SetPosition(*ank)
     if natural:
      rx,ry,rz=head.GetOrientation();head.SetOrientation(rx+extra['head_pitch'],ry+extra['head_roll'],rz+extra['head_yaw'])
     if tailored:pants_actor.GetMapper().SetInputData(pants_mesh(leg_poses))
     ex=(natural_expression if natural else sample_expression)(config['expression'],config['seconds'],min(config['seconds'],t*config['seconds']/6),state)
     sm=ex['smile']; opening=ex['mouth_open']
     if portrait: ex=dict(ex,mouth_corner=ex['mouth_corner']*.70); opening*=.85
     for g in E:g.SetScale(EYE_SCALE[0],EYE_SCALE[1],EYE_SCALE[2]*ex['aperture']) if portrait else g.SetScale(1,1,ex['aperture'])
     if detail:
      for i,(upper,low) in enumerate(lids):
       side=(-1,1)[i]
       for sign,lid in ((1,upper),(-1,low)):
        xs=np.linspace(-.118,.118,15);pts=[(side*.235+x,-.483-.029*np.sqrt(max(0,1-(x/.12)**2)),.16+sign*.118*ex['aperture']*np.sqrt(max(0,1-(x/.12)**2))) for x in xs]
        if portrait:pts=[lid_point(side,x,sign,ex['aperture']) for x in xs]
        update(lid,pts,[.003+.009*np.sin(np.pi*j/14) for j in range(15)],32,12)
     for i,b in enumerate(B):
      side=(-1,1)[i]; xx=np.linspace(-.15,.15,12)
      pts=[(side*.235+x,-.44-.037*np.cos(x/.14),.37+.045*np.cos(x/.15*1.57)+side*x*.06+.022*sm+ex['brow_inner']*(1-side*x/.15)/2+ex['brow_outer']*(1+side*x/.15)/2) for x in xx]
      update(b,pts,([.008+.025*np.sin(np.pi*j/11)**.65 for j in range(12)] if detail else [.033]*12),28,12)
     mouth_cavity.SetScale(.135,.015,max(.001,opening*.60));mouth_cavity.SetPosition(0,-.548,-.353-opening*.35)
     x=np.linspace(-.16,.16,13);pts=[(v,-.492-.052*(1-(v/.17)**2),-.345+ex['mouth_corner']*(abs(v)/.16)**1.6) for v in x];update(mouth,pts,([.004+.008*np.sin(np.pi*i/12) for i in range(13)] if detail else [.012+.01*np.sin(np.pi*i/12) for i in range(13)]),30,12)
     pts2=[(v,-.493-.052*(1-(v/.17)**2),-.366+ex['mouth_corner']*(abs(v)/.16)**1.6-opening*(1-(v/.16)**2)) for v in x];update(lower,pts2,([.003+.010*np.sin(np.pi*i/12) for i in range(13)] if detail else [.007+.014*np.sin(np.pi*i/12) for i in range(13)]),30,12)
     for k,s in enumerate([-1,1]):
      a,c,h,fs,ns,th,tn=arms[k];lift=smooth((t-.35-k*.45)/1.4)*(1-.70*smooth((t-4.1-k*.25)/1.45));lift*= {'idle':0.,'explain':1.,'present':float(s>0)}.get(config['action'],0.);gesture=np.sin(3*t+k)*lift*.045
      shoulder=np.array([s*.57,.015,2.83]);elbow=np.array([s*(.85+.16*lift),-.02-.15*lift,2.34+.03*lift]);wrist=np.array([s*(.91+.35*lift+gesture),-.10-.47*lift,1.83+1.02*lift]);
      # right hand lifted higher, left supports lower
      if s<0:wrist[2]-=.34*lift;wrist[0]+=.14*lift
      if state:shoulder,elbow,wrist=map(np.array,state['arms'][s])
      if tailored:arm_poses[s]=(shoulder,elbow,wrist)
      center=[shoulder,shoulder*.52+elbow*.48,elbow,elbow*.48+wrist*.52,wrist]
      if detail:center[0]=shoulder+np.array([-s*.13,0,.035])
      if not tailored:update(a,center,[.258,.247,.202,.178,.146],42 if detail else 32,36 if detail else 30,.94,.027 if detail else 0.)
      direction=(wrist-elbow);direction/=np.linalg.norm(direction);update(c,[wrist-direction*.135,wrist-direction*.06,wrist+direction*.035],[.154,.157,.144],14,28,.96)
      h.SetPosition(*(wrist+direction*.015));# hand pose via local z oriented along forearm with wrist articulation
      # base palm vertical down when neutral, up and slightly outward during gesture; rotate about y
      h.SetOrientation(12+25*lift, s*(168-136*lift),s*(-10+17*lift));
      if state:
       # Align local hand axis with forearm, preserving a stable lateral palm axis.
       z=direction; x=np.cross([0.,-1.,0.],z);x/=max(1e-9,np.linalg.norm(x));yy=np.cross(z,x);mat=vtk.vtkMatrix4x4()
       for row in range(3):
        for col,axis in enumerate((x,yy,z)):mat.SetElement(row,col,float(axis[row]))
        mat.SetElement(row,3,float((wrist+direction*.015)[row]))
       h.SetPosition(0,0,0);h.SetOrientation(0,0,0);h.SetUserMatrix(mat)
      flex=.32+.28*(.5+.5*np.sin(t*2.7+k))*(1-.6*lift)
      if natural:flex=float(np.clip(flex+extra['finger_relax'],0,1))
      if detail:
       pointing=state['pointing'] if state and config['action']=='point' and s==1 else 0.
       paths=digit_paths(s,flex,lift,pointing);fused[k].GetMapper().SetInputData(hand_mesh(s,paths))
       for nail,(pts,rs) in zip(ns+[tn],paths):
        mat=vtk.vtkMatrix4x4();m=nail_pose(pts,rs[-1]);nail.SetPosition(0,0,0);nail.SetOrientation(0,0,0)
        for row in range(4):
         for col in range(4):mat.SetElement(row,col,float(m[row,col]))
        nail.SetUserMatrix(mat)
       continue
      for j,(f,n) in enumerate(zip(fs,ns)):
       xx=(-.105+j*.068);ln=[.18,.23,.216,.175][j];spread=(j-1.5)*.024*lift; bend=flex+(.11 if j==3 else 0);bend=(bend*(1-state['pointing'])+(0.04 if j==0 else 1.9)*state['pointing']) if state and config['action']=='point' and s==1 else bend;root=np.array([xx,-.002,.235]);mid=root+np.array([spread*.5,-bend*.045,ln*.48]);tip=mid+np.array([spread*.5,-bend*.095,ln*.46]);
       if state and config['action']=='point' and s==1:
        ang=(0.04 if j==0 else 1.38)*state['pointing']+.24*(1-state['pointing']);mid=root+np.array([0,-ln*.48*np.sin(ang),ln*.48*np.cos(ang)]);tip=mid+np.array([0,-ln*.46*np.sin(ang*1.7),ln*.46*np.cos(ang*1.7)])
       update(f,[root,root*.47+mid*.53,mid,tip],[.043,.039,.033,.023],22,16);n.SetPosition(*(tip+np.array([0,.019,-.025])));n.SetOrientation(-bend*38,0,0)
      sign=-1 if s>0 else 1;tr=np.array([sign*.10,-.005,.09]);tm=tr+np.array([sign*.085,-.024,.065]);tt=tm+np.array([sign*(.055+.03*lift),-.048,.072]);update(th,[tr,tm,tt],[.063,.047,.031],22,18);tn.SetPosition(*(tt+np.array([0,.02,-.015])));tn.SetOrientation(0,sign*42,0)
     if tailored:jacket.GetMapper().SetInputData(jacket_mesh(arm_poses))
     cam.SetPosition(2.25+.45*np.cos(t*.55),-10,3.9);cam.SetFocalPoint(0,-.06,2.94)
     if config['camera']=='full':cam.SetParallelScale(2.65);cam.SetFocalPoint(0,0,2.22);cam.SetPosition(2.25+.45*np.cos(t*.55),-10,2.95)
     if state:
      y=state['root_y'];cam.SetPosition(7.3 if config['action'] in ('walk','limp') else 2.4,y-10,3.0 if config['camera']=='full' else 3.9);cam.SetFocalPoint(0,y,2.18 if config['camera']=='full' else 2.94)
      if config['action'] in ('sit','stand','sit_stand','balance_recovery'):cam.SetPosition(7.2,-9,3.0);cam.SetFocalPoint(0,.10,2.12)

     if diverse:
      cam.SetFocalPoint(*scaled_point(cam.GetFocalPoint(),morph)); cam.SetPosition(*scaled_point(cam.GetPosition(),morph))
      cam.SetParallelScale((2.65 if config["camera"]=="full" else 1.92)*max(morph.body))

    def frame(t):
     pose(t);win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGBA();f.ReadFrontBufferOff();f.Update();return vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(N,N,4)[::-1].copy()
    return SimpleNamespace(head=head, frame=frame, pose=pose, close=win.Finalize if shared is None else lambda:ren.RemoveActor(root), renderer=ren, window=win, root=root, body=body, hands=[a[2] for a in arms], fused_hands=fused, garment_meshes=(jacket,pants_actor) if tailored else (), leg_actors=tuple(x[0] for x in legs))
