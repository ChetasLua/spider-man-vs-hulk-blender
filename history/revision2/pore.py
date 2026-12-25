"""H2 • final close-lens modelling, S66 and S68. Blender 4.5.

Additive native controls; all tissue, follicle and filament fields are functions
of undeformed three-dimensional structure. No external assets or runtime hook.
The chart basis is the one in anatomy_hulk: 250 local modelling intervals per
BU, each interval 0.708 mm on stage. Positive depth points out of the face.
"""
from collections import Counter
import math
import bpy
import numpy as np
from mathutils import Vector, Euler
import anatomy_hulk as H
from anatomy_hulk import (sat, gate, g, mul, mix, ellipse, _anatomical, _volume,
                          _field, _smooth_curve)
from express import read, write

STAMP = 'H2 / physical portrait finish 4.2'
sin, cos = np.sin, np.cos
# Roll, tilt and yaw are small angular deltas to the existing head performance,
# not a substitute for its original camera tracking, blink, lip or jaw animation.
# Last channels: medial brow pinch, clenching, upper-lip distortion, squint.
ACTING = {
    'Snarl': [
        (3132, 1.21, .42, .46, .71, .90, .81, .53),
        (3135, 1.49, .71, .58, .86, .98, .94, .37),
        (3139, 1.84, .92, .54, .61, .94, .90, .32),
        (3143, 1.73, .51, .19, .73, .84, .82, .37),
        (3147, 1.35, .43,-.27, .95, .73, .78, .46),
        (3150, 1.46, .11,-.39, .84, .70, .69, .51),
        (3155, 1.39, .29,-.32, .48, .68, .60, .47),
        (3159, 1.31, .53, .37, .42, .62, .56, .39),
        (3163, 1.17, .47, .26, .68, .68, .52, .48),
        (3166,  .83, .07,-.19, .89, .71, .53, .81),
        (3169,  .79,-.33,-.11, .98, .72, .54, .98),
        (3172, 1.03,-.44, .21, .84, .78, .51, .82),
        (3175, 1.24,-.24, .31, .71, .68, .47, .64),
        (3177, 1.15, .03, .16, .62, .35, .25, .49),
        (3179,  .93, .15,-.14, .69, .00, .00, .42),
        (3183,  .68, .16,-.12, .76, .00, .00, .47),
        (3187,  .92, .14,-.04, .68, .00, .00, .48)],
    'Resolve': [
        (3269,  .11, .15,-.19, .86, .81, .93, .52),
        (3273,  .24, .18,-.17, .73, .64, .87, .38),
        (3277,  .39, .24,-.09, .89, .44, .64, .28),
        (3281,  .41, .29, .09, .81, .29, .47, .23),
        (3287,  .39, .24, .13, .73, .13, .34, .21),
        (3295,  .33, .19, .18, .58, .00, .26, .19),
        (3302,  .38, .23, .11, .49, .00, .21, .28),
        (3308,  .41, .31,-.14, .47, .02, .20, .36),
        (3312,  .32, .21,-.22, .63, .09, .25, .46),
        (3315, -.08,-.11,-.05, .74, .12, .27, .93),
        (3318, -.21,-.17, .08, .78, .09, .20, .99),
        (3321, -.15, .03,-.01, .71, .06, .12, .94),
        (3326,  .13, .21,-.12, .45, .00, .03, .61),
        (3331,  .42, .19,-.18, .32, .05, .18, .48),
        (3336,  .49, .13,-.11, .24, .09, .24, .45),
        (3341,  .38, .11, .02, .21, .06, .20, .43),
        (3347,  .27, .06, .09, .16, .01, .17, .28)]
}


def _performance(scene, take, actors, motion):
    frames = ACTING[take]
    for j, name in enumerate(('corrugator','bite','sniff_lip','squeeze')):
        motion.channels[name] = [(r[0], r[j+4]) for r in frames]
    head = actors['portrait'][0].parent
    targets = [(head, 0)] + [(o.parent, -1 if np.mean(H._basis(o.data)[:,0]) < 0 else 1)
                             for o in actors['iris']]
    # Delta channels are local to the insert controls. Preserve all keyed
    # base transforms and the articulation of the teeth and eyeball pivots.
    for actor, side in targets:
        quat = actor.rotation_mode == 'QUATERNION'
        prop = 'delta_rotation_quaternion' if quat else 'delta_rotation_euler'
        for f, roll, tilt, yaw, knot, bite, hook, squeeze in frames:
            if side == 0:
                angles = (tilt, roll, yaw)
            else:
                # Converge at the subject, not outwards toward the temples.
                # In the dip, the pupils rise a little underneath the lids.
                angles = (-.54-1.02*squeeze-.43*hook, 0.,
                          -.47 - side*(1.87+1.71*bite) - .30*yaw)
            e = Euler(tuple(map(math.radians, angles)), 'XYZ')
            setattr(actor, prop, e.to_quaternion() if quat else e)
            actor.keyframe_insert(data_path=prop, frame=f, group='Portrait / sight line')
    # Small fixed registration of the physical camera gate ahead of the
    # existing two-axis trim. The shoulder, face and rafters all move together.
    cam = scene.camera.data
    cam.shift_x += .0061 if take == 'Snarl' else .0206
    cam.shift_y += .0046 if take == 'Snarl' else .0048
    return [o.name for o,_ in targets]


