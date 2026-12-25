"""West rooms • native performance and floor contact • Blender 4.5 LTS.
Pass after movement.py. Every corrected channel is baked into its original
timeline. The camera and motion marks are human readings, not image inputs.
No plates, scripts at replay, per-frame handlers, external files or assets.
"""
import bpy
import math, random
from math import sin,cos,pi,radians,sqrt
from mathutils import Vector,Matrix,Quaternion
from movement import V,X,Y,Z,O,R,ease,beat,suf,sat,rail,Tracks,Camera,find_cast,unit,align,limit

SIDES=(-1,1)
def xyz(f,rows):return V(*rail(f,rows))
def guide(c,u,v,d):
    return c.p+c.q@V((u-480.+960*c.sx)*d*c.width/(960.*c.l),
                     (200.5-v+960*c.sy)*d*c.width/(960.*c.l),-d)
def hand(p,side,target,pole,axis,dorsal,curls=.4,spread=6.,clamp=True):
    p.ik(side,False,target,pole,rebuild=True)
    post=suf(side);j=p.at('Forearm'+post)
    fwd=unit(p.at('Hand'+post)-j)
    axis=unit(axis,fwd)
    if clamp and axis.dot(fwd)<.134:
        axis=unit(.145*fwd+.989*unit(axis-axis.dot(fwd)*fwd))
    p.wrist(side,axis,dorsal)
    if isinstance(curls,(int,float)):
        curls=(curls*.78,curls*.91,curls,curls*1.039,.183+curls*.562)
    p.fingers(side,curls,spread)

def sole(large,angle):
    # Heel, ball and great-toe contact radii of the original Standoff lasts.
    t=radians(angle)
    if large:return max(.138*cos(t)-.014*sin(t),.133*cos(t)+.189*sin(t),.132*cos(t)+.344*sin(t))
    return max(.079*cos(t)-.011*sin(t),.078*cos(t)+.169*sin(t),.076*cos(t)+.198*sin(t))
def foot(p,sd,peg,pole,yaw,angle=0.,cant=0.):
    p.ik(sd,True,peg,pole,rebuild=True)
    p.rotate('Foot'+suf(sd),R(yaw,angle,cant))
def aim(c,target,direction,d,mm,u,v,r=0.):
    # Collisions in the old wide were hidden behind clip_start=2.96 metres.
    # These dollies are inside the room. Never crop geometry at the lens.
    c.ob.data.clip_start=.022
    c.aim(target,direction,d,mm,u,v,r)
    pos=c.p
    x=max(-7.716,min(7.716,pos.x));y=max(-9.603,min(3.889,pos.y))
    z=max(.152,min(4.207,pos.z))
    safe=V(x,y,z)
    if (pos-safe).length>.0001:
        q=align(target-pos,target-safe)@c.q
        c.write(p=safe,q=q)
    if c.ob.data.dof.use_dof:
        c.d.push('dof.focus_distance',c.f,((target-c.p).length,),(c.ob.data.dof.focus_distance,))

def skid(f,s,h,c):
    # 49. Through the break, alternating shoulder roll and final three-point
    # stance. The camera passes *along* the floor and finishes seeing into
    # the room, away from the skyline. Two differently weighted decelerations.
    x,y,z,yaw,fold,tilt=rail(f,[
       (2342,.12,4.423,1.685,-27.,-38.,37.),(2346,.006,3.209,1.437,-31.,-17.,54.),
       (2350,-.119,2.102,1.172,-37.,5.,73.),(2354,-.247,1.294,.773,-45.,21.,83.),
       (2359,-.314,.668,.571,-58.,38.,63.),(2363,-.196,.162,.591,-67.,55.,38.),
       (2367,-.101,-.037,.566,-64.,72.,19.),(2374,-.061,-.201,.657,-58.,75.,11.),
       (2380,-.029,-.239,.679,-55.,71.,6.),(2389,.004,-.289,.728,-46.,67.,1.)])
    crush=beat(f,2361,2371,2382,2395)
    # Head tucks behind the higher right deltoid as the body brakes.
    # The shoulders keep rolling toward the floor after the hands stop.
    yaw-=16.*crush
    tilt-=11.*crush
    fold+=12.*crush
    centre=V(x,y,z);Q=R(yaw,fold,tilt)
    h.body(centre,R(yaw+12.,fold*.59,tilt*.72),Q,
           R(yaw-8.+14.*crush,fold-22.+19.*crush,tilt*.68-7.*crush))
    roll=beat(f,2343,2351,2356,2368)
    brace=ease(f,2358,2371)
    slide=ease(f,2346,2365)
    for sd in SIDES:
        sh=h.at('UpperArm'+suf(sd))
        out=sh+Q@V(.708*sd,-.237,.476 if sd>0 else -.171)
        pad=centre+R(yaw)@V(sd*.786,-1.097,.0)
        pad.z=.186+.086*(sd<0)+.064*(1.-brace)
        dst=out.lerp(pad,slide)
        dst.z=max(.163,dst.z)
        pole=sh+Q@V(sd*.736,.21,-.242)
        pole.z=max(.353,pole.z)
        t=unit(dst-sh)
        hand(h,sd,dst,pole,t.lerp(R(yaw)@V(.24*sd,-.778,-.252),slide),Q@V(sd,-.103,.166),.371-.073*brace)
        launch=centre+Q@V(.529*sd,.281,-.633)
        launch.z=max(.173,launch.z)
        if sd<0:
            dst=V(-.891,-.166,.144).lerp(V(-1.087,-.412,.14),brace)
            k=centre+V(-.816,-.534,.051)
        else:
            dst=V(.697,.642,.138)
            k=centre+V(.158,-.682,-.417)
        target=launch.lerp(dst,slide)
        pole=(centre+Q@V(sd*.616,-.636,.181)).lerp(k,slide)
        pole.z=max(.205,pole.z)
        foot(h,sd,target,pole,yaw+sd*17.,5.*roll,sd*6.*roll)
    # The trailing arm never eclipses the foreground floor spark. Both the
    # metallic face and the wrist socket move as the glove skates over grit.
    px,py,pz,ya,pa,ro=rail(f,[
       (2342,.42,3.727,2.292,182.,-35.,-16.),(2347,.571,1.466,1.789,197.,-51.,19.),
       (2352,.573,-.132,.814,219.,-59.,48.),(2357,.545,-1.451,.58,226.,-25.,63.),
       (2362,.623,-2.756,.439,211.,23.,49.),(2370,.598,-3.961,.341,197.,41.,11.),
       (2378,.552,-4.263,.326,187.,37.,-13.),(2389,.521,-4.531,.351,179.,49.,-18.)])
    # First ground scrape is well right of the shoulder. The hero is
    # carried flat against the floor behind the burning cuff.
    py-=.862*beat(f,2348,2358,2363,2375)+.891*ease(f,2363,2376)
    skidload=beat(f,2349,2358,2383,2397)
    pz=max(.249,pz-.189*skidload)
    pa+=26.*ease(f,2357,2369)
    ro-=124.*beat(f,2348,2357,2361,2370)
    hip=V(px,py,pz)
    T=R(ya,pa,ro)
    s.body(hip,R(ya+8.,pa*.69,ro*.71),T,R(ya-13.,pa-12.,ro*.61))
    land=ease(f,2348,2358)
    for sd in SIDES:
        sh=s.at('UpperArm'+suf(sd))
        base=sh+T@V(.421*sd,-.126,.194)
        if sd<0:
            reach=ease(f,2356,2369)
            dst=V(px-.204,py-.072+.556*reach,.142+.029*(1.-brace))
            # Reach the ground before extending along it. A 57 cm spherical
            # limit prevents an outstretched diagonal from raising the glove.
            horiz=V(dst.x-sh.x,dst.y-sh.y,0.)
            horiz=limit(horiz,sqrt(max(.002,.555**2-(dst.z-sh.z)**2)))
            dst=V(sh.x+horiz.x,sh.y+horiz.y,dst.z)
            direct=V(-.968,.273+.482*reach,-.081)
        else:
            dst=V(px-.367,py+.297,.089)
            direct=V(-.341,.733,-.297)
        target=base.lerp(dst,land)
        target.z=max(.142 if sd<0 else .063,target.z)
        pole=sh+T@V(.394*sd,.251,-.164)
        hand(s,sd,target,pole,(base-sh).lerp(direct,land),Z,.918 if sd<0 else .233,5.,sd>0)
        peg=hip+T@V(.492*sd,.21,-.488)
        peg=peg.lerp(V(px-sd*.492,py-.438*sd,.084),land)
        peg.z=max(.084,peg.z)
        foot(s,sd,peg,hip+T@V(.426*sd,-.572,.263),ya+sd*23.,16.*(1.-land))
    # Short punch-in on impact. A small remnant of the original camera
    # shake is confined to the explosion, not a universal vibration.
    side,up,d,mm,u,v,r=rail(f,[
       (2342,.562,-.136,4.32,31.4,578.,183.,-3.2),
       (2348,.287,-.074,4.78,31.3,471.,141.,-1.7),
       (2352,.126,-.024,5.268,31.2,449.,128.,1.2),
       (2359,-.024,.016,5.782,31.1,319.,140.,1.4),
       (2367,-.174,.092,6.111,31.,216.,171.,.61),
       (2377,-.304,.089,6.121,31.1,218.,159.,.43),
       (2385,-.353,.094,6.142,31.3,228.,148.,.12),
       (2389,-.372,.094,6.158,31.4,231.,146.,.0)])
    shock=beat(f,2340,2344,2352,2367)
    aim(c,h.skull(),V(1.,side,up),d,mm,u+6.*shock*sin(1.377*f),v+8.*shock*cos(1.67*f),r)

