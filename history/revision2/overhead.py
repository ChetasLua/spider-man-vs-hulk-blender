"""S60 | the ceiling comes down. Blender 4.5, native second unit.

Run once on the isolated Slab stage, after torsion. All pivots, antennae,
skinning and light are in metres. The slab and its socket children share a
single rigid translation; the arm solution is rebuilt *around* those sockets.
No file reads, render handlers, ray masks, media, projections or compositor.
"""
from math import sin, cos, pi, sqrt, radians
from random import Random
import bpy
import numpy as np
from mathutils import Vector as V, Quaternion
import anatomy_spider as S
import anatomy_hulk as H
import movement as M
import torsion as T
import atrium as A

TAG = 'R2 • suspended load'
VERSION = 'Overhead 1.1'
FIRST, LAST = 2829, 2848
X, Y, Z = M.X, M.Y, M.Z
g, smooth = S.gaussian, S.ease
ease, beat, rail, unit, suf = M.ease, M.beat, M.rail, M.unit, M.suf
label = S.label


def name(key):
    return 'S60 / ' + key


class Setup:
    def __init__(self, scene):
        self.sc = scene
        self.banks = {}
        self.report = dict(take='Slab', version=VERSION, actors=[], preserved=[],
                           contacts=[], checks=[], light=[], planes=[], atmosphere=[],
                           unit='World m; pin error mm; centroids in 480 x 200.5 gate')
        self.cast = M.find_cast(scene, self.bank, self.report)
        self.root = scene.objects.get('CTRL | Slab trajectory')
        self.sockets = {sd:scene.objects.get('Socket | '+suf(sd)[1]) for sd in (-1,1)}
        self.col = A.make_collection(scene, 'S60   /   The rafters • fine break')
        self.rep = dict(lights=self.report['light'], dust=self.report['atmosphere'])
        self.marks = {}
        self.spool = {}
        self.conf = {}

    def bank(self, ob):
        if ob not in self.banks:
            self.banks[ob] = M.Tracks(ob, FIRST, LAST, set())
        return self.banks[ob]

    def camera(self, f):
        ob = self.sc.camera
        return M.Camera(ob, self.bank(ob), self.bank(ob.data), f)

    def finish(self):
        self.report['channels_written'] = sum(b.commit() for b in self.banks.values())
        self.report['new_objects'] = len(self.col.objects)
        self.sc[TAG] = VERSION
        return self.report


# The loose mass gains velocity after the last intact strands of reinforcement
# fail. The displacement is relative to the existing, independently tumbling
# stone, and is applied to the ONE parent carrying both sockets and all steel.
DROP = [
    (2829,0.,0.,0.), (2840,0.,0.,0.), (2841,.001,-.004,-.006),
    (2842,.003,-.010,-.024), (2843,.006,-.024,-.070),
    (2844,.009,-.044,-.136), (2845,.010,-.063,-.207),
    (2846,.006,-.086,-.249), (2847,-.015,-.140,-.206),
    (2848,-.045,-.206,-.093)
]


def delta(f):
    return V(rail(f, DROP))


def pins(C):
    root = C.root
    assert root and not root.parent and C.bank(root).ok
    assert all(o and o.parent == root for o in C.sockets.values())
    b = C.bank(root)
    for f in range(FIRST,LAST+1):
        T.frame(C.sc, f)
        d = delta(f)
        C.marks[f] = {sd:o.matrix_world.translation.copy()+d for sd,o in C.sockets.items()}
        b.push('location', f, root.location.copy()+d, root.location)
    # The wire leading back to the truss is not parented to the falling mass.
    # Keep its two ends registered until the cable peels free in the old action.
    wire = C.sc.objects.get('Loose | torn wire tails')
    if wire and wire.data.shape_keys and len(wire.data.vertices) == 14*21*6:
        for f in range(2841,LAST+1):
            k = wire.data.shape_keys.key_blocks.get('Pose • '+str(f))
            if not k:continue
            p = S.points(k.data).reshape(14,21,6,3)
            t = np.linspace(0.,1.,21)[:,None,None]
            for j in range(14):
                p[j] += (1.-ease(f,2841.+j%4,2844.51+j%4))*t*np.asarray(delta(f))
            k.data.foreach_set('co',S.mem(p))
        wire.data.update()


# Residual optical-centre trims only. Retain the original 20 different
# shoulder-camera positions, rolls, tilt acceleration, and shutter timing.
GATE = [
    (2829, 1.036, 2., -2.), (2831, 1.035, 7., -3.6),
    (2833, 1.026, 8., -.5), (2835, 1.019, 7.6, 2.6),
    (2838, 1.011, 7.8, .7), (2841, 1.009, 5.1, -.9),
    (2843, 1.015, 5.7, -.5), (2845, 1.023, 6.4, 2.4),
    (2847, 1.032, 3.1, 3.6), (2848, 1.041, .8, 1.9)
]


def camera(C,f):
    c = C.camera(f)
    if c.usable:
        factor, h, v = rail(f,GATE)
        c.write(l=c.l*factor)
        c.sx -= h/480.
        c.sy += v/480.
        c.d.push('shift_x',f,(c.sx,),(c.ob.data.shift_x,))
        c.d.push('shift_y',f,(c.sy,),(c.ob.data.shift_y,))
        c.ob.data.dof.aperture_blades = 9
        c.ob.data.dof.aperture_fstop = 2.08
    return c


def screen(c, point):
    uv = c.uv(point)
    return [round(uv.x*.5,2),round(uv.y*.5,2),round(uv.z,4)] if uv is not None else None


# Elbow and head acting marks. These do not drive a mesh in view space. Each
# elbow can only swing around its shoulder-to-wrist chord at fixed bone lengths.
# Angles are signed, in the world basis of the unrolled double.
ELBOW = [
    (2829,162.,53., 291.,111.), (2830,143.,25., 300.,105.),
    (2832,151.,20., 298.,98.), (2834,155.,24., 287.,80.),
    (2835,157.,32., 279.,68.), (2837,159.,46., 273.,76.),
    (2839,162.,66., 271.,94.), (2841,159.,92., 277.,110.),
    (2843,154.,109., 282.,124.), (2844,151.,128., 290.,133.),
    (2845,152.,150., 295.,145.), (2846,153.,166., 302.,156.),
    (2847,149.,184., 312.,165.), (2848,137.,205., 321.,171.)
]