def _mouth(x):
    axis = [337,351,362,376,394,414,434,454,469,485,495,514,533,548,562,574,582,596,606]
    up = _smooth_curve(x, axis, [364,365,365,363,360,358,358.5,360,362.4,364.1,
                                 364.7,364.4,363.6,363.2,362.9,362.7,363.3,366.7,371])
    lo = _smooth_curve(x, axis, [364,365,368,373.3,380,383.5,387,390.5,393,
                                 393.1,391.6,388.6,384.4,379.5,373,366.8,363.9,366.7,371])
    return up,lo


def _face(p):
    x,h,d = _anatomical(p)
    frontal = gate(d,36.,137.)
    def E(u,v,r,k,s=0.): return ellipse(x,h,u,v,r,k,s)
    def key(title,dx,dh,dd,channel=None):
        p.key(title,mul(_volume(dx,dh,dd),frontal),channel,cap=.112)
    # All these are continuous rest-space fields so that the brow, lashes,
    # facial hair and lower wet rim move along with their supporting tissue.
    n = _field(x,h,d,18.65,3920)
    m = _field(x,h,d,6.42,447)
    q = _field(x,h,d,2.92,693)
    boss = E(577,111,61,33,-.091) + .81*E(407,102,75,33,.18)
    inner = E(546,118,33,34,-.18)+E(453,107,43,33,.38)
    outer = E(629,131,39,28,.264)+.62*E(324,103,41,29,-.12)
    rise = E(591,90,52,33,-.39)+.81*E(389,75,62,38,.28)
    socket = np.zeros_like(x)
    pouch = np.zeros_like(x)
    crease = np.zeros_like(x)
    water = np.zeros_like(x)
    pad = np.zeros_like(x)
    lash = np.zeros_like(x)
    # Only move tissue away from actual corneal contact. The old lid
    # channels still close the whole aperture, including the outer ends.
    for i,(cx,cy,s,span) in enumerate(((388.,143.6,-1.,50.),(581.3,161.4,1.,46.))):
        u = x-cx
        if i:
            t = [530,543,554,570,584,599,613,627,641]
            top = _smooth_curve(x,t,[160,159,157,154.5,154.8,158.1,162.5,168,172])
            bot = _smooth_curve(x,t,[160,161,163,166.1,168.6,170.4,170.7,170,172])
        else:
            t = [318,342,357,375,390,410,421,435,451]
            top = _smooth_curve(x,t,[143,143,141,137,134.6,137.8,141,146,149])
            bot = _smooth_curve(x,t,[143,144,147,150.6,151.9,151,149.5,148,149])
        gap = bot-top
        top,bot = top-.087*gap,bot+.041*gap
        tarsus = h-top
        bag = h-bot+.0038*u*u+.57*m+.83*sin(u*.103+i)
        width = g(u,span*.94)
        socket += gate(abs(u),span+11.,span-7.)*gate(tarsus,-11.,-2.)*gate(h-bot,10.,1.)
        # Broken upper fold with a shorter second fold at the temple.
        lash += width*(g(tarsus+3.,3.1)+.53*g(tarsus+10.+.0014*u*u+.49*m,3.3))
        pad += g(tarsus+13.+.002*u*u+.92*n,8.7)*g(u-s*12.,span)
        pouch += width*(g(bag-10.,7.3)+.66*g(bag-23.,8.8))
        crease += width*(g(bag-16.7,2.42)+.61*g(bag-26.5,2.67))
        water += g(h-bot-2.,2.3)*width
        v = s*u-span
        for j, slope in enumerate((-.08,.17,.335)):
            wrinkle = h-cy-6.4-j*5.9-v*slope+.65*m+1.05*sin(.17*v+j)
            crease += g(v-14.,26.-2.8*j)*g(wrinkle,1.62+j*.22)*.55
    shield = 1.-sat(socket)
    # Reduce the hard triangular brow plane: top convexity, down-turned
    # outer superciliary process and a break just above the eyelashes.
    glabella = E(500,114,35,41,-.15)
    wing = E(548,129,26,17,-.34)+E(443,111,32,19,.317)
    centerline = _smooth_curve(h,[-10,34,79,107,127,148],[475,493,502,499,491,478])
    r = x-centerline+.77*m+1.26*n
    fold = g(r,5.2)*g(h-99.,52.)
    roll = g(r+12.9,11.6)*g(h-94.,51.)
    wall = g(r-17.5-.18*(h-95.),8.71)*g(h-106.,46.)
    # The inner corrugator draws towards a smaller, more deeply tucked
    # furrow, while the wider mate forks at its upper end.
    gall = (g(r+18.6-.13*(h-109.),3.64)*g(h-92.,50.)+
            .94*g(r-21.+.074*(h-114.),4.19)*g(h-94.,44.))
    knit = E(475,105,38,41,.23)+E(527,111,32,39,-.14)
    key('80   orbital fold | split tarsus and infraorbital pad',
        shield*(1.69*outer-.71*roll),
        shield*(2.24*inner+5.45*outer+3.17*pad-1.46*pouch-.86*rise),
        shield*(5.61*rise+4.21*outer-1.88*boss+4.16*pad+3.38*pouch-1.58*crease+
                1.47*glabella-1.81*fold+1.55*roll+1.57*wall+.81*n*boss+.87*m*pouch))
    key('81   corrugator | draw the brows toward the bridge',
        shield*(498.-x)*(.054*inner+.073*knit),
        shield*(2.95*wing+1.76*outer+1.31*inner+1.62*knit),
        shield*(3.47*wing+4.08*roll-5.17*fold+2.66*wall-3.79*gall+
                1.96*knit-1.02*crease),'corrugator')
    key('82   orbicularis | keep the lid crease under compression',
        shield*.017*(493.-x)*pouch,shield*(1.24*pad-2.36*pouch),
        shield*(2.23*pad+2.16*pouch-1.17*crease+.84*m*pouch),'squeeze')
    if p.label not in ('portrait','beard'):
        return

    # Lift the lower cheek out of the original deep incision; turn its
    # pressure into two uneven, interrupted folds rather than one black line.
    alar = E(452,230,24,21,.26) + .85*E(543,231,17,18,-.31)
    septum = E(493,239,22,17,.14)
    dome = E(502,218,37,29,.09)
    # Expand the root and lateral cartilages together, but not the eyes.
    # 21% transverse expansion through the middle of the nasal bridge;
    # flatten the old pointed apex into a rounder double-lobed bulb.
    bridge = E(504,178,52,58,-.07)
    nasal = g(x-500.+.13*(h-212.),76.)*gate(h,112.,164.)*gate(h,282.,238.)*shield
    bulb = E(496,222,44,35,.03)
    key('91   nasal vault | broad root and rounded bulb',
        .219*(x-501.+.11*(h-211.))*nasal,
        .132*(h-211.)*nasal+2.76*bulb,
        5.46*bridge*shield+6.22*bulb-2.78*E(504,220,21,18))
    nostril = E(453,234,19,7.1,.33)+.83*E(542,239,12,6.85,-.31)
    cheek = E(618,241,45,55,.39)+.79*E(341,228,74,63,-.43)
    jaw = E(600,337,48,72,.6)+.84*E(307,337,66,91,-.37)
    fold = np.zeros_like(x)
    roll = np.zeros_like(x)
    for sign,yy,xx in [
            (-1.,[151,173,188,218,255,302,348,378],[479,445,421,391,354,316,296,293]),
            ( 1.,[169,188,216,260,295,326,365,389],[527,546,564,584,605,614,619,620])]:
        t = sign*(x-_smooth_curve(h,yy,xx)) + .92*n
        w = g(h-247.,74.)*gate(h,166.,213.)
        fold += g(t,7.85)*w
        roll += (g(t-19.-1.32*m,14.1)-.37*g(t-33.,4.3))*w
    key('83   nasal cartilage | alar turnover and cheek mass',
        2.04*dome+1.15*septum+.023*(x-478.)*jaw,
        2.69*septum+1.72*dome-.89*alar+.97*roll+1.44*jaw,
        4.26*dome+4.17*septum+2.44*alar+2.38*nostril+1.34*fold-
        .62*roll+2.26*cheek+3.19*jaw+.64*m*cheek)

    up,lo = _mouth(x)
    width = gate(x,341.,385.)*gate(x,606.,559.)
    inside = gate(h,up-1.,up+4.)*gate(h,lo+1.,lo-4.)*width
    upper = g(h-up+7.2,14.8)*width
    lower = g(h-lo-10.,17.4)*width
    lip = g(h-lo-4.9,6.3)*width
    socket_l = E(366,365,23,20,.12)
    socket_r = E(579,364,21,22,-.16)
    cut = socket_l+socket_r
    muzzle = E(494,313,117,54,.12)
    phil = E(485,314,12,38,-.08)
    tuck = E(471,440,98,10,-.021)
    chin = E(467,468,117,58)
    mentalis = E(419,461,46,34,-.07)+E(514,459,46,32,.16)
    # A heavier, broader chin and one concerted vertical travel for both
    # edges of the lip. This retains the sealed beat at 3179 and the release.
    mouth = g(h-(up+lo)*.5,43.)*width
    sweep = (3.82*g(x-489.,48.)-2.73*g(x-409.,36.)-1.89*g(x-552.,26.))
    ripple = sin(.523*x+.079*h+.826*m)+.47*cos(.75*x-.137*h+.913*n)
    key('84   labial volume | turn the lower lip over the chin',
        -.024*(x-474.)*mouth+.061*(x-461.)*chin+1.68*socket_l-1.62*socket_r,
        sweep*mouth+1.73*socket_r+2.16*socket_l+2.61*chin+2.67*tuck,
        (1.-.81*inside)*(4.16*mentalis+2.87*chin+2.49*tuck+2.72*muzzle-
             1.16*phil+4.19*lower+1.12*lip+2.53*upper-3.22*cut+
             .74*ripple*(lower+.59*upper)+.82*m*chin))
    key('85   levator | asymmetrical incisor reveal',
        1.68*upper+1.59*socket_l-1.36*socket_r,
        -upper*(4.33*g(x-433.,38.)+2.04*g(x-523.,27.)+.99)+
         1.55*lower+1.22*lip+1.59*socket_r-.94*alar-1.34*cheek,
        1.31*upper+1.17*cheek-.68*fold-1.48*lip-.58*lower,'sniff_lip')
    if p.label != 'portrait':
        return

    # Pigment and moisture remain mesh attributes, including on a blink.
    c = read(p,H.COLOUR)
    cool = E(370,312,96,108,-.43)+.92*E(549,326,71,58,.26)
    flare = E(563,217,52,43,.414)+.76*E(630,228,41,55,.36)
    shadow = E(410,127,75,31,.23)+E(583,146,69,29,.049)
    patina = sat(.76*muzzle+.44*cool+.71*chin)
    c = mix(c,(.059,.068,.050),frontal*(.35*cheek+.32*dome+.23*alar))
    c = mix(c,(.035,.048,.045),frontal*(.37*patina+.21*jaw))
    c = mix(c,(.061,.053,.045),frontal*(.36*lower+.19*upper))
    c = mix(c,(.009,.012,.011),frontal*sat(.42*lash+.23*shadow+.81*inside+.71*nostril))
    cool_side = gate(x,491.,325.)*gate(h,102.,168.)
    varied = .064*n+.077*m+.112*q
    gain = (1.-.37*cool_side+.15*rise-.31*boss-.17*inner+.13*wall-
            .19*gall-.11*knit+.19*roll-.09*fold+.13*cheek+.18*flare+.29*dome+.24*septum+
            .18*pouch-.14*crease-.21*shadow-.29*lash-.16*phil-.31*cut-
            .42*inside+.42*lower+.15*lip+.26*muzzle+.26*chin-.15*tuck+varied)
    c = mul(c,np.clip(1.+frontal*(gain-1.),.19,2.07))
    c *= np.array([.986,1.021,1.061],'f')
    write(p,H.COLOUR,c)
    oil = read(p,H.SHEEN)
    oil = .80*oil+frontal*(.074*n+.106*q+.09*rise+.16*outer+.09*flare+
            .15*cheek+.19*dome-.22*shadow-.09*boss-.13*patina+.31*lip+
            .15*lower+.09*upper-.11*inside+.21*water)
    write(p,H.SHEEN,oil)
    write(p,H.THIN,read(p,H.THIN)*.79+frontal*(.42*lip+.14*lower+.19*water))
    write(p,H.SALT,read(p,H.SALT)*.83+frontal*(.22*rise+.13*outer+.19*cheek+
            .18*flare+.22*lip+.16*dome+.119*n+.079*m))
    write(p,H.WHISKERS,read(p,H.WHISKERS)*.96+frontal*sat(.31*patina+.13*jaw))
    write(p,H.RELIEF,read(p,H.RELIEF)*.91+frontal*(.12*cheek+.14*rise+.07*patina-
            .16*lip-.17*water+.061*m+.051*q))