def heave(f,h,c):
    # 50. The low release is followed by a one-arm lunge and a sharp check
    # when the boot pays out the last length of silk. Keep the independently
    # planted heels from movement rather than translating them with the hips.
    marks={sd:h.at('Foot'+suf(sd)).copy() for sd in SIDES}
    x,y,z,yaw,pitch,roll,head,dip=rail(f,[
        (2390,-.013,-.306,.741,-26.,65.,-3.,-14.,39.),
        (2393,.018,-.442,.864,-13.,48.,-8.,-7.,14.),
        (2399,.101,-.611,1.019,14.,37.,-7.,1.,12.),
        (2404,.046,-.821,1.143,27.,24.,-2.,3.,7.),
        (2410,.006,-1.034,1.166,18.,17.,-6.,-4.,7.),
        (2416,-.074,-1.222,1.046,-11.,29.,-3.,2.,12.),
        (2423,-.073,-1.328,.861,-3.,61.,2.,8.,42.),
        (2430,-.111,-1.413,.908,-7.,49.,3.,-1.,18.),
        (2438,-.089,-1.506,.924,-6.,47.,-4.,-3.,33.),
        (2445,.033,-1.722,1.013,1.,43.,2.,3.,17.),
        (2451,.058,-1.615,.949,2.,44.,-3.,8.,11.),
        (2456,-.004,-1.382,1.086,0.,33.,2.,3.,9.),
        (2462,-.061,-1.515,1.126,-7.,31.,-3.,1.,8.),
        (2467,-.101,-1.526,1.044,-11.,38.,-1.,8.,17.)])
    hunch=beat(f,2417,2424,2455,2463)
    hip=V(x,y,z)
    pitch+=11.*hunch;dip+=14.*hunch
    T=R(yaw,pitch,roll)
    h.body(hip,R(yaw*.45,pitch*.54,roll*.24),T,R(head,dip,roll*.47))
    release=ease(f,2390,2397)
    check=ease(f,2415,2423)
    jerk=beat(f,2443,2449,2451,2457)
    for sd in SIDES:
        toe=marks[sd];toe.z=max(.132,toe.z)
        force=h.at('Thigh'+suf(sd))-toe
        if force.length>1.252:
            # Lower the centre to preserve the footprint when the web pulls.
            h.move(-Z*min(.082,force.length-1.246))
    for sd in SIDES:
        toe=marks[sd]
        foot(h,sd,toe,hip+V(sd*.638,-.789,-.167),sd*13.-4.,min(9.,30.*max(0.,toe.z-.13)))
        sh=h.at('UpperArm'+suf(sd))
        if sd<0:
            dr=xyz(f,[(2390,-.374,-.316,-.897),(2393,-.112,-.373,-.841),
                (2399,.239,-.733,-.438),(2404,-.064,-.651,-.491),(2410,-.348,-.266,-.823),
                (2416,-.451,.037,-.694),(2423,-.41,.297,-.729),(2437,-.291,.413,-.719),
                (2451,-.376,.507,-.644),(2467,-.464,.357,-.717)])
        else:
            dr=xyz(f,[(2390,.311,-.382,-.792),(2393,.218,.269,-.727),
                (2399,.583,-.544,-.307),(2404,.721,-.518,.322),(2408,.566,-.739,.351),
                (2411,.477,-.673,.092),(2416,.364,.371,-.681),(2423,.398,.276,-.731),
                (2437,.248,.416,-.718),(2451,.31,.591,-.568),(2467,.381,.317,-.662)])
        dr+=V(.094*sd,.131,.075)*hunch
        tip=V(hip.x+.747*sd,hip.y-1.12,.191).lerp(sh+dr,release)
        pole=sh+V(sd*.751,.31+.133*check,.112-.251*jerk)
        swing=beat(f,2396,2402,2410,2416) if sd>0 else 0.
        d=dr.lerp(V(sd*.067,.119,-.779),check)
        d=d.lerp(V(.424,-.743,.349),swing)
        hand(h,sd,tip,pole,d,V(sd,-.277,.339),.541+.373*check-.243*swing,5.)
    # Exit from a knees-up frontal into the low, held check pose. The horizon
    # and exposed ducting rise and fall in counterpoint to his shoulders.
    yawc,up,d,mm,u,v,r=rail(f,[
        (2390,.057,.047,5.319,31.,524.,114.,.7),(2393,.039,.033,4.964,31.,523.,53.,.3),
        (2399,-.021,.059,4.284,31.5,538.,66.,-.7),(2404,-.031,.157,3.814,32.,529.,28.,-1.4),
        (2410,-.047,.172,3.654,31.8,477.,11.,-1.),(2416,.021,.124,4.533,31.1,479.,93.,1.),
        (2423,.019,.047,5.098,30.7,464.,206.,1.2),(2430,.006,.024,4.786,30.8,478.,157.,.6),
        (2438,.018,.032,4.649,31.,458.,148.,.3),(2445,.023,.039,4.383,31.3,463.,114.,-.4),
        (2451,.011,.047,4.324,31.4,471.,93.,-.37),(2461,-.038,.053,4.136,31.6,452.,69.,.17),
        (2467,-.041,.046,4.217,31.4,477.,83.,.42)])
    aim(c,h.skull(),V(yawc,1.,up),d-.257*hunch,mm,u,v,r)

