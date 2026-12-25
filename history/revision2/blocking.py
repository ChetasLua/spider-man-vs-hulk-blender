"""First contact / second blocking pass. Run AFTER movement, before atrium.
Native Blender FK, cut cameras, aperture, practical and individual spline keys.
The marks below are readings in a 960 x 401 active picture or metre coordinates,
NOT a plate. No reference pixels, external libraries, frame change handlers or
render-time operations are used. All coordinates are baked into editable actions.
"""
import bpy
from math import radians, sin, cos, atan2
from mathutils import Vector, Quaternion
from movement import V,X,Y,Z,O,R,unit,sat,rail,ease,beat,suf,align,limit,Tracks,Camera,find_cast

SIDES=(-1,1)
def tr(f,rows):
    return V(*rail(f,rows))
def fingers(s,sd,curl,spread=6.):
    s.fingers(sd,(curl*.75,curl*.92,curl,curl*1.02,.18+curl*.54),spread)

def pose_arm(p,sd,goal,pole,axis,dorsal,curl,spread=6.):
    p.ik(sd,False,goal,pole,rebuild=True)
    forearm=p.at('Hand'+suf(sd))-p.at('Forearm'+suf(sd))
    # Armatures have asymmetric rest hands. Limit the swing of the wrist with
    # respect to the actual pose, not the unattainable outstretched target.
    d=unit(axis);u=unit(forearm)
    if d.dot(u)<.16:
        v=d-u*d.dot(u)
        d=unit(u*.16+unit(v)*.987)
    p.wrist(sd,d,dorsal)
    fingers(p,sd,curl,spread)

def guard_ground(p,stats):
    # Heel, chin, wrist and shoulder allowances are skin radii in metres.
    candidates=[p.skull().z-.107,p.at('Pelvis').z-.113,p.at('Chest').z-.106]
    for side in SIDES:
        candidates.extend(p.at(b+suf(side)).z-r for b,r in
            [('UpperArm',.066),('Forearm',.04),('Hand',.035),('Thigh',.064),('Shin',.066),('Foot',.075)])
    lift=max(0.,-min(candidates))
    if lift>0.:
        p.move(Z*lift)
        stats['support_lift_mm']=max(stats.get('support_lift_mm',0.),round(lift*1000.,3))

def opening(f,s,h,c):
    # Window confrontation, low lens. Hold the heel contacts from movement.
    t=ease(f,195,267)
    camx,camz,dx,mm=rail(f,[(195,504.,203.,.113,30.8),(233,514.,209.,.096,31.35),
        (239,518.,205.,.09,31.4),(269,545.,195.,.053,31.2)])
    c.aim(V(0,.17,1.25),V(dx,1,.145),5.53+.037*t,mm,camx,camz,-.75)
    legs=[]
    # The plant must finish *before* the low hero angle. Do not adopt the
    # raised sole of a previous transition sample as a fixed contact.
    for sd in SIDES:
        step=ease(f,201,217) if sd<0 else ease(f,219,236)
        lift=beat(f,201,208,209,217) if sd<0 else beat(f,219,226,228,236)
        start=V(.428+.485*sd,1.204-.109*sd,.119)
        plant=V(.146+.492*sd,.532-.106*sd,.119)
        legs.append((sd,start.lerp(plant,step)+Z*(.136*lift),R(sd*14.-7.,8.*lift,0.)))
    root=h.at('Pelvis')
    press=ease(f,201,229)
    late=ease(f,240,269)
    root.z=rail(f,[(195,1.201),(205,1.189),(218,1.118),(232,1.021),(240,1.013),(265,.975),(269,.958)])[0]
    # The chest carries most of the closing distance. The chin dips a beat later.
    yaw,tilt,bank=rail(f,[(195,1.,7.,-2.),(205,-4.,12.,-3.),(222,-10.,19.,-4.),
        (236,-11.,25.,-6.),(249,-8.,24.,-4.),(269,-13.,31.,-6.)])
    h.body(root,R(yaw*.84,tilt*.53,bank*.71),R(yaw,tilt,bank),
           R(-12.-13.*press-3.*late,12.+12.*press+late*4.,-5.+late*6.))
    for sd,ankle,q in legs:
        h.ik(sd,True,ankle,root+V(.514*sd,-.76,-.22),rebuild=True)
        h.rotate('Foot'+suf(sd),q)
        sh=h.at('UpperArm'+suf(sd))
        hit=.17*late if sd<0 else .05*press
        tip=sh+V(sd*(.411+.143*press-.078*late),-.104-hit,-.869+.089*press-.119*late)
        pole=sh+V(sd*.711,.228,-.41)
        pose_arm(h,sd,tip,pole,V(.156*sd,-.26,-.94),V(sd,-.34,.07),.41+.372*late,6.-late*2.)
    # The smaller figure shifts weight rather than translating both footprints.
    s.rotate('Head',R(159.-4.*press,-18.-4.*press+4.*late,-2.-late*3.),.76)