def _arcade(p, take):
    x,h,d = _anatomical(p)
    upper = p.label=='upper'
    center = float(np.mean(x))
    extent = abs(center-478.)
    side = (x-center)/max(float(np.ptp(x)),.01)
    incisal = (h-h.min())/max(float(np.ptp(h)),.01)
    if not upper:
        incisal = 1.-incisal
    fit = gate(incisal,.16,.95)
    arch = g(center-477.,66.)
    front = g(center-489.,46.)
    scuff = .61*sin(.31*center)+.31*cos(.53*center)
    # The upper arcade bites slightly IN FRONT of the lower one. Keep
    # unexposed roots fixed and leave the original jaw motion intact.
    if upper:
        dh = fit*(1.47+1.36*arch+.74*scuff+1.22*side)
        depth = (3.29+3.19*arch)*(.63+.37*fit)
        p.key('87   overbite | incisal edge under load',
              _volume(.29*fit,fit*(2.84+1.9*arch),1.76*arch*fit),'bite',.026)
    else:
        dh = -fit*(.87+1.41*arch+.55*scuff-.71*side)
        depth = -1.57+.39*fit
    p.key('86   dentition | bevel the exposed arc',
          _volume(-.063*(center-476.)*fit*arch,dh,depth),cap=.032)
    c = read(p,H.COLOUR)
    strength = (.45+.83*arch+.34*front)*(.76+.31*fit)
    if not upper:
        strength *= 1.14 if take=='Resolve' else .94
    c = mul(c,strength*(1.-.61*gate(extent,37.,83.))*(.83+.09*scuff)*
            (.52+.48*gate(x,424.,479.)))
    c *= np.array([.84,1.,1.06],'f')
    write(p,H.COLOUR,c)