def dig(f,h,c,out):
    # 51. One clawed right foot; the far bare heel remains behind it. A
    # raised heel is computed from the sole's support points, not a tilted
    # ankle hovering above a layer of rubble. Regrip twice under web load.
    y,ang,air,toe,hip_z=rail(f,[
        (2468,-.737,21.,.0,-7.,.938),(2473,-.734,20.,.0,-7.,.916),
        (2479,-.747,23.,.011,-9.,.92),(2482,-.812,29.,.072,-12.,.976),
        (2484,-.901,24.,.023,-11.,.989),(2486,-.928,16.,.0,-9.,.943),
        (2492,-.905,18.,.0,-8.,.907),(2497,-.868,22.,.0,-7.,.875),
        (2501,-.842,25.,.0,-9.,.903),(2504,-.791,31.,.083,-11.,.967),
        (2506,-.721,36.,.114,-12.,1.008),(2508,-.675,30.,.043,-10.,.989),
        (2511,-.693,21.,.0,-7.,.956),(2516,-.697,26.,.0,-8.,.939),
        (2517,-.695,26.,.0,-8.,.937)])
    # More stagger in height than depth: retain a positive line from
    # heel to knee and a view across each distinct toe rather than a
    # single edge-on silhouette.
    hip=V(-.041,-1.376,hip_z+.269)
    h.body(hip,R(-8.,19.,-7.),R(-16.,38.,-6.),R(9.,11.,-3.))
    fore=V(-.399,y,sole(True,ang)+air+.001)
    rear=V(.297,-1.318,.139)
    foot(h,-1,fore,hip+V(-.242,-.643,.081),toe-11.6,ang)
    foot(h,1,rear,hip+V(.512,-.845,-.143),-4.,.0)
    for sd in SIDES:
        sh=h.at('UpperArm'+suf(sd))
        dr=V(.378*sd,.191,-.756)
        hand(h,sd,sh+dr,sh+V(.711*sd,.295,-.134),V(.037*sd,-.183,-.713),
             V(sd,-.112,.19),.812,4.)
    # Heel of the near foot, then the smaller, out-of-focus opposing leg.
    # Looking from -X puts the toes to the right without mirroring the rig.
    snap=beat(f,2481,2484,2485,2489)+beat(f,2504,2507,2508,2512)
    u=202.+9.*snap
    v=136.+4.*snap
    focus=V(-.401,-.844,.253)
    aim(c,focus,V(1.,.443,-.164),1.431,45.2,u,v,-.94)
    c.ob.data.dof.aperture_fstop=9.71
    c.d.push('dof.focus_distance',f,(1.317,),(c.ob.data.dof.focus_distance,))
    if air<1e-5:
        r=h.at('Foot.R')
        out['toe_hold_mm']=max(out.get('toe_hold_mm',0.),round(abs(r.z-fore.z)*1000.,4))
        out['toe_hold_frames']=1+out.get('toe_hold_frames',0)

def rearm(f,s,c):
    # 53. Low wide to portrait. The glove rotates out from the far hip, not
    # a straight arm perpendicular to the lens. The eye line holds the giant.
    x,y,z,hip_yaw,yaw,pitch,head_yaw,head_dip=rail(f,[
       (2567,.049,-6.932,.315,167.,163.,47.,177.,5.),
       (2575,.052,-6.866,.336,163.,151.,44.,175.,8.),
       (2581,.061,-6.814,.374,148.,135.,39.,172.,7.),
       (2587,.077,-6.806,.442,139.,118.,35.,174.,5.),
       (2594,.094,-6.814,.493,128.,103.,29.,177.,6.),
       (2598,.107,-6.829,.534,126.,101.,26.,179.,7.),
       (2605,.126,-6.853,.562,124.,104.,27.,179.,7.)])
    hip=V(x,y,z);T=R(yaw,pitch,-9.)
    s.body(hip,R(hip_yaw,pitch*.69,-7.),T,R(head_yaw,head_dip,-2.+4.*ease(f,2575,2605)))
    pop=ease(f,2573,2592)
    for sd in SIDES:
        boot=V(.742,-6.432,.083) if sd<0 else V(-.43,-7.157,.084)
        pole=V(.542,-6.153,.455) if sd<0 else V(-.433,-6.386,.505)
        foot(s,sd,boot,pole,142. if sd<0 else 204.,2.)
    # Held counterweight palm. Keep the elbow to the right of the figure.
    sh=s.at('UpperArm.L')
    hand(s,1,V(-.442,-6.413,.072+.067*pop),sh+V(-.432,-.114,-.248),
         V(-.164,.656,-.378),V(-.156,.213,.831),.18,8.)
    dx,dz,d,mm,u,v,r=rail(f,[
       (2567,.123,-.224,3.882,28.9,467.,173.,-1.1),
       (2575,.067,-.162,3.171,29.4,466.,159.,-.6),
       (2581,.014,-.106,2.556,30.1,468.,143.,-.3),
       (2591,-.022,.014,1.887,32.8,464.,136.,-.1),
       (2597,-.041,.051,1.681,34.9,456.,146.,-.4),
       (2603,-.053,.084,1.491,36.4,444.,138.,-.76),
       (2605,-.053,.089,1.442,36.7,441.,134.,-.81)])
    aim(c,s.skull(),V(dx,-1.,dz),d,mm,u,v,r)
    c.d.push('dof.focus_distance',f,(d-.024,),(c.ob.data.dof.focus_distance,))
    # Start on floor. The wrist recedes into the shoulder line as the charged
    # *face* comes up; the barrel and harness remain bone-mounted.
    sh=s.at('UpperArm.R')
    xg,yg,behind=rail(f,[(2573,364.,313.,-.143),(2578,347.,301.,-.054),(2581,337.,227.,.038),
                  (2587,366.,158.,.193),(2593,387.,159.,.246),
                  (2597,398.,157.,.221),(2605,389.,153.,.243)])
    low=V(.372,-6.516,.184)
    high=guide(c,xg,yg,d+behind)
    target=low.lerp(high,ease(f,2573,2582))
    dr=xyz(f,[(2567,.887,.21,-.269),(2575,.781,.334,-.201),
                  (2581,.908,.257,-.012),(2591,.837,.387,.064),
                  (2597,.846,.389,.061),(2605,.851,.36,.041)])
    pole=sh+V(.217,-.466,-.191+.241*pop)
    hand(s,-1,target,pole,dr,V(.031,-.168,.941),.941,4.,False)

