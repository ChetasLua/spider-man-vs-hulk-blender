"""Recovery • 09, over the shoulder. Native FK, relative groom keys and lights.
Runs after resetpose. The carrier and the pressure finger share a world-space
lock. The supporting glove is fitted to the animated body, not the bind cage.
Nothing below needs to run on playback.
"""
from math import atan2, radians
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import atrium as A
import balance as B
import resetpose as RP
from air import focus
from movement import (Camera, Tracks, V, X, Y, Z, find_cast, rail, ease, beat,
                      align, unit, planar, limit, suf)

FIRST, LAST = 481, 519
STAMP = '09 / neck contact v2'


def turn(axis, degrees):
    return Quaternion(axis, radians(degrees))


def gaze(forward, crown):
    # The mask faces negative Y in the costume maker's rest coordinates.
    front = unit(forward)
    x = unit(crown.cross(front), X)
    return Matrix((x, -front, x.cross(-front))).transposed().to_quaternion()


def nape(sc):
    """Add the low occipital tuft jointly to the hair bed, tips and wisps.
    Preserve the groom's cuticle keys and leave the temples and face alone.
    """
    from anatomy_hulk import _basis, gate
    names = []
    for ob in sc.objects:
        if ob.type != 'MESH' or ob.library or ob.data.library:
            continue
        name = B.tag(ob.name)
        if not (name.startswith('h / hair •') or 'groom • follow-through fibres' in name):
            continue
        if not ob.parent or 'hulk' not in B.tag(ob.parent.name):
            continue
        if ob.data.shape_keys is None:
            ob.shape_key_add(name='Basis', from_mix=False)
        k = ob.data.shape_keys
        if not k.use_relative or k.library:
            continue
        idx = ob.active_shape_key_index
        co = _basis(ob.data)
        x,y,z = co.T
        # A separate, fuller low curl behind the ear. The outer locks hang
        # further than the bed; a shallow valley follows the spinous process.
        low = gate(z, 2.771, 2.535) * gate(y, -.115, .061)
        ridge = np.exp(-((np.abs(x)-.076)/.071)**2)
        ends = .83 if 'sculpted bed' in name else 1.
        u = (.84 + .19*ridge + .044*np.sin(102*x + 20*y))*ends
        dx = low * (.073*x + .0031*np.sin(36*z + 19*x))
        dy = low * (.043*u + .011*ridge)
        dz = low * (-.092*u + .007*np.sin(73*x - 17*y))
        key = ob.shape_key_add(name='09 / loosened nape', from_mix=False)
        key.relative_key = k.reference_key
        key.data.foreach_set('co', np.ascontiguousarray(
            co + np.column_stack((dx, dy, dz)), dtype='f').ravel())
        for f,val in [(480,0.),(481,.51),(487,.66),(493,.74),(497,.96),
                      (501,.84),(505,.99),(509,.94),(512,1.),(517,.61),(519,.55)]:
            key.value = val
            key.keyframe_insert('value', frame=f, group='09 / nape')
        ob.active_shape_key_index = idx
        names.append(ob.name)
    return names