def whip(f,s,h,c):
    # High reverse. The f272 shoulder is already filling the lens, not below
    # it. At 274 the leading boot travels across the right edge. Keep an
    # increasing roll through the whip, breaking the silhouette at its apex.
    B=R(180.)
    px,py,pz,spin,pitch,bank=rail(f,[
        (270,-.602,-.79,.882,-6.,  0.,  1.),
        (272,-.613,-.72,.892,23.,-4., -3.),
        (274,-.758,-.57,1.03,33.,-20.,-56.),
        (277,-.851,-.16,1.31,77.,-17.,-97.),
        (280,-.883, .08,1.76,119.,17.,-110.),
        (283,-.712, .13,2.36,147.,37., -68.),
        (285,-.601, .41,2.59,167.,21., -37.)])
    u=ease(f,271,275);v=ease(f,273,281)
    hip=V(px,py,pz)
    a=B@R(spin,pitch,bank)
    b=B@R(spin+15.-31.*v+11.*beat(f,270,272,272,275),pitch+4.,bank+7.)
    head=B@R(spin+26.-42.*v,pitch-14.+19.*u,bank+9.)
    s.body(hip,a,b,head)
    for sd in SIDES:
        sh=s.at('UpperArm'+suf(sd))
        if sd<0:
            offset=tr(f,[(270,-.12,-.05,-.527),(272,.271,-.313,-.107),(274,-.408,-.19,-.041),
                     (277,-.424,-.21,.29),(281,.147,-.28,.389),(285,.349,.219,.071)])
            pole=B@V(-.557,-.209,-.086+.295*v)
        else:
            offset=tr(f,[(270,.103,.01,-.571),(272,.487,.062,-.159),(274,.441,-.112,.294),
                      (277,.375,-.127,.356),(281,-.178,-.417,-.03),(285,-.284,-.174,-.271)])
            pole=B@V(.64,.124,-.132+.174*v)
        pose_arm(s,sd,sh+B@offset,sh+pole,B@offset,b@V(sd,-.06,.19),.41-.24*u,9.)
        close=ease(f,270,275)
        target=hip+a@V(.188*sd,.061,-.782)
        target=target.lerp(hip+B@V(.678,.17,.179),close*(1.-v)) if sd<0 else target.lerp(hip+a@V(.359,.287,-.44),u)
        s.ik(sd,True,target,hip+a@V(.29*sd,-.641,-.192),rebuild=True)
        s.rotate('Foot'+suf(sd),a@R(sd*9.,17.+25.*u))
    # This reverse explicitly omits the giant from the render layer. Keep the
    # offscreen pulling hand on the captured boot for the 3-D inspection rig.
    if f>=275:h.move(s.at('Foot.R')-h.end('Hand.R'))
    x,y,d,pan,tilt,roll=rail(f,[
        (270,437.,114.,2.01,-.019,-.417,  .7),(272,440.,91.,1.747,.042,-.36,1.6),
        (274,346.,107.,1.714,.124,-.34,-5.),(277,269.,118.,1.966,.285,-.14,-19.),
        (280,327.,49.,2.189,.42,.036,-35.),(283,349.,-34.,2.273,.511,.22,-43.),
        (285,382.,-88.,2.367,.598,.326,-47.)])
    c.aim(s.skull(),V(pan,-1.,tilt),d,31.75,x,y,roll)

# Fifth setup: the camera is now across the action, +Y windows on frame left.
# B maps shot-right, depth, height to the existing world coordinates. This is
# a proper rotation, not a reflected lens, negative actor scale or edit flip.
B=R(-70.2011)
AIM=V(0.,.17,0.)
def P(x,y,z):
    return AIM+B@V(x,y,z)