def _mantle(p, take):
    x,h,d = _anatomical(p)
    n = _field(x,h,d,44.,133)
    m = _field(x,h,d,13.7,163)
    q = _field(x,h,d,5.32,295)
    side = gate(x,618.,763.)
    top = g(h-191.-.198*(x-813.),49.)*side
    recess = g(x-735.,116.)*gate(h,145.,284.)
    outer = gate(x,763.,940.)*gate(h,162.,314.)
    # The shallow trough below the collar breaks the broad reflection.
    groove = h-298.+.63*(x-818.)-.00132*(x-823.)**2+2.3*n+2.4*m
    line = g(groove,23.)*side
    rise = g(groove-34.,43.)*side
    if p.label=='pectoral':
        pull = (4.7*rise-5.8*line+1.37*m*side+1.61*n*outer)*gate(d,-229.,-25.)
        p.key('88   deltoid | separate clavicular and humeral heads',
              _volume(0.,(2.64 if take=='Resolve' else .93)*top,pull),cap=.041)
    c = read(p,H.COLOUR)
    if p.label=='neck':
        gain = .36+.16*g(x-488.,103.)
    elif p.label=='pinna':
        gain = .66+.10*m
    else:
        gain = (.72-.43*recess+.19*top-.26*line+.18*rise+
                (1.11 if take=='Resolve' else .34)*outer+.16*m+.11*n+.14*q)
    c = mul(c,np.clip(gain,.17,2.08))
    c *= np.array([.82,.956,1.109],'f')
    write(p,H.COLOUR,c)
    write(p,H.SHEEN,.46*read(p,H.SHEEN)+.13*m+.09*q+.05*outer-.14*recess)
    write(p,H.SALT,.48*read(p,H.SALT)+.14*n+.17*m+.11*outer)
    write(p,H.RELIEF,.98*read(p,H.RELIEF)+.12*m+.14*outer)


