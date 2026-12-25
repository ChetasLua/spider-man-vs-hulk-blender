"""R3   |   Scarlet   •   physical costume and performance corrections.

Editable shape keys are defined in the performer's neutral rig, upstream of the armature.
Both the fabric and the separate raised embroidery receive the same continuous fit.
All optics, colour, abrasion and grit use either garment coordinates or local 3D fields.
No video, photographs, raster assets, camera edits or compositor operations.
The original nozzle flash follows the wrist in S06. No added lights.
"""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import anatomy_spider as S

REV = 'Scarlet 3.13'
FLAG = '_tailor_r3'
E = S.ease
G = S.gaussian
CONTACT = {'Pressure','Crush'}
CLOSE = {'Strain','Mask'}
RUBBLE = {'Aftershock','Pressure','Crush','Slab','Snarl','Reflection','End','Hammer'}
WORN = {'Strain','Rush','Clap','Glance','Detect','Breach','Tether','Collision',
        'Gravity','Collapse','Breakout','Regency','Catch','Mask','Inversion'}
MACRO = {'cowl • oxblood bias knit':'study','torso • oxblood bias knit':'study_body',
         'lens • diffusing microgrid':'study_lens','bezel • brushed graphite':'rail',
         'gasket • elastomer':'groove','emboss • black pewter':'piping'}
KINDS = {'structural knit':'body','crimson':'red','compression':'inset','cowl':'hood',
         'glove':'glove','insert · glove':'insert','pewter web':'piping',
         'panel welt':'welt','chest insignia':'crest','dorsal insignia':'back',
         'nested vanes':'rail','elastomer':'groove','optical grille':'lens',
         'moulded receiver':'mount','anodised reservoir':'cartridge'}
# Inhalations, short forced expirations and a last held breath. Between impacts these
# values interpolate, they do not procedurally loop through the cuts.
BREATH = ((1,.28),(42,.74),(77,.35),(105,.69),(132,.31),(155,.87),(178,.62),
          (204,.30),(233,.84),(249,.91),(266,.49),(279,.85),(295,.03),(322,.21),
          (351,.08),(390,.36),(413,.86),(433,.75),(454,.16),(481,.39),(499,.82),
          (537,.13),(560,.64),(585,.14),(608,.39),(632,.86),(646,.24),(677,.48),
          (703,.21),(744,.83),(768,.08),(793,.45),(815,.76),(841,.35),(862,.93),
          (893,.15),(914,.48),(949,.04),(970,.31),(999,.06),(1023,.39),(1048,.87),
          (1080,.31),(1118,.71),(1140,.28),(1187,.92),(1215,.46),(1252,.11),
          (1285,.58),(1306,.34),(1327,.06),(1372,.42),(1415,.87),(1454,.56),
          (1482,.33),(1503,.79),(1529,.46),(1565,.27),(1611,.68),(1656,.33),
          (1684,.74),(1712,.18),(1743,.84),(1779,.21),(1820,.71),(1847,.12),
          (1882,.62),(1916,.36),(1944,.84),(1969,.51),(2001,.24),(2035,.76),
          (2055,.13),(2111,.33),(2144,.77),(2172,.14),(2225,.31),(2260,.74),
          (2291,.33),(2322,.85),(2361,.28),(2387,.71),(2416,.06),(2450,.44),
          (2477,.88),(2514,.16),(2559,.68),(2584,.23),(2600,.77),(2620,.82),
          (2640,.33),(2652,.93),(2673,.45),(2691,.12),(2705,.28),(2718,.64),
          (2730,.69),(2742,.31),(2750,.17),(2784,.80),(2796,.29),(2812,.04),
          (2821,.11),(2837,.81),(2856,.23),(2874,.65),(2885,.10),(2904,.48),
          (2920,.16),(2940,.44),(2957,.13),(2975,.47),(2991,.82),(3003,.47),
          (3023,.73),(3046,.48),(3062,.78),(3080,.29),(3109,.60),(3135,.36),
          (3178,.61),(3218,.80),(3240,.81),(3272,.72),(3327,.27),(3453,.43))
# Mouth tension is independent of the mechanical shutter expression. Sharp impacts
# pull the lower mask underneath the chin, not the eye rims or head socket.
JAW = ((1,.11),(71,.16),(106,.05),(128,.14),(136,.45),(157,.28),(189,.08),
       (229,.17),(260,.13),(273,.61),(281,.84),(296,.17),(304,.61),(324,.31),
       (344,.72),(397,.23),(430,.54),(450,.18),(467,.37),(489,.09),(551,.48),
       (581,.16),(615,.31),(633,.72),(661,.16),(703,.52),(727,.11),(738,.51),
       (778,.21),(813,.62),(831,.21),(857,.11),(883,.56),(907,.34),(933,.76),
       (955,.37),(974,.56),(998,.81),(1025,.12),(1076,.32),(1109,.17),
       (1152,.47),(1197,.12),(1258,.62),(1308,.28),(1334,.84),(1384,.32),
       (1427,.20),(1462,.46),(1498,.17),(1534,.52),(1581,.23),(1659,.37),
       (1725,.21),(1776,.62),(1820,.19),(1927,.26),(1990,.33),(2060,.71),
       (2112,.19),(2166,.66),(2238,.25),(2275,.34),(2360,.73),(2384,.29),
       (2401,.71),(2432,.25),(2510,.12),(2552,.41),(2588,.16),(2607,.34),
       (2638,.11),(2668,.42),(2694,.93),(2759,.46),(2794,.57),(2808,.22),
       (2815,.89),(2825,.56),(2846,.21),(2866,.47),(2884,.76),(2892,.34),
       (2925,.57),(2970,.23),(2978,.72),(2984,.31),(3007,.47),(3054,.19),
       (3076,.34),(3098,.52),(3118,.21),(3172,.39),(3221,.24),(3453,.19))


def unit(v):
    return v/np.maximum(1.e-9,np.linalg.norm(v,axis=-1)[...,None])


def basis(o):
    k = o.data.shape_keys
    return S.points(k.reference_key.data if k else o.data.vertices)


def layer(o,p,d,title,stats,span,beats=None,limit=.048):
    if not len(d):
        return
    amp = float(np.max(np.linalg.norm(d,axis=1)))
    if not np.isfinite(d).all() or amp>limit:
        raise ValueError('Invalid delta '+title+' '+str(amp))
    if amp<.000003:
        return
    if not o.data.shape_keys:
        o.shape_key_add(name='Rest • fitted garment',from_mix=False)
    keys = o.data.shape_keys
    if not keys.use_relative:
        stats['preserve'].append(o.name+' • absolute keys')
        return
    if title in keys.key_blocks:
        return
    k = o.shape_key_add(name=title,from_mix=False)
    k.relative_key = keys.reference_key
    k.data.foreach_set('co',S.mem(p+d))
    k.slider_min = 0.
    k.slider_max = 1.
    k.value = 1.
    if beats:
        lo,hi = span
        f,v = np.asarray(beats).T
        frames = sorted({lo,hi}|{int(i) for i in f if lo<i<hi})
        for frame,weight in zip(frames,np.interp(frames,f,v)):
            k.value = float(weight)
            k.keyframe_insert(data_path='value',frame=frame,group='Scarlet   /   Performance')
        stats['animation_keys'] += len(frames)
    stats['sculpts'].setdefault(title,[]).append([o.name,round(amp*1000,3)])


def cowl(p,take):
    """One deformation cage for the head volume, radial relief and each nested optical stack."""
    sx,y,z = p.T
    x = abs(sx)
    sign = np.sign(sx)
    d = np.zeros_like(p)
    front = E(y,-.038,-.131)
    side = E(x,.010,.081)
    jaw = G(z-1.579,.053)
    chin = G(z-1.549,.031)*front
    lips = G(z-1.591,.019)*front*G(x,.039)
    socket = G(z-1.675,.059)*E(y,-.041,-.106)
    jaw_corner = G(x-.052-.22*(z-1.57),.038)*jaw
    # The chin is a soft-edged plane with fullness on either side, not a point.
    d[:,0] = sign*(.0052*jaw_corner*E(x,0.,.035)+.0021*side*jaw+
                    .0028*G(z-1.636,.026)*side-.0019*G(z-1.737,.041)*side)
    d[:,1] = (.0018*jaw*side*front-.0044*chin*G(x,.047)-.0018*lips+
              .00164*front*G(z-1.575,.009)*G(x,.033))
    d[:,2] = -.0047*chin*G(x,.050)-.0018*jaw_corner+.0022*G(z-1.783,.034)
    # Nasal bridge, alar shelf and a subdued centre keel; avoid a flat hockey mask.
    d[:,1] -= front*(.0034*G(x,.015)*G(z-1.643,.034)+
                      .0028*G(x-.009,.012)*G(z-1.617,.010)-
                      .00186*G(x,.025)*G(z-1.604,.008))
    # Open the medial corner. The outer point climbs and the bottom return drops
    # gently. The contour field crosses all layers, so metal doesn't pierce the silk.
    inner = G(x-.026,.032)
    outer = E(x,.041,.087)
    d[:,0] += sign*socket*E(x,.0,.017)*(-.0021*inner+.00145*outer)
    d[:,1] -= socket*(.0015*G(x-.055,.039)+.0021*G(z-1.704-.32*(x-.047),.017))
    d[:,2] += socket*(.0012+.034*(x-.042)+.093*(z-1.674)
                     -.0016*G(x-.035,.024)*G(z-1.655,.026))
    # The temporal fossa cuts back slightly between the crown and zygomatic arch.
    d[:,0] -= sign*side*.0019*G(z-1.695,.033)*G(y+.043,.041)
    # Anchored lower-face tension lines, not random corrugation all over the visor.
    line = x-.020-.44*(1.610-z)
    rake = front*G(z-1.588,.029)*E(x,.010,.023)
    d[:,1] += rake*(.00057*G(line,.0043)-.00049*G(line-.007,.0051))
    d[:,1] += .00064*G(x-.046,.018)*G(z-1.57-.22*(x-.046),.007)*front
    d[:,2] += .00077*G(sx-.047,.042)*G(z-1.619,.073)*front
    # Keep the original grip envelope underneath the fingers.
    gain = np.ones_like(x)
    if take in CONTACT:
        gain = .12+.41*E(z,1.658,1.56)
    elif take=='Aftershock':
        gain = .55+.45*front
    d *= gain[:,None]
    motion = np.zeros_like(p)
    hinge = G(z-1.55,.047)*E(y,-.004,-.127)*E(z,1.633,1.569)
    motion[:,2] = -.0056*hinge
    motion[:,1] = .0026*hinge-.0011*lips
    motion[:,0] = sign*hinge*E(x,0.,.050)*.0011
    return d,motion*gain[:,None]