def load_blade(sc):
    """Crown the loaded scapula before sampling the hand contacts. Add the
    same displacement to the vein mesh; keep the socket neighbourhood fixed.
    Small-scale film relief comes from the existing bind-space normals.
    """
    from anatomy_hulk import _basis, gate, g
    surfaces = []
    for ob in sc.objects:
        if ob.type!='MESH' or ob.library or ob.data.library:
            continue
        mesh = ob.data
        if mesh.get('H2_organic_12') not in ('live:body','live:vasculature'):
            continue
        if not mesh.shape_keys or mesh.shape_keys.library or not mesh.shape_keys.use_relative:
            continue
        v = _basis(mesh)
        x,y,z = v.T
        # The crest rises away from the die, following the far shoulder.
        # Carve the infraspinous fold below it rather than scaling the torso.
        post = gate(y,.024,.141)*gate(z,1.914,2.066)*gate(z,2.455,2.362)
        far = gate(x,.023,.171)*gate(x,.612,.463)
        path = z+.314*(x-.285)+.008*np.sin(33*x)
        peak = g(path-2.253,.105)*g(x-.30,.248)
        brim = g(path-2.143,.023)*g(x-.275,.192)
        pad = g(z-2.194,.154)*g(x-.421,.122)
        wave = np.sin(163*path + 7*np.sin(13*x)) * np.cos(67*x + 47*y)
        slide = (.037*peak+.017*pad-.0085*brim+.00165*wave)*post*far
        delta = np.column_stack((.083*slide, slide, .36*slide))
        idx = ob.active_shape_key_index
        sk = ob.shape_key_add(name='09 / weight across the far blade', from_mix=False)
        sk.relative_key = mesh.shape_keys.reference_key
        sk.data.foreach_set('co',np.ascontiguousarray(v+delta,dtype='f').ravel())
        for f,w in [(480,0.),(481,.48),(485,.83),(490,.96),(493,.88),(496,.87),
                    (498,.64),(503,.68),(506,.86),(510,.81),(513,.97),(517,.37),(519,.26)]:
            sk.value = w
            sk.keyframe_insert('value',frame=f,group='09 / planted shoulder')
        ob.active_shape_key_index = idx
        surfaces.append(ob.name)

    # The two layers are already on the material's metric rest attribute:
    # a broad fibre grain and a finer beaded skin film. Key their normal
    # slopes only for this angle; no replacement of the anatomy material.
    for m in bpy.data.materials:
        if m.library or not m.use_nodes or not B.tag(m.name).startswith('h2 / skin • live tissue'):
            continue
        for title, strength, distance in [('Grip • Normal',.762,.00237),
                                          ('Grip • Coat Normal',.818,.00119)]:
            n = m.node_tree.nodes.get(title)
            if n is None:
                continue
            for prop,val in [('Strength',strength),('Distance',distance)]:
                port = n.inputs.get(prop)
                if port is None or port.is_linked:
                    continue
                port.keyframe_insert(data_path='default_value',frame=480)
                port.default_value = val
                port.keyframe_insert(data_path='default_value',frame=481)
    return surfaces


# The head passes behind the working hand, then the rider rolls away. These
# are angular offsets of the dolly around the switch, not rotations of a plate.
# Frame / yaw / elevation / roll / lens ratio / pullback (m) / lateral & rise.
ARC = [
    (481,-11.,-5.0, 2.6,1.073, .021, -34., 22.),
    (484,-15.,-5.6, 1.4,1.079, .055,   1., -4.),
    (487,-11.,-5.1,-.7,1.080, .053,   7.,  2.),
    (490, -4.,-6.3,-2.5,1.064, .032, -1., -6.),
    (493, -1.,-7.5,-2.8,1.057, .029,-29.,  0.),
    (496, -3.,-6.1, 1.0,1.104, .049, -6., -4.),
    (498, -6.,-5.7, 2.2,1.141, .064, 35., 13.),
    (500,-10.,-5.0, 2.8,1.175, .072,  0.,  3.),
    (503,-14.,-4.3, 2.7,1.230, .098, -7., 10.),
    (506,-15.,-3.5, 1.5,1.267, .132, -5., 10.),
    (510,-14.,-4.7,  .7,1.278, .147,  2., 17.),
    (512,-11.,-5.4, 2.7,1.220, .124, 11., 10.),
    (514, -2.,-4.4, 1.6,1.111, .040,  7.,  5.),
    (516,  0.,-2.5,  .1,1.092, .000,  0.,  0.),
    (519,  0.,-1.8,-1.4,1.068, .000,  0.,  0.)]


