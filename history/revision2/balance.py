"""Native close-up offsets, practicals, loose chips and silver aging.
Requires the local atrium and anatomy_spider modules. Blender 4.5 LTS.
All measurements are normalized marks on physical cameras, not pixels or paint.
"""
import bpy
import numpy as np
from math import sin,cos,pi,radians
from random import Random
from mathutils import Vector as V, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
import atrium as A
import anatomy_spider as S

VERSION='Balance 2.2'
TAG='_balance_21'
rng=Random(204978)
U,C=rng.uniform,rng.choice
X,Y,Z=A.X,A.Y,A.Z


def tag(value):
    return S.label(value)


def get(sc,fragment,kind=None):
    f=tag(fragment)
    return next((o for o in sc.objects if (kind is None or o.type==kind) and f in tag(o.name)),None)


def at(sc,f):
    sc.frame_set(f)
    bpy.context.view_layer.update()


def sample(ob):
    return [round(float(x),5) for x in ob]


def mat_nodes(m,t):
    return [n for n in m.node_tree.nodes if n.type==t] if m and m.use_nodes else []


def bsdf(m):
    return next(iter(mat_nodes(m,'BSDF_PRINCIPLED')),None)


def restrict(ob,start,end):
    for f,hide in [(start-1,True),(start,False),(end+1,True)]:
        ob.hide_render=hide
        ob.hide_viewport=hide
        ob.keyframe_insert(data_path='hide_render',frame=f)
        ob.keyframe_insert(data_path='hide_viewport',frame=f)
    A.constant(ob)
    return ob


def scale_curve(data,path,k=1.,offset=0.):
    ad=data.animation_data
    action=ad.action if ad else None
    fc=next((q for q in action.fcurves if q.data_path==path),None) if action else None
    if fc is not None:
        for key in fc.keyframe_points:
            for pt in (key.co,key.handle_left,key.handle_right):
                pt[1]=pt[1]*k+offset
        fc.update()
    else:
        obj=data
        parts=path.split('.')
        for name in parts[:-1]:
            obj=getattr(obj,name)
        setattr(obj,parts[-1],getattr(obj,parts[-1])*k+offset)


def power(sc,changes):
    result={}
    for o in sc.objects:
        if o.type!='LIGHT':
            continue
        for match,gain in changes.items():
            if tag(match) in tag(o.name):
                scale_curve(o.data,'energy',gain)
                result[o.name]=gain
                break
    return result


def lamp(col,title,p,q,w,color,size,kind='AREA',spread=70.,span=None):
    obj=A.lamp(col,A.ALL,'B · '+title,p,q,w,color,size,kind,spread)
    if span:
        restrict(obj,*span)
    return obj


def uv_center(sc,cam,ob):
    # Mean of the convex optical cage, not a luminosity or silhouette measurement.
    obj=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts=S.points(obj.data.vertices)
    lo,hi=np.percentile(pts,[3.2,96.8],axis=0)
    p=obj.matrix_world@V(((lo+hi)*.5).tolist())
    q=world_to_camera_view(sc,cam,p)
    return V((q.x,(1.-q.y)*.5625-.0729166667)),p


def strain_loom(sc,rep):
    # The S56 face uses the portrait's mechanical 35-ring optical stacks, not the
    # regular stunt rig. The Shutter drivers, jaw hooks and deformed cage stay intact.
    cache={}
    for ob in sc.objects:
        if ob.type!='MESH' or ob.data.uv_layers.get('Pattern') is None:
            continue
        for slot in ob.material_slots:
            m=slot.material
            if not m:
                continue
            role=S.role(ob,m,'Mask')
            if role not in ('study_lens','study_head','study_body'):
                continue
            if m not in cache:
                try:
                    new=S.study(m,role,'Mask')
                except ValueError as ex:
                    rep['warnings'].append(str(ex))
                    continue
                nt=new.node_tree
                bs=bsdf(new)
                ramp=nt.nodes.get('Substrate and ridge')
                if role=='study_lens':
                    if ramp:
                        ramp.color_ramp.elements[0].color=(.019,.081,.092,1.)
                        ramp.color_ramp.elements[1].color=(.279,.483,.539,1.)
                    if bs:
                        bs.inputs['Emission Strength'].default_value=.084
                        bs.inputs['Roughness'].default_value=.671
                        bs.inputs['Specular IOR Level'].default_value=.064
                        bs.inputs['Coat Weight'].default_value=.037
                elif role=='study_head':
                    if bs:
                        bs.inputs['Specular IOR Level'].default_value=.079
                        bs.inputs['Sheen Weight'].default_value=.026
                    if ramp:
                        ramp.color_ramp.elements[0].color=(.048,.00187,.00485,1.)
                        ramp.color_ramp.elements[1].color=(.327,.0067,.0144,1.)
                cache[m]=new
            slot.material=cache[m]
    rep['optical_materials']=[q.name for q in cache.values()]


