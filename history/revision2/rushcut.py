"""Electrical chase, articulated roll through the trolley and two-foot catch.
Blender 4.5 / Corridor only. After roar.py. No changes to the third shot.
The marks are measured in a 960 × 401 gate. All edits are world-space
armature poses, practical emitters, camera transforms and native curve keys.
"""
import bpy
from math import sin, cos, radians, pi
from mathutils import Quaternion
from movement import V, X, Y, Z, O, R, unit, align, ease, beat, suf, rail, Camera, Tracks, find_cast
import roar
from roar import spline

# At the flash, the folded body itself is below the antagonist in the image,
# while the two actors are actually on different surfaces of the same aisle.
# x1 y1 = belt, x2 y2 = eye line. Distances are in metres and lens in mm.
SWING=[
 (631,445,152,398,269,1.704,24.0,-222),
 (636,431,190,406,187,2.194,23.6,-204),
 (642,437,234,447,114,2.841,24.0,-186),
 (647,454,241,480, 90,3.008,24.5,-172),
 (651,457,242,503, 90,3.025,24.8,-159),
 (653,465,241,503, 89,3.077,24.8,-153),
 (657,482,210,482,118,3.121,24.4,-140),
 (662,513,173,457,163,3.282,23.7,-122),
 (667,527,162,452,181,3.140,23.0,-99),
 (672,542,139,421,210,2.978,22.6,-80),
 (676,558,172,421,196,2.924,22.4,-65),
 (679,541,191,465,112,2.65,22.9,-52),
 (681,512,200,490, 78,2.53,23.3,-43),
 (684,499,243,489, 76,2.608,23.4,-34),
 (688,488,260,444, 86,2.765,23.8,-24),
 (692,479,281,428, 92,2.855,24.1,-16),
 (696,479,312,413, 85,2.927,24.4,-11),
 (700,487,241,402, 99,2.651,24.7,-8),
 (705,472,218,544,158,2.484,24.2,-4)]

def blend(dst,src,w):
    # Blend solved FK in bone space, not a series of partial IK goals.
    if w<.00001:return
    if 'root' in src.dirty:dst.move((src.at('Pelvis')-dst.at('Pelvis'))*w)
    for b in sorted(src.dirty-{'root'}):dst.setq(b,src.local(b),w)

def limit_aisle(p):
    return V(max(-1.608,min(1.608,p.x)),p.y,max(.12,min(3.164,p.z)))

def fold_giant(f,h):
    w=beat(f,634,645,655,671)
    if w<.00001:return
    a=h.r.pose(f)
    ankle=[(h.at('Foot'+suf(sd)),h.rot('Foot'+suf(sd))) for sd in (-1,1)]
    drag=sin((f-646.)*pi/5.86)
    root=h.at('Pelvis')
    a.body(V(root.x-.044,root.y,1.012+.056*drag*drag),
           R(8.*drag,39.,-4.*drag),R(12.-11.*drag,69.+4.*drag,6.*drag),
           R(6.-8.*drag,31.,-3.+5.*drag))
    for i,sd in enumerate((-1,1)):
        foot,q=ankle[i]
        a.ik(sd,True,foot,a.at('Thigh'+suf(sd))+V(.295*sd,-.728,-.315),rebuild=True)
        a.rotate('Foot'+suf(sd),q)
        reach=(1.+sd*sin((f-648)*.422))*.5
        sh=a.at('UpperArm'+suf(sd))
        wrist=sh+V(sd*(.374-.254*reach),-.091-.723*reach,-.37+.984*reach)
        a.ik(sd,False,limit_aisle(wrist),sh+V(.786*sd,.073,-.161),rebuild=True)
        a.wrist(sd,unit(wrist-a.at('Forearm'+suf(sd))),V(sd*.328,.185,.929))
        a.fingers(sd,(.23,.292,.367,.465,.407),8.5)
    blend(h,a,w)