# Screen observations used for staging: 286 forearm across highlights,
# 306 overhead, 323 impact, 340 foreground fist, 375 heave, 409 turned back.
def giant(f,h):
    x,y,z,yaw,pitch,bank=rail(f,[
        (286,-.162, .123,1.204, -19., -6., 20.),
        (291,-.131, .113,1.224,  -8.,-10., 21.),
        (298,-.084, .216,1.198,  11.,-14., 14.),
        (305,-.063, .214,1.164,  34.,  1., 16.),
        (311, .092, .171,1.051,  39., 17.,  4.),
        (317, .201, .143, .823,  21., 39., -9.),
        (322, .237, .107, .716,  12., 55., -5.),
        (328, .226, .159, .768,   6., 43.,  1.),
        (340, .203, .151, .817,   6., 39.,  1.),
        (354, .083, .182, .761,  -9., 48.,  9.),
        (366,-.081, .167, .881, -15., 43.,  8.),
        (375,-.113, .223, .982,  -6., 39., 11.),
        (384,-.021, .271,1.129,  29., 24.,  6.),
        (394, .213, .173,1.094,  67., 21., -9.),
        (402, .443, .092,1.103, 132., 27.,  5.),
        (410, .733, .158,1.132, 176., 39.,  9.)])
    root=P(x,y,z)
    recoil=beat(f,306,319,325,346)
    # Counterturn before the elbow has peaked; settle the chin after impact.
    head_yaw,head_pitch=rail(f,[(286,-27.,6.),(292,-2.,12.),(300,26.,-7.),(305,38.,14.),
        (312,11.,32.),(319,5.,51.),(326,1.,33.),(341,-12.,21.),(355,-21.,32.),
        (375,3.,41.),(383,38.,17.),(394,86.,14.),(403,159.,32.),(410,180.,44.)])
    h.body(root,B@R(yaw*.91,pitch*.66,bank*.53),B@R(yaw,pitch,bank),B@R(head_yaw,head_pitch,bank*.52))
    # Two independent pivots under the turn. No full-body transform of feet
    # as the shoulders lead the last half of this camera passage.
    turn=ease(f,379,409)
    for sd in SIDES:
        if sd==-1:
            a,b,l=rail(f,[(286,-.62,.147,.132),(378,-.62,.147,.132),(390,-.126,.556,.242),
                           (397,.599,.516,.132),(402,.599,.516,.132),(407,1.047,.408,.191),(410,1.222,.325,.132)])
        else:
            a,b,l=rail(f,[(286,.556,-.038,.132),(293,.556,-.038,.132),(302,.603,-.185,.182),
                          (311,.723,-.061,.132),(392,.723,-.061,.132),(399,.572,-.316,.259),(406,.174,-.097,.132)])
        p=P(a,b,l)
        h.ik(sd,True,p,root+h.rot('Pelvis')@V(sd*.76,-.714,-.368),rebuild=True)
        h.rotate('Foot'+suf(sd),B@R(sd*18.+turn*168.,4.*sin(turn*3.14159)))
    right=tr(f,[
        (286,-.602,-.017,1.906),(289,-.696,-.191,2.193),(295,-.506,-.329,2.618),
        (300,-.394,-.375,2.917),(304,-.102,-.341,3.006),(307,.237,-.28,2.874),
        (312,.624,-.546,1.988),(317,.814,-.692,.936),(322,.591,-.834,.241),
        (327,.087,-1.132,.324),(333,-.139,-1.176,.462),(340,-.111,-1.208,.591),
        (346,-.084,-1.195,.537),(353,-.287,-.989,.495),(363,-.526,-.607,.676),
        (371,-.497,-.729,1.127),(375,-.438,-.918,1.263),(382,-.782,-.613,1.122),
        (389,-.469,-.243,1.138),(397,.433,-.041,1.092),(410,1.289,.319,.803)])
    left=tr(f,[
        (286,1.519,-.183,1.533),(291,1.437,-.112,1.121),(299,1.029,-.174,.807),
        (306,1.273,-.121,1.142),(313,1.112,-.26,1.004),(322,1.161,-.613,.292),
        (332,1.007,-.697,.285),(345,.921,-.683,.274),(357,.927,-.583,.513),
        (369,.816,-.741,.759),(375,.887,-.592,.844),(384,.931,-.283,1.072),
        (395,.612,.112,.973),(400,.181,.196,.994),(410,-.161,.417,.833)])
    hand=tr(f,[(286,-.26,-.19,.91),(293,-.12,-.24,.97),(299,.103,-.04,1.),
          (304,.791,-.129,.55),(308,.944,.21,-.24),(314,.37,.079,-.91),
          (321,-.212,-.47,-.545),(329,-.121,-.431,.02),(340,.134,-.89,.133),
          (347,.144,-.718,-.111),(357,.04,-.27,-.81),(375,.43,-.27,-.395),
          (385,.14,-.49,-.63),(399,.289,.31,-.76),(410,.3,.24,-.79)])
    pole=tr(f,[(286,-.78,.143,1.437),(293,-.946,.091,1.96),(301,-.778,-.143,2.765),
                 (306,-.702,-.118,2.682),(313,-.386,-.073,1.937),(320,-.644,-.507,.594),
                 (340,-.821,-.461,.881),(356,-.832,-.112,.822),(374,-1.038,-.572,1.807),
                 (382,-.789,.113,1.121),(393,-.012,.513,1.137),(410,1.467,-.049,1.462)])
    closed=1.-ease(f,314,328)
    pose_arm(h,-1,AIM+B@right,AIM+B@pole,B@hand,B@V(-.8,-.224,.071),.39+.264*closed,4.)
    mount=ease(f,376,406)
    fwd=V(.773,-.127,-.382).lerp(V(.14,-.21,-.935),ease(f,286,294))
    elbow=h.at('UpperArm.L')+h.rot('Chest')@V(.73,.16,-.521)
    brace=beat(f,314,322,345,365)
    fwd=fwd.lerp(V(.272,-.887,-.343),brace)
    pose_arm(h,1,AIM+B@left,elbow,B@fwd,B@V(1.-2.*mount,-.283,.172),.347+.213*recoil,6.)