def _posed(p):
    # Current rest plus its existing static controls, before this pass.
    kb = p.o.data.shape_keys
    coords = p.v.copy()
    if kb:
        for k in kb.key_blocks:
            if k==kb.reference_key or not k.value or k.mute:
                continue
            a = np.empty_like(coords)
            k.data.foreach_get('co',a.ravel())
            coords += (a-p.v)*k.value
    return coords


def _silk(p, support, take):
    # Six bundles of six fibres; 72 transported pentagonal sections per
    # fibre. Re-lay the drape on the actual, corrected trapezius surface.
    if p.n!=36*72*5 or support.n!=314*171:
        raise ValueError('Unrecognized silk or trapezius topology')
    grid = _posed(support).reshape(314,171,3)[:,:67]
    profile = 466.+250.*grid[:,0,0]
    height = 155.-250.*grid[:,:,2]
    depth = 195.-250.*grid[:,:,1]
    base = p.v.reshape(36,72,5,3)
    center = base.mean(axis=2)
    x = 466.+250.*center[:,:,0]
    h = 155.-250.*center[:,:,2]
    section = base-center[:,:,None,:]
    t = np.linspace(0.,1.,72,dtype='f')[None,:]
    fiber = np.arange(36,dtype='f')[:,None]
    bundle = np.floor(fiber/6.)
    main = (fiber%6)==0
    near = (bundle<4)
    a = sin(fiber*47.317+.29)
    b = cos(fiber*13.91+.46)
    # Several slightly stochastic crossings, most of the loosened threads
    # gathered over the crest. Do not turn the fine silver into flat ribbons.
    loosen = np.where(main,.31,1.33)*gate(t,.07,.86)
    fly = (sin(t*19.1+fiber*1.74)+.41*sin(t*34.3-fiber*.48))*loosen
    slide = np.where(near, -39.*(1.-gate(t,.0,.37)), 0.)
    if take=='Snarl':
        slide += np.where(near,(-41.-6.8*bundle)*gate(t,.13,.89),0.)
    else:
        slide += np.where(near,(-3.+2.1*bundle)*gate(t,.11,.94),0.)
    upper = np.interp(x.ravel(),profile,height[:,0]).reshape(x.shape)
    x = x+slide+.59*fly
    apex = np.interp(x.ravel(),profile,height[:,0]).reshape(x.shape)
    h = h+(apex-upper)*gate(t,.21,.79)+fly
    h += np.where(near,17.*(1.-gate(t,.0,.36)),0.)
    h = np.maximum(h,apex+.46+.32*b)
    # Sample two adjoining *geometry sections*, never the rendered view.
    j = np.clip(np.searchsorted(profile,x)-1,0,len(profile)-2)
    weight = sat((x-profile[j])/(profile[j+1]-profile[j]))
    def along(s):
        return np.asarray([np.interp(y,height[k],depth[k])
                           for y,k in zip(h.ravel(),s.ravel())],'f').reshape(h.shape)
    surface = (1.-weight)*along(j)+weight*along(j+1)
    emerge = gate(t,.0,.064)*gate(t,1.,.924)
    wave = .96*sin(t*23.+2.75*fiber)+.53*cos(t*39.+1.88*fiber)
    lift = (5.7+10.5*(1.-t)+1.83*a+wave)*emerge-4.23
    d = surface+lift
    axis = _volume(x-466.,h-155.,d-195.)
    radius = (.63+.148*gate(t,.53,.89)+.093*a+.061*b+.026*wave)*(.77+.23*gate(t,.12,.86))
    radius *= np.where(main,.98,1.13)
    target = axis[:,:,None,:]+section*radius[:,:,None,None]
    delta = target.reshape(-1,3)-_posed(p)
    p.key('89   silk | slipped braid and crest attachment',delta,cap=1.14)
    # The leading sections are dark, dirt-impregnated silk. A few less
    # abraded margins glint at the high point of each actual tube.
    along = gate(t,.32,.91)
    silver = (.037+1.48*along**1.66)*(.84+.23*a+.156*wave+.071*b)
    silver *= np.where(main,1.0,.76)*np.where(near,1.,.52)
    pigment = np.array([.259,.318,.359],'f')*silver[...,None]
    pigment += np.array([.0056,.008,.009],'f')
    attr = p.o.data.attributes.new('Silk / raised threads','FLOAT_COLOR','POINT')
    write(p,attr.name,np.repeat(pigment.reshape(-1,3),5,axis=0))
    mat = p.o.data.materials[0]
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    n = tree.nodes.new('ShaderNodeAttribute')
    n.attribute_name = attr.name
    n.location = (-530,410)
    n.label = 'Silvering along each fibre'
    tree.links.new(n.outputs['Color'],bs.inputs['Base Color'])
    for k,v in [('Roughness',.295),('Specular IOR Level',.327),('Coat Weight',.16),
                ('Coat Roughness',.161),('Sheen Weight',.051)]:
        bs.inputs[k].default_value = v
    return {'bundles':6,'filaments':36,'sections':2592,
            'max_relay_mm':round(float(np.linalg.norm(delta,axis=1).max())*177.,2)}