def screen(c,u,v,d):
    return c.p+c.q @ (roar._ray(c,c.l,u,v)*d)

def tray(f,s,c,w):
    if w<.00001:return
    a=s.r.pose(f);p=s.at('Pelvis')
    B=c.q @ R(0,-90.,0)
    roll,yaw,lean,fold=spline(f,[
        (635,153.,-27.,34.,.41),(642,131.,-16.,51.,.73),
        (648,117.,-6.,59.,.95),(652,119.,0.,61.,1.),
        (656,128.,-12.,54.,.85),(662,147.,-36.,42.,.48)])
    W=B @ R(0,0,roll)
    a.body(p,W @ R(yaw-15,lean*.83,7),W @ R(yaw+4,lean,-5),
             W @ R(yaw+9+24.*fold,32.+21.*fold,4))
    uv=c.uv(p)
    if uv is None:return
    u,v,d=uv
    for sd in (-1,1):
        side=suf(sd);phase=sin((f-651)*.497)*sd
        hip=a.at('Thigh'+side)
        if sd>0:
            # trailing boot extends past the outboard knee
            mark=screen(c,u-72.-29.*phase,v+58.-14.*phase,d+.172+.112*phase)
            pole=screen(c,u-44.,v+7.,d+.432)
        else:
            mark=screen(c,u-9.+13.*phase,v+72.-12.*phase,d-.108+.138*phase)
            pole=screen(c,u+64.,v+88.,d-.513)
        target=mark.lerp(hip+W @ V(.21*sd,.192*phase,-.53),.68*(1.-fold))
        a.ik(sd,True,limit_aisle(target),pole,rebuild=True)
        a.rotate('Foot'+side,Quaternion(Y,radians(178.)) @ R(28.*sd+8,22.+phase*12.,10.*sd))
        cast=(beat(f,650,652,654,658) if sd>0 else
              max(beat(f,642,645,647,650),beat(f,656,660,662,665)))
        sh=a.at('UpperArm'+side)
        if sd>0:
            goal=screen(c,u+47.-18.*phase,v+62.+11.*phase,d-.458)
            pole=screen(c,u+1.,v+46.,d-.451)
        else:
            goal=screen(c,u+83.+7.*phase,v+121.-9.*phase,d-.434)
            pole=screen(c,u+111.,v+89.,d-.232)
        # Alternate physical tray contact and cast onto the opposite breaker.
        free=V(sd*1.62,p.y+1.14,2.98)
        goal=goal.lerp(sh+unit(free-sh)*.576,.535*cast)
        a.ik(sd,False,limit_aisle(goal),pole,rebuild=True)
        wrist=a.at('Hand'+side)
        aim=unit(wrist-a.at('Forearm'+side))
        dr=unit(aim.lerp(unit(free-wrist),cast*.804))
        a.wrist(sd,dr,c.q @ V(-sd*.51,.116,.85))
        a.fingers(sd,(.093,.155+.735*cast,.185+.676*cast,.085,.327),10.1)
    blend(s,a,w)