def swing(f,s,h,stats):
    # Captured ankle is the pivot, never a stretchy leg. The hip is brought
    # into the IK sphere before solving; the grip then releases in the dust.
    anchor=h.end('Hand.R')
    delta=tr(f,[
       (286,-.037,.17,.324),(289,-.118,.198,.487),(295,-.33,.103,.591),
       (301,.37,-.02,.373),(305,.392,.018,-.096),(308,.447,.173,-.194),
       (312,.477,.44,-.281),(317,.221,.554,-.357),(322,-.213,.711,-.043)])
    spin,pitch,bank=rail(f,[
       (286,-11., 9.,-18.),(291,  4., 21.,-52.),(298,-33., 14.,-106.),
       (303,-14., 12.,-164.),(306,  6., 14.,-207.),(311,28.,-12.,-258.),
       (317, 32., 29.,-283.),(320,39., 51.,-299.),(325,58.,67.,-360.),
       (338,61., 65.,-367.),(352,53.,56.,-391.),(364, 4.,49.,-380.),
       (378, 2., 47.,-369.),(388,44.,36.,-361.),(400,115.,38.,-349.),(410,169.,42.,-357.)])
    # Action clears to the hidden side of the body at impact. The release
    # hand touches down, then his two hands climb to the shoulder blades.
    ground=tr(f,[(315,1.031,.206,.951),(321,.657,.279,.343),(326,.213,.865,.265),
                   (337,-.049,.883,.263),(349,-.211,.856,.323),(361,-.264,.768,.559),
                   (369,-.158,.663,.976),(378,-.112,.754,1.378),(390,.118,.568,1.91)])
    letgo=ease(f,315,323)
    ride=ease(f,368,392)
    climb=ease(f,341,374)
    hip=(anchor+B@delta).lerp(AIM+B@ground,letgo)
    hip=hip.lerp(h.at('Neck')+h.rot('Chest')@V(.036,.458,-.269),ride)
    a=B@R(spin,pitch,bank)
    b=B@R(spin-13.,pitch+7.,bank-11.+13.*climb)
    d=B@R(spin-22.,pitch-12.,bank-4.)
    s.body(hip,a,b,d)
    if f<323:
        loc=s.at('Thigh.R');r=(s.at('Shin.R')-loc).length+(s.at('Foot.R')-s.at('Shin.R')).length
        s.move((anchor-loc-limit(anchor-loc,r-.005))*(1.-letgo))
    hip=s.at('Pelvis')
    for sd in SIDES:
        pole=hip+a@V(sd*.479,-.517,-.194)
        free=hip+a@V(sd*.45,.262,-.423)
        tuck=1.-ease(f,288,298)
        if sd<0:
            free=anchor.lerp(free,letgo)
            pole=pole.lerp(hip+B@V(.019,-.531,-.263),tuck)
        else:
            # Fold the loose boot against the window side. The old free leg
            # extended across the giant's eye on the first two exposures.
            free=free.lerp(hip+B@V(-.324,.244,.197),tuck)
            pole=pole.lerp(hip+B@V(-.476,.314,-.247),tuck)
        g=hip+B@V(-.543+sd*.257,.237+sd*.352,-.126)
        g.z=.094+.123*beat(f,326,333,342,353)*(1. if sd>0 else .28)
        foot=free.lerp(g,ease(f,316 if sd>0 else 323,328))
        seat=h.at('Chest')+h.rot('Chest')@V(sd*.447,.227,-.525)
        foot=foot.lerp(seat,ease(f,356,389))
        s.ik(sd,True,foot,pole,rebuild=True)
        s.rotate('Foot'+suf(sd),a@R(8.*sd,29.),1.)
        s.rotate('Foot'+suf(sd),B@R(41.+18.*sd,1.),beat(f,317,325,358,372))
        sh=s.at('UpperArm'+suf(sd))
        out=b@V(.338*sd,-.093,.462)
        trail=b@V(.474*sd,-.178,-.242)
        out=out.lerp(trail,ease(f,298,312))
        out=out.lerp(B@V(-.274 if sd<0 else .223,-.194,-.287),tuck)
        spread=sh+out
        floor=V(sh.x,sh.y,.061)+B@V(sd*.288,-.184,.0)
        target=spread.lerp(floor,ease(f,315,325))
        hold=h.at('Neck')+h.rot('Chest')@V(sd*.278,-.045,-.114)
        target=target.lerp(hold,ease(f,344+(sd>0)*5,377+(sd>0)*3))
        pole=(sh+b@V(sd*.543,.173,-.143)).lerp(sh+B@V(sd*.281,.102,.056),tuck)
        wristdir=out.lerp(B@V(sd*.573,-.877,-.115),letgo)
        wristdir=wristdir.lerp(h.rot('Chest')@V(-sd*.24,-.853,-.174),climb)
        pose_arm(s,sd,target,pole,wristdir,b@V(sd,-.656,.24),.162+.397*climb,8.)
    if 315<=f<=382:guard_ground(s,stats)
    # Correct only the last few millimetres of the no-slip constraint.
    if f<=315:
        miss=anchor-s.at('Foot.R')
        if miss.length>.000001:s.move(miss)
        stats['ankle_clamp_mm']=max(stats.get('ankle_clamp_mm',0.),round((anchor-s.at('Foot.R')).length*1000.,5))