# yaw, forward head pitch, ear cant; then neck pitch. Start angry at the prone
# figure. Glance up under the brow, acquire the stone, then lead the downswing
# with a sharp tuck. No camera tracking constraint is left on the actor.
LOOK = [
    (2829, 76., 18.,  9.,  9.), (2830, 78.,   7.,  7.,  1.),
    (2831, 80., -6.,  5., -7.), (2832, 83., -15., 3.,-13.),
    (2834, 85.,-24., -2.,-19.), (2836, 86., -27.,-4.,-23.),
    (2838, 84.,-18., -3.,-17.), (2839, 81.,  -6.,-2., -6.),
    (2840, 77., 11., -1.,  7.), (2841, 74.,  24., 0., 18.),
    (2842, 73., 32.,   1., 28.), (2843, 72., 40., 1., 37.),
    (2844, 73., 54.,   1., 53.), (2845, 74., 74.,-1., 72.),
    (2846, 78., 86.,  -3., 84.), (2847, 82., 89.,-4., 86.),
    (2848, 86., 88.,  -3., 83.)
]


def circle_pole(C,c,p,sd,goal,old,mix):
    tag=suf(sd)
    a,e,w,L,D = T.upper_arm(p,sd)
    axis=unit(goal-a)
    span=max(.0001,(goal-a).length)
    center=a+axis*((span*span+L*L-D*D)/(2.*span))
    h=sqrt(max(0.,L*L-(center-a).length_squared))
    # Parallel transport of the previous arm's plane through the chest turn.
    sh,el,wr=old
    pole=M.align(wr-sh,goal-a)@M.planar(el-sh,unit(wr-sh))
    b=axis.cross(pole)
    x,y=rail(p.f,ELBOW)[(0 if sd==-1 else 2):][:2]
    last=C.conf.get(sd,0.)
    def cost(angle):
        arc=cos(angle)*pole+sin(angle)*b
        pt=center+arc*h
        q=c.uv(pt)
        if q is None:return 1.e8
        err=(q.x*.5-x)**2+.79*(q.y*.5-y)**2
        return err+(7.1*angle)**2+(5.4*(angle-last))**2
    candidates=[k*radians(4.) for k in range(-13,14)]
    theta=min(candidates,key=cost)
    for step in (2.,1.,.5,.25):
        theta=min((theta+radians(step)*j for j in (-1.,0.,1.)),key=cost)
    theta=max(last-.46,min(last+.46,theta))*mix
    C.conf[sd]=theta
    return center+(cos(theta)*pole+sin(theta)*b)*max(.06,h)


def repin(C,c,p,sd,old):
    f=p.f
    tag=suf(sd)
    key='Hand'+tag
    sh,e,w,hand=old
    start=2833 if sd<0 else 2836
    locked=start<=f<=2846
    original=w.copy()
    if locked:
        w=C.marks[f][sd]
    elif f>2846:
        w=w+delta(2846)*(1.-ease(f,2846.,2848.4))
    elif sd<0:
        w=w+V((-.014,-.060,.064))*(1.-ease(f,2829.,2831.2))
    else:
        # Let the second elbow finish folding before the hand catches up.
        w=w+V((-.039,.039,-.147))*beat(f,2829.,2832.,2832.3,2835.9)
        w=w+V((-.009,.027,.077))*(1.-ease(f,2829.,2831.))
    load=beat(f,2830.3,2834.6,2842.2,2846.1)
    # The nearer acromion was hard against the ear. Settle it slightly while
    # sliding the far clavicle forward to level the opposing shoulder line.
    shift=V((-.022 if sd<0 else .043, -.009*sd, -.040 if sd<0 else -.013))*load
    T.move_joint(p,'Clavicle'+tag,shift)
    a,mid,tip,L,D=T.upper_arm(p,sd)
    chord=w-a
    excess=chord.length-L-D
    if excess>-.002:
        T.move_joint(p,'Clavicle'+tag,unit(chord)*(excess+.003))
    power=.57+.376*beat(f,2830.,2833.,2845.7,2848.)
    pole=circle_pole(C,c,p,sd,w,(sh,e,original),power)
    p.ik(sd,False,w,pole,keep_tip=True)
    p.rotate(key,hand)
    # Protect the actual wrist frame, including the pre-existing finger
    # rotations which sit inside the carved finger sockets.
    drift=w-p.at(key)
    if locked and drift.length>.00002:
        T.move_joint(p,'Clavicle'+tag,drift)
    if locked:
        C.report['contacts'].append(dict(frame=f,side=tag,
            residual_mm=round((p.at(key)-C.marks[f][sd]).length*1000.,5),
            angular_error_deg=round(hand.rotation_difference(p.rot(key)).angle*180./pi,4)))


def performance(C,c):
    f=c.f
    p=C.cast[1].pose(f)
    arms={}
    feet={}
    for sd in (-1,1):
        a,e,w=M.chain(sd,False)
        arms[sd]=(p.at(a),p.at(e),p.at(w),p.rot(w))
        a,e,w=M.chain(sd,True)
        feet[sd]=(p.at(e),p.at(w),p.rot(w))
    open_up=beat(f,2827.,2829.,2831.,2834.7)
    wind=beat(f,2829.,2831.7,2832.4,2835.8)
    press=beat(f,2830.3,2835.,2842.3,2845.6)
    descend=beat(f,2841.4,2845.25,2845.6,2848.65)
    lower=beat(f,2841.8,2845.2,2845.45,2848.6)
    # Hips and spine lead; do not lower the entire armature or slide the feet.
    p.move(V((.023*descend,.022*wind,.030*open_up-.136*lower)))
    T.bend(p,'Spine',p.rot('Spine')@X,18.5*descend)
    T.bend(p,'Chest',p.rot('Chest')@X,3.1*descend-2.1*open_up)
    T.bend(p,'Chest',Z,-8.67*press-3.4*open_up-5.1*descend)
    T.bend(p,'Chest',p.rot('Chest')@Y,5.2*wind-1.6*press)
    yaw,pitch,roll,nod=rail(f,LOOK)
    p.rotate('Neck',M.R(.41*yaw+.59*84.,nod,.67*roll))
    p.rotate('Head',M.R(yaw,pitch,roll))
    for sd in (-1,1):
        knee,foot,q=feet[sd]
        if open_up>0. or lower>0. or wind>0.:
            p.ik(sd,True,foot,knee+Y*(sd*.064*open_up),keep_tip=True)
            p.rotate('Foot'+suf(sd),q)
        repin(C,c,p,sd,arms[sd])
    # Follow the eye socket, then rack past the brow toward the descending stone.
    face=T.relation(p,'Head',(0.,-.261,2.584))
    centre=.5*(p.at('Hand.L')+p.at('Hand.R'))
    focus=face.lerp(centre,.085+.685*ease(f,2842.1,2846.4))
    if c.usable and not c.ob.data.dof.focus_object:
        depth=(c.p-focus).dot(c.q@Z)
        c.d.push('dof.focus_distance',f,(max(1.,depth),),(c.ob.data.dof.focus_distance,))
    if f in (2829,2832,2835,2839,2841,2845,2846,2848):
        C.report['checks'].append(dict(frame=f,eyes=screen(c,face),pitch=pitch,
            joints={n:screen(c,p.at(n)) for n in ('Pelvis','UpperArm.R','Forearm.R','Hand.R',
                    'UpperArm.L','Forearm.L','Hand.L')},
            pole_deg=[round(C.conf[k]*180./pi,2) for k in (-1,1)]))
    C.spool[f]=p
    p.write()