def camera(c, die, forward):
    f = c.f
    yaw,pitch,roll,lens,dolly,du,dv = rail(f, ARC)
    u,v,d,*_ = rail(f, RP.timing)
    # After the hit, begin the lateral move BEFORE the mask overtakes it.
    release = ease(f, 512, 516)
    # Keep the windows above the far arm. Only the arrival and departure
    # take the full arc: during the press, retain 68–74% of the prior bearing.
    mix = rail(f,[(481,.48),(484,.47),(489,.32),(493,.31),(497,.26),
                  (501,.28),(506,.32),(511,.32),(514,.72),(516,1.)])[0]
    q = (turn(Z, 32.*release) @ c.q @ turn(Y, yaw*mix)
         @ turn(X,pitch*mix) @ turn(Z,roll*mix))
    c.write(q=q, l=c.l*(1.+(lens-1.)*mix))
    d += dolly*mix-forward
    p = c.p + die - RP.staged(c, u+du, v+dv, d)
    c.write(p=p)
    return d


def cervical(c, h, tap):
    f = c.f
    right, up, out = c.q@X, c.q@Y, c.q@Z
    t = beat(f, 491, 498, 512, 516)
    early = beat(f, 480, 483, 486, 492)
    # The brace is rooted at C7; no transform of the blade or the housing.
    flex = 5.4*early + 14.7*t + 3.8*tap
    h.rotate('Neck', turn(out, 4.*early+10.7*t) @ turn(right, flex) @ h.rot('Neck'))
    h.rotate('Head', turn(up, 6.7*early-7.1*t+4.2*tap)
             @ turn(right, 3.6*t-2.3*tap) @ h.rot('Head'))


def shoulder_surface(sc, body, h, f):
    """Return the deformed contact patch and a local ray query. Bind space
    only selects a patch; the location and normal come from actual polygons.
    """
    x, height = rail(f, [(481,.327,2.304),(485,.343,2.309),(489,.337,2.324),
                        (493,.375,2.322),(496,.430,2.303),(499,.492,2.263),
                        (503,.492,2.271),(509,.478,2.282),(512,.422,2.299),(516,.216,2.304),
                        (519,.202,2.309)])
    rot = h.rot('Chest')
    size = h.world.to_scale().x
    nominal = h.at('Neck') + rot @ ((V(x,.134,height)-h.r.rest['Neck'].translation)*size)
    normal = unit(rot @ V(.08,.89,.46))
    sc.frame_set(f)
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = evaluated.matrix_world.copy()
    inv = m.inverted_safe()
    mat = inv.to_3x3()
    norm = mat.transposed()

    def cast(p, axis, above=.24, below=.24):
        a = inv @ (p + axis*above)
        direct = mat @ (-axis)
        ok, point, n, _ = evaluated.ray_cast(a, unit(direct), distance=(above+below)*direct.length)
        if not ok:
            return None
        n = unit(norm@n)
        if n.dot(axis) < 0.:
            n = -n
        return m@point, n

    for dz in (0., -.026, -.052, -.081):
        hit = cast(nominal + (rot@Z)*dz, normal, .43, .35)
        if hit:
            p, n = hit
            # Blend the tiny polygon slopes into the wider heel plane.
            return p, unit(n*.66+normal*.34), cast, True
    return nominal + normal*.054, normal, cast, False


def brace(s, h, patch, tap):
    """Roll the palm over the far shoulder. Take up pressure on the first
    pad that touches, including the remaining distal radii of the glove.
    """
    f = s.f
    p, normal, cast, ok = patch
    line = h.rot('Chest') @ V(-.37-.24*ease(f,490,500),-.26,.95)
    axis = planar(line, normal)
    s.wrist(1, unit(axis+.16*normal), normal)
    s.fingers(1, (.206+.033*tap, .243+.046*tap, .286+.052*tap,
                  .329+.055*tap, .314), 8.3-1.1*tap)
    wrist = s.at('Hand.L')
    goal = p + normal*.006 - (s.end('Middle.03.L')-wrist)
    # Measure all four fingertip pads and the thumb instead of constraining
    # the wrist to a depth that drives the fingertips through the shoulder.
    lift = -.007
    if ok:
        for name in ('Index','Middle','Ring','Little','Thumb'):
            for at, rad in [(s.end(name+'.03.L'), .0064),
                            (s.at(name+'.03.L'), .009),
                            (s.at(name+'.01.L'), .012)]:
                pp = goal + (at-wrist)
                hit = cast(pp, normal, .107, .119)
                if hit:
                    lift = max(lift, (hit[0]-pp).dot(normal)+rad)
        lift = min(lift, .037)
    else:
        lift = 0.
    return goal + normal*(lift-.0009*tap), s.rot('Hand.L')