def run(f,s,h,c,out):
    # 54. The camera starts close over a shoulder, runs through the room
    # behind him, then drops below the high knee. The opening above the
    # skyline stays on screen; the low exterior horizon beats against the
    # front of the knee. Keep visible heel plants from the first solve.
    a=s.at('Pelvis').copy()
    peg=[(sd,s.at('Foot'+suf(sd)).copy()) for sd in SIDES]
    x,y,z,yaw,pitch,bank,twist=rail(f,[
       (2606,.119,-6.81,.558,131.,31.,-5.,-18.),
       (2611,.022,-6.588,.512,157.,51.,1.,-9.),
       (2616,-.114,-6.348,.627,177.,39.,-2.,-11.),
       (2623,-.197,-5.992,.818,204.,21.,9.,21.),
       (2626,-.209,-5.766,.813,181.,31.,5.,-7.),
       (2629,-.217,-5.478,.857,169.,24.,3.,-13.),
       (2635,-.264,-4.951,.801,157.,18.,-4.,-14.),
       (2640,-.323,-4.619,.877,166.,12.,-2.,4.),
       (2645,-.363,-4.218,.886,151.,10.,-5.,14.),
       (2649,-.392,-3.968,.897,151.,6.,3.,4.),
       (2653,-.407,-3.709,1.212,151.,-6.,5.,-14.),
       (2657,-.431,-3.462,1.382,132.,-13.,3.,-21.),
       (2661,-.447,-3.256,1.497,111.,-14.,-4.,-22.),
       (2664,-.443,-3.107,1.541,97.,-9.,-7.,-9.),
       (2666,-.423,-3.011,1.566,96.,-7.,-8.,6.)])
    sprint=beat(f,2612,2621,2643,2652)
    spring=ease(f,2647,2654)
    lift=ease(f,2648,2657)
    # The rising centre has a continuous velocity across the knee swing.
    if f>=2649:
        dt=(f-2649)*.022
        z=.897+3.631*dt-4.905*dt*dt
    hip=V(x,y,z)
    T=R(yaw+twist,pitch,bank)
    pelvis=R(yaw,pitch*.74,bank*.54)
    gaze=R(173.-34.*lift,6.-16.*lift,bank*.61)
    s.body(hip,pelvis,T,gaze)
    for sd,orig in peg:
        # Preserve actual advancing Y plants. Bring the left boot down the
        # lane with the hips, with an independent tuck over the last stride.
        orig.x+=(-.113-.069*ease(f,2619,2644))
        orig.z=max(orig.z,.08)
        if sd<0:
            take=ease(f,2636,2644)
            drive=beat(f,2636,2645,2663,2671)
            dest=hip+V(.283+.079*drive,.415-.125*lift,-.645+.304*drive)
            knee=hip+V(.396,.449,.142+.126*lift)
        else:
            take=ease(f,2649,2655)
            dest=hip+V(-.152,-.399+.125*lift,-.559-.184*lift)
            knee=hip+V(-.253,.388,-.209)
        start=hip+V(-sd*.338,.596,-.114)
        solemark=orig.lerp(dest,take)
        pole=start.lerp(knee,take)
        foot(s,sd,solemark,pole,178.-sd*7.-take*(42. if sd<0 else 14.),3.+take*(12. if sd<0 else 39.))
    # Raised knee is the right leg. The left reaches for balance, then the
    # gauntlet sweeps across and above the temple to meet the opposing fist.
    sh=s.at('UpperArm.L')
    back=xyz(f,[(2606,-.42,.192,-.323),(2612,-.268,.46,-.115),(2618,-.285,-.32,-.27),
        (2623,-.322,-.383,-.278),(2627,-.022,.447,-.125),
        (2631,-.271,.427,-.156),(2637,-.133,-.383,-.16),
        (2643,-.179,.467,.044),(2648,.114,.511,.254),(2652,.372,.286,.262),
        (2656,.436,.151,.183),(2661,-.319,-.241,-.221),(2666,-.292,-.248,-.362)])
    hand(s,1,sh+back,sh+V(-.328,-.341,-.234),back,T@V(.827,-.143,.173),.418-.211*lift,8.)
    sh=s.at('UpperArm.R')
    punch=xyz(f,[(2606,.292,-.211,.101),(2610,.29,.144,-.262),(2613,.18,.281,-.408),
        (2617,.337,.424,-.046),(2623,.237,.382,.337),
        (2625,.225,.358,-.199),(2627,.136,.117,-.521),
        (2631,.213,-.367,-.243),(2637,.156,.462,-.073),
        (2643,.222,.437,.208),(2646,.343,.421,.136),
        (2649,.359,.349,-.131),(2652,.174,.364,-.177),(2657,-.148,.233,.016),
        (2661,-.127,-.046,.212),(2665,-.036,.071,.361),(2666,.024,.196,.381)])
    axis=xyz(f,[(2606,.883,-.073,.211),(2611,.451,.438,-.51),(2616,.142,.789,-.161),
        (2623,.761,.466,.455),(2626,.168,.238,-.78),
        (2629,.31,.518,-.483),(2633,.114,.453,-.537),
        (2638,.069,.677,.26),(2644,.47,.707,.194),(2647,.542,.673,.119),(2652,.658,.313,-.247),
        (2656,.306,.731,-.078),(2661,-.213,.683,.462),(2666,.103,.727,.578)])
    hand(s,-1,sh+punch,sh+V(.487,-.347,-.141+.428*lift),axis,
         T@V(-.61,-.068,.707),.922,3.,False)
    # Opposing figure. Drop one shoulder to start, take a step and flash a
    # broad claw just before the reverse angle of S55. Do not take contact
    # early; a small physical gap at 2666 belongs to the cut.
    Xh,Yh,Zh,ht,pit,rb=rail(f,[
       (2606,.03,-.851,.939,-11.,51.,-9.),(2615,.04,-.864,.952,-8.,45.,-7.),
       (2624,.014,-.919,.916,9.,52.,3.),(2637,.061,-1.018,1.072,-12.,31.,-8.),
       (2646,.129,-1.117,1.124,-13.,36.,-6.),(2654,.172,-1.119,1.141,-9.,31.,-4.),
       (2661,.151,-1.194,1.092,-14.,31.,1.),(2666,.187,-1.238,1.12,-19.,26.,5.)])
    gather=beat(f,2635,2644,2657,2666)
    root=V(Xh,Yh,Zh-.111*gather)
    pit+=15.*gather
    h.body(root,R(ht*.46,pit*.58,rb*.41),R(ht,pit,rb),R(-11.,9.-33.*lift+17.*gather,rb))
    for sd in SIDES:
        heel=V(.123+sd*.515,-.968-sd*.236-.221*ease(f,2628,2646),.137)
        foot(h,sd,heel,root+V(.688*sd,-.687,-.326),sd*17.-7.)
        g=h.at('UpperArm'+suf(sd))
        delta=V(sd*(.284+.127*sprint),.217,-.84+.173*lift)
        snap=ease(f,2658,2669)*(1. if sd<0 else .37)
        claw=unit(s.at('Hand.R')-g)*.939
        delta=delta.lerp(claw,snap)
        hand(h,sd,g+delta,g+V(sd*.668,.178,-.217),delta,V(sd,-.198,.263),.766-.559*snap,5.+4.*snap)
    # Optical separation was lost in the first pass. Near 2654 the rider's
    # head is above the shoulder line, not directly obscuring Hulk's face.
    dx,up,d,mm,u,v,r=rail(f,[
        (2606,.028,.039,1.648,29.,377.,186.,1.),
        (2612,.021,.043,2.094,27.8,405.,178.,-.83),
        (2616,-.007,.046,2.482,26.8,416.,141.,-.79),
        (2623,.009,.063,2.651,26.8,412.,96.,-.62),
        (2626,.017,.072,2.882,27.4,425.,101.,.04),
        (2630,.004,.071,3.054,27.6,413.,115.,.63),
        (2638,-.033,.072,3.412,27.6,406.,108.,1.1),
        (2644,-.031,.071,3.673,27.4,400.,92.,.33),
        (2652,-.031,.068,4.087,27.1,392.,61.,.16),
        (2656,-.017,.069,4.098,27.3,391.,56.,-.16),
        (2661,-.021,.079,4.122,27.6,396.,48.,-.27),
        (2666,-.069,.106,4.15,27.7,401.,47.,-.46)])
    aim(c,s.skull(),V(dx,1.,up),d,mm,u,v,r)