def fifth(f,s,h,c,stats):
    giant(f,h);swing(f,s,h,stats)
    aim_z,tilt,dist,mm,u,v,roll=rail(f,[
        (286,1.872,.22,3.841,31.5,482.,208.,-1.5),(295,1.907,.229,3.819,31.5,481.,204.,-.71),
        (305,1.896,.22,3.807,31.5,482.,203.,-.2),(311,1.632,.16,3.82,31.5,483.,194.,-.9),
        (318,1.041,.027,3.893,31.5,507.,201.,-2.35),(323,.936,-.058,3.803,31.5,531.,203.,1.34),
        (327,1.04,-.019,3.868,31.5,528.,200.,-.89),(340,1.214,.017,3.831,31.5,542.,221.,.67),
        (357,1.164,.034,3.868,31.5,519.,202.,.1),(375,1.566,.139,3.899,31.5,484.,196.,-.7),
        (387,1.784,.196,3.902,31.5,483.,204.,-.4),(410,1.827,.206,3.921,31.5,509.,200.,-.4)])
    impact=beat(f,316,320,322,338)
    c.aim(P(0.,0.,aim_z),B@V(.021*impact,1.,tilt),dist,mm,u+impact*6.*sin(f*1.921),v+impact*8.*cos(f*1.731),roll)

def grip_ray(c,s,x,y,d,margin=.022):
    # Ray-sphere intersection. Find the reachable point on the lens ray nearest
    # the reader's chosen depth. If the ray misses, the analytic two-link IK
    # handles the residual instead of stretching the sleeve to fit the crop.
    v=V((x-480.+960*c.sx)*c.width/(960.*c.l),(200.5-y+960*c.sy)*c.width/(960.*c.l),-1.)
    ray=c.q@v
    sh=s.at('UpperArm.R')
    reach=(s.at('Forearm.R')-sh).length+(s.at('Hand.R')-s.at('Forearm.R')).length-margin
    t=(sh-c.p).dot(ray)/ray.length_squared
    r2=reach**2-(sh-c.p-ray*t).length_squared
    if r2>0.:
        z=(r2/ray.length_squared)**.5
        d=max(t-z,min(t+z,d))
    else:d=max(.237,t)
    return c.p+ray*d