def rider(s, h, c):
    """Keep the eyes on the pinch and round the shoulders behind the chin.
    At release the rib cage rolls over the far deltoid, not into the lens.
    """
    f = s.f
    right,up,out = c.q@X, c.q@Y, c.q@Z
    pickup = 1.-ease(f,488,493)
    shoot = ease(f,512,516)
    if pickup:
        origin = s.at('Neck')
        ax = unit(s.at('Neck')-s.at('Chest'))
        lean = turn(ax, -22.*pickup)
        s.rotate('Chest', lean @ s.rot('Chest'))
        s.move(origin-s.at('Neck'))
        sx, sy, yaw, tip, bank = rail(f, [
            (481,134.,146., .88,-.29, .36), (484, 57.,131., .37,-.21,.25),
            (487, 95.,134., .45,-.24,.28), (490,  6.,115., .63,-.30,.16),
            (493,-222., 76., .81,-.41,.13)])
        # Aim at the approaching switch. Carry part of the turn on the neck.
        aim = gaze(right*yaw+up*tip+out, up-right*bank)
        delta = aim @ s.rot('Head').inverted()
        s.rotate('Neck', delta @ s.rot('Neck'), .345*pickup)
        s.rotate('Head', aim, .944*pickup)
        point = c.uv(s.skull())
        if point is not None:
            move = c.back(sx-point.x, sy-point.y, point.z)
            s.move(limit(move,.176)*pickup)
    if shoot:
        jaw = s.at('Head')
        s.rotate('Pelvis', turn(Z,-72.*shoot) @ s.rot('Pelvis'))
        # Root translation follows the actual scapula in the lunge.
        seat = h.at('Neck') + h.rot('Chest') @ V(.462,.352,.130)
        s.move(jaw.lerp(seat,shoot)-s.at('Head'))
        look = gaze(right*.84-up*(.38+.44*ease(f,516,519))-out,up+right*.29)
        delta = look @ s.rot('Head').inverted()
        s.rotate('Neck', delta @ s.rot('Neck'), .31*shoot)
        s.rotate('Head', look, .923*shoot)


def fit(s, side, hand, margin):
    # A ball in translation space for each shoulder. Project onto both
    # repeatedly, then enforce the pressure side as the hard constraint.
    a, b, d = (s.at(k+suf(side)) for k in ('UpperArm','Forearm','Hand'))
    r = (a-b).length + (b-d).length - margin
    return hand-a, r


def plant(s, wrists):
    left, l = fit(s, 1, wrists[1], .007)
    right, r = fit(s,-1, wrists[-1], .0032)
    correction = V(0.,0.,0.)
    for _ in range(12):
        correction = left + limit(correction-left,l)
        correction = right + limit(correction-right,r)
    if correction.length > .000001:
        s.move(correction)


def twist(s, name, axis, a, target, cap, weight):
    a = planar(a,axis)
    t = planar(target,axis)
    angle = atan2(axis.dot(a.cross(t)),a.dot(t))
    angle = max(-radians(cap),min(radians(cap),angle))
    s.rotate(name, Quaternion(axis,angle*weight) @ s.rot(name))