def object_id(o):
    return ' '.join(o.name.split()).split('.')[0]
def find_fx(bank,out):
    # S49, S50 & S54 each have twenty 11-point tension splines; S51 has
    # eight smaller strands plus eight parented windings. Collections are
    # instanced: the actual keys are on the local source data and empties.
    groups={49:[],50:[],51:[],54:[]}
    binding=[];power=[];ctrl=None
    for o in bpy.data.objects:
        tag=object_id(o)
        if tag=='GX | CONTROL':
            ctrl=bank(o);continue
        if tag in ('GX / corona','GX / light on fingers'):
            b=bank(o)
            if b.ok and not o.parent:power.append(b)
        elif tag.startswith('Binding / ') and o.type=='EMPTY':
            b=bank(o)
            if b.ok:binding.append((b,tag.split()[-1]))
        elif tag.startswith('Web / ') and o.type=='CURVE':
            cu=o.data
            if len(cu.splines)!=1 or cu.splines[0].type!='POLY' or len(cu.splines[0].points)!=11:continue
            b=bank(cu)
            if not b.ok or not b.action:continue
            shot=next((j for j in groups if any(col.name.startswith('S'+str(j)+' ') for col in o.users_collection)),None)
            if not shot:
                k0=int(round(b.action.frame_range[0]))
                shot={2342:49,2390:50,2468:51,2606:54}.get(k0)
            if not shot:continue
            pts=list(cu.splines[0].points)
            path=pts[-1].path_from_id('co')
            t=b.action.frame_range[0]
            far=Vector(b.read(path,t,pts[-1].co)[:3])
            groups[shot].append((b,pts,tag.split()[-1],far))
    out['strands']={str(j):len(g) for j,g in groups.items() if g}
    out['rings']=len(binding);out['glints']=len(power)
    return groups,binding,power,ctrl

def binding_axes(h,sd):
    p=h.at('Foot'+suf(sd))
    d=unit(h.at('Shin'+suf(sd))-p)
    orient=align(Z,d)
    return p,d,orient

def lines(f,j,h,fx,out):
    groups,knots,_,_=fx
    if j==51:
        for b,role in knots:
            p,axis,q=binding_axes(h,-1 if role=='boot' else 1)
            at=p+axis*.067
            b.push('location',f,at,b.ob.location)
            if b.ob.rotation_mode=='QUATERNION':
                b.push('rotation_quaternion',f,q,b.ob.rotation_quaternion)
            else:b.push('rotation_euler',f,q.to_euler('XYZ'),b.ob.rotation_euler)
            b.push('scale',f,(.619,.521,.427),b.ob.scale)
    for i,(b,pts,role,dest) in enumerate(groups.get(j,[])):
        v=i%4
        if role in ('boot','heel'):
            at,axis,q=binding_axes(h,-1 if role=='boot' else 1)
            phase=1.18+.324*v
            base=at+q@V(.084*cos(phase),.091*sin(phase),.074+.0315*v)
        elif role=='wrist':
            a=h.at('Hand.R')
            direction=unit(h.at('Forearm.R')-a)
            base=a+direction*(.046+.019*v)+h.rot('Hand.R')@V(-.036,.053,.006)
        elif role=='chest':
            base=h.at('Chest')+h.rot('Chest')@V(-.332+.012*v,.183,.153+.019*v)
        else:continue
        for k,pt in enumerate(pts):
            u=k/(len(pts)-1)
            disp=V(.007*sin(k*.52+i),.005*cos(k*.18+i),.005*cos(f*.429+i*.761+k*.21))
            disp.z-=.011+.022*beat(f,2408,2417,2420,2426)
            point=base.lerp(dest,u)+disp*sin(u*pi)
            b.push(pt.path_from_id('co'),f,(*point,1.),tuple(pt.co))
        out['lines_baked']+=1

def sparks_origin(f,s,fx,out):
    _,_,power,ctrl=fx
    arm=s.at('Hand.R')
    axis=unit(s.end('Hand.R')-arm)
    dep=.71
    if ctrl and 'deploy' in ctrl.ob:
        dep=ctrl.read('["deploy"]',f,(float(ctrl.ob['deploy']),))[0]
    centre=arm+axis*(.235+.087*sat(dep))
    # Power drop in the squat; the next beat burns back up as the palm rises.
    # Offset the lamp by one centimetre from the metallic discharge face.
    for b in power:
        pos=centre+axis*(.011 if b.ob.type=='LIGHT' else .0)
        b.push('location',f,pos,b.ob.location)
    if ctrl and 'charge' in ctrl.ob and f<=2389:
        # Contact reignites the field, followed by the distinct brownout
        # at the next angle. The module's original drivers do the shading.
        level=rail(f,[(2342,.93),(2352,.77),(2355,.99),(2359,.95),
                      (2363,.899),(2371,.622),(2378,.711),(2385,.826),(2389,.699)])[0]
        ctrl.push('["charge"]',f,(level,),(ctrl.ob['charge'],))
    for b in power:
        if b.ob.type=='EMPTY' and f<=2389:
            size=1.185+.496*beat(f,2352,2356,2360,2367)
            b.push('scale',f,(size,)*3,b.ob.scale)
    out['gauntlet_frames']+=1
    return centre

def spark_material():
    mat=bpy.data.materials.new('West • hot magnesium edge')
    mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear()
    emission=nt.nodes.new('ShaderNodeEmission')
    emission.inputs[0].default_value=(1.,.412,.116,1.)
    emission.inputs[1].default_value=17.23
    output=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(emission.outputs[0],output.inputs['Surface'])
    return mat
def drag_sparks(scene,bank,origins,start,end):
    # Small, real tapered streaks. The origin follows the physical wrist
    # trajectory; each chip has its own velocity, gravity and extinction.
    if start>2359 or end<2386 or not origins:return 0
    rnd=random.Random(65741)
    mat=spark_material()
    mesh=bpy.data.meshes.new('Magnesium • lenticular ember')
    mesh.from_pydata([(0.,0.,0.),(.0019,0.,.018),(0.,.0019,.018),(-.0019,0.,.018),(0.,-.0019,.018),(0.,0.,.076)],[],
            [(0,2,1),(0,3,2),(0,4,3),(0,1,4),(5,1,2),(5,2,3),(5,3,4),(5,4,1)])
    mesh.materials.append(mat)
    group=bpy.data.collections.new('05B  /  Gauntlet • scraped sparks')
    scene.collection.children.link(group)
    count=0
    for i in range(128):
        tick=rnd.randint(2352,2366) if i<107 else rnd.randint(2367,2385)
        if tick not in origins:continue
        st=origins[tick].copy();st.z=max(.039,st.z-.054)
        vel=V(rnd.uniform(-3.36,2.41),rnd.uniform(-1.34,4.271),rnd.uniform(1.16,4.01))
        if tick>2367:vel*=.72
        life=rnd.randint(3,10)
        ob=bpy.data.objects.new('Ember • %02d'%i,mesh)
        group.objects.link(ob);ob.rotation_mode='QUATERNION';ob.scale=(0.,0.,0.)
        b=bank(ob);size=rnd.uniform(.521,1.374)
        for f in range(max(start,tick-1),min(end,tick+life+1)+1):
            t=(f-tick)/24.
            loc=st+vel*t-Z*(4.905*t*t)
            loc.z=max(.014,loc.z)
            q=unit(vel-Z*9.81*t).to_track_quat('Z','Y')
            r=size*beat(f,tick-1,tick,tick+life-2,tick+life+1)
            b.push('scale',f,(r,r,r*.78),ob.scale)
            b.push('location',f,loc,ob.location)
            b.push('rotation_quaternion',f,q,ob.rotation_quaternion)
        # Explicit zero throughout the surrounding holds (the prime scale is
        # also zero, so Tracks' guard keys keep a clean empty interval).
        b.push('scale',start,(0.,0.,0.),ob.scale)
        b.push('scale',end,(0.,0.,0.),ob.scale)
        ob.scale=(0.,0.,0.)
        count+=1
    return count