def torso(p,take):
    q = p.copy()
    q[:,0] = abs(q[:,0])
    x,y,z = q.T
    side = np.sign(p[:,0])
    t,axis,r = S.arm_field(q)
    f = E(y,-.019,-.101)
    back = E(y,.024,.094)
    d = np.zeros_like(q)
    core = E(x,.243,.168)*E(z,.862,1.015)*E(z,1.598,1.501)
    neck = G(z-1.530,.067)*E(x,.139,.057)
    upper = G(z-1.417,.125)*E(x,.327,.235)
    shoulder = G(x-.211,.092)*G(z-1.469,.098)*E(z,1.31,1.46)
    # A long sloping clavicle. Lose the high lateral cap and boxy trapezius.
    d[:,2] -= (.0178*shoulder+.0042*G(z-1.452,.096)*G(x-.127,.090)
               +.0038*G(z-1.354,.075)*E(x,.019,.084)*E(x,.214,.138))
    d[:,0] -= .0093*G(x-.246,.083)*G(z-1.446,.119)*E(x,.146,.223)
    d[:,1] -= .075*y*shoulder
    # Flatten the outside shoulder under tension, avoiding a spherical cap.
    cap = G(x-.232,.054)*G(z-1.462,.063)*E(z,1.394,1.478)
    d[:,2] -= .0077*cap
    d[:,0] -= .0044*cap
    d[:,1] -= .042*y*cap
    d[:,0] -= x*neck*.058
    d[:,1] -= (y+.01)*neck*.046
    # External oblique blends into the pectoral fold. Relax the blocky rectus.
    waist = G(z-1.092,.151)
    d[:,0] += core*x*(.049*waist-.020*G(z-1.321,.117))
    pec = G(x-.094,.109)*G(z-1.36,.075)
    outer = G(x-.151,.058)*G(z-1.344-.46*(x-.151),.077)
    d[:,1] += f*core*(.0068*pec+.0031*outer-.0038*G(x,.033)*G(z-1.38,.052)
                        -.0023*G(x-.148,.042)*G(z-1.302,.074))
    d[:,1] += f*core*G(x-.049,.072)*G(z-1.193,.130)*(
             .0049+.0017*np.cos(94.*(z-1.284)+.19*side))
    d[:,1] -= core*f*.0035*G(x-.09,.010)*G(z-1.167,.123)
    d[:,1] += back*upper*(.0029*G(x-.110,.068)*G(z-1.401,.096)
                           -.0026*G(x,.022)*G(z-1.358,.131))
    # Acromion, split of the deltoid, clavicular shelf and sternomastoid heads.
    clav = z-1.451-.131*x+.78*x*x
    d[:,1] += f*upper*G(x-.119,.078)*(.0031*G(clav-.011,.012)-.0038*G(clav,.010))
    d[:,1] += f*upper*.0023*G(x-.163-.308*(z-1.362),.012)*G(z-1.416,.055)
    tendon = x-.025-.300*(z-1.463)
    d[:,1] += neck*E(y,.004,-.067)*(.0022*G(tendon-.012,.008)-.0024*G(tendon,.011))
    d[:,1] -= neck*E(y,-.029,-.064)*.0013*G(x,.015)*G(z-1.509,.023)
    arm = E(t,.011,.125)*E(t,.468,.379)*E(x,.169,.249)*E(r,.136,.084)
    rad = (q-axis)/np.maximum(.025,r)[:,None]
    # Preserve wrist, emitter and forearm contacts; flatten the biceps tube on the inside.
    bicep = G(t-.181,.078)
    elbow = G(t-.300,.035)
    thickness = (-.0023*bicep+.0017*elbow-.0027*G(t-.387,.055)
                 +.0024*G(t-.157,.079)*E(y,.01,-.04)
                 -.0032*G(t-.236,.025)*E(y,.001,-.042)
                 +.0023*G(t-.120,.082)*E(y,-.002,.037))
    d += rad*(arm*thickness)[:,None]
    # Taper the cylindrical secondary flexor mass through the elbow. The distal
    # 98 mm of forearm retain their original socket and web-shooter contacts.
    beak = E(t,.301,.343)*E(t,.482,.439)*E(x,.343,.410)*E(r,.106,.07)
    expected = np.interp(t,[.298,.338,.366,.390,.415,.451,.485],
                         [.049,.050,.051,.051,.049,.045,.040])
    excess = np.clip(r-expected,-.004,.011)
    d -= rad*(beak*(.692*excess+.00275*G(t-.372,.049)))[:,None]
    # Two compression folds on the inside elbow, rather than evenly spaced rings.
    e = t-.308-.18*y+.21*(x-axis[:,0])+.0017*side
    pinch = (.00113*G(e+.011,.0054)-.0019*G(e+.004,.0064)+
             .0014*G(e-.008,.0069)-.0008*G(e-.018,.0056))
    d += rad*(arm*E(y,.01,-.033)*pinch)[:,None]
    # Asymmetric compressed cloth below the shoulder joint and across the hip.
    folds = np.zeros_like(x)
    for h,tilt,skew,gain in ((1.325,-.49,.2,.00126),(1.305,-.31,.12,.00092),
                              (1.238,.57,.05,.00091),(1.061,.32,.19,.00132),
                              (1.031,.245,-.32,.00172),(1.012,.19,.17,.00121)):
        a = z-h-tilt*(x-.137)-skew*y-.0028*side
        folds += gain*(G(a,.0065)-.72*G(a+.009,.007))*G(x-(.159 if h>1.23 else .136),.056)
    d[:,0] += folds*E(x,.073,.151)
    d[:,1] += folds*np.clip(y/.075,-1.,1.)
    # Tighten only the outer thigh, keeping soles, knee and ankle grip untouched.
    thigh = G(z-.708,.129)*E(z,.486,.577)*E(z,.922,.809)*G(x-.138,.102)
    d[:,0] -= thigh*(x-.122)*.049
    d[:,1] -= thigh*y*.039
    d[:,0] *= side
    breathe = np.zeros_like(p)
    lung = G(z-1.306,.136)*E(x,.219,.162)*E(z,1.491,1.409)
    breathe[:,1] = lung*(.0018*back-.0044*f)-.00165*waist*f*core
    breathe[:,0] = lung*p[:,0]*.014
    breathe[:,2] = .00265*lung
    gain = .46 if take=='Aftershock' else .62 if take in CONTACT else 1.
    return d*gain,breathe*gain


def neck_weights(o,p):
    """Extend the chest/neck blend over the trapezius on cloth and welt together.
    The short legacy weights changed direction at a single ring during head turns.
    """
    groups = [o.vertex_groups.get(k) for k in ('Chest','Neck','Head')]
    if not all(g is not None and not g.lock_weight for g in groups):
        return 0
    x,_,z = p.T
    x = abs(x)
    ids = np.flatnonzero((x<.133)&(z>1.431)&(z<1.634))
    if not len(ids):
        return 0
    X,Z = x[ids],z[ids]
    a = E(Z,1.432,1.545)*E(X,.133,.060)
    h = E(Z,1.516,1.598)
    # Quantised values sum to 1. Keep secondary twist/arm memberships untouched.
    allowed = {g.index for g in groups}
    torso_only = np.array([not any(v.group not in allowed and v.weight>.0001
                           for v in o.data.vertices[int(i)].groups) for i in ids],bool)
    chest = np.rint((1.-a)*384.).astype('i')
    head = np.rint(a*h*384.).astype('i')
    for g,w in zip(groups,(chest,384-chest-head,head)):
        order = np.flatnonzero(torso_only)
        if not len(order):
            continue
        order = order[np.argsort(w[order])]
        for batch in np.split(order,np.flatnonzero(np.diff(w[order]))+1):
            value = int(w[batch[0]])
            if value:
                g.add(ids[batch].tolist(),value/384.,'REPLACE')
            else:
                g.remove(ids[batch].tolist())
    return int(torso_only.sum())


def surface(me,v):
    """Nearest garment triangles. Local bind space only; no screen-space samples."""
    me.calc_loop_triangles()
    f = np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',f.ravel())
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