def emitter_bank(bank):
    curves=[]
    for cu in bpy.data.curves:
        if not cu.name.startswith('Silk') or 'fibre' not in cu.name or len(cu.splines)!=1:continue
        spline=cu.splines[0]
        if spline.type!='POLY' or len(spline.points)!=14:continue
        cache=bank(cu)
        if cache.ok and cache.action:
            curves.append((cache,list(spline.points)))
    flashes=[bank(o) for o in bpy.data.objects if o.type=='LIGHT' and o.name.startswith('Wrist') and 'flash' in o.name]
    return curves,[(b,bank(b.ob.data)) for b in flashes if b.ok and bank(b.ob.data).ok]

def emit(f,emitters,c,s,stats):
    curves,flashes=emitters
    if f<441:return
    # The jet leaves the volar side, just behind the palm; retain the original
    # eleven physical splines and point lamp. Taper the spread to *zero* at the
    # emitter, and leave a little loose strand vibration on the retreating tip.
    wrist=s.at('Hand.R')
    axis=unit(s.end('Hand.R')-wrist)
    scene_forward=c.q@(-Z)
    palm=-scene_forward+axis*axis.dot(scene_forward)
    origin=wrist-axis*.029+unit(palm)*.041
    for b,power in flashes:
        # Face the reflected glint toward the metal emitter rather than
        # burying an 84 W practical inside a 40 mm glove.
        b.push('location',f,origin+c.q@V(.047,.044,.082),b.ob.location)
        watts=rail(f,[(441,0.),(445,.037),(446,.121),(448,.49),(451,1.337),(454,.476),(455,.352)])[0]
        power.push('energy',f,(watts,),(power.ob.energy,))
    if f<446:return
    dist=5.68*(f-445)/10.
    ray=unit(c.q@V(-1.,.051,.251))
    for n,(b,pts) in enumerate(curves):
        for i,pt in enumerate(pts):
            v=i/(len(pts)-1)
            jiggle=V(.0009*sin(f*.83+n*.71+v*16.),
                     .0086*sin(v*15.4+f*.47+n*.628),
                     .0111*sin(n*1.93+f*.37+v*21.))*min(1.,v*dist*9.)
            tip=origin+ray*(v*dist)+c.q@jiggle
            b.push(pt.path_from_id('co'),f,(*tip,1.),tuple(pt.co))
            if i==0:stats['emitter_gap_mm']=max(stats.get('emitter_gap_mm',0.),round((tip-origin).length*1000.,6))
    stats['cast_frames']=1+stats.get('cast_frames',0)