def _scruff(p):
    if p.n%9:
        return
    v = p.v.reshape(-1,3,3,3)
    axis = v.mean(2)
    radius = v-axis[:,:,None,:]
    if np.linalg.norm(radius,axis=-1).max()>.0047:
        return
    x = 466.+250.*axis[:,0,0:1]
    h = 155.-250.*axis[:,0,2:3]
    shaft = np.arange(len(v),dtype='f')[:,None]
    t = np.array([0.,.49,1.],'f')[None,:]
    a = sin(3.717*shaft)+.46*cos(12.34*shaft)
    b = sin(.624*shaft)
    stache = g(x-486.,103.)*g(h-311.,51.)
    # Retain embedded follicles and a slightly irregular, oblique cut.
    offset = _volume(.27*b*t,.51*a*t,
                     -.21*(1.-t)+(.11+.32*a+.36*stache)*t)
    delta = offset[:,:,None,:]+radius*(.071*a+.16*t+.05*stache)[:,:,None,None]
    p.key('90   beard | fractured tips',delta.reshape(-1,3),cap=.0055)
    c = read(p,H.COLOUR)
    tint = np.repeat((.79+.23*a+.37*t+.46*gate(b,.84,.98)*t).ravel(),3)
    write(p,H.COLOUR,mul(c,tint))