def recoil(C,c):
    # Spider-Man slips down the true wedge, not through it. The raised glove
    # remains briefly visible at the bottom of the aperture as the mask drops.
    if 0 not in C.cast:return
    f=c.f
    p=C.cast[0].pose(f)
    down=beat(f,2829.5,2835.35,2841.2,2847.7)
    duck=beat(f,2830.,2835.,2838.8,2846.4)
    trips={sd:(p.at('Forearm'+suf(sd)),p.at('Hand'+suf(sd)),p.rot('Hand'+suf(sd))) for sd in (1,-1)}
    step=-T.T*(.253*down)+Y*(.101*down)
    p.move(step)
    T.bend(p,'Neck',p.rot('Neck')@X,-5.7*duck)
    T.bend(p,'Head',p.rot('Head')@Z,9.4*duck)
    for sd in (-1,1):
        tag=suf(sd)
        e,w,q=trips[sd]
        if sd<0:
            extra=beat(f,2836.,2838.6,2841.6,2844.5)
            brace=beat(f,2841.7,2844.6,2846.3,2848.)
            reach=beat(f,2833.,2835.,2835.7,2837.6)
            w+=step*.24+V((.011*reach,-.034*reach,-.088*extra-.061*brace+.021*reach))
            q=Quaternion(c.q@Z,radians(-10.1*reach+5.2*extra))@q
        else:
            w+=step*.86+V((0.,-.034,-.018))
        p.ik(sd,False,w,e+step*.68,keep_tip=True)
        p.rotate('Hand'+tag,q)
    p.write()


def expressions(C):
    # The old lids were entering a blink exactly on the counter-look.
    # Fire the reflex on release instead. Preserve the rest of the H2 shapes.
    table=[(2829,.194,.931,.119,-.50), (2831,.291,.871,.129,.29),
           (2834,.549,.790,.139,.71), (2836,.715,.861,.171,.79),
           (2838,.808,.920,.224,.64), (2840,.462,.974,.109,.09),
           (2841,.281,.989,.083,-.24), (2842,.247,.985,.151,-.39),
           (2844,.512,.976,.268,-.60), (2845,.748,.922,.547,-.72),
           (2846,.784,.859,.899,-.61), (2848,.411,.638,.319,-.42)]
    names=['Jaw','Brow','Lids','Gaze']
    count=0
    for o in C.sc.objects:
        if not T.bound_to(o,C.cast[1]) or not o.data.shape_keys:continue
        sk=o.data.shape_keys
        b=C.bank(sk)
        for k in sk.key_blocks:
            role=k.name.partition(' ')[0]
            if role not in names:continue
            column=names.index(role)
            path=k.path_from_id('value')
            if (path,0) not in b.curves:continue
            for f in range(FIRST,LAST+1):
                value=rail(f,table)[column]
                b.push(path,f,(A.clamp(value,k.slider_min,k.slider_max),),(k.value,))
            count+=1
    C.report['face_channels']=count


def taper(v):
    """Radial reductions measured around the two rest bones, not the object.
    The same continuous field is used on the vein mesh. No hand/seam motion."""
    x,y,z=v.T
    a=np.abs(x);sg=np.sign(x)
    u=.754710*(a-.456)-.656059*(z-2.226)
    r=.656059*(a-.456)+.754710*(z-2.226)
    t=.642788*(a-.87109)-.766044*(z-1.86517)
    h=.766044*(a-.87109)+.642788*(z-1.86517)
    v0=y+.020
    d=np.zeros_like(v)
    elbow=smooth(t,-.146,.122)
    arm=smooth(a,.357,.587)*smooth(u,-.061,.154)*smooth(t,.401,.291)
    crown=g(u-.240,.202)
    radial=.097+.079*crown+.035*g(u-.334,.126)
    radial-=.031*g(u-.163,.067)
    extensor=.106+.052*g(t-.164,.119)-.037*g(t-.020,.061)
    upper=(1.-elbow)*arm*radial
    lower=elbow*arm*extensor
    d[:,0]=-sg*(.656059*r*upper+.766044*h*lower)
    d[:,1]=-v0*(upper+lower)
    d[:,2]=-.754710*r*upper-.642788*h*lower
    chest=smooth(z,1.55,1.80)*smooth(z,2.383,2.234)*smooth(a,.53,.346)
    outer=g(z-1.925,.269)*smooth(a,.12,.34)*chest
    front=smooth(y,-.081,-.249)
    pec=g(a-.218,.185)*g(z-2.066-.102*(a-.23),.15)
    sulcus=g(a-.039,.029)*g(z-2.072,.139)
    lower_edge=g(z-1.941-.093*(a-.175),.021)*g(a-.179,.178)
    # A flatter pectoral shelf, indented outer ribs and a subdued sternal split.
    d[:,0]-=sg*(.024*outer+.008*pec*chest)
    d[:,1]+=(.030*pec+.006*lower_edge-.008*sulcus)*front*chest
    d[:,1]-=.045*y*outer
    d[:,2]+=(.011*pec+.005*lower_edge)*front*chest
    # Anterior serratus and the long tendon entering the lower arm.
    serr=np.zeros_like(a)
    for j in range(3):
        line=z-(1.919-.080*j)+.562*(a-.322+.022*j)
        serr+=(.0038*g(line,.019)-.0026*g(line-.028,.014))*g(a-.322+.022*j,.076)
    d[:,1]-=front*serr
    fibers=.0037*g(h+.007-.168*(t-.21),.039)*g(t-.221,.119)
    d[:,1]-=arm*fibers*smooth(v0,.027,-.082)
    # Do not move the wrist ring even indirectly via a radially close point.
    cap=np.linalg.norm(d,axis=1)
    d*=np.minimum(1.,.047/np.maximum(.0001,cap))[:,None]
    return d