def strain(sc,col,rep):
    at(sc,2737)
    cam=sc.camera
    lenses=[o for o in sc.objects if o.type=='MESH' and 'convex mesh' in tag(o.name)
            and 'lens' in tag(o.name)]
    if len(lenses)==2:
        obs=sorted([uv_center(sc,cam,q) for q in lenses],key=lambda r:r[0].x)
        a,b=obs[0][0],obs[1][0]
        # In full-gate widths. Active rows 280..1879, horizontal fit.
        center=(a+b)*.5
        goal=V((.4875,.15625))
        z=A.clamp(.134/max(.051,b.x-a.x),.986,1.026)
        current=V((.5,.2083333333))+(center-V((.5,.2083333333)))*z
        dx=A.clamp(current.x-goal.x,-.018,.018)
        dy=A.clamp(goal.y-current.y,-.038,.026)
        rep['lens_marks']=[sample(a),sample(b)]
    else:
        dx,dy,z=-.003,-.023,1.
        rep['warnings'].append('S56: using surveyed gate offset; optical count '+str(len(lenses)))
    d=cam.data
    sx,sy,mm=d.shift_x,d.shift_y,d.lens
    for f,weight in [(2702,0.),(2710,.0),(2718,.026),(2723,.098),(2727,.32),
                     (2731,.731),(2735,1.),(2739,1.),(2746,.906)]:
        d.shift_x=sx+dx*weight
        d.shift_y=sy+dy*weight
        d.lens=mm*(1.+(z-1.)*weight)
        for prop in ('shift_x','shift_y','lens'):
            d.keyframe_insert(data_path=prop,frame=f)
    rep['settled_gate']=[round(dx,6),round(dy,6),round(z,5)]
    scale_curve(d,'dof.aperture_fstop',.516)
    strain_loom(sc,rep)
    rep['lamp_scales']=power(sc,{'Sky | Window return':.486,'Sky | Upper key':.831,
                                 'Sky | Contour':.687,'Sky | Ambient gap':.691,
                                 'Pulse | Cowl':1.236,'Pulse | Glove':1.086})
    lamp(col,'Induction • cyan return',(-.444,.712,.021),(.0,1.063,-.016),2.46,
         (.087,.651,.884),(.21,.427))
    lamp(col,'Slide • warm deltoid',(-.163,.793,-.107),(-.028,1.051,-.086),.679,
         (1.,.413,.279),(.372,.161))
    # Keep the arc and pulse locations. Light the air in the existing closed mesh
    # volumes in lieu of an eye-ray-only emission shell.
    for j,rad in enumerate((.033,.119)):
        o=get(sc,'Air | Ion scatter '+str(j),'MESH')
        if not o or not o.material_slots:
            continue
        m=o.material_slots[0].material
        matname='B • plasma air '+str(j)
        A.volume(matname,'6cffe8' if j==0 else '41ddf7',4.2 if not j else 1.574,
                 .014,.0,fall=1.72 if j==0 else 1.93)
        new=A.MAT[matname]
        gain=new.node_tree.nodes.get('Emission Strength · local')
        old=m.node_tree if m and m.use_nodes else None
        act=old.animation_data.action if old and old.animation_data else None
        if act and gain:
            fc=next((f for f in act.fcurves if 'default_value' in f.data_path),None)
            if fc:
                for f in range(2702,2747):
                    gain.inputs[1].default_value=float(max(.0,fc.evaluate(f)))*(.94 if j==0 else .77)*(2.88/(2.*rad))
                    gain.inputs[1].keyframe_insert(data_path='default_value',frame=f)
        o.material_slots[0].material=new
        o.visible_diffuse=True;o.visible_glossy=True;o.visible_transmission=True
    A.volume('B • airborne powder','63bed5',.384,.026,fall=1.76)
    A.mist(col,A.ALL,'B • airborne powder',(-.399,1.002,.026),(.563,.691,.589))
    if len(lenses)==2:
        at(sc,2737)
        rep['settled_lens_marks']=[sample(uv_center(sc,cam,o)[0]) for o in lenses]




def fragment(b,p,r,depth,m,rng):
    """Watertight asymmetrical flake; local Z is its fracture normal."""
    a=rng.uniform(0.,pi)
    n=rng.randint(4,7)
    ring=[]
    for k in range(n):
        t=a+2*pi*k/n+rng.uniform(-.18,.18)
        ring.append(p+V((cos(t)*r*rng.uniform(.69,1.29),sin(t)*r*.76,-depth*.193)))
    top=[p+(q-p)*rng.uniform(.35,.86)+V((.08*r,-.09*r,depth*rng.uniform(.421,.98))) for q in ring]
    j=b.push(ring+top)
    b.poly([j+i for i in reversed(range(n))],m)
    for k in range(n):
        u,w=j+k,j+(k+1)%n
        b.poly((u,w,w+n,u+n),m)
    for k in range(1,n-1):
        b.poly((j+n,j+n+k,j+n+k+1),m)


def pickup(sc,col,rep):
    # Centimetre-scale contact module in a separate concrete insert bay around X=9.
    stage_origin=V((9.,0.,0.))
    rock=get(sc,'Slab / Pitted granite','MESH')
    if rock:
        A.mat('B · iron-rich screed','735648',.461,.121,'2b2422',(136.1,141.,119.))
        m=A.MAT['B · iron-rich screed']
        tree=m.node_tree
        bs=bsdf(m)
        bs.inputs['Specular IOR Level'].default_value=.224
        old=tree.nodes.get('Raised fibres')
        old.inputs['Distance'].default_value=.000776
        old.inputs['Strength'].default_value=.604
        q=tree.nodes.get('Mill coordinates')
        grain=A.node(tree,'TexNoise','Trowelled fines',-739,-284)
        grain.inputs['Scale'].default_value=1263.
        grain.inputs['Detail'].default_value=2.1
        A.wire(tree,q,'Object',grain,'Vector')
        scrape=A.node(tree,'Bump','Sand inclusions',-367,-343)
        scrape.inputs['Strength'].default_value=.379
        scrape.inputs['Distance'].default_value=.000245
        A.wire(tree,grain,'Fac',scrape,'Height')
        A.wire(tree,old,'Normal',scrape,'Normal');A.wire(tree,scrape,0,bs,'Normal')
        rock.material_slots[0].material=m
    for title,hi,metal in [('Feldspar','907951',.093),('Glimmer','928e7d',.427),
                           ('Flint','3c3027',.086),('Quartz','c0b3a1',.158)]:
        A.mat('B · '+title,hi,.286,metal)
    b=A.Batch(col,'B • clay and mica inclusion fan')
    rng_=Random(5851)
    for j in range(1674):
        x=U(-.119,.228)
        y=U(-.121,.141)
        if x*x+y*y<.00061 or (x<-.042 and y<.024):
            continue
        r=min(.00287,.000204+rng_.expovariate(1286.))
        if j%67==0:
            r*=1.413
        fragment(b,stage_origin+V((x,y,.000086)),r,r*U(.29,.891),
                 'B · '+C(('Flint','Flint','Glimmer','Feldspar','Quartz')),rng_)
    rep['pickup_chips_faces']=len(b.f)
    restrict(b.finish(),456,471)
    lamp(col,'Gate • sodium rake',stage_origin+V((.17,.189,.056)),stage_origin,
         .137,(1.,.601,.311),(.22,.028),span=(456,471))
    cam=get(sc,'07 | Pickup','CAMERA')
    if cam:
        cam.data.dof.aperture_fstop=3.27
    rep['pickup_lamps']=power(sc,{'Sodium key':1.01,'Window edge':.646,'Traveller':.494})