def tumble(f,s,c,w):
    # From the last step on the left cabinets the rolling stunt double passes
    # upside down (676–681), tucks the near knee, then opens into the double
    # cast. These angles are an unwrapped cartwheel, not a short arc slerp.
    if w<.00001:return
    a=s.r.pose(f);p=s.at('Pelvis')
    phi,turn,fold,bend,tuck=spline(f,[
        (664,-4.,-74.,36.,24.,.21),
        (668,-42.,-108.,34.,18.,.31),
        (672,-98.,-131.,27.,8.,.16),
        (676,-151.,-157.,19.,-8.,.08),
        (679,-173.,-174.,28.,-7.,.56),
        (681,-198.,-189.,46.,-13.,.99),
        (684,-254.,-214.,22.,-8.,.55),
        (687,-292.,-207.,26.,6.,.29),
        (691,-322.,-191.,18.,14.,.14),
        (696,-342.,-174.,14.,9.,.07),
        (701,-370.,-130.,15.,4.,.09)])
    B=c.q @ R(0,-90.,0)
    orbit=B @ R(0,0,phi)
    P=orbit @ R(turn-8,fold*.58,bend)
    C=orbit @ R(turn+6,fold,-bend*.35)
    G=orbit @ R(turn+7-17*ease(f,687,696),fold*.38,-5)
    a.body(p,P,C,G)
    kick=ease(f,679,686)
    for sd in (-1,1):
        post=suf(sd)
        hip=a.at('Thigh'+post)
        leg=1. if sd<0 else .15
        spin=sin((f-676)*.259)
        load=tuck*(.45+.55*leg)+.44*kick*(1.-leg)*(1.-tuck)
        foot=hip+P @ V((.145+.194*kick+.082*spin)*sd,
                   .088+(.15+.228*leg)*load+.093*sd*spin,-.773+.572*load+.084*leg)
        pole=hip+P @ V(.354*sd,-.533-.128*load,-.169)
        a.ik(sd,True,limit_aisle(foot),pole,rebuild=True)
        a.rotate('Foot'+post,P @ R(13.*sd,28.+11.*spin+13.*load,6.*sd))
        sh=a.at('UpperArm'+post)
        # During the tuck one forearm sweeps past the face. As the spine opens,
        # the second arm stays on the overhead line rather than mirroring it.
        launch=(max(beat(f,667,669,671,675),beat(f,683,686,688,692)) if sd>0 else
                max(beat(f,675,679,681,686),beat(f,693,697,699,703)))
        lever=C @ V((.352+.147*kick)*sd,-.173+.088*spin*sd,-.208-.144*sd)
        across=C @ V(-.058*sd,-.409,.073+.206*leg)
        goal=sh+lever.lerp(across,.797*tuck)
        anchor=V(1.735*sd,p.y+1.689,2.891)
        drive=unit(anchor-sh)
        goal=goal.lerp(sh+.591*drive,.862*launch)
        goal=limit_aisle(goal)
        a.ik(sd,False,goal,sh+C @ V(.598*sd,.087,-.237),rebuild=True)
        arm=unit(a.at('Hand'+post)-a.at('Forearm'+post))
        a.wrist(sd,unit(arm.lerp(drive,launch*.813)),C @ V(sd*.131,.192,.871))
        a.fingers(sd,(.126,.145+.716*launch,.177+.63*launch,.119,.32),9.7)
    blend(s,a,w)

def chase(f,s,h,c):
    mix=beat(f,630,639,695,705)
    if mix<.000001:return
    fold_giant(f,h)
    # Retain world-space corridor speed. The lowered hip frees the two
    # calves and shoulders at the tray and lets the lens see both bodies.
    p=s.at('Pelvis')
    hold=beat(f,635,646,654,662)
    s.move(V(.163*hold,0.,(2.394-p.z)*hold))
    x,y,u,v,dist,lens,roll=spline(f,SWING)
    base=Y.to_track_quat('-Z','Y') @ Quaternion(Z,radians(roll))
    roar._camera_pair(c,s.at('Pelvis'),roar._eyes(h),x,y,u,v,dist,lens,base,mix)
    tray(f,s,c,beat(f,635,644,654,661))
    tumble(f,s,c,beat(f,664,671,695,702))
    if c.ob.data.dof.use_dof:
        c.d.push('dof.focus_distance',f,((s.at('Pelvis')-c.p).length+.219,),(c.ob.data.dof.focus_distance,))