def lat_cage(C):
    """A post-skinning correction, not a reduction of the entire arm.

    When the upper arm turns almost 160 degrees out of its rest plane, the
    volume-preserving joint pivots roll some of the axillary skin OUTSIDE
    the upper arm. Compress this excess in the chest frame, after the turn.
    The rack follows the sternum, never the camera or the stone.
    """
    lat=bpy.data.lattices.new(name('Axillary fold / thoracic field'))
    cage=bpy.data.objects.new(lat.name,lat)
    C.col.objects.link(cage)
    cage.display_type='WIRE'
    cage.rotation_mode='QUATERNION'
    lat.points_u=25
    lat.points_v=5
    lat.points_w=17
    for slot in ('interpolation_type_u','interpolation_type_v','interpolation_type_w'):
        if hasattr(lat,slot):setattr(lat,slot,'KEY_BSPLINE')
    undeformed=np.asarray([tuple(k.co) for k in lat.points],dtype=float)
    lo=undeformed.min(axis=0)
    hi=undeformed.max(axis=0)
    middle=(lo+hi)*.5
    unit_scale=np.array((2.34,1.52,1.28))/np.maximum(hi-lo,.00001)
    pos=(undeformed-middle)*unit_scale
    pos[:,2]+=.377
    x,y,h=pos.T
    a=np.abs(x)
    # Narrow through the axillary hollow, then allow the deltoid and upper
    # triceps to swing free. The rib cage is unchanged near the breastbone.
    line=np.interp(h,[-.15,.005,.14,.26,.377,.48,.59,.76],
                     [.335,.342,.353,.369,.396,.453,.524,.603])
    weight=smooth(h,-.09,.132)*smooth(h,.738,.405)
    excess=a-line
    over=.5*(excess+np.sqrt(excess*excess+.0023))
    side=np.where(x<0.,.555,.43)
    pull=side*over*weight*smooth(a,.222,.399)
    pull=np.minimum(pull,.353)
    change=np.zeros_like(pos)
    change[:,0]=-np.sign(x)*pull
    change[:,1]=-y*weight*smooth(a,.308,.724)*.14
    change[:,2]=.029*weight*smooth(a,.365,.678)
    for k,pt in zip(lat.points,undeformed+change/unit_scale):
        k.co_deform=tuple(pt)
    cage.scale=tuple(unit_scale)
    offset=V(tuple(np.array((0.,0.,.377))-middle*unit_scale))
    last=None
    for f,p in C.spool.items():
        q=p.rot('Chest')
        if last is not None and q.dot(last)<0.:q.negate()
        last=q.copy()
        cage.location=p.at('Chest')+q@offset
        cage.rotation_quaternion=q
        for prop in ('location','rotation_quaternion'):cage.keyframe_insert(data_path=prop,frame=f)
    T.hold(cage,'location','rotation_quaternion')
    lat.update_tag()
    C.report['axilla']={'lattice':cage.name,'points':len(lat.points),
                         'strengths':[.555,.43],'meshes':[]}
    return cage


def axillary_roll(C,o,cage,rest):
    x,y,z=rest.T
    a=np.abs(x)
    # Explicit exclusions at forearm, wrist, pelvis and neckline. Separate
    # hand meshes never receive a lattice and retain their existing sockets.
    w=smooth(a,.133,.28)*smooth(a,.872,.643)*smooth(z,1.549,1.765)*smooth(z,2.528,2.353)
    zone=o.vertex_groups.new(name=name('Axilla • shoulder to lower rib'))
    groups=np.rint(w*25.).astype('i')
    for j in range(1,26):
        ids=np.flatnonzero(groups==j)
        if len(ids):zone.add(ids.tolist(),j/25.,'REPLACE')
    mod=o.modifiers.new(name('Axilla / relax lifted skin'),'LATTICE')
    mod.object=cage
    mod.vertex_group=zone.name
    for frame,k in [(2829,.013),(2830,.178),(2831,.501),(2832,.765),
                    (2833,.925),(2835,1.),(2842,1.),(2843,.963),
                    (2844,.768),(2845,.381),(2846,.146),(2847,.016),(2848,.0)]:
        mod.strength=k
        mod.keyframe_insert(data_path='strength',frame=frame)
    C.report['axilla']['meshes'].append([o.name,int((groups>0).sum())])


def sinew(C):
    cage=lat_cage(C)
    for o in list(C.sc.objects):
        if not T.bound_to(o,C.cast[1]):continue
        tag=label(o.name)
        is_skin='sculpted musculature' in tag
        if not is_skin and 'veins • deltoid' not in tag:continue
        me=o.data
        if me.users>1 or (me.shape_keys and not me.shape_keys.use_relative):continue
        if not me.shape_keys:o.shape_key_add(name='Rest',from_mix=False)
        rest=S.points(me.shape_keys.reference_key.data)
        result=taper(rest)
        key=o.shape_key_add(name=name('Long pull • narrowing of upper arm'),from_mix=False)
        key.relative_key=me.shape_keys.reference_key
        key.data.foreach_set('co',S.mem(rest+result))
        for f,v in [(2829,.482),(2831,.661),(2834,.896),(2838,.983),
                    (2841,1.),(2843,.961),(2845,.817),(2848,.531)]:
            key.value=v
            key.keyframe_insert(data_path='value',frame=f)
        C.report['planes'].append(dict(object=o.name,shape=key.name,
            max_mm=round(1000*float(np.linalg.norm(result,axis=1).max()),2)))
        if is_skin:
            x,y,z=rest.T;a=np.abs(x)
            u=.754710*(a-.456)-.656059*(z-2.226)
            w=g(a-.47,.139)*g(z-2.13,.176)*smooth(a,.277,.391)
            w+=.51*g(u-.515,.174)*smooth(a,.67,.796)
            zone=o.vertex_groups.new(name=name('Deltoid turn and olecranon'))
            rows=np.rint(np.minimum(1.,w)*16.).astype('i')
            for k in range(1,17):
                ids=np.flatnonzero(rows==k)
                if len(ids):zone.add(ids.tolist(),k/16.,'REPLACE')
            # Diffuse the small crease at the rolled shoulder *after* the
            # dual-quaternion pass, keeping the elbow point and wrist sharp.
            m=o.modifiers.new(name('Loaded shoulder roll'),'SMOOTH')
            m.factor=.596;m.iterations=18;m.vertex_group=zone.name
            ix=max((i for i,v in enumerate(o.modifiers) if v.type=='ARMATURE'),default=-1)
            if hasattr(o.modifiers,'move') and ix>=0 and ix<len(o.modifiers)-2:
                o.modifiers.move(len(o.modifiers)-1,ix+1)
            # Variation follows the rest dermis, including the abdominal cuts.
            color=me.attributes.get(H.COLOUR)
            if color and color.data_type=='FLOAT_COLOR' and color.domain=='POINT':
                raw=np.empty((len(rest),4),'f')
                color.data.foreach_get('color',raw.ravel())
                skin=smooth(y,-.021,-.146)*smooth(z,1.49,1.662)
                fold=g(x-.005*np.sin(z*21.),.020)*g(z-1.837,.289)
                for j in range(3):
                    fold+=g(z-(1.827-.112*j)-.12*(a-.115),.012)*g(a-.109,.102)
                    fold+=.86*g(z-(1.907-.078*j)+.47*(a-.31),.012)*g(a-.294,.081)
                line=g(z-1.937-.113*(a-.211),.023)*g(a-.206,.19)
                shade=1.-skin*(.331*fold+.326*line)
                shade-=.124*g(u-.239,.042)*smooth(a,.426,.611)*smooth(z,1.777,1.951)
                # Abraded, asymmetric ribs. A thin layer of light-coloured
                # chalk clings to wet high points; crevices stay darker.
                broken=np.sin(45.*x+23.*z+9.*np.sin(y*19.))
                grit=np.sin(202.*x-163.*z+47.*y)*np.sin(108.*z+81.*y)
                stain=.41*broken+.42*np.sin(37.*y-25.*z+8.*x)+.29*grit
                outer=smooth(a,.077,.304)*smooth(a,.717,.475)*smooth(z,1.451,1.701)*smooth(z,2.43,2.193)
                lateral=outer*(.56+.44*smooth(x,.281,-.36))
                powdered=smooth(stain,.296,.883)*lateral
                shade*=1.+.173*stain*skin-.228*smooth(-stain,.126,.711)*lateral
                raw[:,:3]*=shade[:,None]
                raw[:,:3]+=powdered[:,None]*np.asarray((.055,.062,.058),'f')
                color.data.foreach_set('color',raw.ravel())
        axillary_roll(C,o,cage,rest)
        me.update()