def mount_ray(sc,col,rep):
    # Retire the old animated crossfin and translated white box. A free-standing lamp,
    # bracket and two dusty lobes are set to the ceiling here. They do not follow the lens.
    for fragment_name in ('Emergency spot','Lens scatter'):
        o=get(sc,fragment_name,'MESH')
        if o:
            o.animation_data_clear()
            o.hide_render=True
            o.hide_viewport=True
            rep.setdefault('retired',[]).append(o.name)
    view=A.Survey(sc,478)
    span=(472,480)
    ray=view.ray(.205,.609)
    d=A.clamp((3.568-view.origin.z)/max(.22,ray.z),3.81,6.74)
    p=view.origin+ray*d
    p.z=min(3.78,p.z)
    p.y=max(4.816,p.y)
    beam=(view.origin-p+V((.17,.029,.17))).normalized()
    side=beam.cross(Z).normalized()
    A.mat('B · theatrical metal','202b34',.273,.526)
    A.mat('B · dielectric','7fb0c6',.135,.21,em=3.1)
    A.mat('B · discharge','e9ffff',.158,.1,em=73.3)
    b=A.Batch(col,'B • recovery projector and steel gimbal',bevel=.002)
    b.box((p.x,p.y,4.126),(.619,.187,.056),'B · theatrical metal')
    for side_sign in (-1.,1.):
        a=p-beam*.15+side*.119*side_sign
        b.bar(a,V((a.x,a.y,4.136)),.024,.022,'B · theatrical metal')
        b.rod(a,a-side*.033*side_sign,.021,'B · theatrical metal')
    for lo,hi,r,m in [(-.244,-.137,.11,'theatrical metal'),(-.14,-.037,.089,'theatrical metal'),
                      (-.031,-.004,.072,'dielectric'),(-.007,.02,.036,'discharge')]:
        b.rod(p+beam*lo,p+beam*hi,r,'B · '+m,24)
    b.round(p+beam*.02,.031,'B · discharge',16,10)
    restrict(b.finish(),*span)
    lamp(col,'West • cyan projector',p+beam*.121,p+beam*d,366.,(.391,.824,.973),.049,
         'SPOT',25.,span)
    lamp(col,'West • vault lift',p+beam*.348,None,29.1,(.333,.792,.943),.197,'POINT',span=span)
    domains=[('B • recovery aureole','f1fff8',10.29,.042,2.33,(.57,.61,.541),.149),
             ('B • recovery spill','59d5f7',.786,.013,2.314,(2.36,1.88,1.719),.448),
             ('B • recovery cone','97e3ff',1.184,.012,1.566,1.014,.039)]
    for name,clr,emis,den,fall,r,offset in domains:
        cone=isinstance(r,float)
        A.volume(name,clr,emis,den,cone,fall)
        if cone:shaft_fade(name)
        fog=A.mist(col,A.ALL,name,p+beam*offset,r,beam*(d*.754) if cone else None)
        restrict(fog,*span)
    rep['projector']=sample(p)


def material_tint(m,color,name):
    """A multiplicative trim preserves every existing procedural grain and bump."""
    bs=bsdf(m)
    if not bs:
        return
    s=bs.inputs['Base Color']
    if s.is_linked:
        tree=m.node_tree
        prior=s.links[0].from_socket
        b=S.Nodes(tree)
        mixed=b.mix(1.,prior,(*color,1.),name,'MULTIPLY')
        mixed.node.location=bs.location+V((-234.,396.))
        b.put(bs,'Base Color',mixed)
    else:
        old=s.default_value
        s.default_value=tuple(float(a*b) for a,b in zip(old[:3],color))+(1.,)