def grip(s, c, tap):
    """Settle lesser fingers around the switch. Pronation is about the
    wrist-to-index line, so even the rotation cannot displace the index.
    """
    f = s.f
    press = beat(f,491,496,511,514)
    if not press:
        return
    names = [n+'.0'+str(i)+'.R' for n in ('Index','Thumb') for i in (1,2,3)]
    old = {n:s.local(n).copy() for n in names}
    # Close the outer three fingers as a bundle instead of dangling the
    # two outside hooks independently below the palm.
    seat = ease(f,493,497)
    s.fingers(-1,(.36,.432+.025*tap,.458+.029*tap,.481+.033*tap,.39),
              1.45,.89*press)
    for n,q in old.items():
        s.setq(n,q)
    axis = unit(s.end('Index.03.R')-s.at('Hand.R'))
    # Lay the knuckles together into a single rising arc over the amber die.
    vector = s.at('Index.01.R')-s.at('Little.01.R')
    twist(s,'Hand.R',axis,vector,c.q@V(0.,.084,-1.),34.,seat*press)


def finish_camera(c, s, d):
    f = c.f
    tail = ease(f,512,515)
    if tail:
        x,y,dist = rail(f, [(512,-66.,129.,.762),(513,36.,164.,.810),
                            (514,90.,188.,.853),(515,198.,210.,.90),
                            (516,278.,235.,.94),(518,349.,270.,.979),
                            (519,382.,280.,.99)])
        eye = c.p + s.skull() - RP.staged(c,x,y,dist)
        c.write(p=c.p.lerp(eye,tail))
        d += (dist-d)*tail
    # Hold enough depth for the grain behind the knuckles as well as the die.
    focus(c,d+.027*beat(f,488,493,511,514),9.8)


def pose(sc, body, s, h, c, ctrl, tr, report):
    f = c.f
    case = Vector(tr.read('location',f,ctrl.location))
    housing = tr.qread('rotation_quaternion',f,ctrl.rotation_quaternion)
    # The module is still in flight here. Carry the glove and the entire
    # assembly through the same translation; the seated case never moves.
    forward = rail(f,[(481,.296),(482,.199),(484,.071),(487,.013),(489,0.)])[0]
    travel = (c.q@Z)*forward
    if forward:
        tr.push('location',f,case+travel,ctrl.location)
    die = case + travel + housing @ V(0.,.014,.0114)
    d = camera(c,die,forward)
    tap = (beat(f,495,497,498,500)+.71*beat(f,502,505,506,507)
           +.93*beat(f,507,508,509,511))
    cervical(c,h,tap)
    patch = shoulder_surface(sc,body,h,f)
    if not patch[3]:
        report['missed_casts'].append(f)
    shoulder = h.rot('Chest')
    old_index = s.end('Index.03.R') + travel
    wrists = {-1:s.at('Hand.R') + travel}
    attitudes = {-1:s.rot('Hand.R')}
    elbows = {sd:s.at('Forearm'+suf(sd)) for sd in (-1,1)}
    feet = {sd:(s.at('Foot'+suf(sd)),s.at('Shin'+suf(sd)),s.rot('Foot'+suf(sd)))
            for sd in (-1,1)}
    rider(s,h,c)
    wrists[1],attitudes[1] = brace(s,h,patch,tap)
    right,up,out = c.q@X,c.q@Y,c.q@Z
    release = ease(f,513,516)
    if release:
        seat = h.at('Neck')+shoulder@V(-.053,.247,.084)
        wrists[-1] = wrists[-1].lerp(seat,release)
        s.rotate('Hand.R',attitudes[-1])
        s.wrist(-1,shoulder@V(-.52,-.14,.79),shoulder@Y,release)
        s.fingers(-1,(.23,.275,.33,.38,.23),6.,release)
        attitudes[-1] = s.rot('Hand.R')
    plant(s,wrists)
    for sd in (-1,1):
        pos, knee, q = feet[sd]
        s.ik(sd,True,pos,knee,1.,keep_tip=True)
        s.rotate('Foot'+suf(sd),q)
    reach = 1.-ease(f,490,497)
    elbow = elbows[-1] - up*(.044+.137*reach) + out*(.085+.059*reach)
    elbow = elbow.lerp(wrists[-1]-up*.29+out*.13-right*.101,release)
    s.ik(-1,False,wrists[-1],elbow,1.,keep_tip=True)
    # Roll the receiver to the underside of the forearm. This rotates the
    # actual skinned forearm along its shaft, not the pair of cartridges.
    shaft = unit(s.at('Hand.R')-s.at('Forearm.R'))
    bracket = V(-.538,0.,1.043)-s.r.rest['Hand.R'].translation
    inward = s.rot('Forearm.R') @ bracket
    twist(s,'Forearm.R',shaft,inward,-up*.84-out,72.,.79*(1.-release))
    s.rotate('Hand.R',attitudes[-1])
    grip(s,c,tap)
    pole = elbows[1] + up*.115 - out*.031 - right*.049
    pole = pole.lerp(wrists[1]-right*.19-up*.14+out*.086,release)
    s.ik(1,False,wrists[1],pole,1.,keep_tip=True)
    s.rotate('Hand.L',attitudes[1])
    finish_camera(c,s,d)
    if f <= 513:
        drift = (s.end('Index.03.R')-old_index).length*1000.
        report['working_index_mm'][str(f)] = round(drift,4)
        if drift > .15:
            raise RuntimeError(('pressure solve',f,drift))
    report['brace_reach_mm'][str(f)] = round((s.at('Hand.L')-wrists[1]).length*1000,3)
    if f in (481,484,487,490,493,496,498,500,503,506,510,513,516,519):
        report['marks'][str(f)] = dict(die=RP.sample(c,die),mask=RP.sample(c,s.skull()),
              head=RP.sample(c,h.skull()),brace=RP.sample(c,s.end('Middle.03.L')),
              wrist=RP.sample(c,s.at('Hand.R')))