def nhood(o,n,sides):
    # Recover neighbours by topology rather than spatial proximity. Crossing
    # warp/weft intersections must never be sewn together by accidental proximity.
    pairs = np.empty((len(o.data.edges),2),'i')
    o.data.edges.foreach_get('vertices',pairs.ravel())
    a,b = (pairs//sides).T
    sel = (a!=b)&(a<n)&(b<n)
    a,b = a[sel],b[sel]
    a,b = np.minimum(a,b),np.maximum(a,b)
    i = np.arange(n)
    prev = i.copy()
    nxt = i.copy()
    step = b-a==1
    prev[b[step]] = a[step]
    nxt[a[step]] = b[step]
    # The only remaining edges on this topology are the closing ring.
    prev[a[~step]] = b[~step]
    nxt[b[~step]] = a[~step]
    return prev,nxt


def courses(o,p,d,tree,welt,stats):
    """Retension the actual 6-sided extrusions and press them into the corrected suit.
    A high row of collar trim is tucked under the cowl to prevent a dark tangle.
    """
    n = len(p)//6
    if n<5:
        return
    rings = p[:n*6].reshape(n,6,3)
    c = rings.mean(axis=1)
    r = rings-c[:,None,:]
    widths = np.linalg.norm(r,axis=2)
    ok = ((widths.max(axis=1)<.0021)&(widths.min(axis=1)>.00037)&
          (np.ptp(widths,axis=1)<.00089)&(c[:,2]>.104))
    if ok.sum()<n*.53:
        return
    prev,nxt = nhood(o,n,6)
    a = c+d[:n*6].reshape(n,6,3).mean(axis=1)
    tangent = unit(a[nxt]-a[prev])
    x,y,z = c.T
    collar = E(z,1.427,1.508)*E(abs(x),.172,.077)
    shoulder = G(z-1.442,.091)*E(abs(x),.320,.216)
    # Broadly relax the clavicle paths while retaining the scalloped web pattern
    # on the abs and sleeves. Preserve true contour endpoints.
    motor = (.30*shoulder+.61*collar)*ok*(prev!=np.arange(n))*(nxt!=np.arange(n))
    fair = a.copy()
    for _ in range(5):
        fair += (.5*(fair[prev]+fair[nxt])-fair)*(.56*motor)[:,None]
    norm = np.zeros_like(c)
    target = a.copy()
    if tree is None:
        return
    ids = np.flatnonzero(ok)
    for i in ids:
        hit,normal,_,dist = tree.find_nearest(fair[i].tolist(),.006)
        if hit is None:
            ok[i] = False
            continue
        target[i] = hit
        norm[i] = normal
    # Orient the smooth normal outward even when a mirrored strip has reverse winding.
    # The garment cage has consistent winding. A near-inside cord is a fitting
    # error, not evidence that its adjacent normal should point into the body.
    sign = np.median(np.sum((a[ok]-target[ok])*norm[ok],axis=1)) if np.any(ok) else 1.
    if sign<0.:
        norm *= -1.
    norm = unit(2.*norm+norm[prev]+norm[nxt])
    tangent = unit(fair[nxt]-fair[prev])
    norm = unit(norm-tangent*np.sum(norm*tangent,axis=1)[:,None])
    ok &= np.sum(norm*norm,axis=1)>.50
    scale = (.878 if welt else .894)-(.037 if welt else .089)*collar
    # The intermediate neck row occupies only 19 mm of throat height. Suppress
    # just that course by sinking it under the cloth; retain the vertical radials.
    hoop = E(abs(tangent[:,2]),.65,.20)*collar
    dip = .000085*hoop*E(z,1.503,1.518)*E(z,1.541,1.535)
    if welt:
        dip *= 0.
    lift = (.000717 if welt else .000659)+.000263*shoulder-.000076*collar-dip
    offset = r*scale[:,None,None]
    offset -= .070*np.sum(r*norm[:,None,:],axis=2,keepdims=True)*norm[:,None,:]
    new = target[:,None,:]+(norm*lift[:,None])[:,None,:]+offset
    delta = d[:6*n].reshape(n,6,3)
    delta[ok] = (new-rings)[ok]
    stats['laid_sections'] += int(ok.sum())
    stats['collar_sections'] += int((ok&(collar>.14)).sum())


def badge(p,d,tree,rear,stats):
    """Lift a flattened small spider relief onto the thorax. Re-seat the legs
    independently so widening the emblem does not leave tips hanging in space.
    """
    if tree is None or len(p) != 24*15+22*12+8*48*9:
        return
    n0 = 24*15
    n1 = n0+22*12
    new = p+d
    center = 1.335 if rear else 1.333
    x = p[:,0]
    h = p[:,2]-center
    new[:,0] += x*(.079 if rear else .047)
    new[:,2] += h*(.041 if rear else .167)
    if not rear:
        # Two distinct plates: narrower, pointed abdomen and smaller thorax.
        new[:,0] += np.sign(x)*.00183*E(abs(x),.021,.064)*G(abs(h)-.04,.033)
        new[:,2] -= .001
        new[:n0,0] *= .90+.15*E(h[:n0],-.035,-.007)
        new[n0:n1,0] *= .94
    direction = (0.,1. if rear else -1.,0.)
    sy = direction[1]
    for begin,end,segments in ((0,n0,24),(n0,n1,22),(n1,len(p),9)):
        seg = new[begin:end].reshape(-1,segments,3)
        for j,row in enumerate(seg):
            center3 = row.mean(axis=0)
            if segments==9:
                # Taper the last few mm to a cut metal point and relieve the ankle.
                t = (j%48)/47.
                border = .971+.115*G(t-.413,.228)-.108*E(t,.74,.99)
                row[:,0] = center3[0]+border*(row[:,0]-center3[0])
                row[:,2] = center3[2]+border*(row[:,2]-center3[2])
                height = .00209-.00130*E(t,.74,1.)
                row[:,1] = center3[1]+.73*(row[:,1]-center3[1])
            else:
                height = .00215
                row[:,1] = center3[1]+.705*(row[:,1]-center3[1])
            # A ray *from inside the body* follows the native breastplate form.
            hit,normal,_,dist = tree.ray_cast((float(center3[0]),0.,float(center3[2])),direction,.218)
            if hit is None or dist<.056:
                continue
            y = float(hit[1])+sy*height
            if abs(y-center3[1])<.022:
                row[:,1] += y-center3[1]
    d[:] = new-p
    stats['fitted_crests'] += 1


DIGIT = 'R3 · articulated seam'


def articulated_seams(o,p,bones,suffix):
    """Map each vertex to the closest finger spline *before* skinning.
    Fractional bone length supplies the transverse seam phase. A signed offset
    across the finger supplies the long seam. No rigid rings clipping flexed joints.
    """
    best = np.full(len(p),10.,dtype='f')
    chart = np.zeros_like(p)
    emboss = np.zeros_like(p)
    for digit in ('Index','Middle','Ring','Little','Thumb'):
        for j in (1,2,3):
            bone = bones.get('%s.%02d%s'%(digit,j,suffix))
            if not bone:
                continue
            a = np.asarray(bone.head_local,dtype='f')
            b = np.asarray(bone.tail_local,dtype='f')
            v = unit(b-a)
            l = float(np.linalg.norm(b-a))
            h = (p-a)@v
            nearest = a+np.clip(h,0.,l)[:,None]*v
            perp = p-nearest
            dist = np.linalg.norm(perp,axis=1)
            radius = .015 if digit=='Thumb' else .0113
            score = dist/radius
            use = score<best
            if not np.any(use):
                continue
            phase = j-1+np.clip(h/l,0.,1.)
            gate = E(score,1.48,1.15)*E(phase,.04,.34)*E(phase,2.87,2.60)
            # Sweep the cuff-side line around the phalanx rather than across the pad.
            axis = unit(np.cross(v,np.array((0.,-1.,0.),dtype='f')))
            cross = (perp@axis)/radius
            wave = phase+.041*np.sin(1.75*cross+.35*j)
            transverse = G(np.cos(np.pi*wave),.187)
            lengthwise = G(cross-.28,.169)
            chart[use,0] = wave[use]
            chart[use,1] = gate[use]
            chart[use,2] = cross[use]
            strength = .000205*gate*np.maximum(transverse,lengthwise)
            emboss[use] = (unit(perp)*strength[:,None])[use]
            best[use] = score[use]
    S.attrib(o.data,DIGIT,chart)
    return emboss


def liner(o,p):
    """POV glove inserts use a distinct +X longitudinal hand rig. Fit palm, heel,
    tendon ridges and joint valleys on all twelve finger meshes and their actual trim.
    """
    rig = S.skeleton(o)
    if not rig or not rig.data.bones.get('Palm') or np.max(abs(p))>.605:
        return None
    bones = rig.data.bones
    x,y,z = p.T
    d = np.zeros_like(p)
    dorsal = E(z,.001,.012)
    palm = E(z,.0,-.012)
    # Separate the thenar and hypothenar pads. Loading folds at the heel reach into
    # the forearm; grip pads, receiver sockets, and fingertip contact stay fixed.
    thumb = bones.get('Thumb.01')
    handed = 1. if thumb is None or thumb.head_local.y<0 else -1.
    across = handed*y
    d[:,2] += palm*(.00138*G(x-.050,.021)*G(across,.012)
                    -.00119*G(x-.042,.021)*G(across+.022,.012)
                    -.00089*G(x-.059,.022)*G(across-.025,.014))
    heel = x+.17*across+.0029*np.sin(104.*across)
    gathers = (.00075*G(heel+.014,.0039)-.00124*G(heel+.006,.0042)+
               .00086*G(heel-.0011,.004)-.00048*G(heel-.011,.0038))
    d[:,2] += gathers*(.58*dorsal-.74*palm)
    d[:,1] += .67*gathers*np.clip(y/.031,-1.,1.)
    for digit in ('Index','Middle','Ring','Little','Thumb'):
        start = bones.get(digit+'.01')
        if not start:
            continue
        x0,y0,z0 = start.head_local
        if digit!='Thumb':
            path = y-y0*(.484+.516*E(x,.011,x0))
            tendon = G(path,.0047)-.54*G(path-.0065,.0059)
            d[:,2] += dorsal*(.00096*tendon*G(x-.063,.030)
                             +.00109*G(x-x0+.004,.011)*G(y-y0,.009))
        rad = np.sqrt((y-y0)**2+(z-z0)**2)
        r0 = .014 if digit=='Thumb' else .010
        near = E(rad,r0*1.54,r0*1.01)*E(x,x0-.002,x0+.007)
        radial = np.zeros_like(x)
        for k in (1,2):
            bone = bones.get('%s.%02d'%(digit,k))
            if not bone:
                continue
            lo,hi = float(bone.head_local.x),float(bone.tail_local.x)
            station = x-hi+.12*(y-y0)-.091*(z-z0)
            radial += (.00056*G(station+.003,.0038)-.00049*G(station-.0017,.0024)
                       -.00039*G(x-.5*(lo+hi),.24*(hi-lo)))
        radial *= near*(.23+.77*dorsal)/np.maximum(.003,rad)
        d[:,1] += (y-y0)*radial
        d[:,2] += (z-z0)*radial
    return d


def glove(o,p,suffix,take,web):
    """Anatomical MCPs, extensor tendons, metacarpal valley and thenar crease.
    Clip to the neutral palm frame. Tips and exposed contact pads are pinned.
    """
    rig = S.skeleton(o)
    if not rig:
        return np.zeros_like(p),None
    bones = rig.data.bones
    palm = bones.get('Hand'+suffix)
    if not palm:
        return np.zeros_like(p),None
    origin = np.asarray(palm.head_local,dtype='f')
    axis = unit(np.asarray(palm.tail_local,dtype='f')-origin)
    sign = 1. if suffix=='.L' else -1.
    across = unit(np.cross(np.asarray((0.,-1.,0.)),axis))*sign
    front = unit(np.cross(axis,across))*sign
    frame = np.stack((across,front,axis),axis=1).astype('f')
    u = (p-origin)@frame
    if np.max(abs(u))>.36:
        return np.zeros_like(p),None
    a,b,c = u.T
    dorsum = E(a,-.002,.021)
    inside = E(a,.003,-.021)
    out = np.zeros_like(p)
    # Contact pads across the metacarpal arch and opposable thumb pad.
    pad = (.0015*G(b-.026,.019)*G(c-.045,.024)+.0019*G(b+.028,.019)*G(c-.055,.025)
           -.0018*G(b+.001,.017)*G(c-.052,.023))
    out[:,0] -= inside*pad
    out[:,0] += inside*(.0013*G(c-.064-.13*b,.0037)*G(b,.032)
                        +.00112*G(b-.010-.6*(c-.041),.004)*G(c-.048,.024))
    detail = np.zeros_like(c)
    pressure = take in CONTACT or take=='Aftershock'
    for digit in ('Index','Middle','Ring','Little','Thumb'):
        for j in (1,2,3):
            bone = bones.get('%s.%02d%s'%(digit,j,suffix))
            if not bone:
                continue
            start = (np.asarray(bone.head_local,dtype='f')-origin)@frame
            stop = (np.asarray(bone.tail_local,dtype='f')-origin)@frame
            vec = stop-start
            along = unit(vec)
            h = (u-start)@along
            length = float(np.linalg.norm(vec))
            perp = u-start-h[:,None]*along
            rad = np.linalg.norm(perp,axis=1)
            radius = .015 if digit=='Thumb' else .0117
            close = E(rad,1.61*radius,1.08*radius)
            if j==1 and digit!='Thumb':
                # Pull the proximal knuckle down into the first phalanx and separate
                # it from its neighbours, softening the block across the back of the hand.
                k = start[1]
                edge = G(b-k,.010)*G(c-start[2]+.005,.014)*dorsum
                out[:,0] += .00127*edge
                track = b-k*(.43+.57*E(c,.011,start[2]))
                out[:,0] += .00097*G(track,.0049)*G(c-.057,.026)*dorsum
                out[:,0] -= .00074*G(track+.007,.0045)*G(c-.069,.021)*dorsum
                detail += .6*edge
            base = h+.109*perp[:,1]-.071*perp[:,0]
            # First dorsal compression fold and softer return folds on each pad.
            crease = -.00053*G(base+.00071,.00187)+.00031*G(base-.0029,.00213)
            ridge = .00057*G(h,.0052)
            taper = -.00072*G(h-length*.51,length*.29)
            if j==3:
                taper *= E(h,.72*length,.34*length)
            if j==1:
                crease *= .45
                ridge *= .18
            tv = (crease+ridge+taper)*close*E(h,-.0075,-.0028)*E(h,length+.002,length-.003)
            out += perp*(tv/np.maximum(.006,rad))[:,None]
            detail += close*G(base,.0024)*.52
    if web and len(p)%5==0:
        r = u.reshape(-1,5,3)
        raw = r-r.mean(axis=1,keepdims=True)
        out -= .246*raw.reshape(-1,3)
    # The spread hand in the firing pose needs a flatter thenar silhouette.
    # Apply this to both the thumb pad and the stitched returning wrist edge.
    out[:,0] -= a*.112*G(c-.040,.040)*E(c,.109,.069)
    out[:,1] -= b*.047*G(c-.034,.035)*E(c,.094,.059)
    active = E(c,-.005,.021)
    if pressure:
        active *= .30+.34*dorsum
    out *= active[:,None]
    result = out@frame.T
    if take=='Pressure':
        # The pinned stunt glove already has individually rigged 3D finger trim.
        # Lay the red dorsal high spot and its trim together; do not double-print it.
        soften = E(a,.009,.024)*G(c-.086,.0164)*G(b,.062)
        result -= (.00574*soften)[:,None]*frame[:,0]
    elif not web:
        result += articulated_seams(o,p,bones,suffix)*(.41 if pressure else 1.)
    return result,np.stack((a,b,c),axis=1)


def true_lens(o,p,span,stats):
    """Recover the actual optically smooth dome behind a bent radial cage.
    The previous diaphragm deformed X and Z but kept the old depth samples;
    that produced a sharp facet through the iris. Preserve the moving rim."""
    if len(p)!=2376:
        return
    u,v = p[:,0],p[:,2]
    x = (u-u.mean())/max(.001,float(np.ptp(u)))
    z = (v-v.mean())/max(.001,float(np.ptp(v)))
    A = np.column_stack((np.ones_like(x),x,z,x*x,x*z,z*z,x*x*x,x*x*z,x*z*z,z*z*z))
    # Physical front surface uses the inner 16 of 18 concentric courses.
    ids = slice(200,1800)
    c = np.linalg.lstsq(A[ids].astype('d'),p[ids,1].astype('d'),rcond=None)[0]
    depth = A@c
    w = np.ones(len(p),dtype='f')
    w[:1800] = np.repeat(E(np.arange(18.),.0,3.),100)
    d = np.zeros_like(p)
    d[:,1] = np.clip(depth-p[:,1],-.0037,.0037)*w
    layer(o,p,d,'S3  /  08   Optical polish',stats,span)
    stats['optical_polish_mm'] = round(1000.*float(np.max(abs(d[:,1]))),4)
    # Surface and aperture remain editable and animate as before.
    smooth = np.ones(len(o.data.polygons),dtype=bool)
    o.data.polygons.foreach_set('use_smooth',smooth)


def optical_chart(p):
    """Elliptic edge rolloff on the actual deformed diffuser, never on the screen."""
    result = np.zeros((len(p),3),dtype='f')
    if not len(p):
        return result
    # In the full-size mask both lenses share a mesh; in the macro rig each has its own.
    if p[:,0].max()>.008 and p[:,0].min()<-.008 and np.ptp(p[:,0])>.091:
        sets = [p[:,0]>=0.,p[:,0]<0.]
    else:
        sets = [np.ones(len(p),dtype=bool)]
    for sel in sets:
        a = p[sel]
        if len(a)<3:
            continue
        # Best-fit principal axes allow either optical scale and any local orientation.
        center = a.mean(axis=0)
        _,axes = np.linalg.eigh(np.cov(a.T))
        ab = (a-center)@axes[:,[2,1]]
        lo,hi = np.percentile(ab,[.5,99.5],axis=0)
        q = (ab-.5*(lo+hi))/np.maximum(.5*(hi-lo),.0001)
        r = np.sqrt(np.sum(q*q,axis=1))
        result[sel] = np.stack((r,q[:,0],q[:,1]),axis=1)
    return result


PICKUP = 'R3 · contact and fatigue'
OPTIC = 'R3 · diffuser radius'


def pickup(p,tag,roles,palm=None):
    """Three native point channels: chalk transfer, fold occlusion, compression rib."""
    sx,y,z = p.T
    x = abs(sx)
    out = np.zeros_like(p)
    if palm is not None:
        a,b,c = palm.T
        inside = E(a,.004,-.019)
        out[:,0] = .28+.67*G(c-.092,.036)*E(a,.003,.019)+.44*inside*G(c-.06,.042)
        # A scalloped double saddle stitch follows the palm. It stops at the finger gaps.
        warp = b-.0075*np.sin(28.*c-.46)
        weft = c-.007*np.cos(213.*warp)+.12*b
        u = abs(np.sin(149.*warp))
        v = abs(np.sin(142.*(weft-.012)))
        palm_face = inside*E(c,.002,.019)*E(c,.103,.087)*E(abs(b),.052,.037)
        out[:,2] = np.maximum(G(u,.153),G(v,.163))*palm_face
        out[:,1] = .42*G(c-.063-.17*b,.0051)*inside+.26*G(c-.027,.006)
    elif roles.intersection({'study','hood'}):
        front = E(y,-.016,-.116)
        # Uneven transfer under the cheek, across the left temple and on the jaw.
        out[:,0] = (.11+.76*G(sx-.061,.029)*G(z-1.608,.034)
                    +.85*G(sx+.062,.024)*G(z-1.716,.032)
                    +.52*G(sx+.029,.028)*G(z-1.566,.028))*E(y,.043,-.051)
        out[:,1] = .61*E(z,1.59,1.53)*(1.-.67*front)
        out[:,2] = G(x-.057,.027)*G(z-1.584,.021)*front
    elif roles.intersection({'body','inset','red','study_body','piping','welt'}):
        left = E(sx,-.055,.113)
        collar = E(z,1.390,1.527)*E(x,.205,.060)
        out[:,0] = (.15+.85*G(z-1.44,.087)*G(x-.176,.065)*(.39+.61*left)
                     +.53*G(z-1.112,.151)*G(x-.13,.051)*(.88-.53*left)
                     +.81*G(z-.46,.081)*E(y,.002,-.043)
                     +.64*G(z-.147,.201)+.71*G(x-.43,.105)*G(z-1.21,.096))
        out[:,1] = .90*collar+.4*G(z-1.329,.059)*G(x-.182,.049)
        out[:,2] = (.63*G(x-.197,.067)*G(z-1.36,.059)
                    +.68*G(z-1.05,.084)*G(x-.128,.041)+.66*G(x-.429,.049))
    else:
        out[:,0] = .46
    return np.clip(out,0.,1.)


def split(b,attr,label):
    n = b.node('SeparateXYZ',label)
    b.put(n,0,b.attr(attr))
    return tuple(n.outputs)


def feed(node,key):
    socket = node.inputs[key]
    return socket.links[0].from_socket if socket.is_linked else socket.default_value


def reduce_bump(b,tree,scale):
    for n in list(tree.nodes):
        if n.type!='BUMP':
            continue
        b.put(n,'Strength',b.mul(feed(n,'Strength'),scale))


def fibres(b,tree,bs,base,studied,pressure,tension,rub,powder):
    """A second, finer warp and weft on the actual garment charts. Each strand
    crosses the next with a change of height. The broad knit below stays
    visible, and the highlight breaks up at selvage and contact folds."""
    pattern = tree.nodes.get('Warp × weft')
    if pattern and pattern.inputs[0].is_linked:
        coord = pattern.inputs[0].links[0].from_socket
    else:
        pitch = tree.nodes.get('Pitch') or tree.nodes.get('Pattern pitch')
        if not pitch:
            return base,powder
        coord = pitch.outputs[0]
    sep = b.node('SeparateXYZ','Fitted bias   /   warp and weft')
    b.put(sep,0,coord)
    u,v = sep.outputs[0],sep.outputs[1]
    tau = float(2.*np.pi)
    # About three visible yarn bundles per cell, offset rather than rectangular.
    x = b.add(b.mul(tau*2.37,u),b.mul(tau*.318,v))
    y = b.sub(b.mul(tau*3.91,v),b.mul(tau*.338,u))
    x = b.add(x,b.mul(.557,powder))
    y = b.add(y,b.mul(.732,rub))
    w = b.scalar('SINE',b.add(x,b.mul(.533,b.scalar('SINE',y))),title='Wale   /   over')
    f = b.scalar('COSINE',b.add(y,b.mul(.481,b.scalar('COSINE',x))),title='Course   /   under')
    # Folded crossover gives a dark hollow between twinned yarns, not bright dots.
    texture = b.add(.507,b.sub(b.add(b.mul(.283,w),b.mul(.239,f)),b.mul(.159,b.mul(w,f))))
    dist = b.node('CameraData','Fibre scale   /   avoid distant shimmer').outputs['View Distance']
    resolved = b.smooth(dist,.94,4.1,1.,.145,'Optical thread response')
    thread = b.add(.5,b.mul(resolved,b.sub(texture,.5)))
    density = b.smooth(thread,.145,.876,.812,1.112,'Yarn valley   /   snags')
    base = b.mix(1.,base,density,'Knit shadow   /   interlaced loops','MULTIPLY')
    # Low-frequency changes in nap follow pressure and thread direction.
    scuff = b.smooth(rub,.284,.724,.235,.873,'Uneven nap')
    p = b.add(b.mul(.535,scuff),b.add(b.mul(.293,thread),b.mul(.172,powder)))
    felt = b.smooth(p,.306,.736,.846,1.111,'Fibre packing')
    base = b.mix(.75,base,felt,'Broken pigment','MULTIPLY')
    # Torsion gives diagonal pinches in the jersey, concentrated at fitted
    # elbows, shoulder seams, palm and hip. No displacement at gripping tips.
    crease = b.add(b.mul(1.662,v),b.mul(.636,u))
    pleat = b.scalar('SINE',b.add(crease,b.mul(3.81,rub)),title='Quiet tension lines')
    crest = b.mul(b.smooth(pleat,.451,.99),tension)
    w = b.add(thread,b.add(b.mul(.29,powder),b.mul(.74,crest)))
    height = b.add(w,b.mul(.105,pressure))
    detail = b.node('Bump','Woven relief   /   secondary yarns')
    b.put(detail,'Height',height)
    b.put(detail,'Distance',.000128 if studied else .000163)
    b.put(detail,'Strength',.343 if studied else .408)
    if bs.inputs['Normal'].is_linked:
        b.put(detail,'Normal',feed(bs,'Normal'))
    b.put(bs,'Normal',detail.outputs['Normal'])
    return base,p


def fabric(b,tree,bs,kind,take):
    body = kind in {'body','inset','study_body'}
    glove = kind in {'glove','insert'}
    hood = kind in {'hood','study'}
    study = kind in {'study','study_body'}
    worn = 1. if take in RUBBLE else .78 if take in WORN else .315
    if take=='Pressure' and glove:
        worn *= .427
    base = feed(bs,'Base Color')
    pos = b.attr(S.BIND)
    transfer,shadow,tension = split(b,PICKUP,'Tailoring   /   chalk • seams • tension')
    indigo = .0
    if kind=='body':
        panel = tree.nodes.get('Panel relief · red to navy')
        if panel is not None:
            indigo = b.sub(1.,panel.outputs[0])
    elif kind=='inset':
        indigo = 1.
    # Deep red under flat frontal light. The navy panels have a separate, broader
    # specular lobe and break to a lighter blue at a grazing angle.
    oxide = (.835,.824,.805,1.) if not hood else (.884,.885,.872,1.)
    if study:
        oxide = (.972,.94,.93,1.)
    if kind=='insert' and take=='Relay':
        oxide = (.465,.459,.493,1.)
    dyes = b.mix(indigo,oxide,(.657,.699,.716,1.),'Oxblood • midnight yarn')
    base = b.mix(1.,base,dyes,'Dye bath','MULTIPLY')
    # No simulated cast-shadow image: the collar attenuation lives on the cloth.
    occlusion = b.sub(1.,b.mul(shadow,.297 if not glove else .187))
    base = b.mix(1.,base,occlusion,'Interfold absorption','MULTIPLY')
    # Two-scale dry scuffing: broad contact desaturates first, sparse individual
    # fibres retain limestone on their tips in the later wreckage scenes.
    warp = b.node('VectorMath','Bias   /   stretch the abrasion along the yarn')
    warp.operation = 'MULTIPLY'
    b.put(warp,0,pos)
    b.put(warp,1,(1.34,.78,1.98))
    rub = b.noise(warp.outputs[0],69.,3.05,'Ground stone • smears')
    powder = b.noise(pos,628.,2.25,'Concrete • broken particles')
    patch = b.mul(transfer,b.smooth(rub,.335,.72,.0,worn,'Pressure transfer'))
    dust = b.mul(patch,b.smooth(powder,.27,.73,.048,.335,'Dry grain'))
    base = b.mix(dust,base,(.199,.157,.129,1.),'Dust on high yarn')
    high = b.smooth(powder,.702,.788,.0,1.,'Loose ends')
    base = b.mix(b.mul(patch,b.mul(.26,high)),base,(.338,.29,.253,1.),'Powder tips')
    # Narrow wale contrast for macro shots: avoid the hard-edged rubber scales of R2.
    contrast = tree.nodes.get('Interstitial shadows')
    if contrast and contrast.type=='MAP_RANGE':
        b.put(contrast,3,.731 if hood else .706)
        b.put(contrast,4,1.025)
    reduce_bump(b,tree,.821 if hood else .917)
    base,nap = fibres(b,tree,bs,base,study,patch,tension,rub,powder)
    if glove:
        if kind=='glove':
            phase,gate,across = split(b,DIGIT,'Phalanx   /   fitted piping')
            across = b.scalar('ABSOLUTE',b.sub(across,.28))
            hoop = b.scalar('ABSOLUTE',b.scalar('COSINE',b.mul(phase,np.pi)))
            strand = b.smooth(across,.024,.086,1.,0.,'Side gusset')
            band = b.smooth(hoop,.034,.109,1.,0.,'Articulated piping')
            cord = b.mul(gate,b.scalar('MAXIMUM',strand,band))
            tension = b.scalar('MAXIMUM',tension,cord)
        base = b.mix(b.mul(tension,.824),base,(.016,.008,.011,1.),'Palm   /   inlaid seam')
        bevel = b.node('Bump','Palm   /   debossed welts')
        b.put(bevel,'Strength',.34)
        b.put(bevel,'Height',b.sub(1.,tension))
        b.put(bevel,'Distance',.00032)
        if bs.inputs['Normal'].is_linked:
            b.put(bevel,'Normal',feed(bs,'Normal'))
        b.put(bs,'Normal',bevel.outputs['Normal'])
    b.put(bs,'Base Color',base)
    rough = feed(bs,'Roughness')
    cloth = b.add(b.mul(rough,.492),.305 if hood else .291)
    cloth = b.add(cloth,b.smooth(nap,.29,.733,.171,.009,'Strand roughness'))
    cloth = b.sub(cloth,b.mul(indigo,.068))
    cloth = b.add(cloth,b.mul(.079,patch))
    b.put(bs,'Roughness',cloth)
    nap_gain = b.smooth(nap,.245,.797,.465,1.36,'Scattered highlight   /   fleece')
    sheen = b.mul(nap_gain,b.add(.033 if hood else .044,b.mul(.032,indigo)))
    if kind=='insert' and take=='Relay':
        sheen = b.mul(sheen,.587)
    b.put(bs,'Sheen Weight',sheen)
    b.put(bs,'Sheen Roughness',.702 if body else .764)
    b.put(bs,'Sheen Tint',(.598,.578,.605,1.))
    spec = b.add(.125 if hood else .145,b.mul(.067,indigo))
    b.put(bs,'Specular IOR Level',b.mul(spec,b.add(.575,b.mul(.83,nap))))
    b.put(bs,'Coat Weight',0.)
    b.put(bs,'Coat Roughness',.459)


def optics(b,tree,bs,kind,take,stats):
    study = kind!='lens'
    # The punched substrate sits behind a translucent return, not a black-and-white
    # halftone on the first surface. Attenuate the die edges *before* lighting.
    if study:
        r = tree.nodes.get('Substrate and ridge') or tree.nodes.get('Shaded relief')
        if r and r.type=='VALTORGB':
            signal = feed(r,'Fac')
            soft = .164 if kind=='veil' else .23
            b.put(r,'Fac',b.add(.774,b.mul(soft,b.sub(signal,.774))))
    else:
        mixer = tree.nodes.get('Light return · pearl')
        if mixer:
            signal = feed(mixer,0)
            b.put(mixer,0,b.add(.754,b.mul(.255,b.sub(signal,.754))))
    radius,_,_ = split(b,OPTIC,'Optical stack   /   rolled perimeter')
    rim = b.smooth(radius,.47,1.14,1.046,.785,'Falloff inside the gasket')
    gel = feed(bs,'Base Color')
    gel = b.mix(1.,gel,rim,'Diffuser depth','MULTIPLY')
    pearl = (.987,.995,1.,1.) if study else (1.057,.966,.932,1.)
    gel = b.mix(1.,gel,pearl,'Milk glass • first return','MULTIPLY')
    b.put(bs,'Base Color',gel)
    # Keep the action behind the visor: same pupil, same blink, same shutter,
    # but eliminate the distracting pinhole contrast over the natural iris.
    if kind=='veil':
        for g in list(tree.nodes):
            if g.type!='GROUP' or not g.node_tree:
                continue
            gate = g.node_tree
            mod = gate.nodes.get('Workshop transmission')
            if mod is None or gate.get(FLAG):
                continue
            gb = S.Nodes(gate)
            old = feed(mod,1)
            # Original moving diaphragm still gates the actual transparent shader.
            avg = gb.add(.341,gb.mul(.218,old))
            gb.put(mod,1,avg)
            gate[FLAG] = REV
            gb.finish(next(n for n in gate.nodes if n.type=='GROUP_OUTPUT'))
            stats['veil'] += 1
    if bs.inputs['Emission Color'].is_linked or not study:
        b.put(bs,'Emission Color',gel)
    if not study:
        boost = 1.19 if take in {'Pressure','Aftershock','Glance'} else 1.04
        b.put(bs,'Emission Strength',b.mul(boost,feed(bs,'Emission Strength')))
    b.put(bs,'Roughness',.407 if study else .375)
    b.put(bs,'Coat Weight',.082 if kind=='veil' else .105)
    b.put(bs,'Coat Roughness',.263)
    b.put(bs,'Specular IOR Level',.184)
    b.put(bs,'Metallic',.048)
    reduce_bump(b,tree,.135 if study else .247)


def hardware(b,tree,bs,kind,take):
    # Matched black levels for raised ink, injection-moulded stepped vanes, coated emblems
    # and the satin receiver. No glow on the rails; catchlights come from the shot.
    base = feed(bs,'Base Color')
    if kind in {'piping','welt'}:
        _,throat,_ = split(b,PICKUP,'Fine black cord   /   throat return')
        lift = b.add(.104,b.mul(throat,.202))
        ink = (.042,.018,.022,1.) if kind=='piping' else (.018,.012,.018,1.)
        base = b.mix(lift,base,ink,'Elastic pigment • red bleed')
        b.put(bs,'Base Color',base)
        b.put(bs,'Metallic',.033 if kind=='piping' else .012)
        b.put(bs,'Specular IOR Level',.128)
        rubber = b.noise(b.attr(S.BIND),737.,2.24,'Rubber   /   cured surface')
        rough = b.smooth(rubber,.221,.749,.517,.668,'Soft extruded welt')
        b.put(bs,'Roughness',b.add(rough,b.mul(.069,throat)))
        b.put(bs,'Coat Weight',.0)
        reduce_bump(b,tree,.743)
    elif kind in {'rail','groove'}:
        tint = (.571,.588,.622,1.) if kind=='rail' else (.753,.729,.725,1.)
        b.put(bs,'Base Color',b.mix(1.,base,tint,'Black anodised iris','MULTIPLY'))
        b.put(bs,'Metallic',.18 if kind=='rail' else .019)
        b.put(bs,'Roughness',.468 if kind=='rail' else .636)
        b.put(bs,'Specular IOR Level',.151 if kind=='rail' else .114)
        b.put(bs,'Coat Weight',.025 if kind=='rail' else .0)
        b.put(bs,'Coat Roughness',.337)
    elif kind in {'crest','back'}:
        b.put(bs,'Metallic',.35 if kind=='crest' else .114)
        b.put(bs,'Coat Weight',.074)
        b.put(bs,'Roughness',.414 if kind=='crest' else .487)
        b.put(bs,'Specular IOR Level',.207)
    elif kind in {'cartridge','mount'}:
        b.put(bs,'Roughness',.295 if kind=='cartridge' else .427)
        b.put(bs,'Specular IOR Level',.398 if kind=='cartridge' else .216)
        if kind=='cartridge':
            b.put(bs,'Base Color',b.mix(.217,base,(.412,.447,.471,1.),'Brushed nickel'))
            if take=='Pressure':
                plate = b.attr(S.BIND)
                mist = b.noise(plate,133.,2.1,'Contact • satin oxidation')
                etched = b.noise(plate,988.,2.64,'Grip • fine brushed silver')
                brush = b.mix(mist,(.337,.399,.451,1.),(.839,.873,.901,1.),'Nickel • reserve')
                b.put(bs,'Base Color',brush)
                b.put(bs,'Metallic',.628)
                b.put(bs,'Roughness',b.smooth(etched,.287,.698,.184,.391,'Frosted metal'))
                b.put(bs,'Coat Weight',.045)
                b.bump(bs,etched,.148,.000037)


def role(m,take):
    name = S.label(m.name)
    if name.startswith('r2 · s / '):
        return KINDS.get(name[len('r2 · s / '):])
    if name.startswith('r2 · '):
        name = name[len('r2 · '):]
    if take in CLOSE:
        if take=='Strain' and name.startswith('cowl • '):
            name = name[len('cowl • '):]
        return MACRO.get(name)
    if take in {'Reflection','End'} and name.startswith(('67 / ','69 / ')):
        return {'scarlet knit':'study','black pewter':'piping','rail':'rail',
                'groove':'groove','revealing mesh':'veil','diffuser':'study_lens',
                'glove':'glove','palm seam':'piping'}.get(name[5:])
    return None


def shader(m,kind,take,stats):
    if m.get(FLAG)==REV:
        return
    if not m.use_nodes or not m.node_tree:
        stats['preserve'].append(m.name+' • simple colour')
        return
    tree = m.node_tree
    bs = next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    out = next((n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'),None)
    if not bs or not out:
        stats['preserve'].append(m.name+' • non-standard finish')
        return
    b = S.Nodes(tree)
    if take=='Strain' and kind in {'study','study_lens'}:
        ramp = tree.nodes.get('Substrate and ridge')
        bump = tree.nodes.get('Woven relief')
        if ramp and bump:
            lens = kind=='study_lens'
            pitch = (95.,117.) if lens else (126.,37.)
            relief = S.relief(b,'Pattern',pitch,lens)
            b.put(ramp,'Fac',relief)
            b.put(bump,'Height',relief)
    if kind in {'body','inset','red','glove','insert','hood','study','study_body'}:
        fabric(b,tree,bs,kind,take)
    elif kind in {'study_lens','lens','veil'}:
        optics(b,tree,bs,kind,take,stats)
    else:
        hardware(b,tree,bs,kind,take)
    b.finish(out,870,715,237)
    m[FLAG] = REV
    stats['materials'] += 1


def cast_id(o):
    rig = S.skeleton(o)
    return rig.as_pointer() if rig else 0


def is_head(tag):
    return tag in S.HERO or tag.startswith(('mask • contoured shell','left • optical dome',
            'right • optical dome','left • stepped rail','right • stepped rail',
            'relief • facial courses','relief • occipital'))


def is_panel(tag):
    return tag=='seamless athletic form' or tag.startswith(('suit • raised','suit • fitted',
                                                           'crest •','embedded grit'))


def match_macro(o,roles,take):
    if take not in CLOSE or S.item(o):
        return False
    if 'study_body' in roles:
        return False
    if roles.intersection({'study','study_lens','rail','groove'}):
        return True
    if 'piping' in roles:
        path = [o.name]+[col.name for col in o.users_collection]
        if o.parent:
            path.append(o.parent.name)
        if any('torso' in S.label(s) or 'shoulder' in S.label(s) for s in path):
            return False
        return any('mask' in S.label(s) or 'cowl' in S.label(s) for s in path)
    return False


def insert_performance(scene,take,span,stats):
    """Bend the phalanges, not the whole arm. Compare the old and new distal
    endpoints in wrist space and solve the two proximal links to keep the
    original index and middle contacts on the receiver. No frame stepping."""
    from mathutils import Vector,Quaternion,Matrix
    from math import radians,sqrt
    U = Vector((1.,0.,0.))
    side = 'R' if take=='Relay' else 'L'
    rig = scene.objects.get('RIG | Glove.'+side)
    wrist = scene.objects.get('WRIST | '+side)
    if (not rig or not wrist or rig.parent!=wrist or rig.get(FLAG)==REV or
        not rig.animation_data or not wrist.animation_data):
        return
    def curves(obj,path,n):
        channels = {fc.array_index:fc for fc in obj.animation_data.action.fcurves
                    if fc.data_path==path}
        return [channels[i] for i in range(n)]
    def quaternion(c,f):
        return Quaternion([fc.evaluate(f) for fc in c]).normalized()
    def sample(c,f):
        return Vector([fc.evaluate(f) for fc in c])
    W = curves(wrist,'rotation_quaternion',4)
    L = curves(wrist,'location',3)
    path = {}
    for digit in ('Index','Middle','Ring','Little'):
        row = []
        for i in (1,2,3):
            b = rig.data.bones['%s.%02d'%(digit,i)]
            c = curves(rig,'pose.bones["'+b.name+'"].rotation_quaternion',4)
            row.append((b,b.matrix_local.to_quaternion(),c))
        path[digit] = row
    if take=='Relay':
        beat = [(1924,.08),(1929,.36),(1932,.70),(1935,.39),(1938,.64),
                (1941,.81),(1944,1.),(1946,.56),(1950,.28),(1953,.47),(1958,.15)]
    else:
        beat = [(1985,.16),(1989,.24),(1993,.68),(1996,.22),(2002,.76),
                (2005,.58),(2008,.33),(2012,.42),(2015,.76),(2018,1.),
                (2020,.87),(2024,.41),(2027,.23)]
    bends = {'Index':(-2.45,13.5,8.),'Middle':(-2.62,13.,7.4),
             'Ring':(-4.3,14.3,8.8),'Little':(-5.6,17.1,10.8)}
    frames,weights = np.asarray(beat).T
    edits = []
    worst = 0.
    peak = 0.
    lift_mm = .0
    centering_mm = .0
    peak_yaw = .0
    for f in range(span[0],span[1]+1):
        amp = float(np.interp(f,frames,weights))
        if take=='Reseat':
            amp *= .91
        result = {}
        for digit,bones in path.items():
            source = bones[0][0].head_local.copy()
            oldtip = source.copy()
            newtip = source.copy()
            before = Quaternion((1.,0.,0.,0.))
            after = before.copy()
            rows = []
            for j,(bone,basis,values) in enumerate(bones):
                q = quaternion(values,f)
                local = basis @ q @ basis.inverted()
                before = before @ local
                after = after @ local @ Quaternion((0.,1.,0.),radians(amp*bends[digit][j]))
                oldtip += before @ U * bone.length
                newtip += after @ U * bone.length
                rows.append((q,after.copy(),bone.length))
            result[digit] = (oldtip,newtip,rows)
        pinned = ('Index','Middle')
        offset = sum((result[k][0]-result[k][1] for k in pinned),Vector((0.,0.,0.)))*.5
        peak = max(peak,offset.length)
        oldq = quaternion(W,f)
        oldloc = sample(L,f)
        value = oldloc+oldq @ offset
        world_q = oldq
        contacts = {k:result[k][0]-offset for k in pinned}
        if take=='Reseat':
            # The pressure hand pivots about the straight line through both
            # fingertip contacts. Neither contact can wander under the roll.
            extent = np.interp(f,[1985,1992,1997,2002,2007,2011,2015,2018,2020,2024,2027],
                                [.0,.057,.214,.46,.187,.352,.616,1.,.683,.175,.059])
            stop = oldloc+oldq @ result['Index'][0]
            axis = (oldq @ (result['Middle'][0]-result['Index'][0])).normalized()
            sign = 1. if axis.cross(value-stop).z>=.0 else -1.
            drift = Quaternion(axis,radians(10.8*extent*sign))
            raised = stop+drift @ (value-stop)
            # Pivot the whole forearm out of the top of the insert. Two
            # concentric reach spheres define feasible proximal knuckles; the
            # centres derive from the unchanged distal receiver contacts. Solve
            # the intersection first, then reconstruct the individual joints.
            yaw = 18.6*extent
            peak_yaw = max(peak_yaw,yaw)
            orbit = Quaternion((.0,.0,1.),radians(yaw))
            targets = {k:oldloc+oldq @ result[k][0] for k in pinned}
            centre = .5*(targets['Index']+targets['Middle'])
            raised = centre+orbit @ (raised-centre)
            world_q = (orbit @ drift @ oldq).normalized()
            seed = raised.copy()
            for _ in range(3):
                for k in pinned:
                    rows = result[k][2]
                    radius = rows[0][2]+rows[1][2]-.00048*extent
                    local = path[k][0][0].head_local+(rows[2][1] @ U)*rows[2][2]
                    aim = targets[k]-raised-world_q @ local
                    if aim.length>radius:
                        raised += aim.normalized()*(aim.length-radius+.00003)
            for k in pinned:
                contacts[k] = world_q.inverted() @ (targets[k]-raised)
            centering_mm = max(centering_mm,1000.*(raised-seed).length)
            lift_mm = max(lift_mm,1000.*(raised.z-value.z))
            value = raised
            edits.append((W,f,world_q))
        edits.append((L,f,value))
        for digit,bones in path.items():
            oldtip,newtip,rows = result[digit]
            start = bones[0][0].head_local.copy()
            turns = [v[1] for v in rows]
            # Keep the corrected roll of the distal pad and reconstruct the arc
            # of its two parent joints with an analytic two-link triangle.
            if digit in pinned:
                L1,L2,L3 = [r[2] for r in rows]
                knuckle = contacts[digit]-start-(turns[2] @ U)*L3
                dist = knuckle.length
                n = knuckle.normalized()
                pole = turns[0] @ U
                pole -= n*pole.dot(n)
                if abs(L1-L2)<dist<L1+L2 and pole.length>1.e-6:
                    along = (L1*L1-L2*L2+dist*dist)/(2.*dist)
                    height = sqrt(max(0.,L1*L1-along*along))
                    joint = n*along+pole.normalized()*height
                    for i,v in enumerate((joint,knuckle-joint)):
                        turns[i] = (turns[i] @ U).rotation_difference(v.normalized()) @ turns[i]
                endpoint = start+offset
                for i,r in enumerate(rows):
                    endpoint += (turns[i] @ U)*r[2]
                residual = value+world_q @ (endpoint-offset)-oldloc-oldq @ oldtip
                worst = max(worst,residual.length)
            prior = Quaternion((1.,0.,0.,0.))
            for i,(_,basis,channel) in enumerate(bones):
                fitted = basis.inverted() @ prior.inverted() @ turns[i] @ basis
                if fitted.dot(rows[i][0])<0.:
                    fitted.negate()
                edits.append((channel,f,fitted.normalized()))
                prior = turns[i]
    if worst>.00165 or peak>.019:
        stats['preserve'].append('Liner contact limit: '+str((round(worst,6),round(peak,6))))
        return
    # Existing native Actions already have one key per frame. Validate all
    # tracks before writing any values or changing an interpolation handle.
    pending = []
    tracks = {}
    for channels,frame,values in edits:
        for fc,value in zip(channels,values):
            ptr = fc.as_pointer()
            if ptr not in tracks:
                tracks[ptr] = (fc,{int(round(k.co.x)):k for k in fc.keyframe_points})
            key = tracks[ptr][1].get(int(frame))
            if key is None or abs(float(key.co.x)-frame)>.001:
                stats['preserve'].append('Non-dense liner track at '+str(frame))
                return
            pending.append((key,float(value)))
    for point,value in pending:
        point.co.y = value
        point.interpolation = 'LINEAR'
    for fc,_ in tracks.values():
        fc.update()
    rig[FLAG] = REV
    stats['liner_contact'] = dict(hand=side,keys=len(pending),frames=span[1]-span[0]+1,
                                   wrist_mm=round(1000.*peak,4),lift_mm=round(lift_mm,4),
                                   yaw_deg=round(peak_yaw,2),centering_mm=round(centering_mm,4),
                                   residual_mm=round(1000.*worst,5))
    stats['animation_keys'] += len(pending)


def closeup_position(scene,stats):
    # Both the head carriage and the corresponding cervical loft live under
    # the same local gimbal. Raise that actor, not the lens or skyline.
    root = scene.objects.get('CTRL  /  stage')
    if root and not root.library and root.get(FLAG)!=REV:
        root.delta_location.x += .0016
        root.delta_location.z += .0152
        root[FLAG] = REV
        stats['cowl_shift_mm'] = [1.6,0.,15.2]


def rush_windup(p):
    # Profile turn of the near shoulder and collar at the gauntlet reset.
    # Ease out before the actual charge; never move the wrist or the emitter.
    x,y,z = p.T
    a = abs(x)
    delta = np.zeros_like(p)
    wall = G(z-1.390,.122)*E(a,.312,.201)*E(z,1.529,1.461)
    near = E(x,.028,.153)
    delta[:,0] = -.028*a*near*wall
    delta[:,1] = wall*x*.055
    delta[:,2] = wall*(.0032-.0117*near)
    return delta


def relay_release(scene,take,span,stats):
    """Keep the energy cuff centred on the extensor muscles through wrist
    flexion. Correct only the unconstrained hand during its failed reach."""
    from mathutils import Vector,Quaternion
    from math import radians
    from surge import linear
    socket = scene.objects.get('GX | WRIST AXES')
    device = scene.objects.get('RIG | Glove.R')
    def channels(obj,path,n):
        tracks = {fc.array_index:fc for fc in obj.animation_data.action.fcurves
                   if fc.data_path==path}
        return [tracks[j] for j in range(n)]
    def qAt(curves,f):
        return Quaternion([c.evaluate(f) for c in curves]).normalized()
    if socket and device and socket.parent==device.parent and not socket.animation_data:
        b = device.data.bones['Forearm']
        neutral = b.matrix_local.to_quaternion()
        fore = channels(device,'pose.bones["Forearm"].rotation_quaternion',4)
        roll = socket.rotation_euler.to_quaternion()
        socket.rotation_mode = 'QUATERNION'
        loc = Vector((-.171,-.00105,.00075))
        prev = None
        for f in range(span[0],span[1]+1):
            limb = neutral @ qAt(fore,f) @ neutral.inverted()
            socket.location = limb @ loc
            q = limb @ roll
            if prev and q.dot(prev)<0.:
                q.negate()
            prev = q
            socket.rotation_quaternion = q
            for k in ('location','rotation_quaternion'):
                socket.keyframe_insert(data_path=k,frame=f,group='S3  /  Follow extensor')
            stats['animation_keys'] += 7
        linear(socket)
        stats['forearm_cuff_mm'] = list(round(1000*x,3) for x in loc)
    if take!='Relay':
        return
    wrist = scene.objects.get('WRIST | L')
    if not wrist or wrist.library or wrist.get(FLAG)==REV:
        return
    R = channels(wrist,'rotation_quaternion',4)
    L = channels(wrist,'location',3)
    # Lift and rotate around an open index/middle fan. Unaltered before
    # full release, and completely back on the original path before re-grasp.
    beats = ((1936,.0),(1938,.106),(1941,.393),(1942,.649),(1943,.91),
             (1944,1.),(1945,.681),(1946,.236),(1947,.04),(1948,.0))
    times,amp = np.asarray(beats).T
    free = scene.objects.get('RIG | Glove.L')
    def distal(digit,f):
        joints = [free.data.bones[digit+'.0'+str(i)] for i in (1,2,3)]
        point = joints[0].head_local.copy()
        pose = Quaternion((1.,.0,.0,.0))
        for b in joints:
            basis = b.matrix_local.to_quaternion()
            values = channels(free,'pose.bones["'+b.name+'"].rotation_quaternion',4)
            pose = pose @ basis @ qAt(values,f) @ basis.inverted()
            point += pose @ Vector((b.length,.0,.0))
        return point
    lens = scene.camera
    cam = (channels(lens,'rotation_quaternion',4) if lens and lens.animation_data and
           lens.rotation_mode=='QUATERNION' else None)
    edits = []
    for f in range(1937,1948):
        w = float(np.interp(f,times,amp))
        old = qAt(R,f)
        q = Quaternion((0.,0.,1.),radians(25.6*w)) @ old
        pivot = Vector((.168,-.0291,-.0223))
        loc = Vector([t.evaluate(f) for t in L])
        loc += old @ pivot - q @ pivot + Vector((.0161,-.0093,-.0104))*w
        if free and cam and 1940<=f<=1946:
            # Free catch: pivot about the released index/middle pair. Turn
            # the thumb away from the lens so its tip returns inside the frame.
            crown = .5*(distal('Index',f)+distal('Middle',f))
            thumb = distal('Thumb',f)
            sensor = qAt(cam,f)
            current = q @ (thumb-crown)
            aim = sensor @ Vector((.015,-.092,-.063))
            d = current.rotation_difference(aim)
            amount = float(np.interp(f,[1940,1942,1943,1944,1945,1946],[.058,.371,.753,1.,.561,.139]))
            turn = Quaternion((1.,.0,.0,.0)).slerp(d,amount*min(1.,1.03/max(.01,d.angle)))
            new = (turn @ q).normalized()
            loc += q @ crown - new @ crown + sensor @ Vector((.003,.0201,-.005))*amount
            q = new
        edits.append((f,list(loc)+list(q)))
    for c,fc in enumerate(L+R):
        pts = {int(round(k.co.x)):k for k in fc.keyframe_points}
        for f,row in edits:
            if f in pts:
                pts[f].co.y = row[c]
                pts[f].interpolation = 'LINEAR'
                stats['animation_keys'] += 1
        fc.update()
    wrist[FLAG] = REV
    stats['free_release'] = [1937,1947]


def ejector_surface(name,c,m,r):
    mat = bpy.data.materials.new('S3 · '+name)
    mat.use_nodes = True
    mat.diffuse_color = tuple(c)+(1.,)
    t = mat.node_tree
    b = S.Nodes(t)
    t.nodes.clear()
    out = b.node('OutputMaterial','Finish')
    bs = b.node('BsdfPrincipled','Drawn alloy' if m>.3 else 'Pressure gasket')
    b.put(out,'Surface',bs.outputs[0])
    b.put(bs,'Metallic',m)
    b.put(bs,'Specular IOR Level',.393 if m>.3 else .17)
    b.put(bs,'Base Color',tuple(c)+(1.,))
    b.put(bs,'Coat Weight',.083 if m>.3 else .0)
    b.put(bs,'Coat Roughness',.268)
    # Brushed in the actual longitudinal direction of the cartridges.
    coord = b.node('TexCoord','Press direction').outputs['Object']
    a = b.node('VectorMath','Linear draw marks')
    a.operation = 'MULTIPLY'
    b.put(a,0,coord)
    b.put(a,1,(.31,4.1,3.92))
    etched = b.noise(a.outputs[0],301.,2.61,'Wear along the faces')
    b.put(bs,'Roughness',b.smooth(etched,.24,.76,r+.068,r-.057,'Machined response'))
    b.bump(bs,etched,.128,.000026)
    b.finish(out)
    return mat


def launch_carriage(scene,stats):
    """S06. Resolve the ejector in armature space at full extension, not in
    camera space. Write a small keyed feed adjustment at the launch. The
    control then works from any lens or reverse angle, with the cast hidden."""
    from mathutils import Matrix,Vector
    from math import sin,cos,pi
    from surge import Mesh,v,linear
    rig = scene.objects.get('RIG • Spider-Man')
    silk = scene.objects.get('Web   /   cast')
    if not rig or not silk or not silk.instance_collection or scene.objects.get('S3 · Spinneret pivot'):
        return
    src = next((o for o in silk.instance_collection.objects if o.type=='CURVE' and
                len(o.data.splines) and len(o.data.splines[0].points)>1),None)
    if not src:
        stats['preserve'].append('No physical cast source for spinneret')
        return
    def source():
        offset = -silk.instance_collection.instance_offset
        t = silk.matrix_world @ Matrix.Translation(offset) @ src.matrix_world
        pts = src.data.splines[0].points
        return t @ pts[0].co.xyz,t @ pts[1].co.xyz
    def pose():
        arm = rig.pose.bones['Forearm.R']
        wrist = rig.matrix_world @ rig.pose.bones['Hand.R'].head
        orient = rig.matrix_world @ arm.matrix @ Matrix.Translation((0.,arm.length,0.))
        return wrist,orient,(rig.matrix_world @ arm.head-wrist).normalized()
    prior = scene.frame_current
    sub = scene.frame_subframe
    offsets = {}
    try:
        scene.frame_set(454)
        tip,target = source()
        wrist,frame,x = pose()
        radial = tip-wrist
        z = (radial-x*radial.dot(x)).normalized()
        y = z.cross(x).normalized()
        datum = Matrix((x,y,z)).transposed()
        R = frame.to_3x3().inverted_safe() @ datum
        axial = -1000.*radial.dot(x)
        rise = 1000.*radial.dot(z)
        root = frame.inverted_safe() @ tip
        reverse = datum.transposed() @ (tip-target).normalized()
        if not (11.<rise<74. and -19.<axial<83.):
            stats['preserve'].append('Spinneret rest alignment '+str((axial,rise)))
            return
        for f in range(446,456):
            scene.frame_set(f)
            p,_ = source()
            _,t,_ = pose()
            offsets[f] = t.inverted_safe() @ p
    finally:
        scene.frame_set(prior,subframe=sub)
    anchor = bpy.data.objects.new('S3 · Spinneret pivot',None)
    rig.users_collection[0].objects.link(anchor)
    anchor.parent = rig
    anchor.parent_type = 'BONE'
    anchor.parent_bone = 'Forearm.R'
    anchor.empty_display_type = 'ARROWS'
    anchor.empty_display_size = .019
    anchor.rotation_mode = 'QUATERNION'
    anchor.rotation_quaternion = R.to_quaternion()
    anchor.location = root
    anchor.keyframe_insert(data_path='location',frame=440,group='S3  /  Feed stop')
    for f,p in offsets.items():
        anchor.location = p
        anchor.keyframe_insert(data_path='location',frame=f,group='S3  /  Feed stop')
    linear(anchor)
    parts = [ejector_surface('Anodised silver',(.624,.654,.682),.739,.288),
             ejector_surface('Nickel edge',(.806,.882,.930),.834,.177),
             ejector_surface('Carbon spacers',(.015,.024,.036),.141,.492),
             ejector_surface('Pressure warning',(.473,.022,.008),.318,.279)]
    q = Mesh()
    def rail(t,u,w):
        return v(axial+t,u,w-rise)
    # Two shaped silver pressure flasks. The base follows the true curvature
    # of the wrist and leaves a dark groove of elastomer beneath the lip.
    for sign in (-1.,1.):
        theta = -.286*sign
        c,s = cos(theta),sin(theta)
        section = np.asarray([[1.,.0,.0],[.0,c,s],[.0,-s,c]])
        a = rail(43.,sign*12.1,33.8)
        def pt(t,u,w):
            return a+v(t,u,w)@section
        q.plate(pt(2.,.0,-2.1),(68.,25.4,13.22),section,2)
        q.plate(pt(1.,.0,3.8),(63.,23.83,8.61),section,0)
        for k in range(2):
            t = -14.27+k*30.94
            q.plate(pt(t,0.,6.61),(29.37,23.36,9.41),section,0)
            q.plate(pt(t,.0,11.24),(28.,20.6,.91),section,1)
            q.plate(pt(t-14.8,.0,6.55),(1.27,24.28,9.34),section,2)
            for side in (-1.,1.):
                q.tube([pt(t-13.,side*10.8,10.8),pt(t+13.,side*10.8,10.8)],.584,1,7)
            for side in (-1.,1.):
                q.tube([pt(t+side*10.2,sign*9.,10.6),pt(t+side*10.2,sign*9.,12.1)],1.29,2,9)
        # Release catches, short plunger springs and central red tell-tale.
        q.plate(pt(-21.,-sign*12.,14.1),(36.1,4.61,4.8),section,2)
        q.plate(pt(-21.,-sign*12.,16.33),(36.5,4.18,1.43),section,3)
        q.tube([pt(-15.2,-sign*7.,13.7),pt(27.4,-sign*7.,13.7)],1.97,1,9)
        for k in range(9):
            t = -12.8+2.32*k
            q.tube([pt(t,-sign*7.,13.7),pt(t+.81,-sign*7.,13.7)],2.29,2,8)
    q.plate(rail(9.,0.,42.3),(28.73,18.44,14.6),np.eye(3),2)
    q.plate(rail(8.,0.,46.91),(30.21,17.88,7.47),np.eye(3),0)
    axis = np.asarray(reverse,dtype='f')
    start = v(0.,0.,0.)
    end = 14.8*axis
    bend = rail(-12.,.0,47.8)
    q.tube([start,end,bend,rail(5.,.0,47.8)],[4.8,5.17,5.4,6.44],0,14)
    q.tube([start-.25*axis,start+1.3*axis],3.19,2,16)
    for j in range(4):
        at = 1.48+3.86*j
        q.tube([start+at*axis,start+(at+1.71)*axis],5.92 if j==0 else 5.59,2 if j==2 else 1,16)
    for sign in (-1.,1.):
        q.tube([bend+v(0.,sign*5.8,.0),rail(3.,sign*9.4,47.5),
                rail(27.,sign*10.6,48.4)],1.23,1,8)
    o = q.build('Feed head • articulated ejector',anchor,parts,.414)
    o.name = 'S3 · Silver web shooter • feed and twin drums'
    o.data.name = o.name
    stats['animation_keys'] += 33
    stats['spinneret'] = dict(vertices=q.count,stop_mm=round(axial,3),
                    radial_mm=round(rise,3),feed_travel_mm=round(1000.*max((p-root).length for p in offsets.values()),3))


def pressure_clasp(scene,span,stats):
    """Turn the twin safety cartridges from the inside of the right forearm
    to the exposed dorsal face. Both retainers and sleeves share the same
    rotational solution. The heel guards stored in the same mesh stay put."""
    from mathutils import Matrix,Vector
    from math import atan2,pi
    rig = scene.objects.get('RIG • Spider-Man')
    if not rig or rig.library:
        return
    objects = [o for o in scene.objects if o.type=='MESH' and not o.library and
               S.item(o).startswith(('web shooters • cartridges','web shooters • receiver'))]
    metal = next((o for o in objects if 'cartridges' in S.item(o)),None)
    if not metal or metal.get(FLAG)==REV:
        return
    arm = rig.data.bones.get('Forearm.R')
    if not arm:
        return
    origin = np.asarray(arm.head_local,dtype='f')
    x = unit(np.asarray(arm.tail_local,dtype='f')-origin)
    def patch(q):
        u = q-origin
        axial = (u@x)
        radial = u-axial[:,None]*x
        radius = np.linalg.norm(radial,axis=1)
        ids = (axial>.123)&(axial<.283)&(radius<.073)
        return axial,radial,ids
    stations,offset,mask = patch(basis(metal))
    if int(mask.sum())!=448:
        stats['preserve'].append('Modified cartridge topology: '+str(int(mask.sum())))
        return
    oldradial = unit(offset[mask].mean(axis=0))
    prior = scene.frame_current
    sub = scene.frame_subframe
    try:
        scene.frame_set(3074)
        to_stage = rig.matrix_world @ rig.pose.bones[arm.name].matrix @ arm.matrix_local.inverted_safe()
        origin_eye = to_stage.inverted_safe() @ scene.camera.matrix_world.translation
        towards = np.asarray(origin_eye,dtype='f')-origin
        radial = unit(towards-x*np.dot(x,towards))
    finally:
        scene.frame_set(prior,subframe=sub)
    sin = float(np.dot(x,np.cross(oldradial,radial)))
    cos = float(np.dot(radial,oldradial))
    angle = atan2(sin,cos)+.342
    rot = np.asarray(Matrix.Rotation(angle,3,Vector(x.tolist())),dtype='f')
    for o in objects:
        p = basis(o)
        axial,side,idx = patch(p)
        n = int(idx.sum())
        if n not in (1648,448):
            stats['preserve'].append(o.name+' • mount topology '+str(n))
            continue
        local = side[idx]@rot.T
        if n==1648:
            # Keep the two existing pressure bands, but roll them less proud
            # of the wrist. They are eight-sided tubes, not a painted stripe.
            tubes = local[-848:].reshape(106,8,3)
            tubes[:] = .61*tubes+.39*tubes.mean(axis=1,keepdims=True)
        # Preserve a sliver of shadow between the wrist and the cover plate.
        count = 800 if n==1648 else n
        delta = np.zeros_like(p)
        local[:count] += .00235*radial
        delta[idx] = local-side[idx]
        layer(o,p,delta,'S3  /  11   Dorsal pressure reservoirs',stats,span,limit=.115)
        stats.setdefault('reservoir_turn',[]).append([o.name,n,round(angle*180./pi,2)])


def cuff_bow(p,side,rig):
    """An elastic bow over the first phalanx; vary the amount by finger.
    Taper onto the centre of the original tip, leaving contact endcaps in place."""
    hand = rig.data.bones['Hand'+side]
    origin = np.asarray(hand.head_local,dtype='f')
    axis = unit(np.asarray(hand.tail_local,dtype='f')-origin)
    dorsal = unit(np.cross(np.asarray((0.,-1.,0.)),axis))*(-1. if side=='.R' else 1.)
    out = np.zeros_like(p)
    for digit,peak in zip(('Index','Middle','Ring','Little'),(.00389,.00497,.00428,.00334)):
        a = rig.data.bones.get(digit+'.01'+side)
        b = rig.data.bones.get(digit+'.03'+side)
        if not a or not b:
            continue
        start = np.asarray(a.head_local,dtype='f')
        end = np.asarray(b.tail_local,dtype='f')
        limb = end-start
        t = (p-start)@limb/max(1.e-9,float(np.dot(limb,limb)))
        perp = p-start-t[:,None]*limb
        arc = np.sin(np.pi*np.clip((t+.04)/.93,0.,1.))**2
        arc *= E(np.linalg.norm(perp,axis=1),.0142,.01075)
        arc *= .866+.134*E(perp@dorsal,-.0098,.0098)
        out += (arc*peak)[:,None]*dorsal
    return out


def ridge_join(o,p,peer):
    """Bridge the pressure glove's four longitudinal seams. Each path
    joins the last knuckle course to the first loop on the existing digit.
    Coordinates are fitted before skinning, so loops don't float at extension."""
    if peer is None or len(peer.data.vertices)!=9276:
        return np.zeros_like(p)
    mesh = basis(peer).reshape(-1,6,3)
    centre = mesh.mean(axis=1)
    normal = unit(mesh[:,1]-mesh[:,5])
    nearest = np.full(len(p),.057,dtype='f')
    chart = np.zeros_like(p)
    shape = np.zeros_like(p)
    ring = np.arange(222,296)
    # 296 cuff loops, 10 x 34 warp rings. Then one block of 182 rows
    # per digit: 108 circumferential, 37 along the back and 37 inside.
    for digit in range(4):
        tip = 636+182*digit+108
        end = centre[tip]
        start = int(ring[np.argmin(np.linalg.norm(centre[ring]-end,axis=1))])
        base = centre[start]
        length = np.linalg.norm(end-base)
        if not .002<length<.039:
            continue
        along = unit(end-base)
        up = unit(normal[start]+normal[tip])
        side = unit(np.cross(along,up))
        t = ((p-base)@along)/length
        rel = p-(base+t[:,None]*(end-base))
        x = rel@side
        z = rel@up
        radius = np.sqrt(x*x+.29*z*z)
        gate = E(t,-.088,.14)*E(t,1.11,.867)*E(abs(z),.010,.0048)
        active = (radius<nearest)&(gate>.009)
        nearest[active] = radius[active]
        chart[active,1] = gate[active]
        chart[active,2] = .28+x[active]/.0092
        shape[active] = (.00029*G(x[active],.00083)*gate[active])[:,None]*up
    S.attrib(o.data,DIGIT,chart)
    return shape


def pressure_fit(o,p,delta,skin):
    # Refit each six-sided stitch as a whole. Keep the rounded section instead
    # of flattening it by shrinkwrapping the individual vertices separately.
    if len(p)!=9276 or not skin:
        return
    rings = (p+delta).reshape(-1,6,3)
    center = rings.mean(axis=1)
    outer = rings[:,1]-rings[:,5]
    verts = rings-center[:,None,:]
    for i,c in enumerate(center):
        hit,n,_,gap = skin.find_nearest(c.tolist(),.0044)
        if hit is None:
            continue
        normal = np.asarray(n,dtype='f')
        if np.dot(outer[i],normal)<0.:
            normal = -normal
        center[i] = np.asarray(hit,dtype='f')+.00044*normal
    value = center[:,None,:]+verts
    delta[:] = value.reshape(-1,3)-p


def timed_release(scene,stats):
    """S06. Load below the elbow, lift through the shoulder, snap and cast.
    Solve two real upper-limb links in metres, then carry the actual feed
    head, the physical lamp and eleven animated splines through the same beat."""
    from movement import Tracks,Rig,Camera,rail,V,Z,unit,ease
    from blocking import grip_ray
    from mathutils import Matrix,Vector
    from math import cos,sin
    anchor = scene.objects.get('S3 · Spinneret pivot')
    silk = scene.objects.get('Web   /   cast')
    arm = scene.objects.get('RIG • Spider-Man')
    if not anchor or not arm or not silk or not silk.instance_collection:
        return
    if anchor.get('release')==REV:
        return
    cut = next((m.camera for m in scene.timeline_markers if int(m.frame)==411 and m.camera),None)
    if not cut:
        cut = scene.objects.get('06   /   Web shot')
    if not cut:
        stats['preserve'].append('Could not resolve stage-six marks')
        return
    banks = {}
    def bank(ob):
        if ob not in banks:
            banks[ob] = Tracks(ob,scene.frame_start,scene.frame_end,{195,270,286,411})
        return banks[ob]
    rig = Rig(arm,bank(arm))
    if rig.bad:
        stats['preserve'].append(rig.bad)
        return
    bundle = []
    instance = silk.matrix_world @ Matrix.Translation(-silk.instance_collection.instance_offset)
    for o in silk.instance_collection.objects:
        if o.type!='CURVE' or len(o.data.splines)!=1:
            continue
        row = o.data.splines[0]
        if len(row.points)!=14 or row.type!='POLY' or not bank(o.data).ok:
            continue
        transform = instance @ o.matrix_world
        bundle.append((bank(o.data),list(row.points),transform.inverted_safe()))
    lamps = [(bank(o),bank(o.data)) for o in scene.objects if o.type=='LIGHT' and
             S.label(o.name)=='wrist / flash' and bank(o).ok and bank(o.data).ok]
    if len(bundle)!=11 or not bank(silk).ok:
        stats['preserve'].append('Altered emitter count '+str(len(bundle)))
        return
    # Position and pole landmarks of the lift; the grip-ray solver respects
    # the measured lengths of this particular performer's arm. Pole depth and
    # radius are independent of the active camera's angular field of view.
    move = [(431,373.,409.,.798,266.,362.,.917),
            (436,366.,429.,.767,270.,367.,.966),
            (440,359.,423.,.739,277.,365.,.952),
            (442,342.,389.,.715,282.,314.,.901),
            (444,316.,308.,.656,290.,277.,.866),
            (445,304.,246.,.636,294.,267.,.872),
            (446,307.,171.,.662,305.,262.,.885),
            (447,306.,118.,.713,317.,258.,.904),
            (448,310.,89.,.768,341.,260.,.882),
            (449,283.,158.,.69,351.,252.,.893),
            (450,271.,227.,.623,365.,267.,.873),
            (451,274.,231.,.605,361.,278.,.851),
            (452,273.,244.,.593,355.,287.,.844),
            (453,268.,254.,.57,349.,296.,.849),
            (454,268.,266.,.55,348.,302.,.868),
            (455,274.,268.,.55,348.,304.,.873)]
    gesture = [(431,.31,-.71,.55,-.71,.08,-.69,.41),
               (437,.804,-.362,.507,-.516,.061,-.741,.551),
               (440,.887,.143,.367,-.167,.33,-.874,.641),
               (444,.779,.279,.497,-.409,.366,-.793,.728),
               (446,.593,.513,.659,-.833,.287,-.397,.785),
               (447,.552,.807,.159,-.95,.207,-.18,.73),
               (448,.116,.943,.319,-.915,.063,-.284,.536),
               (449,-.319,.642,.659,-.714,.146,-.697,.496),
               (450,-.922,-.019,.259,-.158,.14,-.972,.062),
               (451,-.994,.078,.074,.017,.139,-.99,.042),
               (454,-.995,-.149,.046,.037,.141,-.992,.021)]
    arm_len = arm.data.bones['Forearm.R'].length
    bind = Matrix.Translation((0.,arm_len,0.))
    launch = 450
    def laid(cam,parent,length,x,y,d):
        # The desired elbow ray intersects the shoulder sphere in two places.
        # Select the closer of the two to the intended acting depth, not merely
        # the nearest point to the camera. A miss approaches the tangent.
        ray = cam.q @ V((x-480.+960.*cam.sx)*cam.width/(960.*cam.l),
                        (200.5-y+960.*cam.sy)*cam.width/(960.*cam.l),-1.)
        y0 = parent-cam.p
        a = ray.dot(y0)/max(1.e-10,ray.length_squared)
        closest = cam.p+a*ray
        residual = length*length-(closest-parent).length_squared
        if residual<1.e-9:
            return parent+unit(closest-parent)*length
        h = (residual/ray.length_squared)**.5
        depth = a-h if abs(d-a+h)<abs(d-a-h) else a+h
        return cam.p+depth*ray
    markers = {}
    worst_length = .0
    worst_gap = .0
    for f in range(432,456):
        c = Camera(cut,bank(cut),bank(cut.data),f)
        if not c.usable:
            stats['preserve'].append('Arm camera incompatible')
            return
        p = rig.pose(f)
        start = p.at('UpperArm.R')
        lengths = ((p.at('Forearm.R')-start).length,(p.at('Hand.R')-p.at('Forearm.R')).length)
        x,y,d,ex,ey,ed = rail(f,move)
        goal = grip_ray(c,p,x,y,d,.012)
        pole = c.p+c.q@V((ex-480.+960.*c.sx)*ed*c.width/(960.*c.l),
                         (200.5-ey+960.*c.sy)*ed*c.width/(960.*c.l),-ed)
        guide = ease(f,440,444)*(1.-ease(f,450,453))
        if guide>.001:
            elbow = laid(c,start,lengths[0],ex,ey,ed)
            hit = laid(c,elbow,lengths[1],x,y,d)
            depth = c.uv(hit)
            if depth and .556<depth.z<.921 and (elbow-pole).length<.231:
                goal = goal.lerp(hit,.887*guide)
                pole = pole.lerp(elbow,.923*guide)
        w = ease(f,431,438)*(1.-ease(f,450,454))
        # Keep the authored grip during the final hold. Both the upper and the
        # lower arm blend globally, without adding the rotation twice.
        if w>.0001:
            p.ik(-1,False,goal,pole,w=w,rebuild=True,keep_tip=True)
            a,b,d,rx,ry,rz,k = rail(f,gesture)
            direction = unit(c.q@V(a,b,d))
            forearm = unit(p.at('Hand.R')-p.at('Forearm.R'))
            if direction.dot(forearm)<.079:
                direction = unit(direction+forearm*(.079-direction.dot(forearm)))
            p.wrist(-1,direction,c.q@V(rx,ry,rz),w)
            engage = ease(f,447,450)
            p.fingers(-1,(k,.82*k+.12+.791*engage,.848*k+.105+.79*engage,
                         min(1.,1.106*k),.12+.58*k),5.4+10.7*engage,w)
        # Fan the exposed thumb away from the index on the recoil. Only the
        # proximal phalanx is rotated; the two distal hinges follow unbroken.
        open_thumb = ease(f,449,452)
        if open_thumb>.0001:
            key = 'Thumb.01.R'
            current = unit(p.end(key)-p.at(key))
            aim = unit(c.q@V(-.233,.915,.328))
            p.rotate(key,current.rotation_difference(aim) @ p.rot(key),.858*open_thumb)
        actual = ((p.at('Forearm.R')-start).length,(p.at('Hand.R')-p.at('Forearm.R')).length)
        worst_length = max(worst_length,*[abs(a-b) for a,b in zip(actual,lengths)])
        if p.dirty:
            p.write()
        if f<441:
            continue
        # Use the evaluated bone-tail attachment as the one and only source.
        # Even the first vertex's quiver is zero; use local positions per spline.
        feed = Vector(bank(anchor).read('location',f,anchor.location))
        tip = p.M('Forearm.R') @ bind @ feed
        if f in (441,444,446,447,448,449,450,451,452,453,454,455):
            def uv(pt):
                q = c.uv(pt)
                return [round(q.x,2),round(q.y,2),round(q.z,4)] if q else []
            markers[f] = {'elbow':uv(p.at('Forearm.R')),'wrist':uv(p.at('Hand.R')),
                          'mouth':uv(tip),'thumb':uv(p.end('Thumb.03.R'))}
        for lamp,watts in lamps:
            lamp.push('location',f,tip+c.q@V(.043,.048,.077),lamp.ob.location)
            power = rail(f,[(441,.0),(445,.012),(447,.038),(449,.139),(450,.595),
                             (451,1.168),(452,.862),(454,.659),(455,.506)])[0]
            watts.push('energy',f,(power,),(watts.ob.energy,))
        if f<445:
            continue
        hidden = float(f<launch)
        bank(silk).push('hide_render',f,(hidden,),(float(silk.hide_render),))
        if ('hide_viewport',0) in bank(silk).curves:
            bank(silk).push('hide_viewport',f,(hidden,),(float(silk.hide_viewport),))
        if f<446:
            continue
        # A tightly caught jet, with a flare at first release and a smaller
        # standing wave as the rope winds up under tension. Early frames are
        # guarded AND physically parked inside the retracted mouth.
        length = (.00003 if f<launch else
                  rail(f,[(450,.812),(451,1.492),(452,2.381),(453,3.744),(454,5.072),(455,5.68)])[0])
        spread = .0 if f<launch else rail(f,[(450,.034),(451,.021),(452,.0057),
                                              (453,.0041),(454,.0036),(455,.0034)])[0]
        ray = unit(c.q@V(-1.,.048+.003*sin(.93*f),.251))
        for j,(track,points,local) in enumerate(bundle):
            for k,point in enumerate(points):
                t = k/13.
                spring = min(1.,t*length*8.)
                freq = .624*j+.941*f
                twist = c.q@V(.0006*sin(freq+16.*t),
                             spread*sin(freq+16.*t),spread*.763*cos(1.43*freq+17.*t))
                destination = tip+ray*(t*length)+twist*spring
                q = local @ destination
                track.push(point.path_from_id('co'),f,(*q,1.),tuple(point.co))
                if k==0:
                    worst_gap = max(worst_gap,(local.inverted_safe() @ q-tip).length)
    if worst_length>.00016 or worst_gap>.00016:
        stats['preserve'].append('Mismatched launcher geometry '+str((worst_length,worst_gap)))
        return
    count = sum(b.commit() for b in banks.values())
    anchor['release'] = REV
    stats['release'] = dict(first=450,last=455,curves=len(bundle),lamps=len(lamps),keys=count,
                  bone_error_mm=round(1000.*worst_length,6),gap_mm=round(1000.*worst_gap,6),marks=markers)
    stats['animation_keys'] += count


def apply(scene,ctx):
    """Work on the loaded revision-two scene only. Sample and restore frames for S06/S65. No render or saves."""
    take = str(ctx['take'])
    span = (int(ctx.get('start',scene.frame_start)),int(ctx.get('end',scene.frame_end)))
    stats = dict(version=REV,take=take,objects=0,vertices=0,materials=0,sculpts={},
                 animation_keys=0,collar_weights=0,laid_sections=0,collar_sections=0,
                 fitted_crests=0,gloves=0,liner_parts=0,cowl_parts=0,macro_parts=0,optics=0,veil=0,
                 preserve=[],errors=[],already_applied=0)
    jobs = []
    surfaces = {}
    scale = .00073 if take=='Mask' else .000837
    for o in S.recursively_used(scene):
        if o.get(FLAG)==REV:
            stats['already_applied'] += 1
            continue
        mats = [(slot.material,role(slot.material,take)) for slot in o.material_slots
                if slot.material is not None]
        mats = [(m,k) for m,k in mats if k and not m.library]
        if not mats:
            continue
        if o.library or o.data.library or o.mode!='OBJECT':
            stats['preserve'].append(o.name+' • linked or in use')
            continue
        roles = {k for m,k in mats}
        tag = S.item(o)
        if o.data.users>1:
            o.data = o.data.copy()
        jobs.append((o,tag,mats,roles))
        if take=='Strain' and 'study' in roles:
            spanx = float(np.ptp(basis(o)[:,0]))
            # The calibrated cowl uses the same seven pieces but a different unit.
            if .035<spanx<1.4:
                scale = spanx/235.
    try:
        if take in {'Relay','Reseat'}:
            insert_performance(scene,take,span,stats)
            relay_release(scene,take,span,stats)
        elif take=='FirstStrike':
            launch_carriage(scene,stats)
            timed_release(scene,stats)
        elif take=='Mask':
            closeup_position(scene,stats)
        elif take=='Pressure':
            pressure_clasp(scene,span,stats)
    except Exception as exc:
        import traceback
        stats['errors'].append(['Glove and cowl controls',str(exc),traceback.format_exc(limit=4)])
    # Skin first: crest and embroidered trim fit the *new* neutral thorax.
    jobs.sort(key=lambda row:0 if row[1]=='seamless athletic form' else
              2 if row[1].startswith('knitted web • gloves') else 1)
    for o,tag,mats,roles in jobs:
        try:
            me = o.data
            p = basis(o)
            position = p
            palm = None
            if not np.isfinite(p).all():
                raise ValueError('Nonfinite neutral control cage')
            valid = np.max(abs(p))<2.48 and np.min(p[:,2])>-.075
            if is_panel(tag) and valid:
                delta,breath = torso(p,take)
                key = cast_id(o)
                if tag=='seamless athletic form':
                    surfaces[key] = surface(me,p+delta)
                elif tag.startswith(('suit • raised','suit • fitted')):
                    courses(o,p,delta,surfaces.get(key),tag.startswith('suit • fitted'),stats)
                elif tag.startswith('crest •'):
                    badge(p,delta,surfaces.get(key),'back' in tag,stats)
                if tag=='seamless athletic form' or tag.startswith(('suit • raised','suit • fitted')):
                    stats['collar_weights'] += neck_weights(o,p)
                layer(o,p,delta,'S3  /  01   Clavicle and athletic taper',stats,span)
                layer(o,p,breath,'S3  /  02   Thoracic cycle',stats,span,BREATH)
                if take=='Rush':
                    layer(o,p,rush_windup(p),'S3  /  09   Uncoil shoulder',stats,span,
                          ((2567,.0),(2576,.13),(2585,.59),(2597,1.),(2605,.73),
                           (2611,.24),(2617,.0),(2666,.0)))
            elif is_head(tag) and valid and np.min(p[:,2])>1.34 and np.max(p[:,2])<1.9:
                delta,flex = cowl(p,take)
                layer(o,p,delta,'S3  /  03   Mandible, temple and brow',stats,span)
                if 'hood' in roles or 'piping' in roles:
                    layer(o,p,flex,'S3  /  04   Breath through the mask',stats,span,JAW)
                stats['cowl_parts'] += 1
            elif take=='Mask' and any('cervical' in S.label(c.name) for c in o.users_collection):
                x = p[:,0]
                delta = np.zeros_like(p)
                delta[:,0] = .046*x*E(abs(x),.058,.165)
                delta[:,2] = .0054*G(abs(x)-.151,.073)
                layer(o,p,delta,'S3  /  10   Cervical sweep',stats,span)
            elif match_macro(o,roles,take):
                # Undo the workshop unit conversion, then apply a reduced version of
                # the volume correction. Preserve all authored shutter and jaw actions.
                factor = np.array([.000837,.000824,.000833],dtype='f')/scale
                position = p*factor+np.asarray([0.,-.044,1.65267],dtype='f')
                if (np.min(position[:,2])>1.435 and np.max(position[:,2])<1.9 and
                        np.max(abs(position[:,0]))<.179):
                    delta,_ = cowl(position,take)
                    weight = .40 if take=='Mask' else .73
                    layer(o,p,weight*delta/factor,'S3  /  05   Matched optical shell',stats,span)
                    stats['macro_parts'] += 1
            elif take in {'Relay','Reseat'} and me.attributes.get('Weft') is not None:
                delta = liner(o,p)
                if delta is not None:
                    if take=='Reseat' and S.skeleton(o).name.endswith('.L'):
                        weight = E(p[:,0],-.236,-.111)*E(p[:,0],.127,.055)
                        delta[:,1] += .119*weight*p[:,1]
                        delta[:,2] += .113*weight*p[:,2]
                    layer(o,p,delta,'S3  /  07   Palm heel and articulated liner',stats,span)
                    stats['liner_parts'] += 1
            elif tag.startswith(('glove.l','glove.r','glove web.l','glove web.r',
                                 'knitted web • gloves.l','knitted web • gloves.r')) and valid:
                suffix = '.L' if tag.endswith('.l') else '.R'
                web = tag.startswith(('glove web','knitted web'))
                delta,palm = glove(o,p,suffix,take,web)
                if palm is not None:
                    if take=='Pressure':
                        if not web:
                            peer = next((part for part,t,_,_ in jobs if
                                t=='knitted web • gloves'+suffix.lower()),None)
                            bridge = ridge_join(o,p,peer)
                            delta += bridge
                            stats['joined_ridge'+suffix] = int(np.count_nonzero(np.linalg.norm(bridge,axis=1)>.00004))
                            surfaces['pressure'+suffix] = surface(me,p+delta)
                        else:
                            pressure_fit(o,p,delta,surfaces.get('pressure'+suffix))
                        bow = cuff_bow(p,suffix,S.skeleton(o))
                        layer(o,p,bow,'S3  /  12   Digit compression',stats,span,
                              ((2955,.41),(2968,.77),(2977,.945),(2984,.75),
                               (2997,.52),(3012,.77),(3025,.82),(3059,.63),
                               (3066,.86),(3074,1.),(3088,.71),(3102,.864),(3131,.53)))
                    layer(o,p,delta,'S3  /  06   Palm arch and tendons',stats,span)
                    stats['gloves'] += int(not web)
            if 'veil' in roles:
                true_lens(o,p,span,stats)
            if roles.intersection({'lens','study_lens','veil'}):
                S.attrib(me,OPTIC,optical_chart(p))
                stats['optics'] += 1
            if not me.attributes.get(S.BIND):
                S.attrib(me,S.BIND,p)
            if roles.intersection({'piping','welt','glove','insert','hood','study',
                                   'body','red','inset','study_body'}):
                S.attrib(me,PICKUP,pickup(position,tag,roles,palm))
            for m,kind in mats:
                shader(m,kind,take,stats)
            me.update()
            o[FLAG] = REV
            stats['objects'] += 1
            stats['vertices'] += len(me.vertices)
        except Exception as exc:
            import traceback
            stats['errors'].append([o.name,str(exc),traceback.format_exc(limit=4)])
    print('[Scarlet]',take,stats['objects'],'parts;',stats['laid_sections'],'courses;',
          stats['animation_keys'],'motion keys;',stats['errors'],flush=True)
    return stats