def receipt(sc,ctrl,rep,col):
    """Bring the moving contact up with its cord, then roll the illuminated T
    out from under the finger. The new final seat lies in the same tangent plane."""
    if ctrl.parent or ctrl.rotation_mode!='QUATERNION':
        rep['warnings'].append('Beacon is constrained: existing bearing retained.')
        return
    strands=[q for q in sc.objects if tag(q.name) in ('filament 11','filament 12','filament 13')]
    # Pan at 24 fps, maintaining the far endpoint on the web hand.
    for f,dx,dy in ((476,.037,.056),(477,.032,.078),(478,-.003,.003)):
        at(sc,f)
        c=sc.camera
        v=c.matrix_world.to_quaternion()
        delta=v@V((dx,dy,0.))
        ctrl.location+=delta
        ctrl.keyframe_insert(data_path='location',frame=f)
        # The luminous die faces the camera as the cartridge spins.
        src=ctrl.rotation_quaternion.copy()
        target=(c.matrix_world.translation-ctrl.location).normalized()
        n=src@Z
        turn=n.rotation_difference(target)
        if n.dot(target)<.68:
            q=Quaternion((1.,0.,0.,0.)).slerp(turn,.546 if f!=478 else .413)@src
            if q.dot(src)<0.:q.negate()
            delta+=q@V((0.,.0075,.004))-src@V((0.,.0075,.004))
            ctrl.rotation_quaternion=q
            ctrl.keyframe_insert(data_path='rotation_quaternion',frame=f)
        for o in strands:
            if o.parent or o.rotation_mode!='QUATERNION':
                continue
            strand=o.rotation_quaternion@Z*o.scale.z-delta
            o.location+=delta
            q=strand.to_track_quat('Z','Y')
            if q.dot(o.rotation_quaternion)<0:q.negate()
            o.rotation_quaternion=q
            o.scale.z=max(.001,strand.length)
            for prop in ('location','rotation_quaternion','scale'):
                o.keyframe_insert(data_path=prop,frame=f)
    # Roll between finger and thumb. The case is still keyed to the shoulder
    # along the old display normal; a 19 mm shift is wholly within its sole.
    for f in range(493,520):
        at(sc,f)
        t=A.clamp((f-493)/4.,0.,1.)
        t=t*t*(3.-2.*t)
        q=ctrl.rotation_quaternion.copy()
        ctrl.location+=q@V((-.0149,-.01154,.0011))*t
        ctrl.rotation_quaternion=q@Quaternion(Z,radians(133.)*t)
        ctrl.keyframe_insert(data_path='rotation_quaternion',frame=f)
        ctrl.keyframe_insert(data_path='location',frame=f)
    rep['beacon_recoil']=[o.name for o in strands]
    # Preserve the original time-varying pressure, failure, battery and color
    # drivers. Extend their emitter through a narrow rib on the edge of the case.
    faces=get(sc,'Backlit T • 36 channels','MESH')
    if faces and len(faces.material_slots):
        lit=next((q.material for q in faces.material_slots if q.material and 'hot cathode' in tag(q.material.name)),None)
        if lit:
            A.MAT['B · spine']=lit
            h=A.Batch(col,'B • luminous perimeter of T')
            h.box((0.,.0136,.00698),(.01057,.00049,.00121),'B · spine')
            for m in (-1,1):
                h.box((m*.00558,.01166,.00698),(.00065,.00361,.00111),'B · spine')
            rim=h.finish()
            rim.parent=faces.parent
            restrict(rim,472,519)
            rep['emitter']=rim.name
    for m in list(bpy.data.materials):
        if 'beacon |' not in tag(m.name) or not m.use_nodes:continue
        bs=bsdf(m)
        if not bs:continue
        name=tag(m.name)
        if name.endswith(('hot cathode','ruby guide')):
            tree=m.node_tree
            # The strength socket is already driven. Multiply its emission colour,
            # never disconnect the keyed gain or replace the hand-built diode.
            power=bs.inputs['Emission Color']
            if power.is_linked:continue
            data=tree.animation_data
            if data:
                for fc in data.drivers:
                    if 'Emission Color' in fc.data_path or fc.data_path==power.path_from_id('default_value'):
                        if fc.array_index==1:fc.driver.expression='0.57*('+fc.driver.expression+')'
            power.default_value[0]=2.11
            for f,value in [(456,1.52),(471,1.52),(472,5.91),(479,5.91),(481,1.58),
                            (492,1.71),(495,4.16),(499,3.73),(503,1.85),(519,1.85)]:
                power.default_value[0]=value
                power.keyframe_insert(data_path='default_value',index=0,frame=f)


def shaft_fade(name):
    tree=A.MAT[name].node_tree
    u=S.Nodes(tree)
    sep=tree.nodes.get('Axial station')
    gain=tree.nodes.get('Emission Strength · local')
    fade=tree.nodes.get('Photometric rolloff')
    if not sep or not gain or not fade:return
    # No hard cap at the end of the physical cone. Dim the outer three quarters
    # and break the beam into diverging radial shafts from the barn doors.
    tail=u.smooth(sep.outputs['Z'],.382,.994,1.,0.,'Air extinction')
    edge=tree.nodes['Aperture axis'].outputs[0]
    split=u.node('SeparateXYZ','Radial plane');u.put(split,0,edge)
    angle=u.scalar('ARCTAN2',split.outputs[1],split.outputs[0],'Blade angles')
    band=u.scalar('SINE',u.mul(angle,9.))
    streak=u.smooth(band,.667,.993,.34,1.564,'Louver shafts')
    tend=u.mul(u.mul(fade.outputs[0],tail),streak)
    u.put(gain,0,tend)
    u.put(tree.nodes['Density · local'],0,tend)
    u.finish(tree.nodes['Volume only'])