def feet(f,h,c):
    # Do not aim at the midpoint between the ankles. Lead the step along
    # the run so the swinging foot crosses left shadow and reveals the far
    # return on screen right before the web goes taut. Preserve both plants.
    d,mm=spline(f,[
        (711,.325,30.7),(717,.462,30.2),(723,.647,29.7),(728,.84,29.5),
        (734,.805,29.4),(739,.674,29.6),(743,.561,30.1),(746,.457,30.7),
        (749,.327,31.),(753,.094,31.35),(757,.001,31.68),(764,.0,32.)])
    # Translation is along the horizontal track, not the tilted sensor.
    along=c.q @ X
    along=unit(V(along.x,along.y,0.))
    pos=c.p+along*d
    pos.x=max(-1.602,min(-1.366,pos.x))
    c.write(p=pos,l=mm)
    if c.ob.data.dof.use_dof:
        near=(h.at('Foot.R')-c.p).length
        c.d.push('dof.focus_distance',f,(near+.166,),(c.ob.data.dof.focus_distance,))

def practicals(scene,bank,out):
    arcs=0
    for obj in list(scene.objects):
        if obj.type=='MESH' and obj.name.startswith('Spark • arc') and not obj.library:
            # Preserve all original arc timing and endpoints at the relay.
            obj.delta_scale.x*=1.48;obj.delta_scale.y*=1.48;obj.delta_scale.z*=1.48
            arcs+=1
    out['live_arcs']=arcs
    # Two actual light sources, on the breaker and beside the out-of-view
    # second contact. Off before and after the appropriate shot windows.
    report=[]
    for name,point,radius,rgb,cues in [
      ('V2   /   Relay fan',(-1.569,-12.355,1.886),.235,(1.,.225,.072),
       [(623,0),(647,0),(649,85),(651,348),(652,303),(653,374),
        (656,176),(659,112),(663,31),(668,0),(710,0)]),
      ('V2   /   Cable rebound',(.966,-14.871,1.433),.265,(1.,.28,.097),
       [(623,0),(669,0),(672,143),(675,206),(676,251),(678,107),(682,0),(710,0)])]:
        light=bpy.data.lights.new(name,'POINT')
        light.energy=0.;light.color=rgb;light.shadow_soft_size=radius
        inst=bpy.data.objects.new(name,light)
        scene.collection.objects.link(inst);inst.location=point
        for f,p in cues:
            light.energy=p;light.keyframe_insert(data_path='energy',frame=f)
        for ch in light.animation_data.action.fcurves:
            for k in ch.keyframe_points:k.interpolation='LINEAR'
        report.append(name)
    out['practicals']=report

    # Physical relay vapour: a bounded falloff, vanishing after the flash.
    name='V2   /   Amber relay vapour'
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    tree=mat.node_tree;tree.nodes.clear()
    new=tree.nodes.new;link=tree.links.new
    v=new('ShaderNodeVolumePrincipled');v.location=(120,0)
    v.inputs['Color'].default_value=(.936,.641,.424,1.)
    v.inputs['Anisotropy'].default_value=.219
    d=new('ShaderNodeVectorMath');d.operation='DISTANCE';d.location=(-520,0)
    d.inputs[1].default_value=(.5,.5,.5)
    tex=new('ShaderNodeTexCoord');tex.location=(-720,0)
    link(tex.outputs['Generated'],d.inputs[0])
    a=new('ShaderNodeMapRange');a.location=(-323,0);a.clamp=True
    a.inputs[1].default_value=.081;a.inputs[2].default_value=.493
    a.inputs[3].default_value=1.;a.inputs[4].default_value=0.
    link(d.outputs['Value'],a.inputs[0])
    intensity=new('ShaderNodeMath');intensity.operation='MULTIPLY';intensity.location=(-114,0)
    link(a.outputs[0],intensity.inputs[0])
    link(intensity.outputs[0],v.inputs['Density'])
    outnode=new('ShaderNodeOutputMaterial');outnode.location=(418,0)
    link(v.outputs[0],outnode.inputs['Volume'])
    for f,amount in [(623,0.),(645,0.),(650,.276),(653,.381),(658,.318),(664,.228),(673,.118),(684,0.),(710,0.)]:
        intensity.inputs[1].default_value=amount
        intensity.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    mesh=bpy.data.meshes.new(name)
    verts=[(x*3.31,y*3.73,z*2.34) for x,y,z in [
        (-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    mesh.from_pydata(verts,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.materials.append(mat);mesh.update()
    fog=bpy.data.objects.new(name,mesh);scene.collection.objects.link(fog)
    fog.location=(-.76,-11.667,1.782);fog.display_type='WIRE'
    for f,hidden in [(623,True),(646,False),(684,True)]:
        fog.hide_render=hidden;fog.keyframe_insert(data_path='hide_render',frame=f)
    out['vapour']=name


def apply(scene,ctx):
    take=str(ctx['take'])
    out=dict(module='rushcut',take=take,keys=0,actors=[],preserved=[],retargeted_webs=0,
             marks=[],frame_range=[],volley=0)
    if take!='Corridor' or scene.get('V2 / rushcut'):return out
    first=max(int(ctx['start']),623,int(scene.frame_start))
    last=min(int(ctx['end']),764,int(scene.frame_end))
    if first>last:return out
    out['frame_range']=[first,last]
    now=int(scene.frame_current);frac=float(scene.frame_subframe)
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda m:m[0])
    cuts={a for a,b in marks}|{623,711,765}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,int(scene.frame_start),int(scene.frame_end),cuts)
        return banks[o]
    cast=find_cast(scene,bank,out)
    if not (0 in cast and 1 in cast):
        out['preserved'].append('Two armatures required.');return out
    changes={}
    for f in range(first,last+1):
        active=scene.camera
        for t,o in marks:
            if t>f:break
            active=o
        if not active:raise ValueError(('missing chase camera',f))
        c=Camera(active,bank(active),bank(active.data),f)
        if not c.usable or active.rotation_mode!='QUATERNION':
            raise ValueError(('not a free pinhole rail',f))
        s=cast[0].pose(f);h=cast[1].pose(f)
        old=[roar._anchors(a) for a in (s,h)]
        if f<=710:chase(f,s,h,c)
        else:feet(f,h,c)
        changes[f]=[]
        for j,a in enumerate((s,h)):
            pts=roar._anchors(a)
            changes[f].append({k:pts[k]-v for k,v in old[j].items()})
            if a.dirty:a.write()
        if f in (636,643,647,651,652,653,658,666,673,676,681,684,688,696,705,717,728,739,746,751,757,764):
            def gate(v):
                p=c.uv(v)
                return [round(float(i),2) for i in p] if p is not None else None
            row=dict(frame=f,eye=[round(float(v),3) for v in c.p])
            if f<=710:
                row.update(spider_head=gate(s.skull()),pelvis=gate(s.at('Pelvis')),giant=gate(roar._eyes(h)),
                           left=gate(s.at('Hand.L')),right=gate(s.at('Hand.R')),
                           foot_R=gate(s.at('Foot.R')),foot_L=gate(s.at('Foot.L')))
            else:
                row.update(ankle_R=gate(h.at('Foot.R')),toe_R=gate(h.end('Foot.R')),
                           ankle_L=gate(h.at('Foot.L')),toe_L=gate(h.end('Foot.L')))
            out['marks'].append(row)
    # Retarget only the original launch endpoints, once. The previous phase
    # already established strand widths; restore those widths before saving.
    if first<=710:
        widths={o.data:o.data.bevel_depth for o in scene.objects if o.type=='CURVE'
                and not o.data.library and o.name.startswith(('Cast ','Drag .','Restraint • chest'))}
        try:roar._move_web(scene,bank,changes,first,min(710,last),out)
        finally:
            for data,value in widths.items():data.bevel_depth=value
        practicals(scene,bank,out)
    for b in banks.values():out['keys']+=b.commit()
    if out['keys']:
        scene['V2 / rushcut']='S12–13'
        scene.frame_set(now,subframe=frac)
    return out