def bsdf(material):
    if not material or not material.use_nodes:return None
    return next((n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)


def tint(material,rgb,level=None):
    shader=bsdf(material)
    if shader is None:return
    if level is not None:shader.inputs['Specular IOR Level'].default_value=level
    nt=material.node_tree
    port=shader.inputs['Base Color']
    q=nt.nodes.new('ShaderNodeMixRGB')
    q.name=q.label=name('Absorbed daylight')
    q.location=(shader.location.x-225,shader.location.y+295)
    q.blend_type='MULTIPLY'
    q.inputs[0].default_value=1.
    q.inputs[2].default_value=(*rgb,1.)
    if port.is_linked:nt.links.new(port.links[0].from_socket,q.inputs[1])
    else:q.inputs[1].default_value=port.default_value
    nt.links.new(q.outputs[0],port)


def cloth_and_skin(C):
    used=set()
    for ob in C.sc.objects:
        if ob.type!='MESH':continue
        for mat in ob.data.materials:
            if not mat or mat in used:continue
            used.add(mat)
            nm=label(mat.name)
            role=mat.get(H.STAMP)
            if role in ('skin','vein','nail'):
                tint(mat,(.721,.752,.917),.191)
                b=bsdf(mat)
                if b:
                    b.inputs['Coat Roughness'].default_value=.305
                    b.inputs['Coat IOR'].default_value=1.286
            elif role=='face':
                tint(mat,(.571,.629,.754),.212)
                b=bsdf(mat)
                if b:b.inputs['Coat IOR'].default_value=1.287
            elif role=='sclera':
                tint(mat,(.994,1.036,1.108),.406)
            elif role in ('iris','pupil'):
                b=bsdf(mat)
                if b:
                    b.inputs['Coat Weight'].default_value=.591
                    b.inputs['Coat Roughness'].default_value=.063
            elif 'torn umber' in nm:
                for node in mat.node_tree.nodes:
                    if node.type!='VALTORGB':continue
                    r=node.color_ramp.elements
                    r[0].color=A.rgb('151a20');r[-1].color=A.rgb('3d4246')
                b=bsdf(mat)
                if b:
                    b.inputs['Specular IOR Level'].default_value=.192
                    b.inputs['Sheen Weight'].default_value=.044
            elif 'h / welt' in nm or 'unraveled edge' in nm:
                tint(mat,(.44,.54,.704),.21)
            elif nm.startswith('r2 · s / ') and any(x in nm for x in ('crimson','hood','structural knit','glove','seam')):
                tint(mat,(.665,.712,.781),.206)


def web(C):
    """Re-lay the existing 13 five-sided silk tubes in world space. Inboard
    loops follow the newly turned rib cage. The two free strands leave the
    outside of each elbow and fan to *different* anchors below the opening."""
    ob=C.sc.objects.get('Web | tension bands')
    if not ob or len(ob.data.vertices)!=13*49*5 or not ob.data.shape_keys:return
    keys=ob.data.shape_keys.key_blocks
    theta=np.linspace(-2.83,2.90,49)
    t=np.linspace(0.,1.,49)
    counts=0
    for f,p in C.spool.items():
        k=keys[0] if f==FIRST else keys.get('Pose • '+str(f))
        if k is None:continue
        v=S.points(k.data).reshape(13,49,5,3)
        prev=v.mean(axis=2)
        radius=v-prev[:,:,None,:]
        mat=np.asarray(p.rot('Chest').to_matrix()).T
        origin=np.asarray(p.at('Chest'))
        for i in range(8):
            # The girdle rides high on one side and digs in at each crossing.
            level=[.280,.196,.106,-.023,-.096,-.143,.396,.482][i]
            z=level-.079*np.sin(theta*.751+i)+.010*np.sin(4.*theta+.068*f)
            rx=np.interp(z,[-.28,-.15,.03,.168,.33,.50,.612],[.333,.359,.389,.459,.476,.463,.337])
            ry=np.interp(z,[-.28,-.15,.03,.168,.33,.50,.612],[.258,.280,.322,.352,.380,.317,.228])
            axilla=beat(f,2829.,2834.1,2842.5,2847.3)
            rx-=.047*axilla*g(z-.292,.207)
            a=np.sin(theta);b=-np.cos(theta)
            x=rx*np.sign(a)*np.abs(a)**.859
            y=ry*np.sign(b)*np.abs(b)**.824
            y+=.037*g(a,.128)*smooth(b,-.34,-.82)
            pos=np.column_stack((x,y,z))@mat+origin
            v[i]=pos[:,None,:]+radius[i]*(1.34 if i in (1,4,7) else .941)
        for i in range(5):
            if i<3:
                slot=(1,3,5)[i]
                begin=v[slot,(13,15,16)[i]].mean(axis=0)
                end=np.array((-2.61+i*.084,-1.769-i*.102,.094))
            else:
                sd=-1 if i==3 else 1
                elbow=p.at('Forearm'+suf(sd))
                begin=np.asarray(elbow+V((.036,.069*sd,.043)))
                end=np.array((-2.231,-2.314,.091) if sd<0 else (-1.989,.147,.053))
            # Short, elastic sag, not an animated opacity or a streak.
            line=(1.-t[:,None])*begin+t[:,None]*end
            line[:,2]-=(.026+.021*sin(.33*f+i))*np.sin(pi*t)
            v[8+i]=line[:,None,:]+radius[8+i]*(1.21 if i<3 else 1.15)
        k.data.foreach_set('co',S.mem(v));counts+=1
    ob.data.update()
    silk=ob.data.materials[0]
    shader=bsdf(silk)
    if shader:
        shader.inputs['Base Color'].default_value=(.633,.677,.654,1.)
        shader.inputs['Roughness'].default_value=.318
        shader.inputs['Emission Strength'].default_value=.17
        nt=silk.node_tree
        op=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if op and op.inputs['Surface'].is_linked:
            old=op.inputs['Surface'].links[0].from_socket
            clear=nt.nodes.new('ShaderNodeBsdfTransparent')
            mix=nt.nodes.new('ShaderNodeMixShader')
            mix.name=mix.label=name('Thin silk bundle • partial coverage')
            mix.inputs[0].default_value=.463
            mix.location=(op.location.x+173,op.location.y)
            clear.location=(op.location.x-67,op.location.y-340)
            op.location.x+=418
            nt.links.new(old,mix.inputs[1])
            nt.links.new(clear.outputs[0],mix.inputs[2])
            nt.links.new(mix.outputs[0],op.inputs['Surface'])
        # Silks pulled out into the open intercept the brighter window. Keep
        # a separate, quieter material on the shaded loops around the ribs.
        edge=silk.copy()
        edge.name=name('Window glint / taut strands')
        lit=bsdf(edge)
        lit.inputs['Emission Color'].default_value=(.701,.798,.751,1.)
        lit.inputs['Emission Strength'].default_value=1.11
        lit.inputs['Roughness'].default_value=.233
        if hasattr(edge.cycles,'emission_sampling'):edge.cycles.emission_sampling='NONE'
        ob.data.materials.append(edge)
        for face in ob.data.polygons:
            if face.vertices[0]>=8*49*5:face.material_index=len(ob.data.materials)-1
        ob.data.update()
    C.report['strand_poses']=counts


# Construction in the fixed building coordinate system. Facing the breach,
# the city is to -X and the shattered concrete pier is to +Y.
IRON=name('Beam / smoked steel')
RIM=name('Galvanised edge')
CORD=name('Wire / rubbed sheath')
COPPER=name('Wire / copper')
SAND=name('Lime skim')
STONE=name('Old limestone')
SLATE=name('Aggregate / shadow')
RUST=name('Rust / stripped return')
CINDER=name('Charred joist')


def materials():
    A.mat(IRON,'333f43',.547,.51,'14191c',(12.,41.,8.))
    A.mat(RIM,'516262',.538,.49,'1c2427',(28.,16.,111.))
    A.mat(CORD,'131819',.668,.053,'070b0d',(14.,63.,12.))
    A.mat(COPPER,'9b6039',.569,.54,'3b2119',(22.,41.,98.))
    A.mat(SAND,'999789',.868,.004,'484745',(19.,17.,26.))
    A.mat(STONE,'879092',.893,.008,'384044',(14.,18.,25.))
    A.mat(SLATE,'494f51',.825,.029,'202428',(25.,19.,24.))
    A.mat(RUST,'61574c',.826,.091,'302e2c',(9.,33.,14.))
    A.mat(CINDER,'222729',.776,.131,'0d1215',(12.,34.,15.))


def chip(b,rng,centre,radii,main,breaks=None):
    # A fractured, tapered prism with planed corners. Small asymmetric flints
    # share the same construction as the larger exposed spine of the pier.
    x,y,z=centre
    a,d,h=radii
    phase=rng.uniform(0.,2.*pi)
    edge=rng.uniform(.51,.88)
    slant=rng.uniform(-.25,.25)
    n=rng.randint(5,8)
    v=[]
    for j in range(2):
        for i in range(n):
            t=phase+2.*pi*i/n
            r=rng.uniform(.82,1.12)*(edge if j else 1.)
            v.append((x+a*(r*cos(t)+j*slant),y+d*r*sin(t),
                      z+h*((1. if j else -1.)+slant*cos(t)+rng.uniform(-.13,.13))))
    start=b.push(v)
    b.poly([start+j for j in reversed(range(n))],breaks or main)
    b.poly([start+n+j for j in range(n)],main)
    for i in range(n):
        a=start+i;d=start+(i+1)%n
        b.poly((a,d,d+n,a+n),breaks if breaks and i%5==3 else main)


def atmosphere_material(ob,glow,density):
    mat=ob.data.materials[0]
    if not mat or not mat.use_nodes:return
    for key,scale in [('Emission Strength · local',glow),('Density · local',density)]:
        node=mat.node_tree.nodes.get(key)
        if node:node.inputs[1].default_value*=scale


def rebuild_edges(C):
    rng=Random(61478);U=rng.uniform
    for o in list(C.sc.objects):
        if o.type!='MESH':continue
        k=label(o.name)
        if 'open web fascia' in k:
            # Pull the overhanging steel up behind the actual timber edge.
            # The previous double fascia hid an extra strip of exterior sky.
            o.location+=V((.534,0.,.136))
        if 'open web fascia' in k or k.startswith('fascia | conduit'):
            xy=S.points(o.data.vertices)
            x,y,z=xy.T
            left=smooth(y,-2.21,-2.53)
            z+=np.maximum(0.,3.342-z)*left*.834
            o.data.vertices.foreach_set('co',S.mem(xy));o.data.update()
        elif k.startswith('pier | fractured'):
            xyz=S.points(o.data.vertices)
            x,y,z=xyz.T
            weight=smooth(y,2.87,1.99)
            y+=weight*(.089*smooth(z,2.37,.84)+.043*np.sin(7.8*z)+.016*np.cos(14.*z+6.27*x))
            o.location+=V((.048,.271,.004))
            o.data.vertices.foreach_set('co',S.mem(xyz));o.data.update()
        elif 'suspended veil' in k:
            atmosphere_material(o,.45,.71)
        elif 'cracked ceiling' in k:
            atmosphere_material(o,.64,.91)
        elif 'slab veil' in k:
            atmosphere_material(o,.547,.93)
        elif k.startswith('frame | broken window'):
            for j,m in enumerate(o.data.materials):
                q=m.copy();q.name=name('Bent mullion '+str(j+1))
                tint(q,(.143,.176,.198),.072)
                b=bsdf(q)
                if b:b.inputs['Metallic'].default_value=.16
                o.data.materials[j]=q
        elif k.startswith('block | 01'):
            # Keep the native mineral variation and cast finger recesses.
            for m in o.data.materials:
                tint(m,(.49,.538,.535),.038)
        elif k.startswith('penthouse | perimeter'):
            for m in o.data.materials:
                tint(m,(.72,.776,.81),.148)
    # A staggered, recessed upper deck is visible through the split in the
    # ceiling. It spans the aperture without obstructing the removable core.
    b=A.Batch(C.col,name('Return above the fracture'),bevel=.0027)
    for j in range(13):
        y=-3.801+.621*j
        b.box((-.73,y,4.172+U(-.009,.009)),(4.65,.641,.195),CINDER if j%3 else SLATE)
        b.box((-1.05,y-.212,3.966), (3.819,.054,.198),IRON)
        b.box((-1.05,y-.212,3.854), (3.867,.103,.017),CINDER)
    b.box((-.371,3.752,2.21),(4.803,.181,3.558),SLATE)
    for j in range(7):
        b.box((-.344,3.646,.762+j*.44),(4.949,.036,.025),IRON)
    # Raked central steel reveals and little fixing points on the lit edge.
    for i in range(3):
        x=-2.794+.145*i
        b.box((x,.015,3.373+.014*i),(.048,6.14,.042),IRON)
        b.box((x-.023,.015,3.359+.014*i),(.015,6.14,.016),RIM)
    for i in range(24):
        y=-2.86+i*.242
        b.box((-2.676,y,3.371),(.281,.019,.036),IRON)
        if i%3==0:b.box((-2.778,y,3.342),(.056,.042,.031),RIM)
    # A chipped, sagged underside to the far room. Sections are physically
    # behind the falling slab and stop at its left-hand clearance plane.
    for j in range(7):
        y=1.315+j*.366
        z=3.112-.031*j
        b.box((-1.42,y,z),(2.489,.359,.204),RUST if j in (2,4) else SLATE,(.018,-.042,.009))
        b.box((-1.42,y-.177,z-.107),(2.54,.043,.062),IRON,(.018,-.042,.009))
    b.box((-2.604,2.28,2.932),(.066,2.197,.077),IRON)
    b.box((-2.553,2.28,2.971),(.132,2.241,.026),RIM)
    b.box((-.298,2.362,2.987),(.096,2.34,.116),CINDER)
    b.finish()
    broken=A.Batch(C.col,name('Ruptured aggregate / pier and return'))
    for k in range(77):
        z=U(.27,3.02);y=2.182+.128*max(0.,2.31-z)+.067*sin(8.74*z)
        x=U(-2.886,-2.59)
        size=U(.041,.152)
        chip(broken,rng,(x,y+U(-.051,.077),z),(size,size*U(.63,1.24),size*U(.51,1.51)),
             rng.choice((STONE,STONE,STONE,SAND,SLATE)),SLATE if k%4==0 else STONE)
    for k in range(96):
        x=U(-2.61,-.21);y=U(1.128,1.496)
        r=U(.032,.126)
        z=3.053+.067*(x+1.42)+U(-.073,.039)
        chip(broken,rng,(x,y,z),(r*1.43,r,r*U(.232,.918)),rng.choice((STONE,SLATE,SLATE,SAND)),SLATE)
    for k in range(68):
        x=U(-2.52,-.34);y=U(1.389,3.391)
        j=max(0,min(6,round((y-1.315)/.366)))
        z=3.029-.031*j+.042*(x+1.42)+U(-.028,.035)
        r=U(.059,.186)
        chip(broken,rng,(x,y,z),(r*1.22,r*.91,r*U(.244,.743)),
             rng.choice((SLATE,STONE,SLATE,CINDER)),rng.choice((SLATE,STONE,SLATE)))
    broken.finish()
    # Loose, kinked cable ends cut the left sky; heavier coils collect around
    # the junction on the shadow side, where the sheathing has been ripped out.
    b=A.Batch(C.col,name('Hanging cable / peeled insulation'))
    for j in range(3):
        p=V((-2.762+.013*j,-2.731+.051*j,3.416))
        end=p+V((-.188,-.104,-(.732,.681,.39)[j]))
        pts=[]
        for i in range(19):
            t=i/18.
            pts.append(p.lerp(end,t)+V((.039*sin(t*5.),-.028*sin(t*7.+j*.37),-.028*sin(pi*t))))
        b.line(pts,.0068 if j else .0091,CORD,7)
    for j in range(15):
        base=V((U(-2.58,-2.18),U(.44,1.351),3.439))
        tail=base+V((U(.11,.59),U(.07,.45),-.091))
        arc=U(.419,.950)
        path=[]
        for k in range(28):
            t=k/27.
            path.append(base.lerp(tail,t)+V((.036*sin(9*t+j),.018*sin(15*t+j),-arc*sin(pi*t)**.719)))
        b.line(path,.0051 if j%4 else .0087,CORD if j%5 else IRON,7)
    for j in range(13):
        z=U(.619,3.109)
        p=V((-2.586,2.271,z))
        q=p+V((U(-.145,.035),U(-.261,-.141),U(-.13,.186)))
        b.rod(p,q,.0068,IRON,7)
        b.rod(q,q+V((.011,-.055,.024)),.0048,COPPER,6)
    b.finish()


def flying(C):
    # Two early flecks already loosened in the broken window, a second wave
    # of small chalk fractures, then a heavier downward throw. Angular meshes
    # tumble freely through 3-D space with gravity, with no plane primitives.
    rng=Random(602848);U=rng.uniform
    pieces=0
    for j in range(24):
        b=A.Batch(C.col,name('Airborne stone %02d'%(j+1)))
        if j<5:
            born=(2830,2832,2834,2838,2840)[j]
            pos=V((U(-2.677,-2.187),U(-2.627,-1.464),3.322))
            speed=V((U(.24,.761),U(-.61,.74),U(-.613,-.072)))
            count=1 if j<3 else 4
        else:
            born=rng.choice([2837,2839,2840,2841,2842,2843,2843,2844,2844,2845])
            sd=-1 if j%3 else 1
            pos=C.marks[born][sd]+V((U(-.171,.711),sd*U(.238,.563),.131))
            speed=V((U(.05,1.447),sd*U(.491,2.245),U(-1.94,.106)-max(0,born-2842)*.466))
            count=rng.randint(3,7)
        for i in range(count):
            r=U(.003,.018) if i else U(.015,.041)
            off=V((U(-.087,.078),U(-.092,.095),U(-.099,.094))) if i else M.O
            chip(b,rng,off,(r*.73,r,r*U(.61,1.736)),rng.choice((SLATE,STONE,SLATE)),STONE)
            pieces+=1
        o=b.finish()
        axis=unit(V((U(-1.,1.),U(-1.,1.),U(-1.,1.))))
        spin=U(-12.,12.)
        o.rotation_mode='QUATERNION'
        for f in range(born,LAST+2):
            t=(f-born)/23.976
            o.location=pos+t*speed-Z*(4.905*t*t)
            o.rotation_quaternion=Quaternion(axis,spin*t)
            for key in ('location','rotation_quaternion'):o.keyframe_insert(data_path=key,frame=f)
        T.hold(o,'location','rotation_quaternion')
        T.gate(o,[(born,LAST)])
    C.report['chips']=pieces


def daylight(C):
    # Separate the dark lifted arms from the broad, pale window. The raking
    # return is low enough to strike the ribs, not the underside of the fist.
    lamps={}
    for o in list(C.sc.objects):
        if o.type!='LIGHT':continue
        tag=label(o.name)
        for part,k in [('window | sun rim',.681),('window | sensor fill',.417),
                       ('window | floor bounce',.571),('window | open sky',.749),
                       ('torn ledge',.243),('skylight in joint',.514)]:
            if part not in tag:continue
            light=o.data
            light.energy*=k
            if 'torn ledge' in tag:
                o.location=V((-3.044,-2.186,2.552))
                o.rotation_euler=(V((-2.066,-.391,2.17))-o.location).to_track_quat('-Z','Y').to_euler()
                light.size=1.142;light.size_y=.881
            if 'sun rim' in tag:light.color=(.749,.901,.928)
            lamps[o.name]=round(float(light.energy),3)
    C.report['rebalance_W']=lamps
    world=C.sc.world
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type=='VALTORGB' and len(n.color_ramp.elements)==3:
                for el,rgb in zip(n.color_ramp.elements,[(.548,.589,.546),(.407,.495,.513),(.186,.321,.394)]):
                    el.color=(*rgb,1.)
            if n.type=='TEX_NOISE':
                n.inputs['Detail'].default_value=5.61
                n.inputs['Roughness'].default_value=.658
                n.inputs['Scale'].default_value=1.471
    # A visible eyelight is an actual specular reflection of this narrow
    # aperture. It stays where the window is, not where the eyes happen to be.
    T.light(C,'60 • return between the joists',[60],(-.655,-.815,2.79),
        (-1.944,-.107,2.674),(.807,.881,.846),(.323,.117),
        [(2829,.249),(2832,.183),(2836,.231),(2839,.244),(2841,.161),(2843,.086),(2845,.018),(2848,.011)],57.)
    T.light(C,'60 • exposed waist',[60],(-2.737,-1.661,1.713),
        (-2.016,-.233,1.875),(.721,.878,.949),(.346,1.049),
        [(2829,5.87),(2835,5.24),(2841,3.71),(2845,.882),(2848,.37)],74.)
    T.light(C,'60 • chipped pier',[60],(-3.669,.688,2.491),
        (-2.612,2.145,2.311),(.503,.761,.917),(1.281,2.016),31.5,71.)
    T.light(C,'60 • old ochre return',[60],(-1.582,2.234,2.274),
        (-1.184,2.462,2.986),(.822,.734,.608),(.937,.521),.654,93.)
    T.light(C,'60 • rolled fascia',[60],(-3.319,-1.11,2.617),
        (-2.249,-1.648,3.46),(.501,.726,.814),(1.561,.51),4.54,83.)


def ash(C):
    # A deeper column in the jamb, a light layer skimming the sill, and
    # a descending turbulent front. Distinct world-space cloud domains avoid
    # veiling the face while it turns through the key.
    T.fog(C,'60 • chalk in the jamb',60,'78929f',.611,.131,
          (-1.918,1.988,2.178),(1.04,.979,1.563),[
          (2829,(-.104,.075,.052),.948),(2835,(.0,-.033,.103),1.021),
          (2841,(.096,-.115,.149),1.109),(2845,(.291,-.141,.046),1.148),
          (2848,(.454,-.199,-.151),1.254)],4.11,1.479)
    T.fog(C,'60 • breeze over the sill',60,'87a4ae',.139,.054,
          (-1.526,-1.165,1.031),(1.36,1.104,.926),[
          (2829,(-.25,.077,.119),.812),(2836,(.006,.147,.165),.937),
          (2843,(.215,.196,.114),1.074),(2848,(.472,.271,.021),1.266)],2.91,1.752)
    T.fog(C,'60 • underside discharge',60,'627f8b',1.046,.142,
          (-.692,-.27,3.157),(1.067,1.638,.966),[
          (2829,(-.50,.037,.15),.009),(2840,(-.407,.034,.119),.017),
          (2842,(-.288,.023,.052),.182),(2844,(-.082,-.021,-.072),.437),
          (2845,(.201,-.042,-.208),.603),(2846,(.396,-.037,-.493),.898),
          (2847,(.621,.021,-.893),1.193),(2848,(.963,.087,-1.334),1.521)],4.41,1.126)
    T.fog(C,'60 • torn seam / left spill',60,'86a1ab',.453,.153,
          (-1.212,-1.315,3.141),(.641,.576,.892),[
          (2829,(-.107,-.04,.092),.006),(2840,(0.,0.,0.),.028),
          (2843,(.05,-.089,-.185),.26),(2845,(.157,-.112,-.393),.629),
          (2847,(.441,-.093,-.891),1.134),(2848,(.646,-.037,-1.326),1.383)],5.74,1.981)


def verification(C):
    # Measure evaluated FK, not just the desired goals in the offline solver.
    rig=C.cast[1].ob
    errors=[]
    for f in range(2833,2847):
        T.frame(C.sc,f)
        for sd,ob in C.sockets.items():
            if sd>0 and f<2836:continue
            w=rig.matrix_world@rig.pose.bones['Hand'+suf(sd)].head
            error=1000.*(w-ob.matrix_world.translation).length
            errors.append((error,f,suf(sd)))
    worst=max(errors)
    C.report['evaluated_pins']={'count':len(errors),'worst_mm':round(float(worst[0]),5),
        'frame':worst[1],'side':worst[2],'released':2847}
    if worst[0]>.5:
        C.report['preserved'].append('Check evaluated pin: '+str(worst))


def apply(scene,ctx):
    if ctx.get('take')!='Slab' or (ctx.get('start'),ctx.get('end'))!=(FIRST,LAST):
        return {'skip':'Outside the S60 reverse'}
    if scene.get(TAG):return {'skip':'Existing overhead pass'}
    saved=scene.frame_current
    sub=scene.frame_subframe
    try:
        C=Setup(scene)
        if 1 not in C.cast:return {'skip':'No direct giant FK rig'}
        pins(C)
        for f in range(FIRST,LAST+1):
            cam=camera(C,f)
            performance(C,cam)
            recoil(C,cam)
        expressions(C)
        sinew(C)
        cloth_and_skin(C)
        web(C)
        materials()
        rebuild_edges(C)
        flying(C)
        daylight(C)
        ash(C)
        report=C.finish()
        verification(C)
        print('OVERHEAD',report['evaluated_pins'],report['new_objects'],flush=True)
        return report
    finally:
        scene.frame_set(saved,subframe=sub)
        bpy.context.view_layer.update()