def exposed_shoulder(sc,rep):
    # Coat the actual H2 bind-space geometry. Use a slightly deeper dry pigment
    # and little islands of persistent perspiration so motion cannot slide the grain.
    for m in bpy.data.materials:
        if not tag(m.name).startswith('h2 / skin • live tissue'):continue
        bs=bsdf(m)
        if not bs:continue
        material_tint(m,(.544,.514,.461),'Shadow side • wet pigment')
        g=m.node_tree
        u=S.Nodes(g)
        dye=u.attr('H2 / rest m')
        drops=u.noise(dye,551.,3.78,'Condensation')
        spread=u.noise(dye,48.7,2.12,'Perspiration • pools')
        weight=u.smooth(u.add(drops,u.mul(spread,1.14)),.961,1.346,.109,.579,'Silken islands')
        u.put(bs,'Coat Weight',weight)
        u.put(bs,'Coat Roughness',u.smooth(drops,.317,.677,.277,.128,'Pooling specular'))
        u.put(bs,'Coat IOR',1.49)
        prior=bs.inputs['Normal'].links[0].from_socket if bs.inputs['Normal'].is_linked else None
        bump=u.node('Bump','Grain • droplets')
        u.put(bump,'Strength',.464);u.put(bump,'Distance',.000356)
        u.put(bump,'Height',drops)
        if prior is not None:u.put(bump,'Normal',prior)
        u.put(bs,'Coat Normal',bump.outputs[0])
        u.finish(next(q for q in g.nodes if q.type=='OUTPUT_MATERIAL'))
        rep.setdefault('sweat',[]).append(m.name)


def recovery(sc,col,rep):
    pickup(sc,col,rep)
    exposed_shoulder(sc,rep)
    b=get(sc,'08 | Receive','CAMERA')
    d=get(sc,'09 | Press','CAMERA')
    if b:
        scale_curve(b.data,'lens',.877)
        scale_curve(b.data,'shift_x',1.,-.038)
        scale_curve(b.data,'shift_y',1.,.028)
        b.data.dof.aperture_fstop=3.095
    if d:
        scale_curve(d.data,'lens',.957)
        scale_curve(d.data,'shift_x',1.,-.031)
        scale_curve(d.data,'shift_y',1.,.005)
        d.data.dof.aperture_fstop=4.308
    mount_ray(sc,col,rep)
    rep['recovery_lamps']=power(sc,{'Welder / theatre left':.372,
                                    'Hard light / east bank':.423,'Cold rim / radiator':.71,
                                    'Spill / exposed tungsten':.383,'Kicker / wet muscle':1.236})
    # The plate-glass walls are the real key. Restrict their self-lighting to avoid
    # lifting the back of the foreground performer on the reverse.
    for m in list(bpy.data.materials):
        key=tag(m.name)
        if key=='pressed tin':
            material_tint(m,(.256,.296,.346),'Cool tin · underexposure')
        if key=='shadow wall':
            material_tint(m,(.345,.428,.456),'Dark cavity')
        if key=='veiled slats' and bsdf(m):
            bsdf(m).inputs['Emission Strength'].default_value=2.626
        if key in ('veiled sky','clear sky'):
            for n in mat_nodes(m,'EMISSION'):
                n.inputs['Strength'].default_value*=.623
    lamp(col,'East • shoulder rim',(-.836,13.127,2.971),(-.176,12.291,2.372),
         81.4,(.757,.956,1.),(.616,.078),span=(481,519))
    # Small source fixed inside the actual pop-out module. Its die follows the existing
    # landed housing, including the dips in battery/press animation, never screen marks.
    beacon=get(sc,'BEACON | CONTROL','EMPTY')
    if beacon:
        receipt(sc,beacon,rep,col)
        l=lamp(col,'Contact • amber pulse',(.0,.011,.014),None,.0,
               (1.,.186,.032),.013,'POINT',span=(472,519))
        l.parent=beacon
        for f,w in [(472,.0),(476,.019),(478,.097),(481,.023),(492,.019),(496,.127),
                    (498,.057),(501,.0),(504,.0),(505,.081),(507,.0),(508,.067),
                    (510,.018),(511,.0),(512,.071),(513,.0),(519,.0)]:
            l.data.energy=w
            l.data.keyframe_insert(data_path='energy',frame=f)
        rep['module_practical']=l.name
    # Preserve the correlated layer of the distant wall, but put a true strip light
    # behind the actor. This is masked to the short reverse while the web recoils.
    lamp(col,'Reverse • sun strip',(-1.781,10.848,3.42),(-.42,11.632,2.498),
         107.,(.617,.804,1.),(.316,1.301),span=(472,480))
    lamp(col,'West • sweat grazing strip',(.09,12.984,2.56),(-.129,12.251,2.343),
         19.2,(.879,1.,.913),(.51,.036),span=(481,519))
    # Short blue snatch on the bracelet as it crosses the shaft.
    lamp(col,'West • bracelet snatch',(.12,11.169,2.419),(.312,11.451,2.594),
         7.8,(.431,.741,.894),(.139,.291),span=(472,480))
    rep['reframed']=[o.name for o in (b,d) if o]




