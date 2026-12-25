"""TITAN | physical doubles, native relative corrections for the R2 cast.

All distances are in rest-space metres, except on the portrait master, where
the original sculptor's 250-unit local chart is used. Only H2-marked geometry
and the bound R3 mouth internals participate. No reference, view, texture
files, drivers, lamps, cameras or render-time Python are required.
"""
import math
from collections import Counter
import bpy
import numpy as np
from numpy import sin, cos
import anatomy_hulk as H
from anatomy_hulk import g, gate, sat, xyz, ellipse, mix, mul, _field, _volume, _anatomical
from express import read, write

STAMP = 'Titan / material and form 4.4'
PRE = 'Titan  /  '
# Effort is on the film clock. These are contraction peaks and releases,
# not a cycle or a second animation of the actor's joints.
BEATS = {
    'Window': [(1,.14),(47,.26),(62,.11),(77,.63),(85,.42),(97,.68),(119,.31),(131,.55)],
    'FirstStrike': [(132,.28),(216,.29),(235,.7),(246,.84),(263,.92),(273,.46),
        (280,.61),(287,1),(294,.72),(305,.36),(337,.56),(383,.27),(423,.7),(455,.51)],
    'Recovery': [(456,.55),(478,.32),(490,.44),(497,.81),(505,.93),(519,.79)],
    'Burst': [(520,.73),(537,.46),(556,.97),(562,.88),(570,.54),(584,.94),(598,.62),(622,.77)],
    'Corridor': [(623,.55),(648,.83),(667,.56),(695,.93),(717,.52),(738,.79),
        (751,.94),(759,.61),(766,.78),(774,.34),(780,.53),(785,.96),
        (789,.88),(793,.99),(799,.57),(805,.92),(817,.67),(827,.94),(839,.4)],
    'Clap': [(875,.51),(887,.97),(897,.64),(902,1.),(908,.52),(924,.36)],
    'Breakout': [(1168,.71),(1208,.45),(1225,.89),(1242,.42),(1263,.77),(1288,.58),
        (1314,.74),(1323,.95),(1330,.7),(1351,.45),(1362,.78),(1373,.91),(1378,1.),
        (1382,.83),(1388,.33),(1391,.42)],
    'Inversion': [(1392,.44),(1418,.65),(1440,.84),(1465,.97),(1478,.52),(1505,.38),
        (1555,.55),(1576,.62),(1585,.93),(1592,.74),(1600,.84)],
    'Lattice': [(1601,.42),(1661,.49),(1677,.71),(1694,.57),(1702,.84),
        (1707,.68),(1711,.97),(1714,.82),(1718,.94),(1791,.61),(1805,.83),
        (1817,.74),(1822,.97),(1825,.72),(1828,.49),(1831,.86),(1835,.64),
        (1838,.99),(1841,.78),(1844,.89),(1874,.61),(1885,.92),(1894,.63)],
    'Arrival': [(1895,.62),(1905,.77),(1913,.94),(1918,.63),(1923,.87)],
    'Relay': [(1924,.82),(1931,.63),(1939,.95),(1944,.71),(1952,.87),(1958,.72)],
    'Reseat': [(1985,.68),(1994,.91),(2007,.51),(2014,.78),(2019,.91),(2027,.69)],
    'Collapse': [(2028,.7),(2041,.41),(2049,.72),(2058,.94),(2063,.81),(2070,1.),
        (2087,.72),(2101,.93),(2116,.6),(2142,.88),(2158,.42),(2187,.65)],
    'Gravity': [(2188,.39),(2228,.87),(2265,.56),(2299,.79),(2307,.98),(2310,.44),
        (2314,.86),(2321,.67),(2341,.39)],
    'Collision': [(2342,.62),(2363,.91),(2377,.38),(2387,.6),(2408,.84),(2426,.47),
        (2442,.65),(2451,.92),(2460,.69),(2470,.88),(2481,.43),(2488,.84),
        (2497,.96),(2505,.34),(2510,.97),(2517,.78)],
    'Tether': [(2518,.86),(2527,.59),(2536,.94),(2546,.89),(2553,.53),(2566,.91)],
    'Rush': [(2567,.81),(2601,.48),(2626,.54),(2643,.88),(2651,.65),(2661,1.),(2666,.72)],
    'Breach': [(2667,.89),(2677,.58),(2681,.95),(2686,.81),(2692,.98),(2701,.77)],
    'Strain': [(2702,.72),(2712,.98),(2718,.53),(2729,.87),(2738,.98),(2746,.87)],
    'Crush': [(2747,.73),(2753,.94),(2759,.75),(2763,.98),(2774,.54),(2782,.84),
        (2791,.91),(2795,1.),(2799,.84),(2805,.57)],
    'Aftershock': [(2806,.84),(2818,.48),(2828,.83),(2849,.71),(2868,.96),(2897,.64),(2918,.85)],
    'Slab': [(2829,.38),(2834,.64),(2841,.97),(2844,.85),(2847,1.),(2848,.81)],
    'Hammer': [(2919,.41),(2923,.81),(2927,1.),(2930,.62),(2934,.97),(2938,.49),
        (2942,.93),(2946,.57),(2949,.97),(2954,.74)],
    'Pressure': [(2955,.61),(2961,.89),(2968,.67),(2977,.98),(2986,.74),(2998,.85),
        (3010,.61),(3024,.96),(3033,.83),(3041,.9),(3054,.71),(3061,.86),
        (3074,.95),(3088,.83),(3101,.69),(3115,.81),(3131,.74)],
    'Snarl': [(3132,.69),(3136,.83),(3140,.98),(3143,.81),(3149,.54),(3155,.69),
        (3161,.38),(3167,.82),(3170,.91),(3176,.77),(3179,.34),(3187,.21)],
    'Resolve': [(3269,.91),(3277,.84),(3286,.64),(3294,.56),(3305,.38),(3315,.22),
        (3321,.29),(3330,.12),(3338,.23),(3347,.08)],
    'End': [(3348,.25),(3370,.43),(3386,.3),(3403,.42),(3427,.26),(3435,.36),(3453,.16)],
}
# Timings of the two breaths with a fully built oral unit, independent of
# the original jaw aperture. Recoil deliberately trails the consonant.
CRY = {
    'Corridor': [(623,0.),(769,0.),(774,.07),(780,.36),(784,.86),(788,.72),
        (792,1.),(795,.93),(800,.52),(806,.85),(813,.46),(818,.68),(827,.21),(839,0.)],
    'Lattice': [(1601,0.),(1719,0.),(1817,0.),(1825,0.),(1827,.18),(1831,.65),
        (1834,.48),(1838,.96),(1841,.78),(1844,.93),(1845,0.),(1894,0.)],
}
# The pupil and tooth surfaces are already small independently articulated
# meshes; corrections travel through their existing keys and weighted parent.
HAIR_MAP = {
    'live': {'curl':(9,6,.32), 'grey':(9,6,.34), 'wisp':(9,4,.68),
             'brow':(7,5,.71),'fibres':(9,3,.9)},
    'bust': {'main':(9,6,.66), 'veils':(8,4,.69), 'forelocks':(12,5,.61),
             'silvers':(7,3,.74), 'flyaway':(7,3,.79)},
    'back': {'locks':(9,5,.69), 'veils':(9,5,.71), 'frost':(9,5,.59)}
}


def _key(p, label, delta, track=None, limit=.019):
    o, me = p.o, p.o.data
    if (delta.shape != p.v.shape or not np.isfinite(delta).all()):
        raise ValueError('invalid delta: '+o.name+' / '+label)
    maxlen = float(np.linalg.norm(delta, axis=-1).max())
    if maxlen < .000005:
        return
    if me.shape_keys and (not me.shape_keys.use_relative or me.shape_keys.library):
        p.audit['fixed'].append(o.name)
        return
    if maxlen > limit:
        delta = delta*(limit/maxlen)
    active = o.active_shape_key_index
    try:
        if me.shape_keys is None:
            o.shape_key_add(name='Basis', from_mix=False)
        if me.shape_keys.key_blocks.get(PRE+label):
            return
        k = o.shape_key_add(name=PRE+label, from_mix=False)
        k.relative_key = me.shape_keys.reference_key
        k.data.foreach_set('co',np.ascontiguousarray(p.v+delta,'f').ravel())
        if track:
            for frame,value in track:
                k.value = float(value)
                k.keyframe_insert(data_path='value',frame=int(frame),group='Titan / tension & release')
            p.audit['keyframes'] += len(track)
            k.value = float(np.interp(p.now,*zip(*track)))
        else:
            k.value = 1.
        p.audit['keys'][label] += 1
    finally:
        o.active_shape_key_index = active


def _surface(p,c=None,oil=None,relief=None):
    if c is not None:
        write(p,H.COLOUR,c)
    if oil is not None:
        write(p,H.SHEEN,oil)
    if relief is not None:
        write(p,H.RELIEF,relief)