def practicals(sc, col, bank, report):
    # Fade the broad wet kicker when the lens comes around. Keep the far
    # shoulder and the camera-side shoulder at different levels. Manipulate
    # only the physical fixtures; leave pigment, contact drivers and sky alone.
    trims = {
        'Kicker / wet muscle':      (1.06, .91, .77, .49, .63),
        'East • shoulder rim':      (1.16,1.09, .92, .58, .81),
        'Hard light / east bank':   (1.01, .80, .45, .32, .83),
        'West • sweat grazing strip': (1.1,1.24,1.16, .89, .59),
        'Louver • shoulder crest':  (1.26,1.39,1.47,1.24,.84),
        'Scratch • varnish':        (1.02,1.18,1.12,.85,.5),
        'Contact • amber pulse':    (1.53, 1.68,1.31,1.28,1.),
    }
    for ob in list(sc.objects):
        if ob.type != 'LIGHT' or ob.data.library:
            continue
        val = next((coeff for name,coeff in trims.items()
                    if B.tag(name) in B.tag(ob.name)),None)
        if val is None:
            continue
        levels = list(zip((481,490,497,504,516),val))
        tr = bank(ob.data)
        for f in range(FIRST,LAST+1):
            power = tr.read('energy',f,(ob.data.energy,))[0]
            tr.push('energy',f,(power*rail(f,levels)[0],),(ob.data.energy,))
        report['trimmed'].append(ob.name)

    # Narrow white-hot edge only on the far blade. The spread is the physical
    # diffuser/barn-door angle, so the wrist still cuts a shadow on the skin.
    RP.lamp(col,'09 • far window reveal',(-1.51,12.721,2.844),(-.715,12.124,2.267),
            5.1,(.865,1.,.836),(.049,.541),(481,519),48.,
            [(481,.53),(487,.91),(491,1.),(496,.83),(502,.67),(509,.61),
             (513,.47),(516,.33),(519,.28)])
    RP.lamp(col,'09 • visor return',(-.361,10.378,3.087),(-.931,11.417,2.491),
            4.7,(.828,.922,1.),(.561,.226),(481,492),59.,
            [(481,1.32),(484,1.),(487,1.04),(490,.67),(492,.061)])
    RP.lamp(col,'09 • glove return',(.21,11.061,2.868),(-.332,11.841,2.373),
            .88,(.836,.929,1.),(.27,.367),(481,513),53.,
            [(481,.517),(484,.854),(488,1.21),(491,1.04),(495,.61),
             (498,.404),(502,.29),(511,.21),(513,.019)])
    RP.lamp(col,'09 • comb the nape',(-1.13,12.795,2.467),(-.363,12.628,2.251),
            2.07,(.706,.852,.934),(.029,.361),(492,516),48.,
            [(492,.12),(496,.591),(499,.841),(504,.614),(510,.67),(516,.18)])
    RP.lamp(col,'09 • glove pull-off',(.423,11.98,2.018),(-.209,12.191,2.29),
            4.2,(.314,.775,1.),(.084,.352),(512,518),57.,
            [(512,.026),(513,1.),(514,.832),(515,.331),(518,.02)])
    RP.lamp(col,'09 • final window edge',(-1.52,12.067,3.052),(-.622,12.487,2.498),
            7.08,(.754,.899,1.),(.219,.663),(513,519),73.,
            [(513,.16),(515,.85),(516,1.),(519,.87)])

    # Leave the shoulder pan loose but prevent the exit from turning into
    # an unreadable smear. These keys are confined to the press shot.
    shutter = [(481,.402),(484,.299),(487,.382),(490,.401),(493,.342),
               (496,.384),(498,.281),(503,.306),(509,.383),(511,.401),
               (512,.396),(513,.357),(514,.283),(515,.238),(516,.279),
               (518,.381),(519,.325)]
    t = bank(sc)
    for f in range(FIRST,LAST+1):
        t.push('render.motion_blur_shutter',f,rail(f,shutter),(sc.render.motion_blur_shutter,))