def ride(f,s,h,c,emitters,stats):
    # Six: the opposing shoulder line passes behind the cowl, the lowered hand
    # winds up, the two central fingers close, then the open palm moves into
    # the extreme foreground. The shot pans from glass to ceiling beam.
    yaw,tilt,roll,depth,lens,u,v=rail(f,[
        (411, -34.,.354,-8.3,1.239,29.7,531.,126.),
        (418, -19.,.387,-9.7,1.143,29.8,597.,117.),
        (429, -4.6,.425,-9.2,1.044,30.,622.,111.),
        (435, 11.,.457,-7.6,1.036,30.1,585.,129.),
        (440, 31.,.507,-5.2,1.046,30.2,553.,145.),
        (446, 53.,.541,-2.1,1.069,30.4,542.,143.),
        (451, 63.,.533,-.9,1.062,30.5,557.,145.),
        (454, 66.47,.529,-.7,1.055,30.5,565.,147.),
        (455, 67.13,.528,-.6,1.054,30.5,566.,147.)])
    T=R(yaw)
    facing=T@V(0.,1.,tilt)
    screen=unit(facing).to_track_quat('-Z','Y')@Quaternion(Z,radians(roll))
    launch=ease(f,429,447)
    draw=beat(f,413,426,431,440)
    recoil=beat(f,445,448,449,454)
    # Hulk's core bucks under the rider. The two pivots follow one at a time.
    base=h.at('Pelvis')
    base.z=1.108-.038*draw-.089*launch+.025*recoil
    h.body(base,T@R(6.,19.+6.*launch,4.),T@R(5.-7.*launch,37.+9.*launch,4.+3.*launch),
        T@R(9.+7.*draw,48.+5.*launch,4.))
    for sd in SIDES:
        pivot=R(-28.+88.*ease(f,412 if sd<0 else 426,437 if sd<0 else 454))
        lift=beat(f,415,420,423,431) if sd<0 else beat(f,431,439,441,451)
        peg=V(.167,.341,0.)+pivot@V(.534*sd,-.147*sd,.132+.126*lift)
        h.ik(sd,True,peg,base+T@V(sd*.68,-.717,-.18),rebuild=True)
        h.rotate('Foot'+suf(sd),pivot@R(sd*15.,12.*lift))
        sh=h.at('UpperArm'+suf(sd))
        catch=(1.-launch) if sd<0 else draw*.44
        offset=T@V(sd*(.47+.079*draw),-.551,-.812+.812*catch)
        pose_arm(h,sd,sh+offset,sh+T@V(.69*sd,.121,-.392),offset,T@V(sd,-.179,.193),.631-.248*catch)
    # Use the giant as the mount origin. Keep the crest and traps low in the
    # close-up by constraining the *difference* between the two skulls in
    # camera axes. The riders remain volumetric, no hero-facing billboards.
    a=T@R(-3.-9.*draw,33.+7.*launch,-6.)
    b=T@R(-7.-9.*draw+4.*launch,58.+7.*draw+5.*launch-4.*recoil,4.-9.*launch)
    gaze=T@R(-34.-18.*launch,27.+8.*draw+6.*launch,6.+5.*launch)
    s.body(None,a,b,gaze)
    crest=screen@V(.113+.011*draw,-.542-.012*draw-.025*launch,.106+.009*launch)
    s.move(h.skull()-crest-s.skull())
    hip=s.at('Pelvis')
    for sd in SIDES:
        target=h.at('Chest')+h.rot('Chest')@V(sd*.429,.257,-.456)
        s.ik(sd,True,target,hip+T@V(.56*sd,-.326,.051),rebuild=True)
        s.rotate('Foot'+suf(sd),T@R(sd*19.,44.,sd*14.))
    c.aim(s.skull(),facing,depth,lens,u,v,roll)
    # Focus at the visible eye, not behind the new, much closer head.
    c.d.push('dof.focus_distance',f,(depth-.058,),(c.ob.data.dof.focus_distance,))
    sh=s.at('UpperArm.L')
    brace=h.at('Neck')+T@V(.463,-.159,-.148)
    pose_arm(s,1,brace,sh+T@V(.267,.036,-.21),T@V(.359,-.281,-.623),
             T@V(.574,-.416,.496),.333+.187*draw)
    x,y,d=rail(f,[(411,298.,442.,.973),(419,341.,411.,.864),(429,351.,402.,.759),
        (434,391.,387.,.732),(439,371.,319.,.664),(443,323.,276.,.536),
        (446,294.,255.,.466),(450,258.,262.,.467),(454,268.,267.,.445),(455,273.,269.,.442)])
    sh=s.at('UpperArm.R')
    wrist=grip_ray(c,s,x,y,d,.011+.034*draw)
    elbow=sh+screen@V(-.312+launch*.119,-.211+.158*launch,.139)
    s.ik(-1,False,wrist,elbow,rebuild=True)
    release=ease(f,431,444)
    distal=screen@V(-.213-.782*release,-.57+.415*release,.21-.164*release)
    dorsal=screen@V(-.824+.861*release,.141,-.345-.647*release)
    s.wrist(-1,distal,dorsal)
    fingers(s,-1,.593-.275*release,6.)
    s.fingers(-1,(.014,.966,.957,.018,.076),18.,release)
    emit(f,emitters,c,s,stats)