def _roots(p,amount):
    """Unshaven distribution, independent of mouth cavities and eyelids."""
    attr = p.o.data.attributes.get('Titan / jaw roots')
    if attr is None:
        attr = p.o.data.attributes.new('Titan / jaw roots','FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(sat(amount),'f').ravel())


def _normal(a):
    return a/np.maximum(1.e-10,np.linalg.norm(a,axis=-1,keepdims=True))


def _join(delta, mask, triplet):
    delta[mask] += np.asarray(triplet,dtype='f')


def _foot(p,delta,drive,colour,oil,rise):
    """Fanned metatarsal shafts and the change of plane at the loaded ankle.
    The soles, web purchase, individual toe ends and nail beds remain locked."""
    rig = next((m.object for m in p.o.modifiers if m.type=='ARMATURE' and m.object),None)
    if not rig or rig.type!='ARMATURE':
        return
    for side in ('R','L'):
        bone = rig.data.bones.get('Foot.'+side)
        if not bone:
            continue
        bx,by,bz = bone.head_local
        s = 1. if bx>=0 else -1.
        x,y,z = p.v.T
        keep = (abs(x-bx)<.182)&(z<.57)&(z>.022)&(y<by+.226)
        if not keep.any():
            continue
        u,t,k = (x[keep]-bx)*s,by-y[keep],z[keep]-bz
        a = abs(u)
        n = _field(u,t,k,.017,269)
        ext = np.zeros_like(k)
        furrow = np.zeros_like(k)
        # The original foot last has a 45 mm transverse spacing between rays.
        for j in range(5):
            end = -.084+.045*j
            line = u-end*(.28+.72*gate(t,-.022,.245))-.0032*sin(28.*t+.34*j)
            ext += g(line,.0127-.00052*j)*(.98-.071*j)
            furrow += g(line-.019,.0081)
        bridge = gate(t,-.015,.058)*gate(t,.278,.221)*gate(k,-.098,-.031)
        instep = gate(t,.211,.132)*g(k-.115,.162)*gate(k,-.06,.04)*gate(t,-.061,.079)
        ankle = g(a-.086,.034)*g(k-.032-.14*u,.057)*g(t,.079)
        achilles = gate(t,-.053,-.112)*g(k-.087,.158)*g(u,.031)
        fold = g(k+.023+.45*(t-.095)+.086*u,.0068)*g(t-.094,.071)
        stretch = g(u+.038-.12*k,.024)-.55*g(u+.011-.12*k,.016)
        on = gate(z[keep],.029,.082)*gate(a,.158,.12)
        d = xyz(s*.0068*np.sign(u)*ankle,
                .0046*achilles-.0072*instep*stretch,
                bridge*(.0073*ext-.0032*furrow+.0028*n)-.0021*fold)
        _join(delta,keep,mul(d,on))
        _join(drive,keep,mul(xyz(.0013*s*ankle,-.0039*instep*stretch,
              .0032*bridge*ext+.0012*ankle),on))
        dirt = gate(z[keep],.185,.045)*(.49+.38*n)
        c = mix(colour[keep],(.093,.086,.048),dirt+.31*ankle)
        colour[keep] = mul(c,1.+.12*n+.056*ext*bridge-.18*furrow*bridge-.23*fold)
        rise[keep] += .16*bridge+.12*instep+.04*n
        oil[keep] += .11*bridge-.12*dirt
        if p.take=='Collision':
            # S51 is a loaded close-up. The toenails, distal pads and
            # calculated web attachment stay untouched. The widest pitch
            # is just outside the extensor tendons on the instep.
            form = np.zeros_like(k)
            groove = np.zeros_like(k)
            heads = np.zeros_like(k)
            crease = np.zeros_like(k)
            force = np.zeros_like(k)
            for j in range(5):
                tip = -.084+.045*j
                path = u-tip*(.38+.62*gate(t,-.039,.231))-.0028*sin(28.1*t+1.06*j)
                joint = .274-.012*j
                sections = g(path,.0167-.00069*j)
                knot = g(t-joint,.0281)*sections
                recess = g(t-joint+.014+.021*path,.0057)
                band = g(t-joint+.021-.054*path,.0037)
                heads += knot
                crease += sections*(recess+.67*band)
                form += sections*g(t-.168,.117)
                groove += g(path-.019,.0077)*g(t-.193,.096)
                force += g(path+.003,.0083)*g(t-.148,.124)
            arch = gate(k,-.101,-.054)*gate(t,-.021,.058)*on
            heat = gate(t,-.21,-.105)*gate(t,.079,-.006)*gate(k,-.102,-.059)
            grip = gate(a,.024,.076)*g(k+.019,.072)*g(t+.018,.094)
            line = k-.004+.09*u+.097*t+.0019*n
            fold = g(line,.0043)+.67*g(line-.012,.0035)+.41*g(line-.025,.0028)
            flare = s*np.sign(u)*grip*(.0041+.0035*n-.00176*fold)
            bump = arch*(.0052*heads+.0036*form-.0021*groove-.00131*crease)
            tendon = .00269*grip*force+.0031*ankle-.00167*fold*heat
            _join(delta,keep,xyz(flare,tendon,bump))
            _join(drive,keep,xyz(.37*flare,.42*tendon,.00411*force*arch))
            colour[keep] = mul(colour[keep],1.+arch*(.071*form+.083*heads-.189*groove-
                        .231*crease)+.071*grip-.113*fold*grip+.079*n)
            rise[keep] += arch*(.12*force+.21*crease)+.071*grip
            oil[keep] += .211*force*arch+.162*heat+.131*grip



def _torso(p):
    x,y,z = p.v.T
    s,a = np.sign(x),abs(x)
    def E(u,h,w,b,k=0.):
        return ellipse(a,z,u,h,w,b,k)
    n = _field(x,y,z,.056,245)
    grit = _field(x,y,z,.013,617)
    f = gate(y,-.082,-.215)
    b = gate(y,.06,.194)
    chest = E(.204,2.083,.213,.147,.133)
    clav = E(.244,2.247,.185,.032,.143)
    collar = E(.217,2.221,.181,.022,.154)
    # A sloping fan into the humeral insertion. Flatten the spherical centres;
    # put the displaced mass at the medial border and at the lower overhang.
    axilla = E(.392,2.11,.047,.128,1.34)
    mid = E(.074,2.049,.061,.125,.483)
    lower = E(.223,1.999,.177,.061,.154)
    tendon = E(.391,2.166,.108,.032,.43)
    fan = np.zeros_like(x)
    line = np.zeros_like(x)
    for i,(angle,offset,width) in enumerate(((.66,1.934,.018),(.52,1.983,.022),
                                (.395,2.026,.024),(.222,2.097,.018),(.091,2.137,.013))):
        h = z-offset-angle*(a-.14)+.0043*sin(a*24.+i*.78)+.004*s
        envelope = g(a-.267,.17)*gate(a,.027,.095)
        fan += (g(h,width)-.67*g(h+.018,width*.67))*envelope
        line += g(h+.019,width*.64)*envelope
    # Lower ribs transition into a weight-bearing abdomen, not a second
    # rigid chest. The pants seam and lower-thoracic anchor stay unchanged.
    waist = gate(z,1.529,1.702)*gate(z,2.074,1.87)*g(a-.316,.111)
    belly = E(.105,1.727,.197,.204)
    fill = np.zeros_like(x)
    for i in range(3):
        fill += E(.107,1.831-.108*i+.004*s,.103,.023,.132-.069*i)
    midline = E(.0,1.77,.024,.206)
    oblique = E(.281,1.805,.079,.142,1.09)
    neck = E(.088,2.325,.045,.092,1.69)
    throat = E(.018,2.325,.023,.048,.2)
    SCM = E(.117,2.346,.022,.047,1.78)
    wedge = E(.247,2.337,.188,.099,-.436)
    upper = gate(z,2.191,2.31)*gate(z,2.485,2.398)*gate(a,.055,.159)*gate(a,.561,.384)
    scap = E(.272,2.094,.156,.133,.367)
    blade = E(.272,2.026,.125,.022,.39)
    teres = E(.344,2.087,.092,.046,.208)
    erector = E(.069,2.027,.043,.25,.76)
    lat = E(.312,1.877,.138,.167,1.07)
    trap = E(.178,2.209,.176,.067,-.529)
    spine = E(.0,2.064,.028,.216)
    dent = E(.167,2.129,.065,.058,.83)
    # Do not shift the contact surface under an already fastened device,
    # the stone, or laced silk when the rider is loaded onto it.
    guard = {'Recovery':.18,'Arrival':.21,'Collapse':.38,'Lattice':.27,
             'Corridor':.34,'Burst':.32,'FirstStrike':.58,'Inversion':.66}.get(p.take,1.)
    mantle = guard*b
    if p.take=='Lattice':
        # Relieve the rise behind the compressed near ear without moving
        # the working deltoid, knuckles or the opposite silk purchase.
        neckseat = gate(x,.042,-.093)*gate(x,-.446,-.246)
        medial = g(x+.134,.098)*g(z-2.409,.082)*g(y+.042,.119)
        platform = gate(z,2.216,2.404)*neckseat*gate(y,-.142,.033)
        trapezius = g(x+.252,.177)*g(z-2.405,.146)*gate(y,-.179,-.013)
        dn = xyz(-.041*medial-.0082*platform,-.048*medial-.0116*platform,
                 -.0062*platform-.0154*trapezius+.0461*medial)
        _key(p,'39  neck compression under the pin',dn,
             [(1601,0.),(1695,0.),(1696,.86),(1704,.95),(1714,.99),(1718,.93),
              (1719,0.),(1816,0.),(1817,.87),(1824,.96),(1838,1.),
              (1844,.96),(1845,0.),(1894,0.)],limit=.078)
    chest_mm = (9.2*mid+10.4*lower-12.7*chest+7.9*tendon-5.3*axilla+
                6.1*clav-4.5*collar+2.31*fan+5.8*belly+6.7*fill+2.85*midline+
                6.2*oblique+6.1*neck+4.1*SCM-2.8*throat)
    back_mm = (14.8*scap+6.4*teres+7.9*erector+12.7*trap-7.1*blade-6.2*dent-
               5.2*spine+7.4*lat+1.27*sin(93.*z+58.*a)*trap)
    chest_mm *= 1.+.1*s+.073*n
    back_mm *= 1.-.126*s+.094*n
    # Upper arm: separate the oblique deltoid insertion from the long and
    # short heads. Split the cylinder into planes at the distal humerus.
    u = .7547096*(a-.456)-.656059*(z-2.226)
    r = .656059*(a-.456)+.7547096*(z-2.226)
    v = -y-.020
    R = np.maximum(.057,np.hypot(v,r))
    theta = np.arctan2(r,v)
    cuff = gate(a,.349,.503)*gate(u,.569,.491)*gate(R,.038,.107)
    flex = g(u-.324,.164)*gate(v,.025,.134)
    longhead = g(u-.343,.164)*gate(v,-.017,-.144)
    summit = g(u-.067,.172)*gate(r,.0,.119)
    anterior = g(theta-.66-.36*u,.529)*g(u-.118,.152)
    posterior = g(theta-2.41+.3*u,.516)*g(u-.091,.172)
    cap = g(r-.156,.062)*g(u-.09,.151)
    insertion = g(u-.218+.074*cos(theta*2.04+.19*s),.031)
    groove = g(r-.036+.107*(u-.21),.021)*flex
    tendon = g(u-.475,.073)*gate(v,.032,.125)
    # Paired side wall and a sinuous, shallow cephalic vessel.
    branch = r-.118+.243*(u-.204)+.009*sin(24.*u+s)
    vessel = g(branch,.0092)*gate(v,-.015,.069)*g(u-.32,.21)
    side = g(r+.031,.087)*g(u-.328,.142)
    stria = sin(11.*theta+5.16*u+.72*s)+.51*sin(19.*theta-4.*u)
    arm_mm = (-10.9*cap+9.3*anterior+8.8*posterior-5.56*insertion+
              6.8*longhead+3.11*flex+5.48*side-6.58*groove-5.84*tendon+
              3.96*vessel+1.74*stria*summit+1.34*n)
    # The secondary head at the ulna and radial ridge over the forearm.
    t = .642788*(a-.87109)-.766044*(z-1.86517)
    q = .766044*(a-.87109)+.642788*(z-1.86517)
    R2 = np.maximum(.043,np.hypot(v,q))
    arm = gate(t,.018,.088)*gate(t,.438,.353)*gate(a,.729,.883)*gate(R2,.026,.072)
    az = np.arctan2(q,v)-.61*t+.031*sin(36.*t)
    sinew = np.zeros_like(q)
    divided = np.zeros_like(q)
    for angle,weight,k in ((-.98,.84,.83),(-.37,1.,-.419),(.24,.68,.328),
                           (.83,1.,-.937),(1.54,.83,.34),(2.17,.69,.74),(-2.0,.91,.52)):
        d = 2.*sin(.5*(az-angle+k*(t-.203)))
        sinew += weight*g(d,.181)
        divided += weight*g(d-.196,.109)
    bone = g(q-.123,.059)*g(t-.082,.119)
    outer = g(t-.22,.141)*g(az-.914,.39)
    fore_mm = (6.2*sinew-3.3*divided+7.1*bone+7.8*outer-4.81*g(t-.287,.098)+1.5*n)
    upperguard = {'Corridor':.64,'Lattice':.57,'Collapse':.64,'Breach':.73}.get(p.take,1.)
    def arms(aa,bb):
        A = aa*cuff*upperguard/R
        B = bb*arm*upperguard/R2
        return xyz(s*(.656059*r*A+.766044*q*B),-v*(A+B),.7547096*r*A+.642788*q*B)
    # No whole-object transform: only the participating muscle bellies rise.
    dx = s*(14.7*waist+guard*7.18*lat*gate(a,.196,.352)+
            4.69*gate(a,.078,.184)*neck+4.9*upper*wedge*guard)
    dy = mantle*back_mm-f*chest_mm
    dz = guard*upper*(21.4*wedge+9.7*trap)+f*(-6.6*chest+2.61*s*mid)+mantle*(6.2*scap+8.2*trap)
    delta = (xyz(dx,dy,dz)+arms(arm_mm,fore_mm))*.001
    strain = arms(6.48*flex+4.18*longhead+4.2*anterior-2.54*groove+1.86*vessel,
                  4.1*sinew+3.68*outer-1.46*divided)
    strain += xyz(2.8*s*oblique, -f*(4.4*SCM+3.7*neck+3.43*lower+1.46*fan)+
                  mantle*(5.16*scap+4.18*teres), guard*upper*7.8*wedge+
                  2.91*f*lower+mantle*3.47*trap)
    strain *= .001
    # Atlas of muscle tone: soft pigments under load and uneven abrasion of
    # the elbows and nearer shoulder. These maps do not depend on the view.
    low = gate(z,1.066,.561)
    bruise = sat(cuff*(.51*anterior+.26*insertion+.31*g(u-.541,.11))+
                 arm*.24+.17*f*chest+.19*b*trap+.18*low)
    grooves = sat(f*(.147*collar+.089*line+.22*axilla)+b*(.18*dent+.167*spine+.165*blade)
                   +.177*cuff*(groove+insertion)+.130*arm*divided)
    c = p.c.copy()
    if p.label=='vasculature':
        c = mix(c,(.062,.091,.053),.38)
    c = mix(c,(.098,.097,.056),bruise*(.72+.47*n))
    c = mix(c,(.05,.071,.05),.16*sat(-n)+.17*vessel*cuff+.19*grooves)
    c = mul(c,(1.-grooves+.111*n+.053*grit+.081*arm*sinew+
               .059*cuff*stria*summit-.063*f*belly+.05*f*fill))
    c *= np.array([1.055,.987,.969],'f')
    oil = .81*p.oil+.115*n+.152*grit+.19*b*trap+.19*cuff*summit+.153*arm*sinew
    rise = .91*p.relief+.106*arm+.101*cuff+.069*b+.078*grit
    if p.label=='body':
        _foot(p,delta,strain,c,oil,rise)
    _key(p,'01  clavicle, pec fan, scapula and long heads',delta,limit=.029)
    _key(p,'02  shoulder drive and toe purchase',strain,p.beats,limit=.014)
    _surface(p,c,oil,rise)


def _live_head(p):
    x,y,z = p.v.T
    s,a = np.sign(x),abs(x)
    def E(u,h,w,b,k=0.):
        return ellipse(a,z,u,h,w,b,k)
    front = gate(y,-.118,-.221)
    near = gate(x,.022,-.061)
    n = _field(x,y,z,.019,913)
    pores = _field(x,y,z,.0052,1229)
    axis = 2.592+.151*(a-.068)
    orbital = E(.066,2.591,.052,.019,.151)
    eye = E(.068,2.592,.045,.013,.151)
    cover = 1.-sat(eye*1.16)
    brow = E(.076,2.626,.058,.029,.214)
    external = E(.103,2.627,.038,.028,.127)
    edge = E(.088,2.639,.042,.011,.081)
    boss = E(.041,2.627,.038,.028,.28)
    wing = E(.018,2.646,.015,.039,.93)
    frown = g(x-.002*sin(55.*z),.007)*g(z-2.641,.047)
    forehead = E(.057,2.67,.088,.049,.117)
    pad = E(.067,2.573,.037,.010,.15)
    crease = g(z-axis+.024+.0037*sin(51.*a)+.00088*n,.0031)*g(a-.073,.047)
    outer = E(.126,2.58,.027,.0044,-.217)
    lower = E(.078,2.56,.046,.017,.21)
    cheek = E(.103,2.532,.045,.046,.274)
    hollow = E(.114,2.493,.04,.04,.69)
    jowl = E(.115,2.445,.051,.056,.263)
    jaw = E(.083,2.408,.041,.036,.38)
    chin = E(.03,2.399,.069,.04,.241)
    # Fill the round punched nostril and turn its outer rim into a fleshy
    # asymmetric slot. A thicker, lower bulb breaks the flat bridge.
    root = E(.005,2.588,.026,.037)
    ridge = E(.007,2.558,.023,.039,-.164)
    tip = E(.012,2.546,.028,.022,-.089)
    ala = E(.038,2.541,.022,.018,.207)
    naris = E(.026,2.529,.012,.0065,.061)
    slit = E(.028,2.528,.0146,.0036,.27)
    septum = E(.005,2.526,.013,.014)
    plane = E(.049,2.521,.021,.025,-.61)
    canal = H.curve(z,[2.425,2.443,2.461,2.484,2.503,2.526,2.534,2.55],
                    [.116,.096,.089,.086,.079,.059,.042,.037])
    groove = g(a-canal,.0087)*g(z-2.491,.054)
    curve = g(a-canal-.016+.002*n,.022)*g(z-2.511,.051)
    philtrum = E(.011,2.496,.024,.026)
    jaw_axis = 2.459-.0125*(x/.081)**2+.001*sin(x*95.)
    edge_gap = .0124*sat(1.-(x/.081)**2)**.73+.0011
    top = g(z-jaw_axis-edge_gap-.005,.012)*g(a-.03,.051)
    low = g(z-jaw_axis+edge_gap+.009,.013)*g(a-.027,.056)
    cavity = gate((a/.089)**2.45+(abs(z-jaw_axis)/.016)**2,1.44,.59)
    corners = E(.086,2.448,.019,.015,.14)
    # The face, eye components, brows and hairs use the same low-frequency
    # deformation so that the rim always follows its supporting skin.
    eye_lock = p.label in {'white','iris','pupil','limbus','lash','lower_lid'}
    align = xyz(s*(-.0035-.092*(a-.067)),.00065*(1.-.4*near),-.108*(z-axis))
    align = mul(align,front*E(.068,2.592,.053,.024,.151))
    # Lift orbicularis from the lower orbit; ease the hard trapezoid traced
    # by the previous animation while retaining a pinched glabella.
    dx = (s*(5.7*jaw+4.1*jowl+1.8*cheek-2.69*external-2.24*boss+2.98*ala+
          .84*ridge+1.28*curve)-1.16*tip-1.2*chin+1.8*near*hollow)
    dz = (4.46*edge-2.91*external-3.18*boss+.76*s*brow-.48*lower+2.41*pad+
          1.77*cheek-3.87*tip-2.5*septum+.95*ala+1.17*top-1.04*low-
          3.32*chin-3.88*jaw-1.71*jowl+1.14*s*corners)
    depth = (5.48*forehead+2.21*external-2.36*edge+3.1*wing+1.98*frown+2.78*boss+
             2.12*pad+1.44*lower-1.32*crease-.72*outer+2.15*cheek+5.6*hollow+
             3.93*jowl+6.21*chin+2.43*jaw+4.33*root+2.62*ridge+6.08*tip+
             2.94*ala+4.79*naris-2.86*slit+3.7*septum+1.98*plane+
             4.03*groove+2.42*curve+2.3*philtrum+1.84*top+2.17*low+
             .74*n*sat(cheek+forehead+curve+chin)-.98*corners)
    mask = front*cover*(1.-.98*cavity)
    if p.take=='Lattice':
        # The near orbit is bright; the opposite side bears on limestone.
        # Leave the web and the stone-side compression where they were solved.
        mask *= (.73+.27*near)*(1.-.61*gate(z,2.617,2.647)*gate(z,2.678,2.65))
    if p.label=='fold':
        depth -= 2.8*naris+1.09*groove
        dz += 1.08*naris
    if p.label=='lip':
        mask *= .6
    if p.label not in {'cavity','teeth','oral'}:
        fix = align+mul(xyz(dx,-depth,dz),mask*.001*(.24 if eye_lock else 1.))
        _key(p,'11  orbital saddle, malar plane and nasal vault',fix,limit=.0165)
    # A pair of branching oblique folds turns at the alar wing; the other
    # side has a shorter crease where cheek tissue is pushed into the jaw.
    # Roll the edges over instead of drawing a black line up to the eye.
    bridge_line = z-2.56+.29*(a-.024)+.0015*sin(161.*x)+.00088*n
    nose_knot = (g(bridge_line,.0029)-.74*g(bridge_line-.0053,.0048))*g(a-.027,.025)
    medial_line = a-.0175-.173*(z-2.657)+.0029*s+.0013*n
    medial_fold = (g(medial_line,.0038)-.61*g(medial_line-.007,.006))*g(z-2.642,.027)
    lip_path = a-canal-.0092+.0023*sin(92.*z+s)+.00148*n
    roll_fold = (g(lip_path,.0039)-.59*g(lip_path-.008,.008))*g(z-2.506-.011*s,.034)
    extra = (1.71*nose_knot+1.62*medial_fold+(1.47+.61*near)*roll_fold)
    # Non-symmetric muscular effort under the existing jaw, gaze and lids.
    sx = s*(-1.63*boss-1.12*wing+2.19*ala+2.28*jowl+1.49*curve)
    sy = -1.94*boss-1.72*pad-1.64*cheek-2.55*jowl-1.57*low+1.01*crease+1.36*groove+extra
    sz = (-1.91*boss+.88*s*external+1.42*pad+1.81*cheek+1.58*ala+
          (1.63+near*1.38)*top+.67*low+1.84*curve+1.05*s*chin)
    if p.label not in {'cavity','teeth','oral'}:
        _key(p,'12  one-sided sneer and masseter load',
             mul(xyz(sx,sy,sz),mask*.001*(.16 if eye_lock else 1.)),p.beats,.006)
    if p.take in CRY and not eye_lock:
        # The vocal action retracts one corner while the chin swings over
        # to the other. Apply to BOTH arches, tongue, gums and lip rolls.
        guard = gate(y,-.079,-.196)*gate(z,2.533,2.478)*gate(a,.16,.089)
        jawplane = gate(z,jaw_axis+.0125,jaw_axis-.014)
        lever = g(a,.131)*jawplane
        curl = gate(z,jaw_axis-.004,jaw_axis+.012)*g(z-jaw_axis-.015,.026)
        turn = 1. if p.take=='Corridor' else -.66
        tx = turn*(-3.08*lever+1.74*corners)-.039*x*1000.*g(z-2.459,.07)
        ty = 2.41*lever+.87*corners-1.83*curl-1.22*jowl
        tz = (1.8+.94*s*turn)*curl-(5.2+1.6*s*turn)*lever-1.53*corners+1.58*curve
        _key(p,'13  uneven mandible and lateral release',mul(xyz(tx,ty,tz),guard*.001),
             CRY[p.take],.011)
    if p.label=='oral':
        if 'Tongue' in p.o.name:
            tongue = g(z-2.451,.015)*g(x,.044)*gate(y,-.216,-.248)
            _key(p,'14  tongue cups against the vocal pulse',xyz(
                .0019*tongue,-.0037*tongue,tongue*(.0061-.004*g(x,.009))),
                CRY.get(p.take),.009)
        return
    if p.label=='teeth':
        _enamel(p)
        return
    if p.label=='white':
        t = sat(.89*gate(z-axis,-.005,.013)+.36*gate(abs(a-.067),.011,.034))
        c = mix(p.c,(.082,.054,.041),.32*t)
        factor = .53 if p.take!='Lattice' else .66
        _surface(p,mul(c,factor*(1.-.49*t)))
        return
    if p.label in {'iris','pupil','limbus'}:
        # Preserve the old pupil fixation, darken the iris under the brow.
        c = mul(p.c,.84-.34*gate(z-axis,-.0007,.012))
        _surface(p,c)
        return
    if p.label in {'lash','brow','beard'}:
        if p.label=='brow':
            # Lower contrast and blend roots back into the tissue. A hard
            # one-piece ridge here looked like black paint in profile.
            _surface(p,mix(p.c,(.026,.029,.017),.57+.3*n))
            _tufts(p)
        else:
            _surface(p,mul(p.c,.84+.11*n))
        return
    if p.label=='fold':
        c = mix(p.c,(.028,.031,.017),sat(.41+.36*naris+.16*groove))
        _surface(p,mul(c,1.-.42*slit),p.oil*.58)
        return
    if p.label=='cavity':
        _surface(p,mul(p.c,.58 if p.take=='Lattice' else .82))
        return
    if p.label=='lip':
        c = mix(p.c,(.05,.053,.032),.62+.15*n)
        c = mul(c,(.9+.088*pores-.21*corners))
        _surface(p,c,p.oil*.77+.105*n,p.relief*.92)
        return
    beard = sat(E(.042,2.412,.081,.048)+.74*E(.122,2.47,.037,.063)+
                .69*E(.042,2.49,.061,.019,-.12))
    mask = front*(1.-.97*cavity)
    _roots(p,mask*beard*(.89+.14*n))
    c = mix(p.c,(.068,.087,.05),mask*.21)
    c = mix(c,(.044,.054,.035),mask*(.37*beard+.17*hollow))
    c = mix(c,(.103,.09,.045),mask*sat(.23*cheek+.28*ala+.19*ridge))
    c = mix(c,(.027,.033,.022),mask*sat(.46*orbital+.24*brow+.47*slit+.28*crease))
    c = mul(c,1.+mask*(.062*n+.045*pores-.19*pad-.14*edge-.134*boss-.13*lower-
                      .122*corners+.111*tip+.103*curve+.104*groove+.13*low-.11*beard))
    # Interrupted roots rather than a uniformly blue lower face.
    c = mul(c,1.-.13*sat((pores-.13)*2.)*beard*mask)
    c = mul(c,1.-.063*mask*extra)
    if p.take=='Lattice':
        c *= np.array([.965,1.014,1.029],'f')
    oil = .81*p.oil+mask*(.18*tip+.174*cheek+.18*wing+.13*curve-.13*orbital+.094*n)
    relief = p.relief*.86+mask*(.086*cheek+.077*beard+.061*pores)
    _surface(p,c,oil,relief)


def _enamel(p):
    # In the stunt double the 16 crowns are interleaved (lower first).
    # On the insert each crown is a separate object on an animated pivot.
    whole = p.family=='live'
    count = 16 if whole else 1
    if p.n%count:
        return
    q = p.v.reshape(count,-1,3)
    x,y,z = q[...,0],q[...,1],q[...,2]
    cx = x.mean(1,keepdims=True)
    scale = 1. if whole else 5.
    side = (x-cx)/np.maximum(1.e-6,np.ptp(x,axis=1,keepdims=True))
    frac = (z-z.min(1,keepdims=True))/np.maximum(1.e-6,np.ptp(z,axis=1,keepdims=True))
    if whole:
        idx = np.arange(count)[:,None]
        lower = idx%2==0
        number = idx//2
        front = g(number-3.5,2.97)
        seed = idx*2.778
    else:
        lower = p.label=='lower'
        front = g(cx-.018,.249)
        seed = cx*49.68
    tip = np.where(lower,frac,1.-frac)
    bite = gate(tip,.052,.941)
    # Lateral enamel rounds into the contact point. Tiny notches interrupt
    # the leading edge, without lowering every tooth by the same amount.
    tangent = gate(abs(side),.265,.504)
    wear = g(side-.237*sin(seed+.8),.116)*(.48+.41*cos(seed*2.4))
    corner = (.52*tangent+.58*wear+.16*side+.116*sin(seed*2.1))
    dX = -.061*(x-cx)*(.58+.43*tangent)*bite+.000163*scale*sin(seed)*bite
    dY = scale*(.00064*tangent+.00023*cos(28.*side+.6*seed)+.000197*sin(seed*4.))*bite
    dZ = scale*np.where(lower,-1.,1.)*.00106*corner*bite**2
    if whole:
        # The R2 lift had pushed the inferior row in front of the lip.
        # Set it back in the arch, especially on the near wall insert.
        dY += np.where(lower,.00146,.00019)*bite
        if p.take=='Corridor':
            dZ -= np.where(lower,.00031,.00154*front)*bite
        if p.take=='Lattice':
            tuck = xyz(-.022*(x-cx)*bite,np.where(lower,.0052,.0021)*bite,
                       np.where(lower,-.0022,.00046)*bite).reshape(-1,3)
            _key(p,'15  lower incisors turn inside lip',tuck,CRY['Lattice'],.0066)
    else:
        if p.take=='Snarl':
            dZ += (.0024 if not lower else .0107)*bite*front
            dY -= (.0029 if not lower else .0057)*bite*front
        elif p.take=='Resolve':
            dZ += (.0021 if not lower else .0037)*front*bite
            dY -= .0031*bite*front
    _key(p,'16  rounded proximal faces and edge wear',xyz(dX,dY,dZ).reshape(-1,3),
         limit=.0038*scale)
    root = gate(tip,.62,.07)
    band = g(tip-.78,.18)
    normal = gate(abs(side),.262,.49)
    # Darken roots by multiplication so the far arcade remains dark under
    # the original lip. Keep a neutral glancing patch at the incisal edge.
    c = p.c*np.array([1.032,.952,.842],'f')
    c = mix(c,(.134,.114,.069),.086*root.ravel())
    value = (1.-.37*root-.26*normal+.095*band+.082*cos(seed+1.73))*(.77+.23*front)
    if whole:
        if p.take=='Corridor':
            value *= np.where(lower,.316,.71)
        elif p.take=='Lattice':
            value *= np.where(lower,1.09,.93)
        else:
            value *= np.where(lower,.69,.78)
    elif p.take=='Snarl':
        value *= 1.14 if lower else 1.24
    elif p.take=='Resolve':
        value *= .57 if lower else .72
    else:
        value *= .63 if lower else .76
    _surface(p,mul(c,value.ravel()))


def _portrait(p):
    if p.label in {'upper','lower'}:
        _enamel(p)
        return
    if p.label in {'white','iris','pupil'}:
        if p.label=='white':
            _surface(p,mul(p.c,1.21 if p.take=='Snarl' else 1.11 if p.take=='Resolve' else .87))
        if p.label=='iris':
            c = mix(p.c,(.068,.063,.040),.112 if p.take in {'Snarl','Resolve'} else 0.)
            _surface(p,mul(c,1.39 if p.take=='Snarl' else 1.09))
        return
    x,h,d = _anatomical(p)
    resolve = p.take=='Resolve'
    prime = p.take in {'Resolve','Snarl'}
    if p.label in {'pectoral','neck','pinna','filament'}:
        if p.label=='pinna':
            _surface(p,mix(p.c,(.084,.077,.044),.227))
            return
        dist = abs(x-467.)
        shoulder = gate(dist,154.,323.)*gate(dist,821.,571.)
        load = shoulder*(1.+.214*g(h-173.,142.))
        # The shoulder mesh and its filament layer share the same low
        # frequency displacement. Correct the unusually low S68 shoulder.
        shift = (24.1 if resolve else 4.7 if prime else 7.9)
        if p.take=='Crush':
            shift = shift+20.7*gate(x,425.,249.)+6.1*gate(x,612.,693.)
        _key(p,'21  mantle meets nape',_volume(-2.7*load,-shift*load,4.2*load),limit=.131)
        _key(p,'22  settling clavicle',_volume(-1.7*load,-8.2*load,1.8*load),p.beats,.046)
        if p.label!='filament':
            speck = _field(x,h,d,12.3,117)
            tendon = g(h-212.-.24*(dist-312.)+4.1*speck,54.)
            c = mul(p.c,1.+.093*speck+.14*tendon*shoulder)
            if p.take=='Crush':
                c = mul(c,.84+.217*speck-.156*gate(x,632.,746.))
            if p.label=='neck' and prime:
                c = mul(c,.73+.11*speck)
            _surface(p,c,p.oil+.15*shoulder+.159*tendon,p.relief*.93)
        return
    if p.label not in {'portrait','beard','brow','lashes','tear'}:
        return
    from pore import _mouth
    def E(u,v,r,k,s=0.):
        return ellipse(x,h,u,v,r,k,s)
    n = _field(x,h,d,21.1,202)
    m = _field(x,h,d,7.7,367)
    frontal = gate(d,34.,129.)
    top,bot = _mouth(x)
    oral = g(x-472.,164.)*g(h-377.,77.)
    opening = gate(x,339.,376.)*gate(x,606.,564.)
    hole = opening*gate(h,top-1.,top+4.)*gate(h,bot+2.,bot-4.)
    upper = opening*g(h-top+9.,13.5)
    lower = opening*g(h-bot-9.,15.)
    upper_under = opening*g(h-top+2.4,4.3)
    lower_under = opening*g(h-bot-3.7,5.6)
    nose = E(496,218,41,31,.09)
    bridge = E(508,178,41,53,.16)
    l = E(449,222,25,19,.28)
    r = E(546,226,21,21,-.19)
    septum = E(494,243,19,17,.08)
    slit = E(454,233,19,6.7,.33)+.83*E(542,238,14,6.1,-.32)
    rim = E(451,227,21,9.6,.3)+.84*E(545,230,17,9.3,-.28)
    nose_root = E(500,136,32,42,-.136)
    cheek = E(339,223,77,66,-.354)+.95*E(611,227,52,61,.317)
    low = E(301,316,63,83,-.37)+.84*E(616,313,43,71,.46)
    filter_lip = E(483,312,21,36,-.078)
    moustache = E(462,318,99,46,.13)
    chin = E(467,461,106,61)
    chin_dip = E(471,435,91,12,.03)
    mouth_corner = E(350,365,20,17,.061)+.91*E(581,364,23,21,-.196)
    masseter = E(305,375,61,76,-.21)+.88*E(621,345,57,73,.514)
    # Soften the diagonal trench and project a raised, rounded cheek just
    # outside the mouth, carrying smooth transitions onto the stubble.
    a = x-H._smooth_curve(h,[151,173,188,218,255,302,348,378],[479,445,421,391,354,316,296,293])
    b = x-H._smooth_curve(h,[169,188,216,260,295,326,365,389],[527,546,564,584,605,614,619,620])
    v = g(h-249.,83.)*gate(h,162.,208.)
    furrow = (g(a,13.7)+.85*g(b,11.9))*v
    ridge = (g(a+26.,27.8)+.92*g(b-20.,23.))*v
    fan = np.zeros_like(x)
    for j in range(3):
        path = h-44.-19.*j-.0012*(x-500.)**2-.097*(x-511.)+1.91*sin(x*.096+j)+2.1*n
        fan += (g(path,3.21)-.54*g(path+5.,4.5))*g(x-496.,105.)
    medial = E(458,109,38,45,.41)+.77*E(541,119,33,36,-.29)
    outer = E(371,100,61,41,.176)+E(611,120,48,37,.079)
    base = E(387,87,89,51,.17)+.88*E(580,91,83,51,.061)
    arch = E(403,111,72,24,.211)+E(582,128,59,26,.082)
    glance = E(428,140,35,13,.28)+E(551,153,27,12,-.16)
    brow = E(411,107,58,32,.16)+.83*E(572,128,44,29,-.1)
    central = g(x-501.+.18*(h-104.)+1.3*m,7.1)*g(h-106.,53.)
    eye = np.zeros_like(x)
    pad = np.zeros_like(x)
    fault = np.zeros_like(x)
    brow_lid = np.zeros_like(x)
    live = np.zeros_like(x)
    # A small animated aperture correction, zeroed over both authored
    # tight blinks. The tear edge and lash roots travel with the eyelids.
    for i,(cx,cy,w) in enumerate(((388.,143.6,50.),(581.3,161.4,46.))):
        u = x-cx
        t = h-cy-.101*u+(.9 if i else .4)
        eye += g(t,12.8)*g(u,w)
        path = t-14.7+.0031*u*u+1.57*sin(.079*u+i)+.84*m
        pad += g(path-3.1,9.9)*g(u,w)
        fault += (g(path-11.8,3.68)+.61*g(path-17.7,2.3))*g(u,w*.85)
        brow_lid += g(t+14.9,10.1)*g(u,w)
        live += np.tanh(t/5.8)*g(t,20.1)*g(u,w*.833)*(1. if i else .76)
    shield = 1.-sat(eye*1.39)
    # The nose has a broad dorsal saddle and a lower, fuller alar turn.
    # Lift the original over-dark slit into the rounded underside of the bulb.
    xshift = .071*(x-502.)*nose-3.2*l+2.9*r-.94*septum-1.38*bridge
    xshift += .027*(x-472.)*masseter-2.18*E(422,349,38,34)+2.53*E(541,359,29,28)
    lift = (6.54*nose+4.4*septum+2.71*l+1.68*r+1.54*slit-2.26*cheek-
            1.47*ridge+2.71*low+2.21*chin+3.14*mouth_corner)
    depth = (7.7*nose+3.8*bridge+5.6*l+4.7*r+3.94*slit+1.94*rim+5.8*septum+
             2.73*nose_root+4.78*cheek+3.6*low+5.7*furrow+2.1*ridge+3.8*chin+
             3.1*masseter+2.9*chin_dip+2.82*moustache+2.4*filter_lip)
    # The outer brow wraps the orbit rather than ending in a square ledge.
    depth += shield*(6.12*base-4.31*arch+3.42*outer+1.32*medial+2.6*pad-
                     1.59*fault+.7*central-1.21*fan+2.21*brow_lid+1.17*n*outer)
    lift += shield*(2.73*outer-3.2*arch-1.66*pad+2.58*glance-.72*medial)
    lift += (1.45*upper-2.19*lower)*(1.-hole)
    lip_grain = .34*sin(.61*x+.026*h+1.42*n)+.29*cos(.276*x-.123*h+1.9*m)
    depth += (1.-hole)*(4.1*lower+2.38*upper+lip_grain*(upper+.91*lower))
    if resolve or not prime:
        # Return some of the long lower muzzle to the nose, using one
        # field above AND below the mouth so that the seal is conserved.
        shift = gate(h,166.,319.)*gate(h,561.,454.)*g(x-474.,208.)
        lift -= (9.9 if resolve else 8.1)*shift
        xshift += .061*(x-478.)*shift
    if not prime:
        # Smaller secondary bust did not receive the close-range H2.1 pass.
        fx,fh,fd = H._portrait_masses(x,h,d)[:3]
        rest = shield*(1.-hole)
        depth += .79*fd*rest
        lift += .77*fh*rest
        xshift += .77*fx*rest
    # Constrain at the live eye line; the global iris pivots are untouched.
    lock = frontal*(1.-.89*sat(eye*1.18))
    _key(p,'23  rounded alae and softened orbital mantle',
         mul(_volume(xshift,lift,depth),lock),limit=.094)
    if prime:
        opening_cue = ([(3132,.0),(3136,.37),(3140,.79),(3143,.93),(3149,.77),
                        (3153,.92),(3161,.71),(3165,.26),(3167,.0),(3172,.0),
                        (3176,.64),(3182,.51),(3187,.43)] if not resolve else
                       [(3269,.53),(3277,.64),(3294,.71),(3306,.42),(3311,.12),
                        (3313,0.),(3323,0.),(3327,.18),(3337,.62),(3347,.68)])
        _key(p,'24  iris reveal between the blinks',
             mul(_volume(0.,6.75*live-1.51*abs(live),1.13*abs(live)),frontal),opening_cue,.034)
    e = shield*(1.-hole)
    _key(p,'25  alar flutter, jaw resistance and cheek release',mul(_volume(
        1.61*r-1.87*l+.015*(x-476.)*masseter-.84*oral,
        -2.78*rim-2.7*cheek+2.31*medial-2.36*pad-1.35*upper+1.48*mouth_corner,
        2.17*medial+1.23*pad-1.29*fault+1.71*nose-1.38*central+
        2.11*masseter+1.96*ridge-1.51*furrow+.72*lower),frontal*e),p.beats,.026)
    if p.label!='portrait':
        if p.label=='brow':
            _surface(p,mul(p.c,.79+.11*n))
        return
    c = p.c.copy()
    # Sculpted shadows follow the actual rolls, not the shape of the lamp.
    area = frontal*(1.-hole)
    if not prime:
        _roots(p,area*sat(.71*moustache+.94*chin+.68*masseter))
    c = mix(c,(.058,.078,.045),area*(.16*nose+.14*cheek+.14*low+.16*base))
    c = mix(c,(.068,.071,.044),area*(.27*lower+.21*upper+.13*moustache))
    c = mix(c,(.036,.044,.028),area*(.22*arch+.19*brow_lid+.11*pad))
    c = mix(c,(.083,.084,.047),area*(.23*rim+.16*bridge+.2*nose))
    c = mul(c,1.+area*(.12*cheek+.16*ridge+.13*furrow+.11*rim-.16*slit+.073*nose-
                       .156*fault-.22*arch-.14*glance-.21*eye-.093*central-.14*pad+
                       .12*low+.105*chin-.17*chin_dip-.11*mouth_corner+
                       .123*lower+.095*upper+.084*n+.034*m))
    if resolve:
        c = mul(c,1.-.119*hole-.15*upper_under+.11*low+.13*moustache)
    c *= np.asarray((1.047,1.019,.958),'f')
    oil = p.oil*.92+area*(.19*outer+.146*cheek+.16*nose+.31*lower_under+
        .22*upper_under+.16*lower+.14*rim-.096*pad+.122*n)
    _surface(p,c,oil,p.relief*.84+area*(.057*cheek+.076*masseter+.049*m))
    salt = read(p,H.SALT)
    if salt is not None:
        write(p,H.SALT,.92*salt+area*(.11*rim+.21*cheek+.19*outer+.129*lower_under))


def _back(p):
    x,y,z = p.v.T
    a,s = abs(x),np.sign(x)
    n = _field(x,y,z,.0225,663)
    grain = _field(x,y,z,.0054,821)
    if p.label!='scapula':
        _surface(p,mul(p.c,.91+.16*n+.044*grain),p.oil*.86+.12*n)
        return
    rim = gate(z,-.104,-.006)
    # Leave a rigid island underneath the magnetic latch and thumb.
    safe = rim*gate(np.hypot(x,y),.108,.198)
    chord = ellipse(a,y,.252,.032,.233,.061,-.411)
    ridge = ellipse(a,y,.301,-.112,.113,.068,.491)
    sulcus = ellipse(a,y,.268,-.172,.169,.024,.49)
    valley = ellipse(a,y,.021,-.181,.037,.322,.45)
    fiber = g(y-.043+.384*(a-.195),.121)*sin(114.*y+47.*a+1.4*n)
    _key(p,'31  rhomboid to scapular spine',xyz(.0037*s*safe*chord,0.,
         safe*(.0084*chord+.0061*ridge-.0031*sulcus+.00148*fiber+.00149*n)),limit=.012)
    _key(p,'32  shoulder pull outside latch',xyz(0.,.0022*safe*chord,
         safe*(.0046*chord+.0037*ridge-.00171*sulcus)),p.beats,.0064)
    c = mix(p.c,(.092,.096,.053),sat(.24*n+.23*chord+.09*ridge))
    c = mul(c,1.+.156*n+.114*grain-.13*valley-.17*sulcus+.066*fiber)
    _surface(p,c,p.oil+.141*n+.174*ridge+.159*chord,p.relief+.119*grain+.096*ridge)


def _hand(p):
    x,y,z = p.v.T
    n = _field(x,y,z,.0218,413)
    grain = _field(x,y,z,.0067,671)
    if p.role=='nail':
        # Retain circumferential nail-bed shading and treat the distal edge
        # as translucent keratin rather than yellow plastic.
        c = mix(p.c,(.09,.09,.057),.42+.21*n)
        c = mul(c,.86+.117*n+.079*grain)
        if p.take in {'Pressure','Lattice'}:
            c = mix(c,(.039,.041,.027),.58)
        _surface(p,c,.74*p.oil+.069*n)
        return
    if p.family=='insert':
        # These are full, independently sampled positions, not armature
        # deformations. Work in the insert's phalanx stations without moving
        # contacts or replacing the original positional blendshapes.
        c = p.c.copy()
        fold = np.zeros_like(x)
        ridge = np.zeros_like(x)
        if p.label=='digit':
            knots = np.unique(np.r_[np.linspace(0.,1.,79),np.linspace(.375,.56,23),
                           np.linspace(.644,.773,17),np.linspace(.952,1.,7)])
            if len(knots)*47==p.n:
                t = np.repeat(knots,47)
                theta = np.tile(np.arange(47)*math.tau/47.,len(knots))
                outer = gate(cos(theta),-.22,.84)
                for j,u in enumerate((.447,.476,.498,.674,.701,.721)):
                    path = t-u+.0083*sin(2.2*theta+1.97*j)+.0041*cos(7.*theta+.81*j)
                    fold += outer*g(path,.0052)
                    ridge += outer*g(path+.011,.0092)
                warm = g(t-.466,.103)+.83*g(t-.708,.072)
                c = mix(c,(.129,.102,.054),.34*warm+.14*ridge)
        c = mul(c,.945+.143*n+.089*grain-.187*fold+.079*ridge)
        _surface(p,c,p.oil*.87+.117*n-.078*fold,p.relief+.14*ridge+.074*grain)
        return
    s = np.sign(x)
    t = (abs(x)-1.1584)*.642788-(z-1.52275)*.766044
    r = (abs(x)-1.1584)*.766044+(z-1.52275)*.642788
    # Place extensor heads in the original transverse hand plane. The distal
    # pads are contact-locked. Only the knuckles and palm wall move.
    width = gate(t,-.019,.074)*gate(t,.336,.211)
    back = gate(abs(r),.011,.047)
    side = np.tanh(67.*r)
    sinew = np.zeros_like(t)
    knuckle = np.zeros_like(t)
    seam = np.zeros_like(t)
    folds = np.zeros_like(t)
    tension = np.zeros_like(t)
    for j,station in enumerate((-.088,-.031,.029,.084)):
        line = y+.018-station*(.485+2.15*t)-.0047*sin(29.*t+.88*j)
        shaft = g(line,.0113+g(t-.196,.036)*.0056)
        sinew += shaft*g(t-.141,.137)
        seam += g(line-.017,.0086)*g(t-.16,.093)
        root = .219+.0091*cos(j*1.16)+.0041*s
        head = g(line,.0258)*g(t-root,.032)
        knuckle += head
        tension += head*(1.06-.104*j)+.44*shaft
        for i,u in enumerate((root-.012,root+.003,root+.021,.294,.305,.318,.36,.374)):
            bend = t-u+.0042*sin(61.*line+2.3*i)+.151*line+.00121*grain
            folds += g(bend,.0028)*g(line,.0262)
    arcs = g(t-.029+.136*y,.014)+.72*g(t-.067+.29*y,.015)
    ridge = g(y+.034-.034*sin(t*18.)+.0032*n,.0061)*g(t-.137,.106)
    strength = (.69 if p.take in {'Collapse','Lattice','Pressure','Breach'} else .91)
    relief = (.0053*sinew-.0029*seam+.0074*knuckle-.0015*folds+
              .0028*ridge-.00187*arcs+.00171*n)
    r0 = strength*side*back*width*relief
    ds = strength*side*back*width*(.0039*tension+.00151*ridge-.00145*folds)
    _key(p,'33  knuckles, extensor sheaths and lateral folds',
         xyz(.766044*s*r0,.034*(y+.018)*width*back,.642788*r0),limit=.0117)
    _key(p,'34  grip pressure and tendon travel',xyz(.766044*s*ds,0.,.642788*ds),p.beats,.0078)
    warm = sat(.36*knuckle+.22*gate(t,.269,.363)*back+.23*arcs)
    c = mix(p.c,(.111,.091,.049),warm*(.75+.42*n))
    c = mix(c,(.052,.077,.052),.211*seam+.29*ridge+.15*sat(-n))
    c = mul(c,.912+.145*n+.094*grain+.069*sinew+.076*knuckle-.152*seam-
              .161*sat(folds*back)-.094*arcs)
    if p.take=='Pressure':
        c *= np.array([.622,.641,.716],'f')
    # Blend the truncated hand mesh into the forearm: the original
    # palm begins behind the wrist and terminates under its volume.
    wrist = gate(t,.043,-.042)*gate(t,-.074,-.044)
    bury = -.127*wrist
    _key(p,'35  blend the wrist seam',xyz(.766044*s*r*bury,(y+.018)*bury,
         .642788*r*bury),limit=.0133)
    _surface(p,c,p.oil*.68+.176*n+.21*ridge+.177*knuckle+.13*sinew,
             .94*p.relief+.18*knuckle+.137*sat(folds)+.113*grain)


def _hair_paths(p, count):
    """Split the 707 native guides into rooted sub-locks in the Head basis.
    Arc length and twist follow each actual lock, not a scalp proxy. Each
    group has one curl direction, a split through the tip and sparse frizz.
    """
    base = p.v.reshape(-1,9,6,3)
    spine = base.mean(axis=2)
    a = base[:,:,0]-spine
    b = (base[:,:,1]-base[:,:,5])*.57735027
    rng = np.random.default_rng(917135)
    num = len(spine)
    strand = np.tile(np.arange(num),count)
    # More fibres over the salt-and-pepper hairline and behind the
    # visible ear, while keeping at least twelve in every old bundle.
    # This keeps the full grooming budget under 180,000 curve vertices.
    if p.take in {'Lattice','Corridor'} and count>12:
        root = spine[:,0]
        xx,yy,zz = root.T
        temples = gate(abs(xx),.072,.121)*gate(zz,2.809,2.704)*gate(yy,.097,-.037)
        if p.take=='Lattice':
            temples *= .35+1.83*gate(xx,.06,-.091)
        mass = .12+temples
        mass = mass.astype('d')/np.sum(mass,dtype='d')
        extra = strand[12*num:]
        extra[:] = rng.choice(num,size=len(extra),p=mass,replace=True)
    belt = np.repeat(np.arange(count),num)[:,None,None]
    N = len(strand)
    def noise():
        return rng.uniform(-1.,1.,(N,1,1)).astype('f')
    def share():
        return rng.uniform(-1.,1.,(num,1,1)).astype('f')[strand]
    x,y,z = spine[:,0,:].T
    grey = gate(abs(x),.069,.131)*gate(z,2.794,2.669)*gate(y,.146,.023)
    grey = grey[strand,None,None]
    up = gate(z,2.609,2.729)[strand,None,None]
    t = np.linspace(0.,1.,9,dtype='f')[None,:,None]
    w = gate(t,0.,.37)
    twist = share()
    spray = noise()
    stray = (noise()>.86).astype('f')
    curl = spine[strand]
    # Loosen the machined curl. Offset tips from their otherwise perfectly
    # concentric centrelines. A small secondary family flares at the temples.
    pull = curl[:,:1,:]*(1.-t)+curl[:,-1:,:]*t
    path = curl+(.291+.188*twist+.119*spray)*(pull-curl)
    angle = (2.399963*belt+.4*noise()+2.93*twist+
             (.78+.51*noise())*sin(t*5.113+2.93*twist)+.77*spray*t)
    normal = _normal(curl-np.asarray((0.,-.075,2.684),'f'))
    out = a[strand]*cos(angle)+b[strand]*sin(angle)
    direction = _normal(out)
    # Roots sit well inside the head-side bed. Guides lift over the
    # crown in one coherent sweep; a small family falls across the hairline.
    path -= normal*(.0094+.0019*spray)*(1.-gate(t,0.,.167))
    # The highest density of loose fibres grows laterally just above
    # the ear. Vary their roots as well as the tip to fill the spaces
    # between the old sculpture's handful of perfectly spaced locks.
    sideflow = np.cross(normal,_normal(curl[:,-1:,:]-curl[:,:1,:]))
    scatter = (.0029+.0093*grey)*noise()
    path += sideflow*scatter*(1.-.27*t)
    path += normal*grey*(.0027+.0046*noise())*w
    path[:,:,2:3] -= grey*(.0049+.0032*spray)*w
    path[:,:,1:2] -= grey*(.0037+.0055*noise())*t
    path += out*(.044+w*(.89+.42*noise()+.31*stray))
    lift = (.0021+.0034*noise()+.0023*twist+.0058*stray)*w
    path += normal*lift*(.33+.78*sin(t*2.61))
    rand_dir = _normal(np.concatenate([noise(),noise(),noise()],axis=2))
    broad = (.0019+.0013*spray+.0037*stray)*w
    path += rand_dir*broad*sin(8.3*t+1.85*twist+1.69*spray)
    tail = .0041+.0037*spray+.0126*stray
    path += t**2.1*(direction*tail+rand_dir*(.0046+.0043*noise())+
                    np.concatenate([-.0061*up,.0081*up,-.0134*grey],axis=2))
    path += w*rng.normal(0.,.00047,path.shape).astype('f')
    radius = (.000239+.000084*noise())*(1.+.16*grey)*(1.-.26*stray)*(1.-.947*t**1.676)
    # Low-saturation black with mixed slate and weathered silver through
    # the sides only. A root shadow travels on every individual strand.
    pale = (noise()<(-.881+1.89*grey)).astype('f')
    pigment = (.0147+.0061*noise()+.0037*twist+.036*grey+
               pale*(.071+.059*noise()+.141*grey))
    if p.take=='Lattice':
        pigment += grey*(.089+.049*noise())+.017
    elif p.take=='Corridor':
        pigment += grey*(.049+.034*noise())
    pigment *= (1.+.19*noise())
    pigment = pigment*(.46+.57*w+.21*t+.084*sin(t*10.7+1.4*twist))
    rgb = pigment*np.asarray((.942,.991,1.025),'f')
    return path.astype('f'),radius[:,:,0].astype('f'),rgb.astype('f')


def _strand_material(curves):
    mat = bpy.data.materials.new('Titan  /  salt at the temples')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (430,220)
    cort = nt.nodes.new('ShaderNodeAttribute')
    cort.attribute_name = 'Titan / cuticle'
    cort.location = (-490,220)
    if curves:
        sh = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
        sh.parametrization = 'COLOR'
        H._input(sh,'Roughness',.492)
        H._input(sh,'Radial Roughness',.641)
        H._input(sh,'IOR',1.44)
        H._input(sh,'Random Roughness',.173)
        nt.links.new(cort.outputs['Color'],sh.inputs['Color'])
    else:
        sh = nt.nodes.new('ShaderNodeBsdfPrincipled')
        H._input(sh,'Roughness',.56)
        H._input(sh,'Specular IOR Level',.184)
        H._input(sh,'Sheen Weight',.018)
        nt.links.new(cort.outputs['Color'],sh.inputs['Base Color'])
    sh.label = 'Cortex and cuticle'
    sh.location = (-35,220)
    nt.links.new(sh.outputs[0],out.inputs['Surface'])
    mat[STAMP] = True
    return mat


def _strand_tint(me,colours):
    a = me.attributes.new('Titan / cuticle','FLOAT_COLOR','POINT')
    rgb = colours.reshape(-1,3)
    rgba = np.column_stack([rgb,np.ones(len(rgb),'f')])
    a.data.foreach_set('color',np.ascontiguousarray(rgba,'f').ravel())


def _comb(p):
    """Use Cycles-native curves under the same Head bone. The fallback
    keeps the same attachment by copying the source's armature modifier."""
    src = p.o
    arm = next((m.object for m in src.modifiers if m.type=='ARMATURE' and m.object),None)
    if not arm or arm.type!='ARMATURE' or len(src.vertex_groups)!=1:
        return
    if src.vertex_groups[0].name!='Head' or not src.users_collection:
        return
    if not (64<=p.n//54<=750) or p.n%54 or any(c.library for c in src.users_collection):
        return
    n = {'Lattice':28, 'Corridor':26, 'Arrival':23, 'Collapse':22, 'Recovery':19,
         'Window':12, 'FirstStrike':12,'Breakout':16,'Pressure':14,'Collision':15,
         'Hammer':11}.get(p.take,7)
    n = min(n,180000//(p.n//54*9))
    path,rad,pig = _hair_paths(p,n)
    child = data = mat = None
    name = 'Titan  /  combed crown and temple fibres'
    try:
        from mathutils import Matrix
        bone = arm.data.bones['Head']
        data = bpy.data.hair_curves.new(name)
        data.add_curves([9]*len(path))
        points = data.attributes.get('position')
        if points is None or len(points.data)!=path.size//3:
            raise RuntimeError('unexpected hair curve topology')
        points.data.foreach_set('vector',np.ascontiguousarray(path,'f').ravel())
        size = data.attributes.get('radius') or data.attributes.new('radius','FLOAT','POINT')
        size.data.foreach_set('value',np.ascontiguousarray(rad,'f').ravel())
        _strand_tint(data,pig)
        mat = _strand_material(True)
        data.materials.append(mat)
        child = bpy.data.objects.new(name,data)
        # For a rigid one-bone skin, pose @ rest^-1 is precisely the
        # deformation. Blender's BONE parent origin is the tail, not the head.
        basis = (src.matrix_parent_inverse @ src.matrix_basis if src.parent==arm and
                 src.parent_type=='OBJECT' else arm.matrix_world.inverted_safe() @ src.matrix_world)
        child.parent = arm
        child.parent_type = 'BONE'
        child.parent_bone = bone.name
        offset = Matrix.Translation((0.,-bone.length,0.)) @ bone.matrix_local.inverted_safe()
        child.matrix_parent_inverse = basis if bone.use_relative_parent else offset @ basis
        child.matrix_basis = Matrix.Identity(4)
        child.hide_render = src.hide_render
        child.hide_viewport = src.hide_viewport
        child.visible_camera = src.visible_camera
        child.visible_shadow = src.visible_shadow
        for coll in src.users_collection:
            coll.objects.link(child)
        child[STAMP] = 'Curves / Head'
        data[STAMP] = 'Rooted 9-point clumps'
        data.update_tag()
        p.audit['groom'] = dict(kind='CURVES',strands=int(len(path)),points=int(path.size//3),
                                head=arm.name,relative_parent=bool(bone.use_relative_parent))
        return
    except Exception as exc:
        p.audit['groom_fallback'] = str(exc)
        if child is not None:
            bpy.data.objects.remove(child,do_unlink=True)
        if data is not None and not data.users:
            bpy.data.hair_curves.remove(data)
        if mat is not None and not mat.users:
            bpy.data.materials.remove(mat)
    # Older farm builds: three-sided, smooth triangular hairs on the
    # original single Head binding. Keep the geometry budget under 180k.
    sample = np.linspace(0,len(path)-1,min(6666,len(path))).astype('i')
    path,rad,pig = path[sample],rad[sample],pig[sample]
    tangent = _normal(np.gradient(path,axis=1))
    axis = _normal(np.cross(tangent,np.asarray((.288,.632,.724),'f')))
    cross = np.cross(tangent,axis)
    a = np.arange(3)*math.tau/3.
    tube = axis[:,:,None,:]*cos(a)[None,None,:,None]+cross[:,:,None,:]*sin(a)[None,None,:,None]
    points = path[:,:,None,:]+tube*rad[:,:,None,None]*1.29
    ids = np.arange(points.size//3,dtype='i').reshape(-1,9,3)
    nxt = np.roll(ids,-1,axis=2)
    faces = np.stack([ids[:,:-1],nxt[:,:-1],nxt[:,1:],ids[:,1:]],axis=-1).reshape(-1,4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(ids.size)
    me.vertices.foreach_set('co',np.ascontiguousarray(points,'f').ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index',np.ascontiguousarray(faces,'i').ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start',np.arange(len(faces),dtype='i')*4)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    me.update(calc_edges=True)
    _strand_tint(me,np.repeat(pig[:,:,None,:],3,axis=2))
    me.materials.append(_strand_material(False))
    child = src.copy()
    child.name,child.data = name,me
    head = child.vertex_groups.get('Head') or child.vertex_groups.new(name='Head')
    head.add(list(range(ids.size)),1.,'REPLACE')
    child[STAMP] = 'Mesh / Head'
    if H.STAMP in child:
        del child[H.STAMP]
    for coll in src.users_collection:
        coll.objects.link(child)
    p.audit['groom'] = dict(kind='MESH',strands=int(len(path)),points=int(ids.size),head=arm.name)


def _tufts(p):
    fmt = HAIR_MAP.get(p.family,{}).get(p.label)
    if fmt is None:
        c = p.c*np.asarray((.79,.712,.614),'f')
        if p.family=='live':
            x,y,z = p.v.T
            age = gate(abs(x),.091,.159)*gate(z,2.776,2.662)*gate(y,.123,-.008)
            if p.label=='scalp' and p.n==144*35:
                # Recess the former sheet of unbroken scalp, varied with
                # the base of the locks. Do not change the root boundary.
                radial = _normal(p.v-np.asarray((0.,-.075,2.684),'f'))
                q = _field(x,y,z,.0229,1269)
                fine = _field(x,y,z,.0091,498)
                rim = gate(np.repeat(np.arange(35),144),34.,30.)
                cut = rim*((.0023+.0036*age)+.0011*q+.00086*fine)
                _key(p,'43  shadow bed between sideburns',mul(-radial,cut),limit=.0074)
                c = mul(c,.91+.17*q+.149*fine)
            tint = (.039,.047,.052) if p.take=='Lattice' else (.023,.029,.031)
            c = mix(c,tint,age*.71)
        _surface(p,c)
        return
    k,sides,size = fmt
    if p.n%(k*sides):
        return
    scale = .2 if p.family=='bust' else 1.
    q = p.v.reshape(-1,k,sides,3)
    spine = q.mean(axis=2,keepdims=True)
    off = q-spine
    if np.max(np.linalg.norm(off,axis=-1))*scale>.019:
        return
    if np.max(np.linalg.norm(np.diff(spine,axis=1),axis=-1))*scale>.076:
        return
    if p.label=='curl':
        _comb(p)
        if not p.audit.get('groom'):
            size = .59
    i = np.arange(len(q),dtype='f')[:,None,None]
    t = np.linspace(0.,1.,k,dtype='f')[None,:,None]
    rng = np.random.default_rng(15069+len(q))
    seed = rng.uniform(-1.,1.,size=(len(q),1,1))
    # The H2 layer has already tapered each tube. Read that layer explicitly
    # to avoid a negative radius on the thinnest tips or an inverted strand.
    prior = np.zeros_like(q)
    keys = p.o.data.shape_keys
    if keys:
        prev = next((key for key in keys.key_blocks if key.name.startswith(H.K0+'22 ')),None)
        if prev and len(prev.data)==p.n:
            prev.data.foreach_get('co',prior.ravel())
            prior = (prior-q)*float(prev.value)
    radial = off+prior
    width = size*(.936+.168*seed)*(.986-.244*t**1.92)
    correction = radial*(width[...,None]-1.)
    # The new shadow locks undulate inside the finer comb, not above it.
    flat = spine[:,:1]*(1.-t[...,None])+spine[:,-1:]*t[...,None]
    if p.family=='live' and p.label in ('curl','grey'):
        correction += (flat-spine)*(.239+.128*seed[...,None])
    _key(p,'41  split thick locks and taper exposed tips',correction.reshape(-1,3),
         limit=.015/scale)
    if p.label not in {'brow','fibres'}:
        angle = seed*1.97+.366*sin(1.438*i)
        amp = (.00148+.00087*seed)*t**1.76/scale
        sweep = xyz(amp*cos(angle),amp*sin(angle),amp*.68*sin(3.96*angle))
        sweep = np.broadcast_to(sweep,q.shape).reshape(-1,3)
        flow = [(f+1,w) for f,w in p.beats] if p.beats else None
        _key(p,'42  root-locked secondary tip motion',sweep,flow,.0031/scale)
    if p.label=='brow':
        return
    hue = np.asarray((.986,.924,.848),'f')
    lifted = np.broadcast_to((.73+.286*t)*(.89+.293*seed),q.shape[:-1]).ravel()
    c = mul(p.c*hue,lifted)
    if p.family=='live':
        # Remove the blue-white cast of the old thick silver tubes.
        c = mix(c,(.012,.013,.014),.34 if p.role=='ash' else .21)
        c = mul(c,.69 if p.label in ('curl','grey') else .89)
        x,y,z = p.v.T
        side = gate(abs(x),.098,.162)*gate(z,2.779,2.674)*gate(y,.137,.018)
        age = np.broadcast_to(np.clip(.731+.426*seed,.083,1.),q.shape[:-1]).ravel()
        tint = (.132,.149,.161) if p.take=='Lattice' else (.067,.074,.076)
        strength = (.22 if p.label=='curl' else .84 if p.label=='grey' else .65)
        c = mix(c,tint,side*age*strength)
    _surface(p,c)


def _material(mat,role,take):
    """Retain R2's light links, named wetness masks and physically dimensional
    shaders. Adjust lobe widths, not a rendered image or compositor pass."""
    if not mat or mat.library or mat.get(STAMP) or not mat.use_nodes:
        return False
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:
        return False
    prime = bool(mat.get(H.PRIME))
    old = list(nt.nodes)
    low = min([n.location.y for n in old]+[0.])-412.
    def node(kind,label,x,y):
        n = nt.nodes.new('ShaderNode'+kind)
        n.label = PRE+label
        n.location = x,y+low
        return n
    def link(s,t):
        if hasattr(s,'is_output'):
            nt.links.new(s,t)
        else:
            t.default_value = s
    def port(name):
        a = bs.inputs.get(name)
        if a is None:
            return None
        return a.links[0].from_socket if a.is_linked else a.default_value
    def scalar(a,b,c,title,x,y):
        m = node('Math',title,x,y)
        m.operation = 'MULTIPLY_ADD'
        for j,u in enumerate((a,b,c)):
            link(u,m.inputs[j])
        return m.outputs[0]
    def gain(name,factor,bias,x,y):
        a = bs.inputs.get(name)
        if a is None:
            return
        if not a.is_linked:
            a.default_value = max(0.,min(1.,factor*a.default_value+bias))
            return
        s = scalar(port(name),factor,bias,'film / '+name,x,y)
        s.node.use_clamp = True
        link(s,a)
    def setv(**values):
        for k,v in values.items():
            a = bs.inputs.get(k.replace('_',' '))
            if a is not None and not a.is_linked:
                a.default_value = v
    def colour(rgb,alpha,title,x,y):
        m = node('MixRGB',title,x,y)
        m.blend_type = 'MULTIPLY'
        link(alpha,m.inputs[0])
        link(port('Base Color'),m.inputs[1])
        link(rgb,m.inputs[2])
        link(m.outputs[0],bs.inputs['Base Color'])
        return m
    def bite_profile(far,near):
        # The dedicated linked source on S35 was illuminating the mouth
        # interior as brightly as the exterior. Its effect must not flatten
        # the closed bite in S32. Restore the lip's occlusion on these small
        # receivers only, with cut guards bracketing the linked light.
        m = node('Value','occlusion by the upper lip',-670,-122)
        v = m.outputs[0]
        for f,k in ((1601,far),(1718,far),(1816,far),(1817,near),
                    (1844,near),(1845,far),(1894,far)):
            v.default_value = float(k)
            v.keyframe_insert(data_path='default_value',frame=f,group='Titan / oral shadow')
        v.default_value = far
        colour(v,1.,'soft tissue shadow',-288,-125)
    if role in {'lock','ash','root','scruff','lash'}:
        for m in old:
            if m.label=='Pale limestone in curls' and m.type=='MIX_RGB':
                # Keep the existing animated factor. Only the exaggerated
                # blue multiplier is replaced with a much smaller neutral one.
                m.inputs[2].default_value = (1.13,1.16,1.17,1.)
        if role in {'lock','ash','root'}:
            gain('Roughness',.91,.171,-365,0)
            setv(Specular_IOR_Level=.121 if role=='root' else .149,
                 Sheen_Weight=.012,Sheen_Roughness=.672)
        else:
            gain('Roughness',.96,.113,-365,0)
            setv(Specular_IOR_Level=.116,Sheen_Weight=.014)
    elif role=='enamel':
        if take=='Lattice':
            bite_profile(1.66,.096)
            setv(Roughness=.456,Coat_Weight=.019,Specular_IOR_Level=.096,
                 Coat_Roughness=.341,Subsurface_Weight=.092,Subsurface_Scale=.00091)
        else:
            setv(Roughness=.363,Coat_Weight=.074,Specular_IOR_Level=.259,
                 Coat_Roughness=.227,Subsurface_Weight=.102,Subsurface_Scale=.00096)
    elif role in {'oral','mouth'}:
        if take=='Lattice':
            bite_profile(.89,.461 if role=='oral' else .501)
        if 'Salivary' not in mat.name:
            setv(Specular_IOR_Level=.091 if take=='Corridor' else .14,
                 Coat_Weight=.023 if take=='Corridor' else .053,Coat_Roughness=.368)
            gain('Roughness',.94,.16,-483,-112)
        if role=='oral':
            colour((.29,.84,.88,1.),.96,'cool mucosa',-55,-197)
    elif role=='tear' and take in {'Snarl','Resolve'}:
        setv(Roughness=.127,Coat_Weight=.531,Coat_Roughness=.084,Specular_IOR_Level=.363)
    elif role=='sclera':
        setv(Roughness=.233,Coat_Weight=.153,Coat_Roughness=.13,
             Specular_IOR_Level=.31,Subsurface_Weight=.081)
    elif role in {'iris','pupil'}:
        facecut = take in {'Lattice','Corridor'}
        setv(Roughness=.168 if facecut else .088,
             Specular_IOR_Level=.147 if facecut else .425,
             Coat_Weight=.106 if facecut else .433,
             Coat_Roughness=.118 if facecut else .072,Coat_IOR=1.396)
        if take=='Lattice':
            setv(Roughness=.189,Specular_IOR_Level=.088,Coat_Weight=.06,Coat_Roughness=.152)
        if take in {'Snarl','Resolve'}:
            setv(Roughness=.101,Specular_IOR_Level=.493,Coat_Weight=.546,Coat_Roughness=.084)
    elif role=='nail':
        setv(Specular_IOR_Level=.232,Coat_Weight=.076,Coat_Roughness=.29)
        gain('Roughness',.92,.115,-331,0)
    elif role in H.SKIN:
        face = role=='face'
        lip = role=='lip'
        body = role in {'skin','vein','palm'}
        # Restore the tissue beneath the hard granulated wall tint and
        # control only the high-frequency albedo, retaining sculpt normals.
        for m in old:
            if m.type=='MIX_RGB' and m.label=='Granular dust' and m.inputs[2].is_linked:
                ramp = m.inputs[2].links[0].from_node
                if ramp.type=='VALTORGB':
                    ramp.color_ramp.elements[0].color=(.753,.817,.856,1.)
                    ramp.color_ramp.elements[-1].color=(1.208,1.181,1.132,1.)
            if m.type=='MIX_RGB' and m.label in ('Translucent islands','Interrupted capillaries',
                    'Dry skin','Surface colour breakup','Follicular variation','Translucent chroma breakup'):
                if not m.inputs[0].is_linked:
                    m.inputs[0].default_value *= (.57 if take=='Lattice' else .81 if prime else .91)
            if m.type=='BUMP' and m.label.startswith('01 / Soft skin') and take=='Lattice':
                m.inputs['Distance'].default_value *= .72
        if take=='Lattice':
            # Knot has animated dry/wet and specular levels. Preserve that
            # curve instead of inserting a constant over its f-curves.
            gain('Roughness',.891,.093,-526,-92)
            gain('Coat Weight',.58,.011,-526,-375)
            setv(Subsurface_Weight=.092 if face else .055,Subsurface_Scale=.00179)
        elif prime and take in {'Snarl','Resolve'}:
            gain('Roughness',.927,.058 if face else .035,-526,-92)
            gain('Coat Weight',.582,.006 if face else .019,-526,-375)
            setv(Specular_IOR_Level=.254 if face else .199,
                 Subsurface_Weight=.118 if face else .063,
                 Subsurface_Scale=.00173 if face else .00229)
        elif lip:
            gain('Roughness',.93,.077,-526,-92)
            gain('Coat Weight',.65,.021,-526,-375)
            setv(Specular_IOR_Level=.243,Coat_Roughness=.279,Subsurface_Weight=.106)
        elif role=='fold':
            gain('Roughness',.931,.124,-526,-92)
            gain('Coat Weight',.37,.0,-526,-375)
            setv(Specular_IOR_Level=.138)
        else:
            spec = .26 if face else .194 if take=='Pressure' else .224
            if take not in {'Breach','Collapse','Collision'}:
                setv(Specular_IOR_Level=spec,Subsurface_Weight=.083 if face else .059,
                     Subsurface_Scale=.00212 if face else .00246,
                     Subsurface_Radius=(1.,.65,.371))
            gain('Roughness',.92,.088 if face else .111,-526,-92)
            gain('Coat Weight',.68 if face else .56,.007,-526,-375)
            setv(Coat_Roughness=.287 if face else .329)
        rest = next((n for n in old if n.type=='ATTRIBUTE' and n.attribute_name==H.REST),None)
        if rest and face:
            # Damp, uneven corneum: broaden the size of individual patches
            # in the live action double but retain the portrait's tiny pores.
            for m in old:
                if m.type=='BUMP' and 'Folded grain' in m.label:
                    m.inputs['Distance'].default_value *= 1.31
                if m.type=='BUMP' and 'Wet meniscus' in m.label:
                    m.inputs['Distance'].default_value *= 1.14
            accent = node('TexNoise','sweat on high points',-2080,-1360)
            link(rest.outputs['Vector'],accent.inputs['Vector'])
            H._input(accent,'Scale',157. if prime else 201.)
            H._input(accent,'Detail',2.29)
            H._input(accent,'Roughness',.657)
            damp = scalar(accent.outputs['Fac'],6.31,-3.41,'beads near temples',-1830,-1372)
            damp.node.use_clamp = True
            binding = node('Attribute','oil in the moving skin',-2080,-1740)
            binding.attribute_name = H.SHEEN
            gleam = node('Math','dew response',-1598,-1482)
            gleam.operation = 'MULTIPLY'
            link(damp,gleam.inputs[0])
            link(binding.outputs['Fac'],gleam.inputs[1])
            film = scalar(gleam.outputs[0],.286 if prime else .349,port('Coat Weight'),'wet peaks',-1063,-1367)
            film.node.use_clamp = True
            link(film,bs.inputs['Coat Weight'])
            gloss = scalar(gleam.outputs[0],-.127,port('Coat Roughness'),'small broken glints',-838,-1475)
            gloss.node.use_clamp = True
            link(gloss,bs.inputs['Coat Roughness'])
            high = scalar(accent.outputs['Fac'],1.56,.217,'mottled stratum',-1444,-1161)
            colour(high,.684 if prime else .897,'fine pores and scuffs',-311,-1285)
        if rest and (face or lip):
            # Break up wide plastic specular lobes with low-relief skin
            # stretching. Dry creases follow the vermilion at a finer pitch
            # than the tissue surrounding it.
            scale = node('VectorMath','tissue axis',-2090,-100)
            scale.operation = 'MULTIPLY'
            link(rest.outputs['Vector'],scale.inputs[0])
            scale.inputs[1].default_value = (3.8,.78,.76) if lip else (1.27,.969,.79)
            tex = node('TexNoise','lip grain' if lip else 'fine dermal crumple',-1820,-113)
            link(scale.outputs[0],tex.inputs['Vector'])
            H._input(tex,'Scale',108. if lip else 136. if prime else 154.)
            H._input(tex,'Detail',2.38)
            H._input(tex,'Roughness',.622)
            H._input(tex,'Distortion',.416)
            broken = scalar(tex.outputs['Fac'],2.62,-.817,'short folds',-1557,-61)
            broken.node.use_clamp = True
            height = broken
            if face and not (prime and take in {'Snarl','Resolve'}):
                root = node('Attribute','unshaven lower jaw',-2108,-747)
                root.attribute_name = 'Titan / jaw roots'
                pit = node('TexVoronoi','short clipped bristles',-1825,-783)
                pit.voronoi_dimensions = '3D'
                pit.feature = 'F1'
                link(scale.outputs[0],pit.inputs['Vector'])
                H._input(pit,'Scale',452.)
                ends = scalar(pit.outputs['Distance'],-6.13,1.47,'cut hairs',-1534,-706)
                ends.node.use_clamp = True
                tips = node('Math','stubble distribution',-1266,-732)
                tips.operation = 'MULTIPLY'
                link(root.outputs['Fac'],tips.inputs[0])
                link(ends,tips.inputs[1])
                shadow = scalar(tips.outputs[0],-.79,1.,'scatter under hairs',-905,-701)
                colour(shadow,.93,'recessed follicle',-188,-743)
                height = scalar(tips.outputs[0],.69,broken,'warm raised tips',-824,-287)
            derm = node('Bump','grazing skin',-160,-315)
            H._input(derm,'Strength',.477 if lip else .373 if prime else .496)
            H._input(derm,'Distance',.00111 if lip else .00098 if prime else .00139)
            link(height,derm.inputs['Height'])
            if bs.inputs['Normal'].is_linked:
                link(port('Normal'),derm.inputs['Normal'])
            link(derm.outputs[0],bs.inputs['Normal'])
            if not prime:
                link(derm.outputs[0],bs.inputs['Coat Normal'])
            grease = scalar(broken,-.118,.067,'natural sebum',-1178,-402)
            polish = scalar(port('Roughness'),1.,grease,'broken facial sheen',-511,-709)
            polish.node.use_clamp = True
            link(polish,bs.inputs['Roughness'])
        if rest and body and take not in {'Collapse','Breach'}:
            # Long, broken creases in the tissue basis. This mid-frequency
            # layer survives reductions and differentiates polished highs
            # from dry valleys. No camera coordinates or image lookup.
            close = take in {'Pressure','Strain','Crush','Collision','Relay','Reseat','Recovery'}
            scale = node('VectorMath','grain follows the limb',-1640,-72)
            scale.operation = 'MULTIPLY'
            link(rest.outputs['Vector'],scale.inputs[0])
            scale.inputs[1].default_value = (1.17,.694,1.919) if close else (.917,.641,1.34)
            tex = node('TexNoise','worked hide',-1400,-31)
            link(scale.outputs[0],tex.inputs['Vector'])
            H._input(tex,'Scale',119. if close else 79.)
            H._input(tex,'Detail',2.21)
            H._input(tex,'Roughness',.611)
            H._input(tex,'Distortion',.329)
            h = tex.outputs['Fac']
            crease = scalar(h,2.74,-.83,'broken ridges',-1140,-85)
            crease.node.use_clamp = True
            gain_col = scalar(crease,.78 if close else .744,.606 if close else .617,
                              'pigment in valleys',-881,-111)
            colour(gain_col,.82 if close else .69,'grain holds dust',-207,-16)
            normal = node('Bump','raised stratum',-199,-412)
            link(crease,normal.inputs['Height'])
            H._input(normal,'Distance',.00143 if close else .00191)
            H._input(normal,'Strength',.506 if close else .406)
            if bs.inputs['Normal'].is_linked:
                link(port('Normal'),normal.inputs['Normal'])
            link(normal.outputs[0],bs.inputs['Normal'])
            if not prime:
                link(normal.outputs[0],bs.inputs['Coat Normal'])
            wet = scalar(crease,-.105,.047,'wet tips',-911,-476)
            mixed = scalar(port('Roughness'),1.,wet,'anisotropic wear',-495,-647)
            mixed.node.use_clamp = True
            link(mixed,bs.inputs['Roughness'])
        if role=='skin' and take in GRIP_TAKES:
            _handsurface(nt,bs,node,scalar,port,link,colour)
        if face and take in ('Snarl','Resolve'):
            # Separate the meniscus and vermilion from the much drier cheek.
            # The reflection comes exclusively from the active film lights.
            salt = node('Attribute','waterline and lip edge',-1710,-2447)
            salt.attribute_name = 'Titan / saline edge'
            fossa = node('Attribute','alar undercut',-1710,-2741)
            fossa.attribute_name = 'Titan / nasal recess'
            chamber = scalar(fossa.outputs['Fac'],-.938,1.,'inner mucosa',-1310,-2676)
            chamber.node.use_clamp = True
            colour(chamber,.982,'shadow inside the valve',-472,-2691)
            wet = salt.outputs['Fac']
            for j,(label,amount) in enumerate((('Roughness',-.227),('Coat Weight',.314),
                         ('Specular IOR Level',.152),('Coat Roughness',-.075))):
                base = port(label)
                if base is None:
                    continue
                shift = scalar(wet,amount,base,'meniscus  /  '+label,-970,-2310-j*199)
                if label=='Roughness':
                    shift = scalar(fossa.outputs['Fac'],.192,shift,'dry inner sill',-740,-2246)
                    floor = node('Math','soft surface limit',-472,-2281)
                    floor.operation = 'MAXIMUM'
                    link(shift,floor.inputs[0])
                    floor.inputs[1].default_value = .171
                    shift = floor.outputs[0]
                shift.node.use_clamp = True
                link(shift,bs.inputs[label])
    mat[STAMP] = role
    return True



# Sculpt companion panel. Perform fairing on the existing edge graph, not
# on any camera output. All corrections are added before the armature.
POSE = dict(Corridor=789,Lattice=1838,Snarl=3143,Resolve=3315,Crush=2759,
            End=3435,Window=85,FirstStrike=239,Recovery=496,Collapse=2058,
            Arrival=1912,Burst=561,Pressure=3025,Collision=2451,Breakout=1373)


def _sample(p,frame=None):
    """Local position of the skin including the authored mouth/lid actions."""
    key = p.o.data.shape_keys
    pos = p.v.copy()
    if not key or not key.use_relative:
        return pos
    frame = POSE.get(p.take,p.now) if frame is None else frame
    action = key.animation_data.action if key.animation_data else None
    curves = {fc.data_path:fc for fc in action.fcurves if not fc.mute} if action else {}
    buf = np.empty_like(pos)
    ref = np.empty_like(pos)
    for k in list(key.key_blocks)[1:]:
        if k.mute or k.vertex_group or len(k.data)!=p.n:
            continue
        fc = curves.get(k.path_from_id('value'))
        w = (fc.evaluate(frame) if fc else k.value)
        if abs(w)<.00001:
            continue
        k.data.foreach_get('co',buf.ravel())
        if k.relative_key==key.reference_key:
            pos += (buf-p.v)*w
        else:
            k.relative_key.data.foreach_get('co',ref.ravel())
            pos += (buf-ref)*w
    return pos


def _box(a,width,axis):
    pads = [(0,0)]*a.ndim
    pads[axis] = (width+1,width)
    num = np.cumsum(np.pad(a,pads,mode='edge'),axis=axis,dtype='d')
    A = [slice(None)]*a.ndim
    B = [slice(None)]*a.ndim
    A[axis] = slice(2*width+1,None)
    B[axis] = slice(None,-2*width-1)
    return (num[tuple(A)]-num[tuple(B)])/(2*width+1)


def _knit_grid(a,w,rx,ry):
    # The portrait is a tensor loft: rows of 487 points, of which the
    # first 393 form the front. Neighbourhoods stop at the cavity.
    q = np.stack([a*w,w],axis=2)
    for radius in (1.,.91,.73):
        q = _box(_box(q,max(1,round(rx*radius)),1),max(1,round(ry*radius)),0)
    return np.where(q[:,:,1]>.027,q[:,:,0]/np.maximum(.01,q[:,:,1]),a).astype('f')


def _smooth_live(p,pose,mask):
    # Constrained diffusion across actual connected edges of the head.
    # No shortcut can cross an open mouth, eyelid or the opposite cheek.
    edges = np.empty((len(p.o.data.edges),2),'i')
    p.o.data.edges.foreach_get('vertices',edges.ravel())
    a,b = edges.T
    active = (mask[a]>.009)&(mask[b]>.009)
    a,b = a[active],b[active]
    js = np.r_[a,b]
    ks = np.r_[b,a]
    weights = mask[ks].astype('d')
    sums = np.bincount(js,weights=weights,minlength=p.n)
    keep = sums>.11
    sums = np.maximum(sums,.11)
    steps = 19
    # On a 5 mm marching lattice, this corresponds to about one cm of
    # lateral roll-off, preserving the larger cheek and chin volumes.
    sm = pose.copy()
    for i in range(steps):
        for c in range(3):
            average = np.bincount(js,weights=sm[ks,c]*weights,minlength=p.n)/sums
            sm[keep,c] += .63*(average[keep]-sm[keep,c])
        if i==4:
            small = sm.copy()
    return small-pose,sm-pose


def _register(p,delta,visible):
    from mathutils.kdtree import KDTree
    ix = np.flatnonzero(visible)
    if not len(ix):
        return
    kd = KDTree(len(ix))
    for j in ix:
        kd.insert(p.v[j].tolist(),int(j))
    kd.balance()
    p.group[p.family] = (kd,delta)


def _follow(p):
    """Carry the fairing to each root, independent of the hair's length."""
    if p.family not in p.group:
        return
    kd,delta = p.group[p.family]
    if p.label=='beard':
        block = 6 if p.family=='live' else 9
    elif p.label=='brow':
        block = 5 if p.family=='live' else 3
    elif p.label in {'lashes','tear'}:
        block = 1
    else:
        return
    if p.n%block:
        return
    roots = p.v.reshape(-1,block,3)
    points = roots[:,:3].mean(axis=1) if block>2 else roots[:,0]
    dist = .009 if p.family=='live' else .042
    moves = np.zeros_like(points)
    if p.family=='live' and p.label in {'beard','brow'}:
        # Transport each root by a local quadratic falloff. The intermediate
        # roots of a thin eyebrow should not jump between the nearest
        # vertices on the coarser 2.5 mm head lattice.
        for i,P in enumerate(points):
            bins = kd.find_n(P.tolist(),5)
            if not bins or bins[0][2]>=dist:
                continue
            acc = np.zeros(3,'f')
            total = 0.
            for _,j,d in bins:
                u = 1./(.000001+d*d)
                acc += delta[j]*u
                total += u
            moves[i] = (acc/total)*min(1.,2.-2.*bins[0][2]/dist)
    else:
        for i,P in enumerate(points):
            _,j,d = kd.find(P.tolist())
            if d<dist:
                moves[i] = delta[j]*min(1.,2.-2.*d/dist)
    _key(p,'51  follicles follow tissue',np.repeat(moves,block,axis=0),
         limit=.037 if p.family=='live' else .122)




def _relief_live(p,P):
    """Turn the original loft's hard frontal pads and pointed nose into a
    connected cartilaginous arch. All correspondence is to the existing
    sculpt lattice. The inverted part of the nostril keeps its undercut."""
    x,y,z = p.v.T
    X,Y,Z = P.T
    s,a = np.sign(x),abs(x)
    def E(u,h,w,b,k=0.):
        return ellipse(a,z,u,h,w,b,k)
    def profile(zs,vals):
        return H._smooth_curve(z,np.array(zs)*.001+2.,np.array(vals)*.001)
    press = p.take=='Lattice'
    call = p.take=='Corridor'
    front = gate(y,-.157,-.239)
    inside = gate(y,-.225,-.271)
    edge = gate(x,.059,.006) if press else 1.
    mask = front*gate(z,2.488,2.521)*gate(z,2.614,2.574)
    mask *= gate(a,.074,.046)
    # U-shaped arch: the forward edge of each wing turns back under
    # the nostril well before the longer mobile midline comes down.
    center = -.0009+.0017*sin((z-2.519)*55.)
    u = abs(x-center)
    radius = profile([501,517,525,537,548,563,584,601,618],
                     [22,22,28,36,37,33,26,22,21])
    height = profile([496,513,520,527,539,550,561,571,588,609],
                     [4,7,13,32,53,58,52,40,28,23])
    base = profile([497,519,546,573,604,621],[287,282,271,264,261,266])
    plane = base-.0131*(a/.068)**1.68
    vault = height*np.exp(-np.abs(u/radius)**2.17)
    tip = E(.007,2.546,.0207,.0187,.043)
    ala = E(.037,2.539,.0143,.0144,.196)
    fan = E(.044,2.543,.018,.024,.17)
    base_wing = E(.048,2.533,.0134,.016,.18)
    columella = E(.004,2.525,.0117,.012,.04)
    a0 = (a-.0254-.0014*s)/.0119
    b0 = (z-2.5299-.00191*a0+.00161*a0*a0)/.0054
    hole = np.exp(-np.power(a0*a0+b0*b0,1.23))
    hood = g(np.sqrt(a0*a0+b0*b0)-1.27,.57)*gate(b0,-.49,.16)
    groove = E(.051,2.54,.0061,.0171,-.3)
    cloud = _field(x,y,z,.0062,2923)
    shape = (plane+vault+.0036*tip+.0157*ala+.0031*fan+
             .0073*base_wing+.0078*columella-.0058*hole+
             .0024*hood-.0029*groove+.00051*cloud)
    extent = g(a,.053)*g(z-2.546,.045)
    rise = (.01439 if call else .00881 if press else .0067)
    climb = rise*extent+.0024*hood+.0012*columella+.0014*ala
    press_side = .69+.31*edge
    # The openings are not flattened into the forward envelope. The
    # recess stays several millimetres behind its rounded valve.
    movex = x*(.871 if call else .934)+center+.0017*s*fan
    dx = (movex-X)*.87
    dy = np.clip(-shape-Y,-.019,.024)*(.66+.26*inside)
    dz = z+climb-Z-.0023*hole-.0016*columella
    nasal = mul(xyz(dx,dy,dz),mask*press_side)
    # A paired, curved glabellar crease. The forehead has one continuous
    # falloff over the nose, not a vertical trench underlying the hair.
    bridge = g(a-.029,.038)*g(z-2.625,.044)
    wing = g(a-.083,.045)*g(z-2.623-.113*(a-.068),.036)
    hood = g(a-.07,.052)*g(z-2.61-.118*(a-.067),.0171)
    pin = g(a,.039)*g(z-2.631,.038)
    q = a-.014-.096*(z-2.63)-.0031*sin(57.*(z-2.636)+.62*s)
    furrow = (g(q,.0049)-.64*g(q-.008,.0091))*g(z-2.641,.029)
    arch = z-2.68-.0072*(x/.086)**2+.00191*sin(92.*x)+.00071*cloud
    knot = (g(arch,.0031)-.57*g(arch-.0044,.0041))*g(x,.086)
    bowl = (.253-.031*(a/.121)**2.35+.0287*bridge+.0283*wing+
            .0093*hood+.0071*pin-.0043*furrow-.0019*knot+.00049*cloud)
    w = gate(z,2.604,2.621)*gate(z,2.726,2.682)*gate(a,.124,.055)*front
    w *= .97-.32*gate(a,.04,.092)
    fx = .66*(x-X)+.00091*s*pin
    fy = np.clip(-bowl-Y,-.019,.022)
    fz = .34*(z-Z)+.00121*bridge-.0018*wing
    forehead = mul(xyz(fx,fy,fz),w)
    # Deepen the socket from the inside of the bony arch. A sunken
    # eyelid is cupped by one roll of skin and a softer second one.
    axis = 2.592+.151*(a-.068)
    level = z-axis
    orbit = g(a-.069,.043)
    upper_lid = g(level-.016,.0103)*orbit
    lower_lid = g(level+.018,.0091)*orbit
    groove = g(level+.026+.0036*cos(a*61.),.0048)*g(a-.066,.04)
    cheek = E(.112,2.537,.037,.042,.27)
    side = E(.116,2.484,.036,.041,-.29)
    crow = (E(.117,2.58,.028,.0031,-.291)+.73*E(.122,2.59,.029,.0036,.08))
    pad = E(.101,2.553,.027,.015,.41)
    eyeline = g(level,.0061)*orbit
    aperture = .00378 if press else .00243 if call else .00187
    lid = mul(xyz(
        -.0033*s*cheek-.0039*s*side-.0017*s*pad,
        .0036*upper_lid-.0023*lower_lid+.00244*groove+
        .0039*cheek-.0046*side+.00144*crow+.0025*eyeline,
        aperture*upper_lid-.00176*lower_lid+.00168*cheek),front)
    # The folds originate in two lateral anchors. Shape the cheek on
    # the OUTSIDE of the crease and roll the muzzle on the inside.
    cut = H._smooth_curve(z,[2.425,2.45,2.475,2.496,2.521,2.534,2.553],
                           [.104,.095,.087,.077,.058,.046,.039])
    f = a-cut+.0014*cloud+.0015*s
    w = g(z-2.497,.055)*gate(a,.04,.062)
    trench = g(f,.0063)*w
    outer = g(f-.012,.014)*w
    inner = g(f+.011,.013)*w
    jaw = E(.119,2.431,.044,.052,.274)
    pillar = E(.063,2.421,.035,.043,-.574)
    corner = E(.091,2.442,.019,.025,.126)
    muzzle = mul(xyz(-s*(.0056*jaw+.0018*outer+.0054*corner),
               .00244*trench-.0038*outer-.0039*inner-.0117*corner-
               .0069*pillar-.00332*jaw,-.0029*inner+.00264*pillar),front)
    delta = nasal+forehead+lid+muzzle
    delta = mul(delta,np.minimum(1.,.0264/np.maximum(np.linalg.norm(delta,axis=1),1.e-9)))
    _key(p,'64  septal arch, valve and folded eyelid',delta,limit=.027)
    c = read(p,H.COLOUR)
    c = mix(c,(.073,.086,.047),.63*mask)
    c = mix(c,(.014,.015,.009),.577*hole*mask)
    c = mix(c,(.048,.054,.034),.39*sat(lower_lid+upper_lid)*front)
    beard = E(.027,2.493,.061,.036)+.93*E(.103,2.459,.051,.069)
    c = mul(c,1.+front*(.11*tip+.13*ala+.16*columella+.18*base_wing-
            .12*furrow-.14*trench+.134*outer-.17*groove-.17*sat(beard)+
            .104*cloud+.064*_field(x,y,z,.0033,328)))
    _surface(p,c,read(p,H.SHEEN)+front*(.19*tip+.152*hood+.163*beard),
             read(p,H.RELIEF)+front*(.15*beard+.127*outer+.083*mask))
    _roots(p,read(p,'Titan / jaw roots')+sat(beard*front)*.67)
    return delta


def _commissure(group):
    # Register both banks to the real lip sections at the two fullest
    # jaw poses. The skull skin meets the rolled bevel without a static,
    # protruding tube, while the older hollow interior can still recede.
    p,lip = group.get('face skin'),group.get('lip rail')
    if p is None or lip is None or p.take not in CRY or lip.n!=2020:
        return
    x,y,z = p.v.T
    a,s = abs(x),np.sign(x)
    axis = 2.459-.0125*(x/.081)**2+.001*sin(x*95.)
    u,v = x/.0868,(z-axis)/.0153
    radius = (abs(u)**2.41+abs(v)**2.08)**.5
    w = gate(radius,.72,1.096)*gate(radius,2.15,1.18)*gate(y,-.166,-.244)
    near = (w>.001)
    if not np.any(near):
        return
    # Arc coordinates are rest-space coordinates around the original
    # aperture, not angles from a camera. Interpolate the actual rails.
    X = _sample(p)
    lip_rings = _sample(lip).reshape(2,101,10,3)
    q = lip_rings.mean(axis=2)
    width = .5*(q[:,:,0].max()-q[:,:,0].min())
    center = .5*(q[:,:,0].max()+q[:,:,0].min())
    t = np.clip(u/np.maximum(.03,radius)**.834,-1.,1.)
    target = t*width+center
    def strip(row):
        seq = q[row]
        seq = seq[np.argsort(seq[:,0])]
        return xyz(*(np.interp(target,seq[:,0],coord) for coord in seq.T))
    join = gate(v,-.137,.137)
    top,low = strip(0),strip(1)
    anchor = mul(top,join)+mul(low,1.-join)
    side = gate(abs(t),.61,.97)
    # The lower edge has a thicker, softer connection to the chin. Depth
    # falls away rapidly through the inner ring, not outside the lip.
    outward = (.0062+.0197*(radius-1.205))*(1.+.57*side)
    outside = np.maximum(0.,radius-1.27)
    sit = .0029+.0021*(1.-join)-.0031*side
    bow = (.048*g(radius-.66,.241)+.025*outside*outside-
           .0013*g(radius-1.32,.25)+.00057*sin(177.*x))
    guide = anchor+xyz(t*outward,bow-sit,np.clip(v,-1.,1.)*outward)
    ease = sat(.99-.45*outside)
    delta = guide-X
    delta[:,0] = np.clip(delta[:,0],-.009,.009)*(.26+.51*side)
    delta[:,1] = np.clip(delta[:,1],-.032,.021)*(.69+.19*side)
    delta[:,2] = np.clip(delta[:,2],-.009,.009)*(.36+.33*side)
    d = mul(delta,w*ease)
    # The timing belongs to the native jaw track, including its holds and
    # recoveries. The wall scene only reaches a little over half aperture.
    lo,hi = CRY[p.take][0][0],CRY[p.take][-1][0]
    jaw = H._keys_for(p.o.data.shape_keys,'mandibular opening',lo,hi)
    if jaw:
        full = .513 if p.take=='Lattice' else 1.
        track = [(k,float(sat((v-.08)/(full-.08)))) for k,v in jaw]
    else:
        track = CRY[p.take]
    _key(p,'65  loaded upper lip and turned commissure',d,track,.033)
    p.o.data.update()
    p.audit['lip_contact'] = dict(points=int(np.sum(near)),timings=len(track),
                              opening_width_mm=round(float(width)*2000.,2),
                              max_correction_mm=round(float(np.linalg.norm(d,axis=1).max())*1000.,2))


def _orbit_roll(p,P):
    """An anti-pinching pass on the close-range knitted brow. The painted
    inset was already removed; reflow the mesh itself in tissue coordinates.
    Do not join disconnected eye loops, lash inserts or mucosal rails.
    """
    x,y,z = p.v.T
    a,s = abs(x),np.sign(x)
    front = gate(y,-.111,-.226)
    near = gate(x,.028,-.055) if p.take=='Lattice' else np.ones_like(x)
    brow = g(a-.061,.073)*g(z-2.635-.139*(a-.077),.041)
    center = g(x-.003*sin((z-2.62)*37.),.023)*g(z-2.641,.051)
    bridge = g(a-.028,.026)*g(z-2.613,.021)
    stripe = g(z-2.652-.334*(a-.023),.021)*g(a-.057,.054)
    temple = g(a-.116,.041)*g(z-2.627,.044)
    outer = g(a-.134,.036)*g(z-2.603,.038)
    cheek = g(a-.097,.057)*g(z-2.535,.061)
    gash = g(a-.058+.725*(z-2.514),.022)*g(z-2.506,.043)
    alar = g(a-.043,.014)*g(z-2.535-.318*(a-.043),.016)
    muzzle = g(a-.062,.039)*g(z-2.493,.034)
    chin = g(x,.084)*g(z-2.406,.028)
    gap = g(z-2.592-.151*(a-.068),.016)*g(a-.066,.044)
    mouth = gate((x/.094)**2+(abs(z-2.459+.012*(x/.082)**2)/.029)**2,
                 2.017,.897)
    nose = g(x,.046)*g(z-2.544,.034)
    safe = front*(1.-sat(1.58*gap))*(1.-mouth)*(1.-.915*nose)*gate(z,2.337,2.411)
    low,hi = _smooth_live(p,P,safe)
    areas = sat(.71*brow+1.34*center+.73*stripe+.82*temple+.71*outer+
                .49*cheek+1.12*gash+.67*muzzle+.64*alar+.34*chin)
    fair = mul(.58*hi+.353*low,safe*areas)
    fair[:,[0,2]] *= .63
    skin = _field(x,y,z,.01362,419)
    # A rising eyebrow following the orbital rim, filled in toward the temple,
    # and a short medial pinch distinct from the older continuous furrow.
    fold = g(z-2.604-.286*(a-.061)-.0016*sin(63.*x),.0098)*g(a-.082,.052)
    arch = g(z-2.623-.219*(a-.048)+.67*(a-.048)**2,.014)*g(a-.083,.044)
    pin = g(a-.017+.007*cos(z*35.+1.721*s),.0071)*g(z-2.642,.038)
    rise = g(a-.061,.051)*g(z-2.563-.08*(a-.069),.023)
    fan = g(a-.125,.057)*g(z-2.577-.229*(a-.109),.031)
    cheek_pad = g(a-.113,.036)*g(z-2.528-.17*(a-.11),.043)
    lift = g(a-.079,.049)*g(z-2.494+.19*(a-.085),.041)
    repose = .76+.32*near
    dx = -.0033*s*temple-.0027*s*outer+.0021*s*bridge-.00138*s*cheek
    dy = (.0051*brow-.0013*center+.0029*pin+.0022*temple+.0034*outer-
          .0023*fold+.0037*arch-.00241*rise-.00196*fan-.0022*cheek_pad-
          .0031*gash-.0028*lift-.0041*alar-.00045*skin*areas)
    dz = -.0025*center-.0039*temple-.0011*brow-.0026*bridge+.0011*rise+.0017*alar
    d = fair+mul(xyz(dx,dy,dz),safe*repose)
    d = mul(d,np.minimum(1.,.013/np.maximum(1.e-8,np.linalg.norm(d,axis=1))))
    _key(p,'66  bend the brow into the temporal plane',d,limit=.014)
    colour = read(p,H.COLOUR)
    c = mix(colour,(.031,.037,.023),sat(.32*arch+.24*fold)*front)
    c = mix(c,(.07,.068,.044),sat(.16*rise+.11*lift+.23*muzzle)*front)
    c = mul(c,1.+front*(.071*outer+.063*fan-.091*pin+.11*center+.057*skin))
    _surface(p,c,read(p,H.SHEEN)+front*(.11*rise+.069*fan+.13*cheek_pad),
        read(p,H.RELIEF)+front*(.141*cheek+.117*temple+.08*muzzle))
    return d


def _live_finish(p):
    x,y,z = p.v.T
    s,a = np.sign(x),abs(x)
    def E(u,h,w,b,k=0.):
        return ellipse(a,z,u,h,w,b,k)
    lab = p.label
    if lab in {'beard','brow'}:
        _follow(p)
        if lab=='beard' and not p.n%6:
            v = _sample(p).reshape(-1,2,3,3)
            mid = v.mean(axis=2,keepdims=True)
            base = mid[:,:1]
            # Eliminate the conspicuous black triangular shards. Individual
            # shafts remain, cut short and finer at the dry temple edge.
            x0 = abs(base[:,:,:,0:1])
            side = gate(x0,.063,.134)
            narrower = (mid-v)*(.672-.107*side)
            cut = (base-mid)*(.61-.249*side)
            press = np.asarray((0.,.00034,.00003),'f')
            _key(p,'52  clipped salt and pepper scruff',(narrower+cut+press).reshape(-1,3),limit=.0042)
            c = read(p,H.COLOUR)
            n = _field(x,y,z,.00187,642)
            c = mix(c,(.048,.058,.042),.49+.23*n)
            if p.take=='Lattice':
                seed = np.random.default_rng(3410)
                side = gate(a,.091,.142)
                coarse = np.repeat(seed.uniform(0.,1.,len(v))>.71,6)
                c = mix(c,(.141,.143,.113),side*(.18+.61*coarse))
            _surface(p,c)
        if lab=='brow' and not p.n%35:
            q = p.v.reshape(-1,7,5,3)
            t = np.linspace(0.,1.,7,dtype='f')[None,:,None,None]
            rng = np.random.default_rng(2391)
            scatter = rng.uniform(-.0043,.0043,(len(q),1,1,1))
            spread = np.zeros_like(q)
            spread[:,:,:,2:3] = scatter*(.37+.79*t)-.0024*t
            spread[:,:,:,1:2] = .00076-.0014*t
            _key(p,'53  broken eyebrow fan',spread.reshape(-1,3),limit=.0066)
        return
    if lab=='fold':
        # The prop builder inserted a dark ellipsoid in each naris and
        # two separate black tubes on either side of the scored face.
        # The new sculpt carries its own relief. Sink the old dark inserts
        # behind the mobile face instead of letting them draw opaque lines.
        nostril = (a<.0515)&(z<2.558)&(z>2.508)
        dy = np.where(nostril,.0541,.0281)
        _key(p,'54  occluded recess pieces',xyz(0.,dy,0.),limit=.056)
        return
    if lab in ('white','iris','pupil','limbus','lower_lid','lash'):
        _socket(p)
        return
    if lab in ('lip','cavity','teeth'):
        _oral_finish(p)
        return
    if lab!='head':
        return
    P = _sample(p)
    front = gate(y,-.103,-.217)
    near = gate(x,.018,-.035)
    axis = 2.592+.151*(a-.068)
    eye = g(a-.068,.046)*g(z-axis,.018)
    socket = E(.064,2.591,.052,.026,.151)
    guard = 1.-sat(eye*1.38)
    jaw_axis = 2.459-.0125*(x/.081)**2+.001*sin(x*95.)
    gap = .0123*sat(1.-(x/.081)**2)**.68+.00108
    hole = gate((a/.0868)**2.41+(abs(z-jaw_axis)/.0153)**2.08,1.716,.961)
    visible = front*gate(z,2.819,2.731)
    nasal = E(.0,2.543,.061,.039)
    bridge = E(.0,2.582,.025,.041)
    safe = visible*(1.-sat(eye*1.07))*(1.-hole)
    small,wide = _smooth_live(p,P,safe)
    # Broad frontal pad and two lateral ramps, not two spheres bisected
    # by one rigid black cut. The asymmetric glabellar groove has breadth.
    median = g(x-.0027*sin(58.*z),.0112)*g(z-2.646,.042)
    frontalis = E(.043,2.659,.081,.054,.18)
    brow = E(.078,2.625,.061,.029,.13)
    crown = E(.095,2.636,.047,.022,.136)
    wing = E(.110,2.617,.042,.027,.092)
    knit = E(.025,2.644,.024,.035,.7)
    base = E(.064,2.609,.041,.013,.144)
    socket_roll = E(.072,2.571,.049,.018,.151)
    canthus = E(.117,2.593,.023,.018,.153)
    cheek = E(.117,2.535,.054,.058,.218)
    cheek_pad = E(.103,2.494,.038,.043,.37)
    fold = H.curve(z,[2.436,2.461,2.484,2.503,2.526,2.535,2.557],
                   [.105,.089,.086,.079,.059,.042,.037])
    nasolabial = g(a-fold,.018)*g(z-2.493,.061)
    chin = E(.025,2.394,.078,.046,.18)
    jowl = E(.099,2.419,.042,.064,.12)
    middle = E(.0,2.398,.018,.061)
    mouth = g(z-jaw_axis,.027)*g(x,.107)
    old_stripe = E(.04,2.676,.035,.008,.582)+.77*E(.068,2.685,.038,.007,.011)
    smooth = sat(.71*frontalis+.95*median+.74*old_stripe+.43*crown+
                 .44*wing+.53*cheek+.38*socket_roll+.97*nasolabial+.41*chin+
                 .85*middle+.53*jowl+.36*mouth)
    # Fairing is localized to the sculpted face. Leave the nose cartilage,
    # the perimeter of the mouth and the upper web anchor independent.
    fade = safe*guard*(1.-.89*nasal)
    d = mul(.69*wide+.42*small,fade*smooth)
    d[:,[0,2]] *= .49
    # A rounded pyramidal bridge. Flatten the cutout vertically, roll the
    # cartilaginous wing down across the old capsule and taper the recess.
    lobe = E(.013,2.542,.027,.020,-.149)
    alar = E(.038,2.538,.02,.018,-.16)
    septum = E(.003,2.526,.014,.014,-.02)
    r = a-.0262
    floor = z-2.529-.137*r
    recess = g(r,.0148)*g(floor,.0079)
    slit = g(r,.012)*g(floor+.0013,.0041)
    peak = E(.005,2.550,.021,.013)
    dome = E(.008,2.543,.026,.024)
    wall = E(.052,2.526,.017,.033,-.184)
    cheekbone = E(.107,2.544,.038,.035,.24)
    upper = g(z-jaw_axis-gap-.0078,.013)*g(x,.068)
    lower = g(z-jaw_axis+gap+.0096,.0161)*g(x,.077)
    corner = E(.083,2.447,.025,.022,.17)
    n = _field(x,y,z,.0127,2487)
    flatten = -.43*floor*recess
    flare = (.0041*alar-.00171*peak+.094*r*recess+.00174*wall)
    dx = s*(flare+.0047*cheek_pad-.0041*jowl-.0021*base)
    dx -= .0021*dome
    # One small, physical nostril shadow; the old black insert is buried.
    dy = (.0056*crown-.0068*wing-.0053*frontalis-.0047*median-.0029*knit-
          .0037*socket_roll-.0031*canthus+.00176*base-.0076*nasolabial-
          .0037*cheek_pad-.0027*cheekbone-.0084*middle-.0036*chin-
          .0047*bridge-.0051*lobe-.0054*alar-.0042*septum-.0029*recess+
          .0022*slit-.0037*wall-.0037*corner-.00059*n*cheek)
    dz = flatten-.0047*alar-.0008*septum+.0012*lobe+.0033*peak-.0013*wall
    dz += -.0036*wing-.00086*brow-.0034*base+.0016*cheekbone+.0034*chin
    # The existing roar tunnel must remain hollow. Flesh moves out around
    # the entire lower rim, taking up the crease behind the old lip tube.
    dy -= .0058*upper+.0118*lower
    dz += .0019*upper-.0016*lower
    fix = mul(xyz(dx,dy,dz),safe*guard)
    d += fix
    # Reduce the orphaned stalk in the old ear. The new folded outer ear
    # shares this model's skinned space and overlaps the recessed attachment.
    ear = gate(a,.143,.172)*g(y+.081,.074)*g(z-2.565,.076)
    d += xyz(-.0163*s*ear,.0026*ear,-.0018*ear)
    # Saturate extreme irregularities locally rather than scaling the entire
    # field by a single vertex deep inside the mouth.
    d = mul(d,np.minimum(1.,.0181/np.maximum(1.e-9,np.linalg.norm(d,axis=1))))
    _key(p,'55  malar roll, ear seat and fleshy nasal tip',d,limit=.019)
    p.group['face skin'] = p
    c = read(p,H.COLOUR)
    sideburn = gate(a,.089,.127)*g(z-2.485,.09)
    dark = E(.083,2.595,.065,.024,.159)
    c = mix(c,(.067,.079,.046),front*sat(.47*nasolabial+.22*median+.16*upper+.19*lower))
    c = mix(c,(.040,.045,.028),front*sat(.24*base+.21*wing+.34*slit+.22*sideburn))
    c = mul(c,1.+front*(.17*wing-.15*dark+.094*cheekbone+.12*median+
                          .099*frontalis+.143*nasolabial+.181*middle-.21*recess-.19*slit-
                          .117*upper-.09*lower+.071*n+.083*sideburn))
    # Brow shadow is a diffuse falloff with a few cut roots, not painted
    # black strokes. Add fresher sweat over the cheek and short beard.
    shaft = g(z-2.618-.139*(a-.064)-.002*sin(56.*x),.012)*g(a-.083,.048)
    c = mix(c,(.022,.026,.018),.44*shaft*front)
    moisture = .21*cheekbone+.23*alar+.29*wall+.29*chin+.24*frontalis+.23*sideburn
    _surface(p,c,read(p,H.SHEEN)+front*moisture,
             read(p,H.RELIEF)+front*(.159*sideburn+.118*cheek+.11*frontalis))
    prior = read(p,'Titan / jaw roots')
    if prior is not None:
        _roots(p,prior+.72*shaft*front+.77*sideburn*front)
    wet = read(p,H.SALT)
    if wet is not None:
        write(p,H.SALT,wet+front*(.37*moisture+.19*cheek+.48*sideburn))
    contour = _relief_live(p,P+d)
    if p.take in {'Lattice','Corridor','Arrival','Collision','Hammer','Pressure'}:
        contour += _orbit_roll(p,P+d+contour)
    _register(p,d+contour,(front>.12)&(z>2.355)&(z<2.745))
    _ears(p)


def _socket(p):
    x,y,z = p.v.T
    a,s = abs(x),np.sign(x)
    center = 2.592+.151*(a-.068)
    angle = z-center
    tag = p.label
    # The pupil rolls on the same corneal cap as the limbal ring.
    if tag in {'iris','pupil','limbus'}:
        x0 = s*.0685-.0036
        u = x-x0
        v = z-2.5915
        radius = .0048 if tag=='pupil' else .0091 if tag=='iris' else .0104
        f = sat(np.hypot(u,v)/radius)
        gain = .189 if tag=='pupil' else -.004
        if p.take=='Lattice':
            gain -= .106
        dx = gain*u+(-.0038 if p.take=='Lattice' else .0018 if p.take=='Corridor' else .00031)
        dz = gain*v-(.00021 if p.take=='Lattice' else .00124)
        dy = dx*s*(.33+.018*(a-.067)/.036**2)-.00081-.00043*(1.-f*f)
        _key(p,'56  dark iris under the tarsal fold',xyz(dx,dy,dz),limit=.0071)
        c = read(p,H.COLOUR)
        if tag=='iris':
            c = mix(c,(.036,.026,.014),.34)
            c = mul(c,.211+.087*g(f-.591,.179))
        elif tag=='limbus':
            c = c*.48
        _surface(p,c)
        return
    move = 1.
    if tag=='lower_lid' and p.n==2*8*72:
        move = np.tile(np.repeat([1.,.88,.701,.531,.332,.16,.044,0.],72),2)
    upper = gate(angle,-.002,.009)
    sight = g(a-.069,.027)
    dx = -.042*s*(a-.068)*move
    dy = (.00108+.00148*upper-.00069*sight)*move
    up = .0051 if p.take=='Lattice' else .00209
    dz = (sight*(up*upper-.00126*(1.-upper))-.00104)*move
    if tag in {'lower_lid','lash','white'}:
        dz -= .0023*gate(a,.074,.108)*move
        dy -= .00096*gate(a,.067,.098)*move
    if tag=='lower_lid':
        dy -= .00239*g(angle+.016,.011)*sight
    if tag=='lash' and p.n%6==0:
        q = p.v.reshape(-1,6,3)
        radial = (q-q.mean(1,keepdims=True)).reshape(-1,3)
        dx -= .48*radial[:,0]
        dy -= .48*radial[:,1]
        dz -= .48*radial[:,2]
    _key(p,'57  horizontal aperture and curved waterline',xyz(dx,dy,dz),limit=.0044)
    c = read(p,H.COLOUR)
    if tag=='white':
        # Just a sliver of warm sclera below the shadow of the brow.
        c = mix(c,(.057,.045,.039),.41*gate(abs(a-.067),.006,.029))
        c = mul(c,(.492 if p.take=='Corridor' else .806)-.279*upper)
        if p.take=='Lattice':
            c = mix(c,(.177,.096,.074),.34*gate(a,.079,.04))
    if tag=='lower_lid':
        c = mix(c,(.061,.052,.033),.41*g(angle+.012,.007))
        c = mul(c,.79+.19*gate(abs(angle),.007,.024))
    _surface(p,c)


def _oral_finish(p):
    x,y,z = p.v.T
    a,s = abs(x),np.sign(x)
    if p.label=='lip' and p.n==2020:
        # The two radius profiles are different. Tuck the external bulge
        # back into the cheek and keep the wet interior in contact.
        p.group['lip rail'] = p
        q = _sample(p).reshape(2,101,10,3)
        center = q.mean(axis=2,keepdims=True)
        normal = q-center
        t = np.linspace(-1.,1.,101,dtype='f')[None,:,None]
        side = gate(abs(t),.44,.99)
        lower = np.arange(2,dtype='f')[:,None,None]
        front = np.maximum(0.,-normal[:,:,:,1])
        tuck = -normal*(.154+.11*side+.039*lower)[...,None]
        tuck[:,:,:,1] += .0057+.00049*side-.00073*lower+.106*front
        tuck[:,:,:,2] += .00153-.00137*lower-.00074*side
        _key(p,'58  lip roll meets cheek',tuck.reshape(-1,3),limit=.0085)
        c = read(p,H.COLOUR)
        c = mix(c,(.045,.051,.031),.73)
        c = mul(c,.83+.174*_field(x,y,z,.0054,615))
        _surface(p,c,read(p,H.SHEEN)*.82+.13)
    if p.label=='cavity' and p.n==1770:
        fix = xyz(-.038*x,.00465+.0031*gate(a,.049,.078),.00072)
        _key(p,'59  rear buccal turn',fix,limit=.009)
        _surface(p,read(p,H.COLOUR)*np.asarray([.32,.56,.58],'f'))
    if p.label=='teeth' and p.n==3200:
        q = p.v.reshape(16,200,3)
        u = q[:,:,0]-q[:,:,0].mean(axis=1,keepdims=True)
        h = q[:,:,2]
        row = np.arange(16)[:,None]
        lower = row%2==0
        v = (h-h.min(axis=1,keepdims=True))/np.maximum(.0001,np.ptp(h,axis=1,keepdims=True))
        tip = np.where(lower,v,1.-v)
        edge = gate(tip,.069,.987)
        # Tighter proximal contacts and a heavier upper arch. These small
        # dimensional changes are confined to the part visible below gum.
        delta = xyz(.083*u*edge, -.00092*edge, np.where(lower,.00122,-.00221)*edge)
        _key(p,'60  squarer incisor contact',delta.reshape(-1,3),limit=.0034)
        if p.take=='Lattice':
            clench = xyz(.018*u,-.00091*edge,np.where(lower,.00328,-.00128)*edge)
            edge_d = xyz(.084*u,-.00041*edge,np.where(lower,.00061,-.00059)*edge)
            _key(p,'68  enamel tangent',edge_d.reshape(-1,3),limit=.0015)
            _key(p,'61  clench before the release',clench.reshape(-1,3),
                 [(1601,0.),(1695,.11),(1706,.73),(1714,1.),(1718,.79),
                  (1817,.53),(1823,.57),(1828,0.),(1894,0.)],.0035)
        if p.take=='Corridor':
            _surface(p,read(p,H.COLOUR)*np.asarray([.77,.804,.815],'f'))


def _ears(p):
    """Closed pinnae with an actual deep concha, forked antihelix and
    fleshy lobule. The medial wall is buried under the original auricle."""
    src = p.o
    rig = next((m.object for m in src.modifiers if m.type=='ARMATURE' and m.object),None)
    if rig is None or not src.users_collection or any(c.library for c in src.users_collection):
        return
    angular = 96
    radial = np.r_[np.linspace(.002,1.,54),np.linspace(.956,.002,17)]
    r,t = np.meshgrid(radial,np.linspace(0.,math.tau,angular,endpoint=False),indexing='ij')
    back = np.broadcast_to(np.arange(len(radial))[:,None]>=54,r.shape)
    body = []
    polys = []
    tones = []
    oil = []
    for idx,s in enumerate((-1.,1.)):
        # Local anterior and cranial axes. A swept top rim and narrower
        # lower lobe distinguish the helix from a simple concentric tube.
        a = r*cos(t)
        b = r*sin(t)
        u = a*(1.+.171*b)-.145*b+.089*g(b+.753,.187)
        v = b+.096*a-.068*g(a-.66,.39)*g(b+.27,.36)
        wav = .0061*sin(7.*t+.57*s)+.0113*sin(3.*t-1.34)
        rim = g(r-.836+wav,.121)*(.91+.16*g(b-.44,.51))*(1.-.69*g(a-.79,.25)*g(b,.25))
        trough = g(r-.654+.71*wav,.092)*gate(b,-.68,-.27)
        anti = g(u+.271-.28*v-.63*v*v,.132)*g(v-.032,.561)
        fork = g(v-.348-.37*(u+.052),.091)*g(u-.068,.331)
        ridge = g(v-.367+.188*(u-.308),.103)*g(u-.378,.276)
        tragus = g(u-.536,.135)*g(v+.13,.234)
        antitragus = g(u-.094,.214)*g(v+.451,.13)
        notch = g(u-.298,.109)*g(v+.351,.139)
        lobe = g(u-.191,.406)*g(v+.688,.213)
        concha = g(u-.134,.311)*g(v+.037,.339)
        canal = g(u-.237,.154)*g(v+.126,.151)
        cartilage = .47*anti+.61*rim+.29*fork+.44*ridge+.46*tragus+.33*antitragus
        depth = (.0156+.0108*rim-.0056*trough+.0118*anti+.0071*fork+
                 .0068*ridge+.0107*tragus+.0069*antitragus-.0054*notch+
                 .0068*lobe-.0084*concha-.0095*canal)
        depth += .0012*(s*.28+sin(3.22*u+1.78*v))
        depth *= 1.-gate(r,.892,1.)*.868
        depth = np.where(back,-.0163*np.sqrt(np.maximum(.001,1.-r*r)),depth)
        across = .0417*u+.0031
        x = s*(.1579+.814*depth-.581*across)
        y = -.0839-.581*depth-.814*across
        z = 2.5608+(.0618+.00109*s)*v-.0019*u
        V = xyz(x,y,z).reshape(-1,3)
        body.append(V)
        grid = np.arange(r.size,dtype='i').reshape(r.shape)+idx*r.size
        nxt = np.roll(grid,-1,axis=1)
        Q = np.stack([grid[:-1],grid[1:],nxt[1:],nxt[:-1]],axis=2).reshape(-1,4)
        if s>0:
            Q = Q[:,::-1]
        polys.extend(Q.tolist())
        # Two tiny terminal faces close the radial skin without any seam.
        polys.append((grid[0,::-1] if s<0 else grid[0]).tolist())
        polys.append((grid[-1] if s<0 else grid[-1,::-1]).tolist())
        shade = sat(.35*trough+.54*concha+.63*canal+.24*notch+.17*back)
        c = mix(H.col(len(V),(.074,.097,.055)),(.104,.087,.051),(.34*lobe+.25*cartilage).ravel())
        c = mix(c,(.0081,.0094,.0059),shade.ravel())
        n = _field(*V.T,.00517,277)
        tones.append(mul(c,(.94+.16*cartilage.ravel()+.109*n)))
        oil.append((.391+.212*cartilage-.159*shade).ravel()+.16*n)
    V = np.concatenate(body)
    me = bpy.data.meshes.new('Titan  /  bilateral auricular cartilage')
    me.from_pydata(V.tolist(),[],polys)
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
    me.materials.append(src.data.materials[0])
    me.update(calc_edges=True)
    child = bpy.data.objects.new(me.name,me)
    child.parent = src.parent
    child.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    child.matrix_basis = src.matrix_basis.copy()
    child.vertex_groups.new(name='Head').add(list(range(len(V))),1.,'REPLACE')
    mod = child.modifiers.new('One bone / auricle','ARMATURE')
    mod.object = rig
    mod.use_deform_preserve_volume = True
    child[STAMP] = 'Cartilage'
    me[STAMP] = 'Cartilage'
    for coll in src.users_collection:
        coll.objects.link(child)
    P = H.Paint(child,'live','ear','face',V)
    P.c = np.concatenate(tones)
    P.oil = np.concatenate(oil)
    P.prime = bool(me.materials[0].get(H.PRIME))
    P.relief = .393
    P.salt = .208
    P.thin = .39
    P.transfer()
    p.audit['pinnae'] = {'count':2,'vertices':int(len(V)),'polygons':int(len(polys))}


def _valve(p,x,h,d,front,top,low):
    """Roll the alar wall under the raised tip toward a recessed, irregular
    nasovestibular pocket. Both banks are made from the existing head loft.
    The wet relief is a skin attribute, not a reflection painted on the face.
    """
    def E(a,b,r,w,k=0.):
        return ellipse(x,h,a,b,r,w,k)
    grain = _field(x,h,d,4.26,1339)
    cloud = _field(x,h,d,11.7,2843)
    chamber = np.zeros_like(x)
    rim = np.zeros_like(x)
    wall = np.zeros_like(x)
    underside = np.zeros_like(x)
    ladder = np.zeros_like(x)
    spread = np.zeros_like(x)
    for i,(cx,cy,width,height,slope) in enumerate(((454.7,235.9,17.4,6.92,.316),
                                                    (537.1,238.3,13.8,6.3,-.261))):
        side = -1. if i==0 else 1.
        u = (x-cx)/width
        # Outer bank sweeps lower and is the wider of the two turns.
        center = cy+slope*(x-cx)+2.37*u*u+.39*cloud
        v = (h-center)/height
        radius = (u+.083*slope*v)**2+(v*(1.-.105*side*np.clip(u,-1.,1.)))**2
        pocket = np.exp(-.713*radius**1.63)
        arch = g(np.sqrt(radius)-1.36,.423)*gate(v,.72,-.46)
        illum = E(cx+side*6.,cy-13.,width*1.32,13.7,slope*.74)
        outer = E(cx+side*13.,cy-14.3,15.5,19.1,.211*side)
        bridge = E(cx+side*20.,cy-3.1,16.1,11.6,-.36*side)
        base = E(cx+side*4.,cy+6.1,width*1.31,6.9,slope*.69)
        cut = E(cx+side*28.,cy-8.6,7.2,18.8,.412*side)
        chamber += pocket
        rim += arch
        wall += .81*illum+.72*outer+.28*bridge
        underside += base
        ladder += cut
        spread += side*(3.94*outer+2.83*bridge+1.83*illum+1.37*pocket)
    support = E(495.,237.,17.8,17.3,.013)
    phil = E(488.,267.,26.,13.1,.094)
    tip = E(498.,218.,28.,23.,.116)
    taper = E(495.,249.,31.,9.3,.127)
    snoot = E(493.,227.,67.,42.,.061)
    brow = E(404.,111.,59.,18.,.13)+E(584.,125.,56.,17.,.066)
    orbit = E(385.,129.,65.,8.,.16)+E(581.,149.,53.,7.,.12)
    canthus = E(411.,159.,44.,14.,.119)+E(593.,179.,43.,11.,.133)
    under = E(388.,164.,57.,10.3,.115)+E(583.,181.,39.,9.3,.086)
    lip = g(x-474.,111.)
    upper = g(h-top+7.2,9.6)*lip
    lower = g(h-low-11.8,14.6)*lip
    crest = g(h-low-5.1,6.84)*lip
    cupid = g(h-top+11.7,10.7)*g(x-483.,49.)
    vermilion = sat(.91*lower+.65*upper+.63*crest)
    ripple = sin(.536*x-.043*h+1.82*cloud)+.617*sin(.237*x+.134*h+1.14*grain)
    # Lift the raised brow slightly out of the moving eyelid. Give the bag
    # below that opening enough volume to carry the little wet line.
    dh = (2.73*tip+3.82*support+1.54*taper-1.71*wall-.74*rim-
          3.59*brow-1.91*orbit+.87*under+1.74*lower+.61*upper+.87*cupid)
    if p.take=='Resolve':
        dh += 1.77*upper-1.07*lower
    depth = (10.65*wall+5.61*rim-26.7*chamber-4.45*underside-5.79*ladder+
             8.46*support+3.15*tip-6.12*taper-3.19*phil+1.31*cloud*snoot+
             4.71*lower+1.48*upper+1.81*crest+.73*ripple*vermilion-
             4.02*brow-2.47*orbit+4.43*under+1.64*canthus)
    dx = spread-1.51*support+.017*(x-471.)*lower
    correction = mul(_volume(dx,dh,depth),front)
    # Lower water line follows the asymmetric curve of each lid. It is
    # widest medially, interrupted by tiny dry breaks at its outer edge.
    tear = np.zeros_like(x)
    for i,span in enumerate((49.,44.)):
        if not i:
            t = [318,342,357,375,390,410,421,435,451]
            rr = [143,144,147,150.6,151.9,151,149.5,148,149]
        else:
            t = [530,543,554,570,584,599,613,627,641]
            rr = [160,161,163,166.1,168.6,170.4,170.7,170,172]
        k = H._smooth_curve(x,t,rr)
        u = x-(581.3 if i else 388.)
        tear += (g(h-k-1.62+.34*grain,3.62)+.36*g(h-k-6.9+.88*cloud,5.83))*g(u,span)
    wet = sat((.72*crest+.536*lower+.372*upper+.108*cupid+.91*tear+
               .21*under+.24*canthus+.27*wall+.147*tip+.14*rim+.17*brow)*
              (1.+.19*grain+.086*ripple))
    wet *= front*(1.-sat(chamber))
    dark = sat(chamber*.996+.23*underside+.21*taper+.08*phil)*front
    _point_attribute(p,'Titan / saline edge','FLOAT',wet)
    _point_attribute(p,'Titan / nasal recess','FLOAT',dark)
    p.audit['valve'] = {'recess':int(np.sum(dark>.56)),'tear':int(np.sum(tear*front>.46)),
                        'sheen':int(np.sum(wet>.36))}
    return correction,wet,dark


def _portrait_finish(p):
    lab = p.label
    if lab in {'brow','beard','tear','lashes'}:
        _follow(p)
        if lab=='brow':
            x,h,d = _anatomical(p)
            eye = gate(x,519.,566.)
            c = read(p,H.COLOUR)
            _surface(p,mul(c,(.68+.18*eye)))
            if p.n%3==0:
                q = p.v.reshape(-1,3,3)
                _key(p,'62  feather brow tips',(.29*(q.mean(1,keepdims=True)-q)).reshape(-1,3),
                     limit=.003)
        return
    if lab!='portrait':
        return
    x,h,d = _anatomical(p)
    face = gate(d,28.,135.)
    prime = p.take in ('Snarl','Resolve')
    resolve = p.take=='Resolve'
    def E(u,v,w,r,t=0.):
        return ellipse(x,h,u,v,w,r,t)
    from pore import _mouth
    upper,lower = _mouth(x)
    oral = gate(x,327.,378.)*gate(x,612.,558.)
    slit = gate(h,upper-3.2,upper+.71)*gate(h,lower+3.1,lower-.8)*oral
    open_eye = E(388,144,49,18,.107)+E(582,161,44,17,.134)
    eyes = 1.-sat(1.46*open_eye)
    live = face*eyes*(1.-slit)
    nose = E(497,213,63,48,.047)
    alae = E(447,221,33,22,.312)+E(546,227,24,21,-.224)
    phil = E(485,304,38,56,.04)
    upper_roll = g(h-upper+11.,17.)*oral
    under_roll = g(h-lower-12.,21.)*oral
    groove = E(466,440,88,13,.03)
    chin = E(467,463,113,56,.014)
    C = E(351,370,31,22,.049)+.98*E(585,369,28,22,-.026)
    left_jaw = E(280,361,87,101,-.54)
    right_jaw = E(603,357,72,94,.51)
    glabella = E(497,89,69,69,.028)
    blaze = E(411,99,86,43,.22)+.94*E(579,111,81,46,.11)
    upper_brow = E(405,72,91,57,.16)+E(600,85,71,48,.113)
    brow = E(408,113,79,24,.23)+.78*E(584,131,63,26,.119)
    outer = E(347,105,47,39,.13)+.89*E(632,128,48,37,.229)
    cheek = E(331,233,76,61,-.447)+.89*E(615,241,52,58,.241)
    pad = E(389,167,63,21,.14)+.87*E(582,186,51,22,.15)
    # The hero is a 414 x 487 tensor loft. Fair depth and the sculptor's
    # tangential offsets over actual neighbouring rings. Eye and oral cuts
    # are excluded from the average. Back vertices keep their old shape.
    P = _sample(p)
    px,ph,pd = 466.+250.*P[:,0],155.-250.*P[:,2],195.-250.*P[:,1]
    repair = np.zeros_like(P)
    if p.n%487==0 and 380<=p.n//487<=460:
        shape = (-1,487)
        region = np.zeros(p.n,'f')
        region.reshape(shape)[:,:393] = 1.
        weights = (live*region).reshape(shape)
        def avg(a,rx,ry):
            return _knit_grid(a.reshape(shape),weights,rx,ry).ravel()
        normal = avg(pd,7,9)-pd
        small = avg(pd,4,3)-pd
        # Smooth along the vermilion, not across the open lips, so the
        # embossed uniform vertical rails dissolve into soft striations.
        along = avg(pd,5,1)-pd
        cheeks = E(363,247,72,67,-.42)+E(587,270,51,87,.38)
        broad = sat(.94*glabella+.61*blaze+.47*outer+.39*chin+.37*cheeks+.32*pad)
        lips = sat(.92*upper_roll+1.11*under_roll)
        df = np.clip(normal,-19.,19.)*broad+.29*small*sat(cheek+blaze+chin)
        df += np.clip(along,-8.,8.)*lips*.94
        mix_x = avg(px-x,5,8)-(px-x)
        mix_y = avg(ph-h,6,7)-(ph-h)
        repair = mul(_volume(mix_x*broad*.71,mix_y*broad*.74,df),live*region)
    # Re-loft the old triangular nasal prism into a continuous cartilaginous
    # saddle. Measurements are in the original physical modelling intervals.
    # Both side walls and the active bridge ease into the untouched cheek.
    n = _field(x,h,d,9.7,3733)
    grain = _field(x,h,d,3.7,1028)
    bridge_x = H._smooth_curve(h,[106,147,179,201,221,241,258],[509,507,505,501,498,494,489])
    u = x-bridge_x
    radius = H._smooth_curve(h,[129,165,187,205,221,237,253,268],[31,31,39,48,49,42,29,22])
    thickness = H._smooth_curve(h,[127,151,176,192,206,219,230,239,248,256,269],
                                [24,33,46,52,58,60,52,39,24,9,0])
    ridge = np.exp(-np.abs(u/(1.039*radius))**2.23)*thickness
    apex = E(496,221,32,27,-.034)
    tip = E(497,219,28,25,.097)
    wing_l = E(448,223,24,22,-.189)
    wing_r = E(544,225,21,23,.21)
    septum = E(491,243,17,16,.052)
    root = E(503,169,39,51)
    nose_rim = np.zeros_like(x)
    nares = np.zeros_like(x)
    # Offset the apertures from the outer alar ends; a soft side rim and a
    # gently rounded columella prevent two symmetric black V-shaped slits.
    for cx,cy,rx,ry,k in ((457.,237.,15.,6.8,.174),(536.,240.,11.6,5.8,-.164)):
        a = (x-cx)/rx
        t = (h-cy-(x-cx)*k-1.36*a*a)/ry
        rad = a*a+t*t
        nares += np.exp(-.83*rad**1.29)
        nose_rim += g(np.sqrt(rad)-1.21,.379)*gate(t,.53,-.49)
    alar_gate = gate(abs(u),86.,50.)*gate(h,129.,178.)*gate(h,287.,243.)*live
    side_envelope = E(447,221,35,31,-.18)+E(543,228,30,31,.22)
    alar_gate = sat(alar_gate+.52*side_envelope*live)
    contour = (212.+16.*E(489,274,123,94,.141)+6.4*root-.043*(x-497.)+
               ridge+12.9*tip+9.1*apex+9.4*septum+31.*wing_l+27.8*wing_r+
               3.44*nose_rim-13.7*nares+.57*n+.247*grain)
    aim_x = x-3.52*apex-1.89*root+.088*(x-498.)*nose-2.1*wing_l+1.4*wing_r
    aim_h = h+4.64*apex+1.12*tip+4.39*wing_l+3.72*wing_r+2.86*septum
    nasal = _volume(np.clip(aim_x-px,-14.,14.),np.clip(aim_h-ph,-19.,19.),
                     np.clip(contour-pd,-38.,38.))
    repair = mul(repair,1.-alar_gate)+mul(nasal,alar_gate*.951)
    # A short eye-side bulge and a longer rising far cheek. The lip corners
    # turn upward together; the right retains a hint more residual tension.
    inner = E(454,106,29,39,.33)+E(541,123,27,31,-.172)
    join = g(x-495.+.133*(h-102.),14.)*g(h-104.,48.)
    knit = E(462,84,41,55,.28)+.89*E(535,98,36,48,-.06)
    line = g(h-129.-.00094*(x-504.)**2-.065*(x-488.),8.)*g(x-494.,83.)
    left = E(366,370,52,38,.14)
    right = E(577,366,44,34,-.08)
    lift = 10.1 if prime else 8.2
    if resolve:
        lift = 8.91
    turn = lift*(left+.87*right)+2.93*C
    if prime:
        turn += 4.61*left+4.17*right-1.41*g(h-375.,44.)*g(x-477.,67.)
    # Bring in the left jaw, then broaden the turn of the chin itself.
    # The jaw contour is lateral, so its movement doesn't vanish at the
    # front-face depth gate.
    side = gate(d,-65.,94.)
    support = E(264,334,49,94,-.63)+.34*left_jaw
    cut = (7.6 if p.take=='Snarl' else 6.7 if resolve else 5.9)*support
    cut += 2.8*left_jaw
    relief = (6.7*outer+5.86*upper_brow+3.81*blaze+2.68*inner+3.66*join+
              3.81*pad+4.61*cheek-1.19*line+3.09*chin+5.28*groove+
              1.62*under_roll+.87*upper_roll+1.27*n*sat(cheek+glabella))
    dx = 1.27*inner-.017*(x-467.)*C+.054*(x-465.)*chin
    dh = (3.24*outer+3.82*inner+1.78*knit-2.51*pad+2.16*cheek-
          turn+2.43*chin+.71*glabella+1.21*under_roll-1.43*upper_roll)
    if resolve:
        dh += 4.13*g(h-375.,55.)*g(x-469.,121.)
    else:
        dh -= 2.31*g(h-375.,55.)*g(x-469.,121.)
    # The upper lip is a plane running off the outer nose rather than a
    # continuous dome. A rolling nasolabial fold flattens into the cheek
    # at each end. The two sides have different widths and tensions.
    u = x-H._smooth_curve(h,[150,177,188,214,247,289,322,359,380],
                         [478,445,421,399,369,335,316,305,301])
    v = x-H._smooth_curve(h,[169,188,216,260,295,326,365,389],
                         [527,546,564,584,605,614,619,620])
    track = g(h-243.,87.)*gate(h,157.,208.)
    trench = (g(u+1.31*n,9.1)+.98*g(v+1.16*n,7.9))*track
    roll = (g(u+19.,21.)+.91*g(v-17.,16.8))*track
    snout = (g(u-21.,20.)+.83*g(v+18.,19.9))*track
    glabellar = np.zeros_like(x)
    for j,guide in enumerate(((461.,471.,477.,470.),(521.,516.,516.,529.))):
        z = x-H._smooth_curve(h,[43,78,103,135],guide)+.83*n
        glabellar += (g(z,5.6)-.48*g(z-10.*(1.-2.*j),8.2))*g(h-92.,52.)
    pouch = np.zeros_like(x)
    wrinkle = np.zeros_like(x)
    for j,(cx,cy) in enumerate(((388,144),(582,161))):
        u = x-cx
        k = h-cy-.104*u-17.9+.0027*u*u-1.31*sin(.083*u+.67*j)
        pouch += g(k,8.4)*g(u,47.)
        wrinkle += (g(k-11.7,3.8)+.43*g(k-19.2,2.9))*g(u+4.,42.)
    fold = E(468,435,100,12,.046)
    philtrum = E(478,308,18,34,.052)
    orbicular = g(h-lower-13.,17.)*g(x-476.,107.)
    crest = g(h-upper+8.,10.)*g(x-489.,99.)
    relief += (-11.74*trench+6.38*roll+3.47*snout-6.93*glabellar+
               5.44*pouch-3.69*wrinkle-7.58*fold-3.49*philtrum+
               10.87*orbicular+3.21*crest+.87*grain*sat(cheek+pad+orbicular))
    tip_weight = E(493,233,28,19,-.064)
    plane = 1.-.59*alar_gate
    if prime:
        relief += 3.17*side_envelope+2.14*septum+4.34*apex-2.91*nares
        dh += 3.86*tip_weight+1.73*septum+1.04*side_envelope
        relief += 4.47*roll-3.14*trench+2.3*snout+2.6*pouch-1.41*wrinkle
    # Tongue-side skin rolls down over the lower alveolar row, softening
    # the angular upper contour without closing the mouth.
    repair += mul(_volume(-3.71*tip_weight,3.1*tip_weight,4.01*tip_weight),face)
    dh += (1.93*orbicular-1.19*crest+.77*pouch-1.31*wrinkle+
           1.62*cheek+.97*roll)
    dx += .023*(x-475.)*sat(crest+orbicular+under_roll)-.89*snout
    repair += mul(_volume(dx,dh,relief),face*eyes*plane)
    repair += _volume(side*cut,0.,0.)
    if prime:
        correction,saline,fossa = _valve(p,x,h,d,face,upper,lower)
        repair += correction
    repair = mul(repair,np.minimum(1.,.149/np.maximum(1.e-9,np.linalg.norm(repair,axis=1))))
    _key(p,'63  nasal re-loft, relaxed cheek and weighted brow',repair,limit=.151)
    _register(p,repair,(d>43.)&(h>12.)&(h<507.))
    # Resolve relaxes into the same expression from a compressed lower
    # orbit. The slip is shared by both banks of the lip to keep it sealed.
    c = read(p,H.COLOUR)
    arch = E(414,105,82,31,.181)+E(583,126,64,29,-.14)
    eyebrow = E(415,109,79,24,.201)+.93*E(592,125,57,29,-.153)
    c = mix(c,(.113,.127,.068),alar_gate*.786)
    c = mul(c,1.+live*(.062*roll-.21*trench-.19*glabellar-.138*wrinkle-
                        .13*fold+.054*pouch+.084*orbicular+.067*tip_weight))
    c = mix(c,(.009,.011,.006),.828*nares*face)
    if prime:
        c = mul(c,1.+live*(-.127*trench+.068*roll-.094*glabellar-.082*snout+.052*tip))
    c = mix(c,(.037,.047,.033),.31*eyebrow*face)
    c = mul(c,1.+face*(.096*apex+.14*wing_r+.123*nose_rim+
                       .114*pad-.13*arch-.166*open_eye-.17*slit-.126*groove+
                       .168*sat(left_jaw+right_jaw)+.061*n+.046*grain))
    salt = read(p,H.SALT)
    if salt is not None:
        write(p,H.SALT,salt+live*(.38*upper_brow+.21*outer+.2*pad+.28*cheek+.26*under_roll))
    oil = read(p,H.SHEEN)
    oil = oil*(1.-.24*sat(under_roll+upper_roll))+.24*upper_brow+.19*cheek+.14*pad+.19*nose_rim
    if prime:
        c = mix(c,(.005,.005,.003),.84*fossa)
        c = mix(c,(.08,.064,.048),.227*saline*sat(upper_roll+under_roll))
        c = mul(c,1.+.129*saline+.129*live*pad+.146*live*arch)
        oil += .227*saline-.284*fossa
    _surface(p,c,oil,read(p,H.RELIEF)+.114*upper_brow+.071*cheek+.071*under_roll)





GRIP_TAKES = {'Window','FirstStrike','Pressure','Breach','Hammer','Collapse',
              'Lattice','Breakout','Aftershock','Clap','Gravity','Inversion',
              'Arrival','Corridor','Crush','Collision','Recovery','Strain','Slab'}


def _point_attribute(p,name,type_id,field):
    attr = p.o.data.attributes.get(name)
    if attr is None:
        attr = p.o.data.attributes.new(name,type_id,'POINT')
    attr.data.foreach_set('vector' if type_id=='FLOAT_VECTOR' else 'value',
                          np.ascontiguousarray(field,'f').ravel())


def _handskin(p):
    # Pores and fingerprint creases stretch with the finger sections. The
    # broad channels are actually raised. The taper stops before contact.
    x,y,z = p.v.T
    s = np.sign(x)
    t = (abs(x)-1.1584)*.642788-(z-1.52275)*.766044
    u = (abs(x)-1.1584)*.766044+(z-1.52275)*.642788
    v = -y-.02
    flow = gate(t,-.242,-.139)*gate(abs(x),.882,1.063)
    # No cylindrical cut or UV seam: all three components are original
    # object coordinates. Distort the longitudinal field over the joint.
    r = np.hypot(u,v)
    joint = g(t-.225,.047)+.88*g(t-.314,.039)+.71*g(t-.379,.028)
    scuff = _field(u,v,t,.018,460)
    along = t+.092*v+.067*u+.0029*sin(v*61.+t*23.)+.00133*scuff
    axes = xyz(u*.447,v*.454,along*1.75)
    _point_attribute(p,'Titan / phalanx axis','FLOAT_VECTOR',axes)
    _point_attribute(p,'Titan / phalanx wear','FLOAT',sat(flow*(.406+.491*joint+.116*scuff)))
    if p.label=='body':
        if p.take=='Pressure':
            shade = gate(t,-.511,-.138)*gate(abs(x),.721,.971)
            c = read(p,H.COLOUR)*(1.+shade[:,None]*np.asarray([-.382,-.361,-.271],'f'))
            _surface(p,c)
        return
    front = gate(u,-.017,.041)*gate(t,-.159,-.091)*gate(t,.389,.213)
    n = _field(u,v,t,.0072,315)
    warm = g(t-.196,.041)*g(v,.124)
    hoof = g(t-.306,.039)*g(u-.023,.044)
    # The radius is broadest just above the wrist. The cephalic branch
    # runs over the side and splits into collateral return paths.
    ray = v-.023+.036*sin(t*9.1+.74)+.0039*sin(t*51.3)+.00157*scuff
    root = g(ray,.00981)*g(t-.003,.149)
    fork = (g(ray-.579*(t-.061),.00671)+.58*g(ray+.288*(t-.045),.0052))
    fork *= gate(t,.037,.087)*gate(t,.241,.159)
    branches = sat(root+.92*fork)*front
    # Blend dorsal and arm gauges together on the existing dual-weight
    # inlay. Its material must not be brighter than the surrounding hand.
    c = read(p,H.COLOUR)
    if p.label=='carpal':
        c = mul(c,.984+.114*scuff+.094*n-.111*branches)
        c *= np.array([.665,.673,.747],'f')
        lip = gate(t,.121,.077)*gate(t,.016,.046)
        arm = gate(t,-.231,-.188)*gate(t,-.067,-.123)
        # An arch over the loaded wrist: the former dorsal panel
        # retreated behind the palm near its radial edge, exposing two
        # separate cap profiles where the articulated volumes overlapped.
        # Open the reach around the thumb without filling the flexor pit.
        cos_a = u/np.maximum(r,.001)
        sin_a = v/np.maximum(r,.001)
        arc = gate(cos_a,-.056,.63)
        blend = gate(t,-.225,-.154)*gate(t,.127,.064)*arc
        core = H.curve(t,[-.23,-.174,-.118,-.077,-.018,.023,.078,.124],
                    [.147,.146,.133,.121,.112,.107,.096,.091])
        core += .0057*sin_a**2-.0065*g(t+.049,.029)
        thickness = np.minimum(.054,np.maximum(0.,core-r))
        crest = .0071*g(t+.023,.096)+.0051*g(t-.033,.057)*g(sin_a-.54,.26)
        shift = blend*(.87*thickness+crest+.0029*branches+.00119*scuff)
        shift -= front*(.031*r*lip+.011*r*arm)
        _key(p,'36  carpal inlay under the forearm',
             xyz(s*.766044*cos_a*shift,-sin_a*shift,.642788*cos_a*shift),limit=.043)
    else:
        mcp = g(t-.218,.042)*g(v-.082,.038)
        side = (g(v-.075,.032)+.78*g(v-.045,.031))*g(t-.172,.127)
        bump = (.0041*branches+.00216*front*warm-.00134*front*scuff)
        if p.take=='Pressure':
            # Broaden the visible lead finger and merge the tangent to
            # the index metacarpal; the actual pad and tip are reserved.
            load = front*(.0102*mcp+.0054*side+.0041*g(t-.29,.044)*g(v-.079,.034))
            _key(p,'38  dorsal index under opposing pull',
                 xyz(s*.766044*load,-.62*load,.642788*load),limit=.015)
        _key(p,'36  carpal vessel and knuckle load',
             xyz(s*.766044*bump,0.,.642788*bump),limit=.0067)
    c = mix(c,(.038,.061,.042),.19*branches+.07*front)
    c = mix(c,(.072,.069,.039),.18*hoof)
    c = mul(c,.98+.14*scuff+.115*n-.11*branches+.059*warm)
    oil = read(p,H.SHEEN)
    relief = read(p,H.RELIEF)
    _surface(p,c,.91*oil+.162*branches+.122*warm+.104*n,
             .98*relief+.162*joint+.143*front+.117*n)


def _handsurface(nt,bs,node,scalar,port,link,colour):
    axes = node('Attribute','phalangeal basis',-2270,-1541)
    axes.attribute_name = 'Titan / phalanx axis'
    wear = node('Attribute','folds under load',-2270,-1901)
    wear.attribute_name = 'Titan / phalanx wear'
    def product(a,b,x,y,title):
        u = node('Math',title,x,y)
        u.operation = 'MULTIPLY'
        link(a,u.inputs[0])
        link(b,u.inputs[1])
        return u.outputs[0]
    folds = node('TexNoise','dorsal grooves',-1990,-1511)
    link(axes.outputs['Vector'],folds.inputs['Vector'])
    H._input(folds,'Scale',218.)
    H._input(folds,'Detail',2.84)
    H._input(folds,'Roughness',.574)
    H._input(folds,'Distortion',.192)
    raised = scalar(folds.outputs['Fac'],4.73,-1.669,'rolled edges',-1771,-1589)
    raised.node.use_clamp = True
    valley = scalar(raised,-1.,1.,'compressed interstices',-1503,-1504)
    depth = product(valley,wear.outputs['Fac'],-1286,-1641,'crease depth')
    pigment = scalar(depth,-.471,1.002,'dark fold centres',-1011,-1663)
    colour(pigment,.88,'worked finger creases',-511,-1912)
    strength = scalar(wear.outputs['Fac'],.687,0.,'skin on bone',-1480,-1982)
    bump = node('Bump','skin under grip',-478,-1573)
    link(strength,bump.inputs['Strength'])
    H._input(bump,'Distance',.00131)
    link(raised,bump.inputs['Height'])
    if bs.inputs['Normal'].is_linked:
        link(port('Normal'),bump.inputs['Normal'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(bump.outputs[0],bs.inputs['Coat Normal'])
    gloss = scalar(depth,.095,port('Roughness'),'finger joints',-745,-1739)
    gloss.node.use_clamp = True
    link(gloss,bs.inputs['Roughness'])




def _vellus(p):
    """Individual, tapered 3D shafts on the radial side of the loaded forearm.
    No particle settings, patches or growing from the binding itself. Reject
    roots at flexor blends and any that lift through the posed skin envelope.
    """
    from mathutils import Matrix
    src = p.o
    arm = next((m.object for m in src.modifiers if m.type=='ARMATURE' and m.object),None)
    key = 'Forearm.L'
    if not arm or not src.users_collection or key not in src.vertex_groups:
        return
    if any(c.library for c in src.users_collection):
        return
    bone = arm.data.bones[key]
    wrist = np.asarray(tuple(bone.tail_local),'f')
    along = _normal(wrist-np.asarray(tuple(bone.head_local),'f'))
    u = _normal(np.cross(np.array([0.,-1.,0.],'f'),along))
    lateral = np.cross(along,u)
    P = _sample(p,3074)
    Q = P-wrist
    t = Q@along
    w = Q@u
    v = Q@lateral
    region = np.flatnonzero((t>-.316)&(t<-.064)&(w>-.043)&(v>-.049)&(P[:,0]>.803))
    g = src.vertex_groups[key].index
    ids = np.asarray([int(i) for i in region if any(a.group==g and a.weight>.994
                       for a in src.data.vertices[int(i)].groups)],'i')
    if len(ids)<29:
        return
    # Dense skin normals follow anatomy, not a cylinder pointing at the lens.
    normal = np.empty_like(P)
    src.data.vertices.foreach_get('normal',normal.ravel())
    outward = _normal(normal[ids])
    radial = _normal((Q-t[:,None]*along)[ids])
    N = _normal(.77*outward+.23*radial)
    drift = np.zeros(len(ids),'f')
    for frame in (2955,2977,3025,3061,3102,3131):
        drift = np.maximum(drift,np.linalg.norm(_sample(p,frame)[ids]-P[ids],axis=1))
    good = (drift<.0036)&((N*radial).sum(axis=1)>.572)
    ids,N,drift = ids[good],N[good],drift[good]
    if len(ids)<29:
        return
    rng = np.random.default_rng(393503)
    choose = rng.choice(len(ids),size=min(1170,len(ids)),replace=False)
    ids,N,drift = ids[choose],N[choose],drift[choose]
    count = len(ids)
    D = _normal(along-(N@along)[:,None]*N)
    T = np.cross(N,D)
    phase = 5.8*t[ids]+18.1*w[ids]+3.4*v[ids]
    slip = .329*sin(phase)+.298*cos(phase*.472)+rng.normal(0.,.34,count)
    L = _normal(D+slip[:,None]*T)
    lengths = rng.uniform(.005,.0215,count)
    length = lengths*(.74+.24*gate(t[ids],-.068,-.217))
    radius = rng.uniform(.000057,.000216,count)
    peak = rng.uniform(.26,.76,count)
    seed = rng.uniform(-1.,1.,count)
    s = np.linspace(0.,1.,6,dtype='f')[None,:]
    depth = .00159+drift+.00031*abs(seed)
    run = (length[:,None]*s)
    root = s*(1.97-.77*s)
    lift = -depth[:,None]+root*(depth+length*peak)[:,None]
    curl = ((.00312*seed)[:,None]*s*s+.00119*sin(3.*s+phase[:,None])*s)
    path = P[ids,None,:]+L[:,None,:]*run[:,:,None]+N[:,None,:]*lift[:,:,None]+T[:,None,:]*curl[:,:,None]
    rad = radius[:,None]*(1.-.972*s**1.38)
    dark = np.asarray((.018,.017,.012),'f')
    pale = np.asarray((.104,.106,.073),'f')
    pig = dark+(pale-dark)*(rng.uniform(0.,1.,count)**2.8)[:,None]
    pig = pig[:,None,:]*(.632+.731*s[:,:,None])
    data = child = mat = None
    try:
        name = 'Titan  /  tapered forearm guard hairs'
        data = bpy.data.hair_curves.new(name)
        data.add_curves([6]*count)
        pos = data.attributes.get('position')
        pos.data.foreach_set('vector',np.ascontiguousarray(path,'f').ravel())
        thickness = data.attributes.get('radius') or data.attributes.new('radius','FLOAT','POINT')
        thickness.data.foreach_set('value',np.ascontiguousarray(rad,'f').ravel())
        _strand_tint(data,pig)
        mat = _strand_material(True)
        mat.name = 'Titan  /  forearm cortex'
        data.materials.append(mat)
        child = bpy.data.objects.new(name,data)
        basis = (src.matrix_parent_inverse @ src.matrix_basis if src.parent==arm and
                 src.parent_type=='OBJECT' else arm.matrix_world.inverted_safe() @ src.matrix_world)
        child.parent = arm
        child.parent_type = 'BONE'
        child.parent_bone = key
        offset = Matrix.Translation((0.,-bone.length,0.)) @ bone.matrix_local.inverted_safe()
        child.matrix_parent_inverse = basis if bone.use_relative_parent else offset @ basis
        child.matrix_basis = Matrix.Identity(4)
        child.hide_render = src.hide_render
        child.hide_viewport = src.hide_viewport
        for c in src.users_collection:
            c.objects.link(child)
        child[STAMP] = 'Curves / guard'
        data[STAMP] = 'Tapered six-point shafts'
        data.update_tag()
        p.audit['forearm_groom'] = dict(strands=count,points=6*count,
                                          seal_mm=round(float(depth.min()*1000.),3))
    except Exception:
        if child:
            bpy.data.objects.remove(child,do_unlink=True)
        if data and not data.users:
            bpy.data.hair_curves.remove(data)
        if mat and not mat.users:
            bpy.data.materials.remove(mat)
        raise


def _index(p):
    # The aperture at the wall is a loaded finger, not a separately placed
    # thumb plate. Work in the chain's own rest frame on both sides. Grow
    # dorsal skin and nail bed together and never move the pad or the tip.
    rig = next((m.object for m in p.o.modifiers if m.type=='ARMATURE' and m.object),None)
    if not rig or rig.type!='ARMATURE':
        return
    total = np.zeros_like(p.v)
    for side,sd in (('L',1.),('R',-1.)):
        base = rig.data.bones.get('Index.01.'+side)
        tip = rig.data.bones.get('Index.03.'+side)
        if not base or not tip:
            continue
        root = np.asarray(base.head_local,'f')
        axis = np.asarray(tip.tail_local,'f')-root
        length = np.linalg.norm(axis)
        if length<.135:
            continue
        axis /= length
        dorsal = _normal(np.cross(np.asarray([0.,-1.,0.],'f'),axis))*sd
        transverse = sd*np.cross(axis,dorsal)
        local = p.v-root
        t,u,v = local@axis,local@dorsal,local@transverse
        h = t/length
        r = np.hypot(u,v)
        mask = gate(h,-.142,.028)*gate(h,1.044,.913)*gate(r,.038,.026)
        # Exclude the volar hemisphere irrespective of the pose.
        mask *= gate(u,.00023,.0118)
        long = .743+.24*g(h-.279,.27)+.17*g(h-.637,.087)
        force = .64 if p.take=='Pressure' else 1.
        head = (.0081+.0041*g(h-.413,.064)-.0021*g(h-.34,.024))*long
        head *= (1.-.414*gate(h,.681,.903))
        lift = np.clip(head,0.,.0117)*mask*force
        widen = np.clip(v*.297,-.0058,.0068)*mask*force
        total += lift[:,None]*dorsal+widen[:,None]*transverse
    if not np.any(total):
        return
    if p.take=='Lattice':
        cue = [(1601,0.),(1695,0.),(1696,.867),(1706,.94),(1714,1.),
               (1718,.96),(1719,0.),(1816,0.),(1817,.89),(1838,.96),
               (1844,.96),(1845,0.),(1894,0.)]
    else:
        cue = [(2919,0.),(2954,0.),(2955,.78),(2977,.94),(3012,.87),
               (3013,.61),(3059,.61),(3060,.833),(3074,1.),(3131,.89)]
    _key(p,'40  dorsal index and supported nail',total,cue,.014)


def _strength(p):
    """Define early thoracic planes, broken clavicle fan and small
    subcutaneous branches which stay in the existing armature skin."""
    x,y,z = p.v.T
    s,a = np.sign(x),abs(x)
    front = gate(y,-.132,-.269)
    def E(cx,cz,u,v,slope=0.):
        return ellipse(a,z,cx,cz,u,v,slope)
    noise = _field(x,y,z,.0197,143)
    tone = _field(x,y,z,.054,317)
    pec = E(.207,2.089,.218,.161,.116)
    clav = E(.276,2.24,.178,.034,.154)
    furrow = E(.259,2.198,.167,.019,.107)
    sternal = E(.011,2.089,.024,.164,.082)
    pad = E(.103,2.087,.076,.117,.043)
    seam = E(.225,1.942,.174,.018,.091)
    bridge = E(.216,2.010,.163,.081,.118)
    ab = E(.16,1.794,.132,.168,.077)
    lower = E(.121,1.664,.206,.132,.081)
    ar = E(.296,1.999+.003*s,.0191,.0141,.087)
    bud = E(.298,1.998+.003*s,.0074,.0069,.14)
    navel = E(.006,1.596,.036,.0087,-.147)
    neck = E(.089,2.329,.039,.081,1.82)
    angle = .7547096*(a-.456)-.656059*(z-2.226)
    side = .656059*(a-.456)+.7547096*(z-2.226)
    collar = gate(a,.349,.508)*gate(angle,.517,.34)
    delt = g(angle-.113,.169)*gate(side,-.029,.132)
    arm = np.arctan2(side,-y-.02)
    r = np.maximum(.052,np.hypot(side,y+.02))
    # Gently sinuous vessels with varying calibre, sparse branching solid
    # enough to catch the edge light, not tubes floating above the skin.
    veins = np.zeros_like(x)
    bed = np.zeros_like(x)
    for j,(zs,xs,width) in enumerate([
            ([1.953,2.001,2.042,2.083,2.13,2.171,2.207],[.153,.168,.154,.187,.195,.249,.329],.0062),
            ([2.073,2.092,2.121,2.167,2.209],[.186,.157,.151,.126,.141],.0041),
            ([2.029,2.071,2.117,2.151,2.192,2.213],[.266,.293,.311,.315,.347,.385],.0071),
            ([2.112,2.127,2.154,2.176,2.208],[.31,.274,.268,.244,.207],.0047),
            ([1.706,1.768,1.823,1.852,1.903],[.24,.226,.25,.247,.259],.0057)]):
        q = a-H.curve(z,zs,xs)+.0078*sin(z*43.+1.37*j+s*.61)+.0051*noise
        taper = gate(z,zs[0],zs[0]+.045)*gate(z,zs[-1],zs[-1]-.028)
        taper *= .79+.21*sin(33.*z+2.312*j)
        veins += g(q,width)*taper
        bed += g(q-.008,.0058)*taper
    venous = front*veins
    pressure = sat(collar*delt)
    twine = .52*sin(15.3*arm-6.1*angle+.38*s)+.49*sin(22.1*arm-8.46*angle)
    peak = g(angle-.138,.086)*g(arm-.866,.614)*collar
    belt = g(angle-.223+.041*cos(2.17*arm),.027)*collar*gate(arm,-.37,.27)
    crest = (6.71*peak-4.96*belt+3.8*twine*pressure+.91*tone*pressure)/r
    ab_mass = 5.31*lower-4.3*ab+2.69*navel
    plane = (6.94*clav-4.27*furrow-5.36*sternal+6.1*pad-
             4.83*seam+5.4*bridge+ab_mass+4.63*veins+2.34*ar+2.41*bud+
             4.81*neck+2.36*pec*tone)
    delta = xyz(.656059*s*side*crest,
                -front*plane+(y+.02)*crest,
                .7547096*side*crest+front*(3.76*clav-4.46*bridge+.94*s*pec))*.001
    guard = .53 if p.take in {'Corridor','Lattice','Collapse','Recovery','Arrival','Burst'} else 1.
    _key(p,'37  clavicular plane and vessel relief',delta*guard,limit=.014)
    c = read(p,H.COLOUR)
    c = mix(c,(.018,.014,.009),front*sat(.63*ar+.89*bud))
    if p.take=='Lattice':
        c *= np.array((.868,.955,1.089),'f')
    c = mix(c,(.05,.073,.049),sat(.27*venous+.14*pressure))
    c = mul(c,1.+front*(.103*pad+.091*clav-.18*sternal-.126*furrow-.163*seam-
              .132*bed-.17*navel+.086*tone*pec)+.113*twine*pressure-.121*belt)
    oil = read(p,H.SHEEN)
    relief = read(p,H.RELIEF)
    _surface(p,c,oil+.16*pressure+.26*venous+.16*front*bridge+.13*noise,
             relief+.13*pressure+.127*venous+.093*noise)


def _act(scene,take):
    """Pose just the free finger joints. Preserve each wrist, both loaded
    fingertips, the red gloves, and every camera exactly as received."""
    from movement import Tracks, Rig, beat, rail, unit
    from mathutils import Quaternion
    active = (23,131) if take=='Window' else (3060,3131)
    start,end = max(scene.frame_start,active[0]),min(scene.frame_end,active[1])
    if start>end:
        return {'skip':'outside cut'}
    rig = None
    for ob in scene.objects:
        if ob.type!='ARMATURE' or len(ob.pose.bones)!=49:
            continue
        if any(b not in ob.pose.bones for b in ('Head','Index.01.L','Thumb.03.L','Hand.R')):
            continue
        if ob.data.bones['Head'].head_local.z<2.0 or ob.get(STAMP):
            continue
        bank = Tracks(ob,scene.frame_start,scene.frame_end,{3060})
        candidate = Rig(ob,bank)
        if not candidate.bad and candidate.giant:
            rig = candidate
            break
    if rig is None:
        return {'skip':'no unmodified giant FK rig'}
    shots,anchors,joints = [],[],set()
    for frame in range(start,end+1):
        p = rig.pose(frame)
        locked = ['Hand.L','Hand.R']
        if take=='Pressure':
            locked += ['Index.03.L','Thumb.03.L']
        original = [(key,p.at(key),p.end(key)) for key in locked]
        if take=='Window':
            # The weight changes hands: right hand closes around empty air,
            # left hand bears its own weight below the wrist. The smaller
            # fingers begin the closure and take longer to release.
            tension,relax = rail(frame,[
                (23,0.,0.),(35,.54,.03),(42,.73,.04),(49,.89,.11),
                (57,.87,.25),(63,.79,.52),
                (69,.78,.77),(78,.94,.83),(85,1.,.94),(90,.973,.88),
                (99,.91,.74),(108,.68,.56),(118,.3,.176),(130,0.,0.)])
            if tension>.0001:
                w = beat(frame,55,72,102,117)
                p.fingers(-1,(.768+.049*w,.873+.033*w,.896+.033*w,
                           .856+.041*w,.733+.041*w),1.74,tension)
            if relax>.0001:
                p.fingers(1,(.173,.27,.342,.39,.28),6.81,relax)
            closing = beat(frame,107,122,127,135)
            if closing>.0001:
                p.fingers(1,(.735,.834,.886,.84,.691),2.57,.926*closing)
        else:
            # Roll the three free knuckles below the lead index. Their
            # distal joints uncurl to allow for the change in metacarpal
            # angle. Do not disturb the temple or jaw purchase.
            w = rail(frame,[(3060,.64),(3068,.784),(3074,1.),(3087,.91),
                             (3093,.965),(3106,.86),(3122,.69),(3131,.56)])[0]
            axis = unit(p.at('Index.01.L')-p.at('Little.01.L'))
            for digit,amount in [('Middle',13.6),('Ring',16.8),('Little',17.2)]:
                for phalanx,m in (('01',-1.),('02',.42),('03',.31)):
                    key = digit+'.'+phalanx+'.L'
                    p.rotate(key,Quaternion(axis,math.radians(m*amount*w))@p.rot(key))
        for key,a,b in original:
            drift = max((p.at(key)-a).length,(p.end(key)-b).length)
            anchors.append(drift)
            if drift>.00001:
                raise AssertionError((key,frame,'unexpected drift',drift))
        if p.dirty:
            p.write()
            joints.update(p.dirty)
            shots.append(frame)
    n = bank.commit()
    if n:
        rig.ob[STAMP] = len(shots)
    return dict(frames=len(shots),keys=n,actuated_bones=len(joints),
                protected_anchors=len(anchors),max_drift_mm=round(max(anchors,default=0.)*1000.,6))


def _nape(p,scene):
    """Close the compression hollow between the near ear and trapezius.
    Solve on the actual posed skin, unrotate the shift into its bind space
    and store a pair of relative keys. No new shell, rig, frame handler,
    canvas match or camera dependency. DQ rotations use the armature weights.
    """
    from movement import Tracks, Rig
    from mathutils import Quaternion
    mod = next((m for m in p.o.modifiers if m.type=='ARMATURE' and m.object),None)
    if not mod:
        return
    arm = mod.object
    rig = Rig(arm,Tracks(arm,scene.frame_start,scene.frame_end,{1696,1719,1817,1845}))
    if rig.bad or not rig.giant:
        return
    x,y,z = p.v.T
    mask = gate(x,-.521,-.325)*gate(x,.039,-.061)*gate(z,2.108,2.268)*gate(y,-.23,-.079)
    ids = np.flatnonzero(mask>.0001)
    index = np.full(p.n,-1,'i')
    index[ids] = np.arange(len(ids))
    local = mask[ids]
    names = {g.index:g.name for g in p.o.vertex_groups if g.name in rig.rest}
    bybone = {}
    for j,i in enumerate(ids):
        for k in p.o.data.vertices[int(i)].groups:
            if k.group in names and k.weight>1.e-5:
                bybone.setdefault(names[k.group],[]).append((j,k.weight))
    if not bybone:return
    edges = np.empty((len(p.o.data.edges),2),'i')
    p.o.data.edges.foreach_get('vertices',edges.ravel())
    pairs = index[edges]
    aa,bb = pairs[(pairs>=0).all(axis=1)].T
    a,b = np.r_[aa,bb],np.r_[bb,aa]
    counts = np.maximum(1.,np.bincount(a,minlength=len(ids)))
    report = p.audit['nape'] = {}
    for frame,times in [(1714,[(1695,0.),(1696,.826),(1706,.94),(1714,1.),(1718,.91),(1719,0.)]),
            (1838,[(1816,0.),(1817,.826),(1828,.924),(1838,1.),(1844,.964),(1845,0.)])]:
        positions = _sample(p,frame)[ids].astype('d')
        pose = rig.pose(frame)
        inv = pose.world.inverted_safe()
        def at(key):
            return np.asarray(tuple(inv@pose.at(key)),'d')
        def deformation(key):
            return inv@pose.M(key)@rig.rest[key].inverted()
        base = deformation('Chest').to_quaternion()
        qr,qd = np.zeros((len(ids),4)),np.zeros((len(ids),4))
        for key,seq in bybone.items():
            m = deformation(key)
            r = m.to_quaternion()
            if r.dot(base)<0:r.negate()
            d = Quaternion((0.,*m.translation))@r
            k = np.asarray([j for j,s in seq],'i')
            weight = np.asarray([s for j,s in seq])[:,None]
            qr[k] += weight*np.asarray(tuple(r))
            qd[k] += (.5*weight)*np.asarray(tuple(d))
        length = np.maximum(1.e-6,np.linalg.norm(qr,axis=1,keepdims=True))
        qr /= length; qd /= length
        v,r = qr[:,1:],qr[:,0:1]
        def spin(a,b):
            return a+2.*np.cross(b,np.cross(b,a)+r*a)
        move = 2.*(r*qd[:,1:]-qd[:,0:1]*v+np.cross(v,qd[:,1:]))
        Q = spin(positions,v)+move
        # Shoulder-to-occiput bridge, rounded toward the external neck.
        head = at('Head');neck = at('Neck');shoulder = at('UpperArm.R')
        axis = head-shoulder
        u = ((Q-shoulder)@axis)/max(1.e-6,np.dot(axis,axis))
        core = shoulder+np.clip(u,0.,1.)[:,None]*axis
        radial = Q-core
        radius = np.linalg.norm(radial,axis=1)
        outward = _normal(radial)
        bridge = gate(u,.098,.46)*gate(u,1.21,.91)
        up = _normal(neck-at('Chest'))
        under = gate((Q-neck)@up,-.18,.043)
        # Only the tucked-in side needs new volume. Smooth a dense connected
        # region first, so the elbow of the deformed skin is not simply lifted.
        soft = Q.copy()
        for n in range(73):
            for j in range(3):
                avg = np.bincount(a,weights=soft[b,j],minlength=len(ids))/counts
                soft[:,j] += .724*(avg-soft[:,j])*local
        fair = (soft-Q)*(.49+.533*bridge)[:,None]
        span = .231-.028*np.clip(u,0.,1.)
        fill = np.clip(span-radius,0.,.092)*bridge*under
        target = fair+outward*(.98*fill)[:,None]
        # One rise under the tragus; release into the unmodified deltoid.
        target += (.042*under*bridge)[:,None]*up
        target *= local[:,None]
        for n in range(11):
            for j in range(3):
                avg = np.bincount(a,weights=target[b,j],minlength=len(ids))/counts
                target[:,j] += .61*(avg-target[:,j])
        for_key = np.zeros_like(p.v)
        for_key[ids] = spin(target*local[:,None],-v)
        for_key = mul(for_key,np.minimum(1.,.062/np.maximum(1.e-9,np.linalg.norm(for_key,axis=1))))
        _key(p,'67  compressed shoulder • '+str(frame),for_key,times,limit=.064)
        c = read(p,H.COLOUR)
        c[ids] = mul(c[ids],1.+.191*local*bridge*under)
        _surface(p,c)
        report[frame] = dict(points=int(len(ids)),mean_mm=round(float(
                        np.linalg.norm(for_key[ids],axis=1).mean()*1000.),3))


def _identity(o):
    if ('Carpal bridge' in o.name and len(o.data.vertices)==5628 and
            o.data.attributes.get(H.COLOUR) is not None):
        return 'live','carpal'
    tag = o.get(H.STAMP) or o.data.get(H.STAMP)
    if tag=='fibres':
        return 'live','fibres'
    if isinstance(tag,str) and ':' in tag:
        family,label = tag.split(':',1)
        if family in {'live','bust','insert','back'}:
            return family,label
    if o.get('H2 / physical portrait finish 4.2')=='filament':
        return 'bust','filament'
    if o.name.startswith('R3   /   ') and o.data.attributes.get('R3 / bind tissue'):
        return 'live','oral'
    return None


def _take(p):
    if p.label=='carpal':
        return
    if p.label=='oral':
        _live_head(p)
    elif p.family=='insert' or (p.family=='live' and p.label in ('hand','nail')):
        _hand(p)
    elif p.role in {'root','lock','ash'} and p.label!='filament':
        _tufts(p)
    elif p.family=='live':
        if p.label in {'body','vasculature'}:
            _torso(p)
        else:
            _live_head(p)
    elif p.family=='bust':
        _portrait(p)
    elif p.family=='back':
        _back(p)


def apply(scene,ctx):
    """Apply to a loaded R2 stage. No dependence on the working directory."""
    take = str(ctx['take'])
    audit = dict(take=take,revision=STAMP,keys=Counter(),families=Counter(),
                 materials=Counter(),fixed=[],keyframes=0,vertices=0,meshes=0,errors=[])
    pending,group = {},{}
    objects = list(H._objects(scene))
    objects.sort(key=lambda q: 0 if _identity(q) in {('live','head'),('bust','portrait')} else 1)
    for o in objects:
        who = _identity(o)
        if not who:
            continue
        family,label = who
        me = o.data
        if me.get(STAMP) or o.library or me.library or not me.is_editable or not o.is_editable:
            continue
        mat = me.materials[0] if len(me.materials) else None
        role = mat.get(H.STAMP) if mat else None
        if label=='oral':
            role = 'oral'
        elif label=='filament':
            role = 'filament'
        if not role:
            # The muscle mat may have been copied by a prior take's surface
            # pass. Obtain the physical tag only from an existing H2 actor.
            old = H._inspect(o,family=='bust',family=='back')
            if old:
                role = old[-1]
        if role not in H.PALETTE and role not in {'oral','filament'}:
            audit['fixed'].append(o.name)
            continue
        try:
            p = H.Paint(o,family,label,role if role in H.PALETTE else 'mouth',H._basis(me))
            p.role = role
            p.audit,p.now,p.take,p.beats = audit,scene.frame_current,take,BEATS.get(take)
            for field,member in ((H.COLOUR,'c'),(H.SHEEN,'oil'),(H.RELIEF,'relief')):
                a = me.attributes.get(field)
                if a is not None and a.domain=='POINT' and len(a.data)==p.n:
                    setattr(p,member,read(p,field))
            p.group = group
            _take(p)
            if family=='live' and label in {'body','vasculature'}:
                _strength(p)
            if family=='live' and label in {'hand','nail'} and take in {'Lattice','Pressure'}:
                _index(p)
            if family=='live' and label in {'body','hand','carpal'} and take in GRIP_TAKES:
                _handskin(p)
                if label=='body' and take=='Pressure':
                    _vellus(p)
                if label=='body' and take=='Lattice':
                    _nape(p,scene)
            if family=='live' and label in {'head','brow','beard','lip','teeth','cavity',
                      'lower_lid','white','iris','pupil','limbus','lash','fold'}:
                _live_finish(p)
            elif family=='bust':
                _portrait_finish(p)
            me.update()
            me[STAMP] = family+':'+label
            audit['meshes'] += 1
            audit['vertices'] += p.n
            audit['families'][family] += 1
            if mat and label!='filament':
                pending[mat.as_pointer()] = (mat,role)
        except Exception as exc:
            import traceback
            audit['errors'].append((o.name,str(exc),traceback.format_exc()[-640:]))
    if take in CRY:
        try:
            _commissure(group)
        except Exception as exc:
            import traceback
            audit['errors'].append(('cheek seal',str(exc),traceback.format_exc()[-640:]))
    for mat,role in pending.values():
        try:
            if _material(mat,role,take):
                audit['materials'][role] += 1
        except Exception as exc:
            import traceback
            audit['errors'].append((mat.name,str(exc),traceback.format_exc()[-640:]))
    if take in {'Window','Pressure'}:
        try:
            audit['performance'] = _act(scene,take)
        except Exception as exc:
            import traceback
            audit['errors'].append(('finger FK',str(exc),traceback.format_exc()[-640:]))
    for key in ('keys','families','materials'):
        audit[key] = dict(audit[key])
    print('TITAN',take,'actors',audit['families'],'keys',sum(audit['keys'].values()),
          'groom',audit.get('groom'), 'errors',audit['errors'],flush=True)
    return audit