def soften_head(sc,col,rep):
    # H2 uses its own local modelling chart. Work in that space and parent the
    # additional short, tapered baby hairs to the actual head, not to the mirror.
    face=get(sc,'Sculpt | Face','MESH')
    if not face:
        rep['warnings'].append('Sculpt | Face unavailable; groom left intact')
        return
    pts=S.points(face.data.vertices)
    x,y,z=pts.T
    screen_h=155.-250.*z
    anterior=195.-250.*y
    temple=np.clip(np.abs(x)/.899,0.,1.)
    line=-29.+83.*temple**2+6.*np.sin(13.*x)+3.*np.sin(48.*x+.413)
    d=screen_h-line
    f=S.ease(anterior,87.,183.)*S.ease(d,49.,-15.)
    att=face.data.attributes.get('H2 / dermis')
    if att is None:
        att=next((a for a in face.data.attributes if 'dermis' in tag(a.name) and a.domain=='POINT'),None)
    if att is not None and att.domain=='POINT' and att.data_type in ('FLOAT_COLOR','BYTE_COLOR'):
        colors=np.empty((len(pts),4),'f')
        att.data.foreach_get('color',colors.ravel())
        # Muted olive on the lit brow; darken the scalp into the roots progressively.
        colors[:,:3]*=np.asarray([.923,.681,.651])[None,:]
        colors[:,:3]*=1.-f[:,None]*np.asarray([.688,.674,.559])[None,:]
        colors[:,:3]=np.clip(colors[:,:3],0.,1.)
        att.data.foreach_set('color',S.mem(colors))
        face.data.update()
        rep['follicle_field']=int((f>.033).sum())
    A.mat('B · soot roots','141917',.627)
    A.mat('B · weathered roots','282e26',.671)
    b=A.Batch(col,'B • short forelocks at the brow')
    ids=np.flatnonzero((d>-19.)&(d<16.)&(anterior>132.)&(np.abs(x)<.927))
    if len(ids)<12:
        rep['warnings'].append('Face topology outside forelock bounds')
        return
    # Restrict the feathering to the outer front surface, tapering towards the temples.
    g=np.random.default_rng(3571)
    ix=g.choice(ids,min(751,len(ids)),replace=False)
    for j in ix:
        root=V(pts[j].tolist())
        out=V((root.x*.28,-1.,.206)).normalized()
        t=U(.034,.12)
        strand=V((U(-.48,.256)+.247*root.x,.163,1.)).normalized()*t
        low=root-out*.0042
        mid=root+out*U(.0051,.0147)+strand*.427
        tip=root+out*.011+strand
        mat='B · soot roots' if U(0.,1.)>.269 else 'B · weathered roots'
        r=U(.0011,.0037)
        b.rod(low,mid,r,mat,4,.81*r)
        b.rod(mid,tip,.81*r,mat,4,r*.102)
    ob=b.finish()
    ob.parent=face
    rep['forelocks']=int(len(ix))


def aged_stone(sc,col,unit,rep):
    slab=get(sc,'Limestone • torn upper face','MESH')
    rail=get(sc,'Buckled rebar','MESH')
    if not slab:
        rep['warnings'].append('Physical limestone shell not found')
        return
    # The actual limestone is the emitter of debris. No smooth stand-in surface.
    p=S.points(slab.data.vertices)
    xx=p[:,0]/unit+480.
    yy=201.-p[:,2]/unit
    eligible=np.flatnonzero((xx>-97.)&(xx<1082.)&(yy>77.)&(yy<564.))
    if not len(eligible):
        return
    g=np.random.default_rng(92341)
    # Irregular millimetre-scale ridges on all exposed control vertices.
    delta=((np.sin(xx*.097+1.64)*2.13+np.sin(yy*.117)*2.31)+g.normal(0.,2.67,len(p)))*unit
    p[:,1]+=delta
    p[:,2]+=g.normal(0.,.843,len(p))*unit
    slab.data.vertices.foreach_set('co',S.mem(p))
    slab.data.update()
    for name,k,r,m in [('B · gypsum','ccbea4',.769,.02),('B · quartz dust','a3977b',.657,.19),
                       ('B · carbon','36383b',.694,.256),('B · shale','726454',.722,.142),
                       ('B · oxide','382e2b',.459,.687)]:
        A.mat(name,k,r,m)
    chips=A.Batch(col,'B • parapet erosion and concrete spalls')
    n=0
    for j in g.choice(eligible,1541,replace=True):
        q=p[j]
        center=V((float(q[0]),float(q[2]),-float(q[1])))
        r=unit*(U(.56,3.861) if n%9 else U(3.9,8.61))
        center+=V((U(-3.,3.)*unit,U(-3.,3.)*unit,r*.174))
        fragment(chips,center,r,U(.56,1.237)*r,C(('B · gypsum','B · carbon',
                  'B · shale','B · quartz dust','B · gypsum','B · shale')),rng)
        n+=1
    # Map the local +Z flake axes to the parapet's -Y exterior.
    chips.v=[(x,-z,y) for x,y,z in chips.v]
    ob=chips.finish();ob.parent=slab
    rep['stone_inclusions']=n
    if rail:
        b=A.Batch(col,'B • delaminated reinforcing rod')
        points=S.points(rail.data.vertices)
        ids=g.choice(len(points),586,replace=True)
        for j in ids:
            q=V(points[j].tolist())
            r=U(.42,3.12)*unit
            t=V((U(.6,3.71)*unit,U(-.92,.39)*unit,-U(.67,3.7)*unit))
            b.rod(q,q+t,r,C(('B · oxide','B · carbon','B · quartz dust')),5,r*.319)
        ob=b.finish();ob.parent=rail
    # Grazing, cool daylight catches actual broken relief, not specular on the screen.
    q=V((-.18,385.*unit,-.067))
    lamp(col,'Silica • raking sun',q+V((-.162,-.193,.153)),q,1.73,
         (.804,.936,1.),(.32,.039))