def fall(f,s,c):
    # Mailroom: restore the near eye before the mask hits, then gather the leg
    # toward the abdomen on the second half-roll. Respect the floor contacts.
    hit=beat(f,943,946,947,950)
    tuck=beat(f,952,955,957,961)
    if hit:
        # Rotate around the actual neck / spine axis, not the world vertical.
        # This is a face-down three-quarter look, not a full head reversal.
        head=s.rot('Head');neck=s.rot('Neck')
        axis=unit(s.at('Head')-s.at('Neck'))
        look=head@(-Y)
        wanted=unit(c.p-s.skull())-Z*.56
        a=unit(look-axis*look.dot(axis))
        b=unit(wanted-axis*wanted.dot(axis))
        angle=atan2(axis.dot(a.cross(b)),a.dot(b))
        angle=max(-1.19,min(1.19,angle))
        s.rotate('Neck',Quaternion(axis,angle*hit*.46)@neck)
        s.rotate('Head',Quaternion(axis,angle*hit)@head)
        z=s.skull().z
        if z<.111:s.move(Z*(.111-z))
    if tuck:
        hip=s.at('Pelvis')
        s.ik(-1,True,hip+V(.366,-.162,.443),hip+V(.112,-.313,.486),.92*tuck,keep_tip=True)
        s.rotate('Foot.R',R(91.,-20.,-49.),.48*tuck)
    # A little headroom on the swinging boot, and a lower body in the frame.
    # Pure optical change and shift: no intrusion by dolly, no set movement.
    if c.usable:
        a=beat(f,940,946,948,953)
        b=beat(f,949,955,957,965)
        c.write(l=c.l*(1.-.063*a-.106*b))
        c.d.push('shift_y',f,(c.sy+(.081*a+.064*b),),(c.ob.data.shift_y,))
        c.d.push('shift_x',f,(c.sx-(.018*a+.011*b),),(c.ob.data.shift_x,))

def audit(f,c,s,h,out):
    def vec(v):return [round(float(x),4) for x in v] if v is not None else None
    note=dict(frame=f,camera=c.ob.name,eye=vec(c.p),direction=vec(c.q@(-Z)),lens=round(c.l,3),
              spider=vec(c.uv(s.skull())),hand=vec(c.uv(s.at('Hand.R'))),hip=vec(c.uv(s.at('Pelvis'))))
    if h:
        note.update(hulk=vec(c.uv(h.skull())),grip=vec(c.uv(h.end('Hand.R'))))
    out['marks'].append(note)

def apply(scene,ctx):
    take=str(ctx['take'])
    start=max(int(ctx['start']),int(scene.frame_start))
    end=min(int(ctx['end']),int(scene.frame_end))
    out=dict(take=take,actors=[],preserved=[],keys=0,frames=0,marks=[],
             units='mark x/y active 960x401; third component camera depth m')
    if take not in ('FirstStrike','Regency') or end<start:return out
    if scene.get('V2 / blocking')==take:
        out['preserved'].append('already baked');return out
    original=int(scene.frame_current);sub=float(scene.frame_subframe)
    markers=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda item:item[0])
    cuts={f for f,cam in markers}
    banks={}
    def bank(ob):
        if ob not in banks:banks[ob]=Tracks(ob,start,end,cuts)
        return banks[ob]
    cast=find_cast(scene,bank,out)
    if 0 not in cast or (take=='FirstStrike' and 1 not in cast):
        out['preserved'].append('missing direct FK cast');return out
    if take=='FirstStrike':
        emitters=emitter_bank(bank)
        web_ready=len(emitters[0])==11 and len(emitters[1])>=1
        out['fibres']=len(emitters[0]);out['flashes']=len(emitters[1])
        if not web_ready:out['preserved'].append('S06 preserved: web or practical unavailable')
        lo,hi=195,455
    else:lo,hi=940,965
    for f in range(max(start,lo),min(end,hi)+1):
        ob=scene.camera
        for k,obj in markers:
            if k>f:break
            ob=obj
        if not ob or ob.type!='CAMERA':continue
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable or ob.rotation_mode!='QUATERNION':
            if ob.name not in out['preserved']:out['preserved'].append(ob.name)
            continue
        s=cast[0].pose(f)
        h=cast[1].pose(f) if 1 in cast and take=='FirstStrike' else None
        if take=='Regency':fall(f,s,c)
        elif f<270:opening(f,s,h,c)
        elif f<286:whip(f,s,h,c)
        elif f<411:fifth(f,s,h,c,out)
        elif web_ready:ride(f,s,h,c,emitters,out)
        else:continue
        for p in (s,h):
            if p and p.dirty:p.write()
        out['frames']+=1
        if f in (195,233,239,269,272,274,279,286,288,306,318,323,340,375,409,411,429,446,454,455,947,955):
            audit(f,c,s,h,out)
    if take=='FirstStrike' and out.get('cast_frames'):
        for b,pts in emitters[0]:
            # Eleven strands in close-up, rather than an opaque white ribbon.
            b.ob.bevel_depth=max(.00052,min(.00146,b.ob.bevel_depth*.342))
    for b in banks.values():out['keys']+=b.commit()
    if out['keys']:
        scene['V2 / blocking']=take
        scene.frame_set(original,subframe=sub)
    return out