def _material(mat,role):
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs is None:
        return
    def setv(**values):
        for name,value in values.items():
            slot = bs.inputs.get(name.replace('_',' '))
            if slot is not None and not slot.is_linked:
                slot.default_value = value
    if role in ('pupil','iris','sclera','tear'):
        setv(Roughness={'pupil':.076,'iris':.101,'sclera':.191,'tear':.179}[role],
             Coat_Roughness=.074 if role!='tear' else .143,
             Coat_Weight=.39 if role in ('iris','pupil') else .22,
             Specular_IOR_Level=.42 if role!='tear' else .26)
        return
    if role=='enamel':
        setv(Roughness=.329,Coat_Weight=.106,Coat_Roughness=.204,Specular_IOR_Level=.303)
        return
    if role=='scruff':
        setv(Specular_IOR_Level=.24,Sheen_Weight=.072,Sheen_Roughness=.52)
        return
    if role not in ('face','skin'):
        return
    face = role=='face'
    setv(Subsurface_Weight=.078 if face else .037,
         Subsurface_Scale=.00131 if face else .00181,
         Subsurface_Radius=(1.,.624,.348),Specular_IOR_Level=.417 if face else .14,
         Coat_IOR=1.362 if face else 1.309)
    old = {n.label:n for n in nt.nodes if n.label}
    def node(kind,label,x,y):
        n = nt.nodes.new('ShaderNode'+kind)
        n.label = label
        n.location = (x,y)
        return n
    def link(src,dest):
        if isinstance(src,(float,int)):
            dest.default_value = src
        else:
            nt.links.new(src,dest)
    def ma(a,b,c,name,x,y,clamp=False):
        n = node('Math',name,x,y)
        n.operation = 'MULTIPLY_ADD'
        n.use_clamp = clamp
        for i,v in enumerate((a,b,c)):
            link(v,n.inputs[i])
        return n.outputs[0]
    def over(value,amount,name,x,y):
        slot = bs.inputs['Base Color']
        src = slot.links[0].from_socket
        n = node('MixRGB',name,x,y)
        n.blend_type = 'MULTIPLY'
        link(amount,n.inputs[0]);link(src,n.inputs[1]);link(value,n.inputs[2])
        link(n.outputs[0],slot)
    # Reuse the physical divots in the original shader as pigment wells.
    # A recess still reads as a darkened root when its specular lobe is
    # too small to resolve. The colour, height and polish stay registered.
    rest = next(n for n in nt.nodes if n.type=='ATTRIBUTE' and n.attribute_name==H.REST)
    for n in list(nt.nodes):
        if n.type=='BUMP':
            if 'Soft skin' in n.label:
                n.inputs['Distance'].default_value = .00195 if face else .00291
            elif 'Folded grain' in n.label:
                n.inputs['Distance'].default_value = .00047 if face else .00061
            elif 'Wet meniscus' in n.label:
                n.inputs['Distance'].default_value = .00068
        if n.type=='TEX_VORONOI':
            if 'Pores' in n.label:
                n.inputs['Scale'].default_value = 489. if face else 361.
            if 'Beard' in n.label:
                n.inputs['Scale'].default_value = 422.
            if 'Damp flecks' in n.label:
                n.inputs['Scale'].default_value = 184. if face else 138.
        if n.type=='MATH' and n.label=='Sweat veil':
            n.inputs[1].default_value = .279 if face else .089
            n.inputs[2].default_value = .009 if face else .005
        if n.type=='MATH' and n.label=='Rough / worn':
            n.inputs[1].default_value = -.314 if face else -.266
            n.inputs[2].default_value = .656 if face else .705
        if n.type=='MATH' and n.label=='Dust on film':
            n.inputs[1].default_value = -.169 if face else -.124
            n.inputs[2].default_value = .301 if face else .364
        if n.type=='MATH' and n.label=='Lip and water line':
            n.inputs[1].default_value = .194
    if 'Sunken pit • raised collar' in old:
        holes = old['Sunken pit • raised collar'].outputs['Color']
        pig = ma(holes,1.629,.192,'Dermal pits / iron-rich rims',-1570,2230)
        over(pig,.79 if face else .58,'Pigment in the recess',-934,2390)
    if face and 'Moustache / jaw' in old:
        stubble = old['Moustache / jaw'].outputs[0]
        # Different sheens at each cut end, with darker roots.
        tint = ma(stubble,-.61,1.,'Blue-black follicle core',-1330,2120)
        over(tint,.87,'Unshaven shadows',-658,2390)
    n = node('TexNoise','Salt-grey islands • irregular walls',-2130,2950)
    n.inputs['Scale'].default_value = 263. if face else 183.
    n.inputs['Detail'].default_value = 3.17
    n.inputs['Roughness'].default_value = .664
    n.inputs['Distortion'].default_value = .19
    link(rest.outputs['Vector'],n.inputs['Vector'])
    f = n.outputs['Fac']
    spread = ma(f,4.03,-1.509,'Crumbled surface',-1880,2840,True)
    speck = ma(spread,.824,.593,'Coarse dermal variation',-1660,2840)
    over(speck,.69 if face else .51,'Interrupted capillaries',-403,2390)
    # A secondary glint lobe at the broader, denoiser-stable scale.
    # No emission: all three surface layers reflect the same stage lamps.
    rr = bs.inputs['Roughness']
    if rr.is_linked:
        v = rr.links[0].from_socket
        base = ma(spread,-.131,.066,'Polished island edges',-1410,2780)
        gloss = ma(v,1.,base,'Mixed skin polish',-1180,2780,True)
        link(gloss,rr)
    mat[STAMP] = True