def fissures(sc,col,unit,rep):
    glass=get(sc,'Mirror • forty-four','MESH')
    if not glass:
        rep['warnings'].append('Original silver assembly not found')
        return
    # Edge chips run through material thickness. They only return the light falling on
    # the silvered sash and its adjacent fractured edges. Keep the glossy face unobstructed.
    A.mat('B · frit','9ab6b5',.193,.649,em=.186,lamp_col='79a5ac')
    A.mat('B · bruise','273239',.276,.472)
    A.mat('B · exposed silver','c1d3d8',.128,.881,em=.283,lamp_col='bfe3e8')
    b=A.Batch(col,'B • concentric fracture and branched silver')
    def point(x,y,depth=899.2):
        return V(((x-480.)*unit,depth*unit,(201.-y)*unit))
    def edge(a,c,w,n,branches=True):
        dx,dy=c[0]-a[0],c[1]-a[1]
        prev=point(*a)
        for i in range(1,n+1):
            u=i/n
            px=a[0]+dx*u+(0. if i==n else U(-1.67,1.67))
            py=a[1]+dy*u+(0. if i==n else U(-2.81,2.81))
            v=point(px,py,U(898.09,899.337))
            rad=w*unit*U(.61,1.018)
            b.rod(prev,v,rad,C(('B · frit','B · frit','B · exposed silver')),5,.724*rad)
            b.rod(prev-Z*rad,v-Z*rad,.517*rad,'B · bruise',4)
            prev=v
            if branches and i<n and U(0.,1.)<.272:
                edge((px,py),(px+U(5.,37.),py+U(-13.,19.)),.42*w,4,False)
    for j,(u,v) in enumerate(((291.,-123.),(334.,-51.),(377.,-15.),(414.,33.),
                              (342.,111.),(368.,177.),(278.,186.),(229.,227.),(184.,171.))):
        edge((194.,51.),(u,v),U(.39,.84),14)
    for pts,w in [([(192.,43.),(241.,50.),(308.,45.),(401.,65.),(507.,61.),
                   (613.,76.),(721.,89.),(853.,108.),(987.,127.)],1.097),
                  ([(229.,121.),(261.,123.),(308.,107.),(323.,67.),(308.,42.),(311.,17.)],.518),
                  ([(411.,57.),(430.,98.),(443.,159.),(452.,173.)],1.279),
                  ([(455.,171.),(468.,141.),(489.,72.),(467.,69.)],.815)]:
        for s,t in zip(pts,pts[1:]):
            edge(s,t,w,7)
    for j in range(233):
        p=point(U(178.,984.),U(-7.,249.),U(896.,898.3))
        r=U(.266,1.76)*unit
        b.rod(p,p+V((r*1.034,-r*.61,r*.38)),r*.582,C(('B · frit','B · bruise')),4,r*.217)
    o=b.finish();o.parent=glass
    rep['fracture_faces']=len(o.data.polygons)
    for slot in glass.material_slots:
        m=slot.material
        if not m or not m.use_nodes or 'true ray mirror' not in tag(m.name):
            continue
        tree=m.node_tree
        coat=tree.nodes.get('Planar silver • real reflection')
        if not coat:
            continue
        # Fine tarnish breaks reflected highlights but keeps the 3-D return legible.
        u=S.Nodes(tree)
        coord=u.node('TexCoord','Physical silver').outputs['Object']
        n=u.noise(coord,52.,4.69,'Mineral bloom')
        rough=u.smooth(n,.462,.741,.006,.019,'Hairline pitting')
        u.put(coat,'Roughness',rough)
        prior=coat.inputs['Color'].links[0].from_socket if coat.inputs['Color'].is_linked else (.79,.896,.891,1.)
        patina=u.smooth(n,.178,.617,.431,1.024,'Thin smoke film')
        q=u.mix(1.,prior,patina,'Ash on glass','MULTIPLY')
        u.put(coat,'Color',q)
        u.finish(next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'))
        break


def chalk_wall(sc,col,unit,rep):
    pier=get(sc,'Pier • masonry','MESH')
    if not pier:return
    for n,co,hi,m in [('Burnt umber','583f36','291d1d',.02),('Lime mortar','736e63','343637',.072),
                      ('Manganese','554d43','262424',.63),('Split grit','574339','373131',.109)]:
        A.mat('B · '+n,co,.591,m,hi,(276.,63.,78.))
    w=A.Batch(col,'B • cracked west jamb and spalls',bevel=unit*.82)
    def point(x,y,d):
        return V(((x-480.)*unit,d*unit,(201.-y)*unit))
    def part(x,y,d,W,H,D,m,angle=0.):
        w.box(point(x,y,d),V((W,D,H))*unit,'B · '+m,(.0,angle,.0))
    # Exposed quoin with deep pointing and a bent bronze bed rail.
    part(53.,64.,795.,208.,755.,13.,'Lime mortar')
    for r in range(9):
        y=-269.+r*79.
        shift=U(-4.,3.)
        bounds=(-55.,84.+shift,151.) if r%2 else (-55.,23.+shift,151.)
        for a,b in zip(bounds,bounds[1:]):
            d=U(775.,784.)
            part((a+b)*.5,y,d,b-a-4.37,U(69.,74.),19.1,'Burnt umber',U(-.019,.032))
            for k in range(29):
                rr=U(.34,2.74)
                part(U(a+2.,b-2.),U(y-36.,y+37.),d-10.,rr,rr*U(.84,2.86),rr,
                     C(('Split grit','Split grit','Lime mortar')),U(-1.,1.))
    for x,d,t,m in [(144.,781.,13.,'Manganese'),(152.,768.,4.71,'Lime mortar'),
                    (159.,793.,18.,'Manganese'),(170.,808.,5.,'Lime mortar')]:
        part(x,55.,d,t,761.,t*1.72,m)
    for j in range(3):
        p=point(-103.,32.+j*32.,742.)
        r=U(5.,13.)*unit
        for x in (2.,27.,67.,79.,104.,116.):
            q=point(x,63.+j*33.-x*.72+U(-7.,2.),U(695.,742.))
            w.rod(p,q,r,'B · Manganese',9,r*.81)
            r*=.887;p=q
    q=w.finish();q.parent=pier
    rep['quoin_faces']=len(q.data.polygons)
    # Fog sits on the return path only, well behind the taking lens. The unreflected
    # foreground, the cracked film and stone remain optically clean.
    A.volume('B · dust in return','627991',.197,.814,fall=1.94)
    A.mist(col,A.ALL,'B · dust in return',(295.*unit,-3346.*unit,35.*unit),
           (437.*unit,361.*unit,306.*unit))


def final_fabric(sc,rep):
    # The reflected study has independent OBJECT slots prefixed P | 69 /.
    # Re-drive its own sewn coordinates; never the chart of the taking camera.
    revised={}
    for o in sc.objects:
        if o.type!='MESH' or not o.data.uv_layers.get('Pattern'):continue
        for slot in o.material_slots:
            m=slot.material
            if not m:continue
            n=tag(m.name)
            title={'p | 69 / scarlet knit':'study_head','p | 69 / diffuser':'study_lens'}.get(n)
            if not title:continue
            if m not in revised:
                try:
                    out=S.study(m,title,'End')
                except ValueError as exc:
                    rep['warnings'].append(str(exc))
                    continue
                bs=bsdf(out)
                ramp=out.node_tree.nodes.get('Shaded relief')
                if title=='study_head':
                    if ramp:
                        ramp.color_ramp.elements[0].color=(.024,.00163,.00341,1.)
                        ramp.color_ramp.elements[1].color=(.213,.00641,.0181,1.)
                    if bs:
                        bs.inputs['Specular IOR Level'].default_value=.11
                        bs.inputs['Sheen Weight'].default_value=.033
                elif bs:
                    bs.inputs['Emission Strength'].default_value=.092
                    bs.inputs['Coat Weight'].default_value=.081
                    bs.inputs['Specular IOR Level'].default_value=.129
                    if ramp:
                        ramp.color_ramp.elements[0].color=(.029,.079,.102,1.)
                        ramp.color_ramp.elements[1].color=(.298,.411,.454,1.)
                revised[m]=out
            slot.material=revised[m]
    rep['final_fabric']=[q.name for q in revised.values()]


def end(sc,col,rep):
    at(sc,3435)
    d=sc.camera.data
    unit=abs(sc.camera.location.y)/2560.
    if d.type!='ORTHO' or not .00002<unit<.0018:
        raise ValueError('Expected the physical reflected stage')
    rep['metric_unit']=round(unit,9)
    actor=get(sc,'CTRL | Reflected giant','EMPTY')
    if actor and actor.parent:
        # Reframe the actual bust BEHIND the taking lens, not the camera itself.
        step=V((15.6*unit,0.,5.7*unit))
        actor.location+=actor.parent.matrix_world.to_3x3().inverted_safe()@step
        actor.scale=(1.049,1.028,1.076)
        actor.rotation_euler.y+=radians(2.31)
        actor.rotation_euler.z+=radians(-4.77)
        rep['bust_world_trim']=sample(step)
    # Retain the original rack. The final focus point is just short of the virtual
    # reflection: the stone comes up part-way whilst the face stays optically soft.
    for f,aperture in [(3348,30.8),(3398,30.8),(3409,34.),(3415,43.7),(3425,68.8),(3453,68.8)]:
        d.dof.aperture_fstop=aperture
        d.keyframe_insert(data_path='dof.aperture_fstop',frame=f)
    for f,depth in [(3418,4305.),(3423,6771.),(3428,7805.),(3453,7793.)]:
        d.dof.focus_distance=unit*depth
        d.keyframe_insert(data_path='dof.focus_distance',frame=f)
    rep['lamp_scales']=power(sc,{'Face • cold side':.612,'Face • soft frontal':.294,
                                 'Face • rim':.539,'Exterior spill':.467,
                                 'Cool reveal':.482,'Cloud wash':.714})
    h=V((126.*unit,-3882.*unit,63.*unit))
    lamp(col,'Return • shuttered brow',h+V((-.228,.194,.16)),h+V((-.021,.039,.032)),
         1.142,(.872,.881,.793),(.053,.234))
    soften_head(sc,col,rep)
    final_fabric(sc,rep)
    chalk_wall(sc,col,unit,rep)
    aged_stone(sc,col,unit,rep)
    fissures(sc,col,unit,rep)
    for m in list(bpy.data.materials):
        k=tag(m.name)
        if k.startswith('h2 / skin • live tissue'):
            material_tint(m,(.664,.536,.498),'Return • west shoulder')
        if k.endswith('69 / palm'):
            material_tint(m,(.891,.847,.776),'Contact • warm palm')
            bs=bsdf(m)
            if bs:
                bs.inputs['Roughness'].default_value=.61
                bs.inputs['Specular IOR Level'].default_value=.219
        if '69 / rib' in k or '69 / cold building' in k:
            material_tint(m,(.556,.574,.588),'Off-axis shade')
        elif '69 / chipped plaster' in k:
            material_tint(m,(1.061,1.055,.986),'Broken lime')


def apply(scene,ctx):
    take=str(ctx.get('take'))
    rep={'take':take,'version':VERSION,'warnings':[]}
    handlers={'Recovery':recovery,'Strain':strain,'End':end}
    if take not in handlers:
        return dict(rep,skip='Outside the portrait corrections')
    if scene.get(TAG):
        return dict(rep,skip='Already installed')
    frame,sub=scene.frame_current,scene.frame_subframe
    rng.seed(204978)
    col=A.make_collection(scene,'R2 / '+take+' • material and optical corrections')
    try:
        handlers[take](scene,col,rep)
        rep['added_meshes']=sum(q.type=='MESH' for q in col.objects)
        rep['added_lamps']=sum(q.type=='LIGHT' for q in col.objects)
        rep['added_vertices']=sum(len(o.data.vertices) for o in col.objects if o.type=='MESH')
        scene[TAG]=VERSION
        print('[balance]',rep,flush=True)
        return rep
    finally:
        scene.frame_set(frame,subframe=sub)
        bpy.context.view_layer.update()