def room_lights(scene):
    # Two simple bronze housings on the deep return wall. Their slots and
    # practical pools survive when the camera turns away from the daylight.
    col=bpy.data.collections.new('02B   /   West return • ribbed pilasters and practicals')
    scene.collection.children.link(col)
    def material(label,colr,metal=0.,light=0.):
        m=bpy.data.materials.new(label);m.use_nodes=True
        bs=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=(*colr,1.)
        bs.inputs['Roughness'].default_value=.478
        bs.inputs['Metallic'].default_value=metal
        if light:
            bs.inputs['Emission Color'].default_value=(*colr,1.)
            bs.inputs['Emission Strength'].default_value=light
        return m
    materials=[material('West • rolled bronze',(.103,.067,.039),.73),
               material('West • fluted stone',(.031,.044,.056),.14),
               material('West • amber opal',(1.,.341,.081),.22,3.14),
               material('West • black frame',(.014,.021,.024),.55)]
    Vtx=[];Faces=[];Mats=[]
    def box(loc,size,mi,r=0.):
        p=V(*loc);idx=len(Vtx);x,y,z=size
        rot=R(r)
        for dx,dy,dz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            Vtx.append(p+rot@V(dx*x*.5,dy*y*.5,dz*z*.5))
        for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            Faces.append(tuple(idx+v for v in face));Mats.append(mi)
    def point(p,watts):
        ld=bpy.data.lights.new('West • amber slit','POINT');ld.energy=watts
        ld.color=(1.,.413,.132);ld.shadow_soft_size=.211
        o=bpy.data.objects.new(ld.name,ld);col.objects.link(o);o.location=p
    for y in [-8.611,-5.273,-2.141,.984]:
        box((7.821,y,2.38),(.521,.763,4.85),1)
        for side in (-1,1):
            box((7.543,y+side*.354,2.39),(.102,.071,4.86),0)
            for a in range(3):box((7.53,y+side*(.276-.033*a),2.39),(.069,.021,4.824),1)
        box((7.383,y,2.079),(.294,.279,.593),3)
        box((7.216,y,2.136),(.139,.167,.284),2)
        for z in [1.982,2.13,2.277]:box((7.144,y,z),(.038,.201,.032),0)
        point((6.994,y,2.123),41.)
    # Back hallway handrails & irregular partition frames, deep behind the
    # portrait. Keep the central and both side lens lanes unobstructed.
    for sign in (-1,1):
        for n in range(6):
            x=sign*(2.029+.31*n)
            box((x,-9.891,.603),(.032,.035,1.198),3)
        for z in [.151,.639,1.201]:box((sign*2.837,-9.88,z),(1.732,.049,.039),0)
        for n in range(3):
            x=sign*(1.973+.423*n)
            box((x,-9.518,.291),(.431,.741,.577),1,sign*(13.+7.*n))
        box((sign*1.993,-10.032,1.913),(.054,.048,3.823),0)
        box((sign*2.811,-10.032,1.913),(.054,.048,3.823),0)
    mesh=bpy.data.meshes.new('Ribs   /   west and return')
    mesh.from_pydata(Vtx,[],Faces);mesh.update()
    for m in materials:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',Mats)
    body=bpy.data.objects.new('West • bronze ribs and glow cages',mesh);col.objects.link(body)
    be=body.modifiers.new('Burnish','BEVEL');be.width=.004;be.segments=2
    return len(Faces)