def _finish_lights(scene,actors,take):
    # Physical cards in common stage coordinates. Keep practicals compact:
    # the eye card, lower dental return and sheen on the crest are separate
    # reflections rather than a single bright frontal wash.
    def group(labels):
        return [o for role in labels for o in actors.get(role,())]
    def receivers(o,parts):
        if not parts:
            return
        c = bpy.data.collections.new('Portrait / '+o.name+' • receivers')
        for part in parts:
            c.objects.link(part)
        o.light_linking.receiver_collection = c
    def aim(o,pos,to,width,height):
        o.location = pos
        o.rotation_euler = (Vector(to)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        o.data.shape = 'RECTANGLE'
        o.data.size,o.data.size_y = width,height
    near = [o for o in group(('iris','pupil','white','tear'))
            if np.mean(H._basis(o.data)[:,0])>0]
    teeth = group(('upper','lower'))
    hair = group(('main','veils','silvers','flyaway','forelocks','crown'))
    tissue = group(('portrait','beard','brow','tear','lashes','pinna'))
    bay = [o for o in scene.objects if o.type=='MESH' and o.name.startswith('Bay |')]
    changed = {}
    for ob in list(scene.objects):
        if ob.type!='LIGHT' or ob.data.type!='AREA':
            continue
        n = ob.name
        l = ob.data
        if 'Iris card' in n:
            aim(ob,(.149,2.692,.005),(.067,3.307,.013),.044,.031)
            receivers(ob,near)
            l.energy = .519
            l.color = (.838,.93,1.)
            ob.visible_diffuse = True
        elif 'Dentine' in n:
            aim(ob,(.519,2.124,-.131),(.018,3.279,-.144),.318,.217)
            l.energy = .72 if take=='Snarl' else .641
            l.color = (.66,.839,.98)
            ob.visible_glossy = False
            receivers(ob,teeth)
        elif 'Dental wash' in n:
            aim(ob,(.188,2.623,-.14),(.018,3.27,-.13),.319,.234)
            receivers(ob,teeth)
            l.energy = .142
        elif 'Through spill' in n:
            aim(ob,(.482,3.648,.354),(.217,4.472,.039),.823,.679)
            l.energy *= 1.52
            receivers(ob,bay)
        elif 'Skyline kick' in n:
            receivers(ob,tissue+hair+group(('pectoral',)))
            l.energy *= .84
        elif 'Opposed far return' in n:
            aim(ob,(-.868,2.108,.003),(-.053,3.297,-.043),.683,.79)
            l.energy *= 1.18
            ob.visible_glossy = False
        elif 'Chin return' in n:
            aim(ob,(.402,3.038,-.207),(.071,3.29,-.108),.134,.127)
            l.energy = .686
            l.spread = math.radians(54.)
            l.color = (.713,.891,.972)
        elif 'Orbital thread' in n:
            aim(ob,(.279,3.122,.149),(.089,3.291,.012),.068,.181)
            l.energy = .412
        elif 'Wet edge' in n:
            l.energy *= .73
        elif 'Shoulder cyan' in n:
            aim(ob,(.392,3.467,.138),(.244,3.547,-.024),.089,.194)
            l.name = 'Sky | Silk rim'
            l.energy = .394
            receivers(ob,group(('filament',)))
        elif 'Shoulder edge' in n:
            l.energy *= .69
        elif 'brow rake' in n:
            # Restrict the rake to the face and hair, and move its major
            # reflection towards the outer brow, off the bridge.
            aim(ob,(.484,3.103,.098),(.038,3.29,-.019),.148,.431)
            receivers(ob,tissue+hair)
            l.energy *= 1.09
        else:
            continue
        changed[n] = round(float(l.energy),6)
    # Cool bounce visible only through the opening of each moving eyelid.
    # No second hard glint and no increase to the broad cheek fill.
    lamp = bpy.data.lights.new('Sky | Eye socket return',type='AREA')
    obj = bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(obj)
    aim(obj,(.036,3.018,-.012),(.011,3.327,.002),.191,.091)
    lamp.energy = .331
    lamp.color = (.699,.844,.965)
    obj.visible_glossy = False
    receivers(obj,group(('iris','pupil','white','tear')))
    changed[obj.name] = round(float(lamp.energy),6)
    return changed


def apply(scene,ctx):
    take = ctx['take']
    if take not in ACTING:
        return {}
    if scene.get(STAMP):
        return {'module':STAMP,'take':take,'existing':True}
    actors = {}
    for o in H._objects(scene):
        tag = o.get(H.STAMP,'')
        if 'silk' in o.name.lower() and 'shoulder' in o.name.lower():
            label = 'filament'
        elif isinstance(tag,str) and tag.startswith('bust:'):
            label = tag.split(':',1)[1]
        else:
            continue
        actors.setdefault(label,[]).append(o)
    if any(len(actors.get(k,()))!=n for k,n in
           [('portrait',1),('iris',2),('pectoral',1),('filament',1)]):
        raise RuntimeError('Expected the complete H2 close-range bust before pore')
    motion = H.Motion(ctx,None)
    report = {'module':STAMP,'take':take,'motion_keys':0,'correctives':Counter(),
              'unsupported_keys':[],'vertices':0,'materials':{},'actors':{}}
    report['delta_controls'] = _performance(scene,take,actors,motion)
    report['controller_samples'] = len(ACTING[take])*3
    materials = {}
    shoulder = None
    # Process support first, filaments last. The displacement is additive
    # to every existing static and expressive shape on the bust.
    for label in ('pectoral','neck','pinna','portrait','brow','beard','tear','lashes',
                  'upper','lower','white','pupil','iris','filament'):
        for o in actors.get(label,()):
            mat = o.data.materials[0]
            role = mat.get(H.STAMP,'silk')
            p = H.Paint(o,'bust',label,role if role in H.PALETTE else 'ash',H._basis(o.data))
            p.prime = True
            if label in ('portrait','brow','beard','tear','lashes'):
                _face(p)
                if label=='beard':
                    _scruff(p)
            elif label in ('upper','lower'):
                _arcade(p,take)
            elif label in ('pectoral','neck','pinna'):
                _mantle(p,take)
                if label=='pectoral':
                    shoulder = p
            elif label=='filament':
                report['silk'] = _silk(p,shoulder,take)
            elif label in ('white','iris'):
                c = read(p,H.COLOUR)
                c *= np.array((.94,1.041,1.137) if label=='white' else (1.18,1.14,1.08),'f')
                write(p,H.COLOUR,c)
            p.sculpt(motion,report)
            o.data.update()
            o[STAMP] = label
            materials[mat.name] = (mat,role)
            report['actors'][label] = report['actors'].get(label,0)+1
            report['vertices'] += int(p.n)
    for mat,role in materials.values():
        _material(mat,role)
        report['materials'][mat.name] = role
    report['lamps_before_meter'] = _finish_lights(scene,actors,take)
    report['correctives'] = dict(report['correctives'])
    scene[STAMP] = True
    print('PORE',take,report['vertices'],'vertices',report['motion_keys'],'motion keys',
          report['silk'],flush=True)
    return report