def apply(scene,ctx):
    if ctx.get('take') != 'Recovery' or scene.get(STAMP):
        return {}
    report = dict(actors=[],preserved=[],working_index_mm={},brace_reach_mm={},
                  missed_casts=[],trimmed=[],marks={})
    marks = sorted(((int(m.frame),m.camera) for m in scene.timeline_markers if m.camera),
                   key=lambda k:k[0])
    cuts = {f for f,_ in marks}
    banks = {}

    def bank(ob):
        if ob not in banks:
            banks[ob] = Tracks(ob,456,LAST,cuts)
        return banks[ob]

    cast = find_cast(scene,bank,report)
    ctrl = B.get(scene,'BEACON | CONTROL','EMPTY')
    body = next((o for o in scene.objects if o.type=='MESH'
                 and o.data.get('H2_organic_12')=='live:body'),None)
    if body is None:
        body = B.get(scene,'Anatomy • sculpted musculature','MESH')
    if body is None or ctrl is None or len(cast)!=2:
        raise ValueError(('09 / expected Recovery after resetpose',report))
    old,sub = scene.frame_current,scene.frame_subframe
    try:
        report['scapula'] = load_blade(scene)
        for f in range(FIRST,LAST+1):
            ob = next((cam for start,cam in reversed(marks) if start<=f),scene.camera)
            c = Camera(ob,bank(ob),bank(ob.data),f)
            if not c.usable or ob.rotation_mode!='QUATERNION':
                raise ValueError(('09 / physical camera',ob.name))
            s,h = cast[0].pose(f),cast[1].pose(f)
            pose(scene,body,s,h,c,ctrl,bank(ctrl),report)
            s.write()
            h.write()
        report['groom'] = nape(scene)
        col = A.make_collection(scene,'09 • Physical shoulder / pressure pickups')
        practicals(scene,col,bank,report)
        report['lamps'] = len(col.objects)
        report['keys'] = sum(t.commit() for t in banks.values())
        report['max_index_drift_mm'] = max(report['working_index_mm'].values(),default=0.)
        report['max_brace_error_mm'] = max(report['brace_reach_mm'].values(),default=0.)
        scene[STAMP] = True
        print('NECKCLOSE',report,flush=True)
        return report
    finally:
        scene.frame_set(old,subframe=sub)