def airway(scene,take,out):
    import numpy as np
    big=0;fine=0;skies=0
    # Original procedural weather, with the hard noon sun softened through
    # lighter, flatter banks of overcast. Do not use a sky map or backdrop.
    if scene.world and scene.world.use_nodes and not scene.world.library:
        for n in scene.world.node_tree.nodes:
            if n.type=='VALTORGB':
                for el in n.color_ramp.elements:
                    r,g,b,a=el.color
                    lum=.283*r+.608*g+.109*b
                    lift=.286+.674*lum
                    el.color=(.245*r+.746*lift,.245*g+.755*lift,.245*b+.761*lift,a)
            if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
                vec=n.inputs[1].default_value
                if vec[2]>9.:
                    n.inputs[1].default_value=(1.515,1.468,5.15)
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.library:continue
        if not mat.name.startswith(('Tungsten filament','Arc   /   cyan','Friction   /   magnesium')):continue
        for node in mat.node_tree.nodes:
            if node.type!='EMISSION' or node.inputs['Strength'].is_linked:continue
            if mat.name.startswith('Tungsten filament'):
                node.inputs['Strength'].default_value=1.331
                node.inputs['Color'].default_value=(1.,.29,.068,1.)
            elif mat.name.startswith('Friction'):
                node.inputs['Strength'].default_value=5.86
            elif mat.name.startswith('Arc'):
                node.inputs['Strength'].default_value=10.31 if take=='Collision' else 7.73
    # Footfall lane. Dust breaks the polished layer but the original
    # fractal roughness variation, mineral veins and pores remain intact.
    # Use a copied material for each shard type so the fibres, which share
    # clear glass in the original shot, keep their narrow specular glints.
    dusty={}
    for ob in scene.objects:
        tag=object_id(ob)
        if ob.library or ob.parent:continue
        if ob.type=='LIGHT':
            if tag=='Amber / cove':
                ob.location.y-=1.86;ob.location.z-=.44
                ob.data.energy*=.31
            if tag=='Light box / west':ob.data.energy*=.766 if take=='Collision' else .815
            if tag=='Floor light / left':ob.data.energy*=.447
            if tag=='Rim / West sun':ob.data.energy*=1.16
            if tag=='Breach / reflection':ob.data.energy*=1.87
            continue
        if tag.startswith('Shear / loose reinforcement') and ob.type in ('CURVE','MESH'):
            ob.delta_location.z+=.771 if take=='Rush' else .362
            continue
        if ob.type!='MESH':continue
        if tag.startswith('Hudson / '):
            # Lower each *physical skyline row* as a unit. The exposed window
            # now has sky above the hero, distant terraces at the horizon.
            try:row=int(tag.split('/')[-1].strip())
            except ValueError:continue
            depth=(486.,353.,209.,147.,114.,87.)
            if 0<=row<len(depth):
                ob.delta_location.z-=depth[row]*(.115 if take=='Rush' else .107)
                skies+=1
            continue
        if tag.startswith('Air / ') or tag.startswith('Plaster / cloud'):
            # Leave the low, backlit turbulence. Do not fill the near lens
            # with an opaque volume, especially in the ankle close-up.
            ob.delta_scale.z*=.638
            ob.delta_location.z-=.131
            for slot in ob.material_slots:
                m=slot.material
                if not m or m.library or not m.use_nodes:continue
                for node in m.node_tree.nodes:
                    if node.bl_idname!='ShaderNodeVolumePrincipled':continue
                    for name,fac in [('Density',.739 if take=='Collision' else .388),('Emission Strength',.414)]:
                        sock=node.inputs.get(name)
                        if not sock or not sock.is_linked:continue
                        factor=sock.links[0].from_node
                        if factor.bl_idname!='ShaderNodeMath' or factor.operation!='MULTIPLY':continue
                        for i in factor.inputs:
                            if not i.is_linked and i.enabled:i.default_value*=fac
            continue
        if tag not in ('West room / footprint','Foyer / return mouldings','Masonry / pillow',
                       'Marble dust / floor','Breaking light / quartz','Chippings / macro'):continue
        if ob.data.library or ob.data.users>1:ob.data=ob.data.copy()
        data=ob.data
        if tag in ('West room / footprint','Breaking light / quartz'):
            shard=tag=='Breaking light / quartz'
            for mi,src in enumerate(list(data.materials)):
                if not src or not src.use_nodes:continue
                if not shard and object_id(src) not in ('Tile / old water','Stairs / worn limestone'):continue
                if src in dusty:
                    data.materials[mi]=dusty[src];continue
                m=src.copy();m.name='Dust   /   '+src.name
                nt=m.node_tree
                for bs in list(nt.nodes):
                    if bs.type!='BSDF_PRINCIPLED':continue
                    for key,mul,bias in [('Roughness',.387,.434 if not shard else .296),
                          ('Specular IOR Level',.321,.033),('Coat Weight',.047,0.),
                          ('Coat Roughness',.384,.449),('Metallic',.592,0.)]:
                        sock=bs.inputs.get(key)
                        if sock is None:continue
                        if sock.is_linked:
                            source=sock.links[0].from_socket
                            fn=nt.nodes.new('ShaderNodeMath');fn.operation='MULTIPLY_ADD'
                            fn.location=(bs.location.x-225,bs.location.y-233*(1+int(key=='Coat Weight')))
                            fn.inputs[1].default_value=mul;fn.inputs[2].default_value=bias
                            nt.links.new(source,fn.inputs[0]);nt.links.new(fn.outputs[0],sock)
                        else:sock.default_value=mul*sock.default_value+bias
                dusty[src]=m;data.materials[mi]=m
        pts=np.empty((len(data.vertices),3),dtype=np.float32)
        data.vertices.foreach_get('co',pts.ravel())
        x=pts[:,0];y=pts[:,1];z=pts[:,2]
        if tag=='West room / footprint':
            back=(y < -9.681);y[back]-=1.86
            opening=(y>2.152)&(np.abs(x)>3.49)&(np.abs(x)<8.297)&(z>-.314)
            old=np.abs(x[opening])
            x[opening]=np.sign(x[opening])*(7.218+.338*(old-4.89))
            ceiling=(z>4.38)&(y>-3.827)
            z[ceiling]+=1.118 if take=='Rush' else .419
            big+=int(opening.sum())
        elif tag=='Foyer / return mouldings':
            lamps=(y< -9.837)&(y> -10.351)&(z>2.08)&(z<2.767)
            z[lamps]=2.051+(z[lamps]-2.412)*.661
            cm=np.rint(x[lamps]/1.386)*1.386
            x[lamps]=cm+(x[lamps]-cm)*.816
            y[y< -9.681]-=1.86
            # Move the two booth columns outboard, never through the long lens.
            pylons=(y> -9.497)&(y< -8.22)&(np.abs(x)>2.897)
            x[pylons]+=np.sign(x[pylons])*.769
        elif tag=='Masonry / pillow':
            x[:]=np.sign(x)*(1.921+.733*np.abs(x))
            z[:]*=.447 if take=='Collision' else .554
            big+=len(x)
        elif tag=='Marble dust / floor':
            # Compress only large center-line grit; preserve silhouettes and
            # scale of the rubble banks around the perimeter.
            z[:]*=.101+.532*np.clip((np.abs(x)-1.097)/1.707,0.,1.)
            fine+=len(x)
        elif tag=='Breaking light / quartz':
            z[:]*=.237+.419*np.clip((np.abs(x)-1.127)/1.16,0.,1.)
            fine+=len(x)
        elif tag=='Chippings / macro':
            z[:]*=.581
            fine+=len(x)
        data.vertices.foreach_set('co',pts.ravel());data.update()
    out['runway']=dict(fragments=big,ground_vertices=fine,skyline_rows=skies,faces=room_lights(scene),dust_coats=len(dusty))

def breathing_room(bank,eyes,out):
    # The incoming blocks are independent physical objects. Shift a trajectory
    # once as a whole if its bounding sphere would touch the moving camera.
    # Do NOT disable shadows, hide objects or increase the near clip.
    checked=0;moved=0;closest=1.e6
    for ob in bpy.data.objects:
        if ob.type!='MESH' or ob.library:continue
        if object_id(ob).startswith('Friction / '):
            ob.delta_scale*=.374
            continue
        if not object_id(ob).startswith('Pavement / #'):continue
        b=bank(ob)
        if not b.ok:continue
        checked+=1
        rmax=max((v.co.length for v in ob.data.vertices),default=.1)
        shrink=.357 if rmax>.37 else .659
        ob.delta_scale*=shrink
        radius=rmax*shrink+.081
        samples=[]
        for f,p in eyes.items():
            if f>2389:continue
            q=Vector(b.read('location',f,ob.location))
            samples.append(q-p)
        if not samples:continue
        gap=min(v.length for v in samples)-radius
        if gap<.10:
            ray=X if sum(v.x for v in samples)>0. else -X
            disp=ray*.318
            for _ in range(19):
                if min((v+disp).length for v in samples)>radius+.143:break
                disp+=ray*.313
            ob.delta_location+=disp
            gap=min((v+disp).length for v in samples)-radius
            moved+=1
        closest=min(closest,gap)
    out['flight']=dict(checked=checked,repositioned=moved,minimum_sphere_gap_m=round(closest,4))

def toe_roll(scene,rig):
    # Sculpt on the local unposed foot region only. A five-lobed splay at the
    # loaded ball, fading to the instep. The ankle and heel stay rigid.
    import numpy as np
    foot0=rig.rest['Foot.R'].translation
    edited=0
    for ob in scene.objects:
        if ob.type!='MESH' or ob.library or ob.data.library:continue
        if not any(mod.type=='ARMATURE' and mod.object==rig.ob for mod in ob.modifiers):continue
        nail='toenail' in ob.name.lower()
        if not ob.vertex_groups.get('Foot.R') or (len(ob.data.vertices)<10000 and not nail):continue
        local=rig.ob.matrix_world.inverted_safe()@ob.matrix_world
        if local.translation.length>.00001 or abs(local.to_scale().x-1.)>.00001 or local.to_quaternion().angle>.00001:continue
        me=ob.data
        if me.users!=1:continue
        C=np.empty((len(me.vertices),3),dtype='f')
        me.vertices.foreach_get('co',C.ravel())
        x=C[:,0]-foot0.x;y=foot0.y-C[:,1];z=C[:,2]-foot0.z
        region=(np.abs(x)<.128)&(y>.149)&(y<.421)&(z>-.154)&(z<.038)
        if int(region.sum())<70:continue
        if not me.shape_keys:ob.shape_key_add(name='Basis',from_mix=False)
        key=ob.shape_key_add(name='West • toe spread / grit purchase',from_mix=False)
        w=np.clip((y[region]-.152)/.142,0.,1.);w=w*w*(3.-2.*w)
        u=x[region].copy()
        # Each nail and its toe travel together. The extra splay and a
        # shallow groove between digits catch the raking strip at full load.
        index=np.clip(np.rint((.084-u)/.045),0.,4.)
        center=.084-.045*index
        groove=g=np.clip((np.abs(u-center)-.011)/.011,0.,1.)
        upper=np.clip((z[region]+.119)/.052,0.,1.)
        C[region,0]+=w*(.189*center-.096*(u-center))
        C[region,1]+=w*(.009+.003*g+.001*index)
        C[region,2]+=w*(.0018+upper*(.008-.002*index-.009*groove))
        key.data.foreach_set('co',C.ravel())
        for f,v in [(2467,0.),(2468,.763),(2475,.87),(2481,.11),(2484,.561),(2487,.981),
                    (2495,.743),(2500,.963),(2505,.05),(2510,.889),(2514,.953),(2517,.834)]:
            key.value=v;key.keyframe_insert(data_path='value',frame=f)
        edited+=int(region.sum())
    return edited

def rim(scene,bank,fx,first,last):
    # A short silver strip behind the ball of the foot picks the loaded
    # tendons and the gaps between the toes out of deep shadow at S51.
    if first<=2468 and last>=2517:
        data=bpy.data.lights.new('West • rake at the ankle','AREA')
        data.shape='RECTANGLE';data.size=.769;data.size_y=.221
        data.energy=0.;data.color=(.823,.911,1.)
        ob=bpy.data.objects.new(data.name,data);scene.collection.objects.link(ob)
        ob.location=(.16,-1.038,.936)
        ob.rotation_euler=(V(-.398,-1.119,.159)-ob.location).to_track_quat('-Z','Y').to_euler()
        b=bank(data)
        for f in range(max(first,2467),last+1):
            b.push('energy',f,(0. if f<2468 else 14.6,),(0.,))
    for lamp in fx[2]:
        if lamp.ob.type!='LIGHT' or lamp.ob.data.library:continue
        data=lamp.ob.data;b=bank(data)
        for f in range(first,last+1):
            if f<=2389:
                factor=1.356+.689*beat(f,2352,2357,2362,2368)+1.299*ease(f,2373,2387)
            elif 2567<=f<=2605:
                factor=1.97+.514*beat(f,2579,2588,2598,2605)
            else:continue
            w=b.read('energy',f,(data.energy,))[0]
            b.push('energy',f,(min(236.,w*factor),),(data.energy,))
        data.color=(.022,.767,1.)

def audit(f,j,s,h,c,emit,out):
    def xyz(v):return [round(float(x),4) for x in v] if v is not None else None
    pad=1e5
    for p in ([s] if j==53 else [h] if j in (50,51) else [s,h]):
        for b,r in [('Pelvis',.255),('Chest',.336),('Head',.238),('Shin.R',.15),('Hand.R',.176),('Hand.L',.176)]:
            pad=min(pad,(c.p-p.at(b)).length-r*(1. if p.r.giant else .592))
    if emit is not None:pad=min(pad,(emit-c.p).length-.132)
    out['camera_body_sample_m']=min(out.get('camera_body_sample_m',1e5),round(pad,4))
    if f in (2342,2350,2357,2359,2367,2373,2385,2393,2399,2403,2410,2416,2423,2438,2451,2461,2469,
             2483,2484,2497,2505,2516,2567,2575,2581,2591,2597,2605,2606,2612,2623,2626,2638,2644,2646,2654,2661,2666):
        row=dict(frame=f,eye=xyz(c.p),direction=xyz(c.q@(-Z)),lens=round(c.l,3))
        if j!=53:
            row.update(hulk=xyz(c.uv(h.skull())),heel=xyz(c.uv(h.at('Foot.R'))),toes=xyz(c.uv(h.end('Foot.R'))))
        if j in (49,53,54):
            row.update(spider=xyz(c.uv(s.skull())),wrist=xyz(c.uv(s.at('Hand.R'))),
                       arc=xyz(c.uv(emit)),leg=xyz(c.uv(s.at('Shin.R'))))
        out['marks'].append(row)

def apply(scene,ctx):
    take=ctx['take']
    out=dict(take=take,actors=[],preserved=[],keys=0,frames=0,lines_baked=0,gauntlet_frames=0,marks=[],
             units='960 x 401 active; world and depth in metres')
    if take not in ('Collision','Rush'):return out
    if scene.get('V2 / charge')==take:
        out['preserved'].append('already baked');return out
    first=max(int(ctx['start']),int(scene.frame_start),2342 if take=='Collision' else 2567)
    last=min(int(ctx['end']),int(scene.frame_end),2517 if take=='Collision' else 2666)
    if first>last:return out
    now=int(scene.frame_current);sub=float(scene.frame_subframe)
    markers=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda e:e[0])
    cuts={f for f,ob in markers}
    banks={}
    def bank(ob):
        if ob not in banks:banks[ob]=Tracks(ob,first,last,cuts)
        return banks[ob]
    cast=find_cast(scene,bank,out)
    if not (0 in cast and 1 in cast):
        out['preserved'].append('requires two FK actors');return out
    fx=find_fx(bank,out)
    eyes={};origins={}
    for f in range(first,last+1):
        j=49 if f<2390 else 50 if f<2468 else 51 if f<2518 else 53 if f<2606 else 54
        active=scene.camera
        for t,ob in markers:
            if t>f:break
            active=ob
        if not active or active.type!='CAMERA':continue
        c=Camera(active,bank(active),bank(active.data),f)
        if not c.usable or active.rotation_mode!='QUATERNION':
            if active.name not in out['preserved']:out['preserved'].append(active.name)
            continue
        s=cast[0].pose(f);h=cast[1].pose(f)
        if j==49:skid(f,s,h,c)
        elif j==50:heave(f,h,c)
        elif j==51:dig(f,h,c,out)
        elif j==53:rearm(f,s,c)
        else:run(f,s,h,c,out)
        if j!=53:lines(f,j,h,fx,out)
        if j in (49,53,54):origins[f]=sparks_origin(f,s,fx,out)
        if s.dirty:s.write()
        if h.dirty:h.write()
        eyes[f]=c.p.copy()
        audit(f,j,s,h,c,origins.get(f),out)
        out['frames']+=1
    if not out['frames']:return out
    for j,items in fx[0].items():
        for b,pts,role,far in items:
            # Replace the old thick luminous cables with individual filaments.
            b.ob.bevel_depth=max(.00041,min(.00132,b.ob.bevel_depth*(.287 if j==51 else .492)))
    for ob in bpy.data.objects:
        if ob.type=='CURVE' and object_id(ob).startswith('Winding / ') and not ob.data.library:
            ob.data.bevel_depth=min(.00119,ob.data.bevel_depth*.413)
    if take=='Collision':
        breathing_room(bank,eyes,out)
        out['friction_chips']=drag_sparks(scene,bank,origins,first,last)
        out['toe_vertices']=toe_roll(scene,cast[1])
    airway(scene,take,out)
    rim(scene,bank,fx,first,last)
    for item in banks.values():out['keys']+=item.commit()
    if out['keys']:
        scene['V2 / charge']=take
        scene.frame_set(now,subframe=sub)
    return out
