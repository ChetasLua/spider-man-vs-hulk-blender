"""Third pass — high-wire unit, on the baked Orbit and Gravity actions.

All offsets below are in metres in a moving camera basis (up is positive).
The splines describe acting beats, not geometry. Only native FK action curves,
the existing arrest-line curves and camera channels are written. No retarget
handler or runtime dependencies. All samples come from the immutable R2 take.
"""
from math import radians, degrees, atan2, cos, sin, sqrt
from mathutils import Quaternion, Matrix, Vector
from movement import (V, R, X, Y, Z, unit, align, planar, sat, beat, ease, suf,
                      chain, Camera, Tracks, find_cast)

CASES={'Breakout':(1168,1391), 'Inversion':(1392,1600),
       'Lattice':(1601,1894), 'Gravity':(2188,2341)}
WITNESS={1184,1208,1218,1223,1243,1249,1308,1320,1323,1380,1387,1433,1466,1474,
         1518,1524,1530,1532,1536,1547,1553,1562,1585,1601,1634,1667,1675,1687,
         1860,1880,1882,1884,1888,1892,2195,2235,2254,2259,2278,2298,2302,2306,2309,2317}
RIGHT=('Forearm.R','Hand.R')
LEFT=('Forearm.L','Hand.L')
BOTH=RIGHT+LEFT


def spline(f, points):
    """C1 shape-preserving Hermite; pass through an in-between at speed.
    No duplicated end frames or independent smoothstep stalls at every mark."""
    n=len(points)
    if f<=points[0][0]:return points[0][1:]
    if f>=points[-1][0]:return points[-1][1:]
    i=next(k for k in range(n-1) if f<=points[k+1][0])
    a,b=points[i:i+2]; length=b[0]-a[0];u=(f-a[0])/length
    def tangent(k,j):
        p,q=points[max(0,k-1)],points[k]
        r=points[min(n-1,k+1)]
        if k==0:return (r[j]-q[j])/(r[0]-q[0])
        if k==n-1:return (q[j]-p[j])/(q[0]-p[0])
        h=q[0]-p[0];g=r[0]-q[0]
        l=(q[j]-p[j])/h;t=(r[j]-q[j])/g
        if l*t<=0.:return 0.
        return 3.*(h+g)/((2.*g+h)/l+(g+2.*h)/t)
    return tuple(a[j]+(b[j]-a[j])*u*u*(3.-2.*u)+
                 length*u*(1.-u)*((1.-u)*tangent(i,j)-u*tangent(i+1,j))
                 for j in range(1,len(a)))


def gate(c, pivot, dx, dy, roll=0., zoom=1., absolute=False, rise=0.):
    """Roll about a real object and translate parallel to the sensor.
    Hold the optical depth, never move geometry with the framing adjustment.
    Framing notations are in 480 by 200.5 dailies units."""
    a=c.uv(pivot)
    if a is None or a.z<.18:return
    x=dx*2. if absolute else a.x+dx*2.
    y=dy*2. if absolute else a.y+dy*2.
    mm=c.l*zoom
    q=c.q@Quaternion(X,radians(rise))@Quaternion(Z,radians(roll))
    k=a.z*c.width/(960.*mm)
    ray=V((x-480.+960.*c.sx)*k,(200.5-y+960.*c.sy)*k,-a.z)
    c.write(p=pivot-q@ray,q=q,l=mm)


def basis(up,toward):
    z=unit(up); x=unit(z.cross(planar(toward,z)),X)
    return Matrix((x,z.cross(x),z)).transposed().to_quaternion()


def backbone(a,c,roll,twist,curl,lead=0.,side=-1,keep_both=False):
    """Redact the counter-rotation from the leading arm, including its twist.
    With two anchors the chest can only pivot around the shoulder-to-shoulder
    line. Otherwise it may also lead the pelvis through the turn."""
    if max(map(abs,(roll,twist,curl,lead)))<.0001:return
    arms=('UpperArm.R','UpperArm.L') if keep_both else ('UpperArm'+suf(side),)
    lock=a.at(arms[0])
    old={k:a.rot(k) for k in ('Pelvis','Spine','Chest','Neck','Head')+arms}
    shoulder=unit(a.at('UpperArm.L')-a.at('UpperArm.R'))
    n=c.q@Z
    hip=Quaternion(n,radians(roll))@old['Pelvis']@R(twist,-curl)
    chest=Quaternion(shoulder,radians(lead))@old['Chest']
    if not keep_both:
        chest=Quaternion(n,radians(-.19*roll))@chest@R(-.28*twist)
    a.rotate('Pelvis',hip)
    a.rotate('Spine',Quaternion(n,radians(.54*roll))@old['Spine']@R(.46*twist,-.44*curl))
    a.rotate('Chest',chest)
    a.rotate('Neck',Quaternion(shoulder,radians(.38*lead))@old['Neck'])
    a.rotate('Head',old['Head'])
    for key in arms:a.rotate(key,old[key])
    a.move(lock-a.at(arms[0]))


def leg(a,c,sd,ankle,pole,w=1.,point=24.):
    """Articulate two segments on a measured bend plane. Preserve both
    lengths, limit extension and plantar flexion. The toe follows the shin,
    not the tangent of the pelvis (which made the old soles skate)."""
    if w<=.0001:return
    w=sat(w)
    t,k,b=chain(sd,True);root=a.at(t)
    femur=(a.at(k)-root).length;calf=(a.at(b)-a.at(k)).length
    v=c.q@V(*ankle)
    d=min(femur+calf-.003,max(v.length,.37*(femur+calf)))
    e=unit(v);u=planar(c.q@V(*pole),e)
    run=(femur*femur-calf*calf+d*d)/(2.*d)
    knee=e*run+u*sqrt(max(0.,femur*femur-run*run))
    shin=e*d-knee
    q1,q2,foot=(a.rot(o) for o in (t,k,b))
    def segment(key,child,delta):
        rest=a.r.rest[child].translation-a.r.rest[key].translation
        return basis(-delta,u)@basis(-rest,-Y).inverted()
    thigh=segment(t,k,knee)
    shank=segment(k,b,shin)
    # Blend absolute orientations to avoid compound knee motion.
    a.rotate(t,q1.slerp(thigh,w))
    a.rotate(k,q2.slerp(shank,w))
    a.rotate(b,foot.slerp(shank@R(sd*4.,point,sd*2.5),w))


def swing(a,c,sd,goal,pole,w,open_hand=None,dorsal=(0.,.5,1.)):
    if w<.0001:return
    upper=a.at('UpperArm'+suf(sd))
    a.ik(sd,False,upper+c.q@V(*goal),upper+c.q@V(*pole),w,rebuild=True)
    if open_hand is None:return
    distal=a.at('Hand'+suf(sd))-a.at('Forearm'+suf(sd))
    a.wrist(sd,unit(distal),c.q@V(*dorsal),w)
    a.fingers(sd,open_hand,9.,w)


def cords(scene,bank,match='arrest'):
    """The arrest strand on S27 was baked from the LEFT palm in R2.
    Only retarget the explicitly named POLY strands. All other lengths,
    including the receiver-side socket, stay on their original solve."""
    result=[]
    # R2 stores the three lengths in a collection instance on a timed empty,
    # not in the scene's direct object list. Resolve the actual linked data.
    lengths={}
    for ob in scene.objects:
        if ob.type=='CURVE' and match in ob.name.lower():
            lengths[ob]=ob.matrix_world.copy()
        elif ob.type=='EMPTY' and ob.instance_collection and match in ob.name.lower():
            coll=ob.instance_collection
            base=ob.matrix_world@Matrix.Translation(-coll.instance_offset)
            for strand in coll.all_objects:
                if strand.type=='CURVE' and match in strand.name.lower():
                    lengths[strand]=base@strand.matrix_world
    for o,world in lengths.items():
        if o.type!='CURVE' or match not in o.name.lower():continue
        if not o.data.splines or o.parent or not bank(o.data).ok:return ()
        pts=o.data.splines[0].points
        if len(pts)<4:return ()
        result.append((bank(o.data),world,
                       tuple((p.path_from_id('co'),tuple(p.co)) for p in pts)))
    return result


def tow(lines,f,old,goal,deploy=True):
    """Verify the original bind, then carry displacement to zero at the
    far socket. Preserve every existing loose fibre's transverse sway."""
    for b,m,pts in lines:
        path,base=pts[0];p=m@Vector(b.read(path,f,base)[:3])
        if (old-p).length>.001:
            raise ValueError(('free-fall line on unexpected mount',f,(old-p).length))
    error=0.
    for b,m,pts in lines:
        if deploy:
            b.push('bevel_factor_end',f,(ease(f,1553.5,1561.),),(b.ob.bevel_factor_end,))
        inv=m.inverted_safe()
        for i,(path,base) in enumerate(pts[:-1]):
            x,y,z,h=b.read(path,f,base)
            p=m@V(x,y,z)
            k=i/(len(pts)-1)
            loc=inv@(goal if i==0 else p+(goal-old)*(1.-k))
            b.push(path,f,(*loc,h),base)
            if i==0:error=max(error,(m@loc-goal).length)
    return error


def hinge(h,f):
    """World-space eye of the loop; its two outside terminals are fixed."""
    a=V(-.17,-.132,1.968)
    b=V(2.334,-4.302,-1.211)
    p=h.at('Hand.L').lerp(h.end('Hand.L'),.55)
    return a.lerp(b,.419).lerp(p,ease(f,1578,1586))


def loop_strands(scene,bank,rig):
    """Require both braids of BOTH existing lengths. Orient each point list
    from the moving middle knot out toward its original world terminal."""
    raw=cords(scene,bank,'return line')
    if len(raw)!=4:return ()
    oriented=[]
    def at(b,m,pt,f):
        return m@Vector(b.read(pt[0],f,pt[1])[:3])
    p=hinge(rig.pose(1587),1587)
    for b,m,pts in raw:
        if len(pts)!=19:return ()
        if (at(b,m,pts[0],1587)-p).length>.001:pts=pts[::-1]
        oriented.append((b,m,pts))
    for f in range(1576,1599):
        p=hinge(rig.pose(f),f)
        for b,m,pts in oriented:
            if (at(b,m,pts[0],f)-p).length>.001:return ()
    return oriented


def pull(c,h,lines):
    """Drop the elbow and catch the cord near the head instead of stretching
    across the entire skyline. The heel of the hand sweeps inward first."""
    f=c.f
    old=hinge(h,f)
    w=beat(f,1576,1583,1587,1598)
    x,y,z,px,py,pz=spline(f,[
        (1576,189.,134.,2.43,-.26,-.39,.17),
        (1581,217.,119.,2.44,-.37,-.44,.27),
        (1585,237.,117.,2.42,-.55,-.361,.557),
        (1588,229., 96.,2.47,-.39,-.46,.36),
        (1592,205., 78.,2.37,-.29,-.46,.25),
        (1598,183., 43.,2.22,-.31,-.37,.24)])
    sh=h.at('UpperArm.L')
    h.ik(1,False,ray(c,x,y,z),sh+c.q@V(px,py,pz),w,rebuild=True)
    h.wrist(1,c.q@V(-.763,.557,-.251),c.q@V(.31,.16,.93),w)
    return tow(lines,f,old,hinge(h,f),False)


def receiver(c,s,lines):
    """S26: unroll the palm, pull the elbow out of the torso and let the
    web leave BETWEEN the bent fingers; keep the other end at the transmitter.
    Only attempted after verifying every pre-existing filament at every key."""
    f=c.f
    old=s.end('Hand.L')
    w=beat(f,1455,1464,1469,1481)
    if w:
        x,y,d,e,g=spline(f,[
            (1455,126.,125.,1.87,38.,139.),
            (1461,113.,148.,1.842,54.,133.),
            (1466,126.,155.,1.815,72.,133.),
            (1471,133.,156.,1.831,74.,127.),
            (1476,145.,159.,1.851,81.,122.),
            (1481,161.,157.,1.846,88.,125.)])
        s.ik(1,False,ray(c,x,y,d),ray(c,e,g,d+.174),w,rebuild=True)
        s.wrist(1,c.q@V(.871,-.361,.243),c.q@V(.049,-.127,-.993),w)
        s.fingers(1,(.057,.839,.866,.072,.282),16.1,w)
    return tow(lines,f,old,s.end('Hand.L'),False)


def freefall(s,c,lines,out):
    """S27: crossed thigh, tucked double rotation, gauntlet clears the ribs,
    then a hard check on the silk. Hand, shoulder, pelvis and heels each
    reverse on different frames. No hold frames in the rotating portion."""
    f=c.f
    if not lines:
        # Never move a terminal without its bind. An incomplete stage still
        # gets a restrained body pass under the original shoulder contacts.
        w=beat(f,1517,1524,1558,1563)
        backbone(s,c,9.*w,-11.*w,18.*w,4.*w,keep_both=True)
        trail=beat(f,1542,1551,1555,1562)
        if trail:
            leg(s,c,-1,(-.617,-.189,.113),(-.339,.164,.284),trail*.95,31.)
            leg(s,c,1,(-.587,-.443,-.198),(-.282,-.143,.297),trail*.94,29.)
        return
    old=s.end('Hand.L')
    hip=s.at('Pelvis')
    x,y,zoom,bank=spline(f,[
        (1517,165,147,1.083,-3.),(1520,184,127,1.033,-1.8),
        (1524,169,124,.917,1.),(1527,185,100,.978,2.6),
        (1530,203,76,1.045,2.8),(1532,202,71,1.079,2.5),
        (1536,183,81,.978,1.4),(1541,170,96,.935,.1),
        (1547,185,106,.989,-1.),(1553,186,98,1.011,-1.7),
        (1559,185,98,1.005,-2.5),(1563,196,103,.986,-2.4)])
    gate(c,hip,x,y,bank,zoom,absolute=True)
    # Rotation is deliberately unwrapped here. Interpolating a pair of
    # endpoint quaternions loses the shoulder roll as the hips pass overhead.
    theta,depth,yaw,curl,cant,look=spline(f,[
        (1517,19.,-.29,171.,24.,13.,-28.),
        (1520,13.,-.32,149.,35.,18.,-31.),
        (1524,21.,-.164,61.,24.,14.,-37.),
        (1527,-42.,-.46,115.,30.,-8.,-28.),
        (1530,-86.,-.65,161.,32.,-15.,-17.),
        (1532,-78.,-.49,208.,47.,-24.,-22.),
        (1536,-27.,-.37,247.,49.,-28.,-25.),
        (1540,25.,-.17,300.,39.,-16.,-14.),
        (1544,77.,.14,335.,27.,11.,-10.),
        (1547,81.,.16,349.,19.,16.,-14.),
        (1550,78.,.042,339.,28.,-4.,-7.),
        (1553,65.,-.052,318.,31.,-11.,9.),
        (1558,54.,.021,296.,20.,-14.,18.),
        (1563,46.,.13,268.,15.,-17.,28.)])
    t=radians(theta)
    up=V(cos(t),sin(t),depth)
    base=c.q@basis(up,Z)@R(yaw)
    chest=base@R(0.,curl*.38)
    s.body(hip,base@R(cant,-curl*.61,-6.),chest,chest@R(look,13.,-6.))
    # Ankle paths in metres from the corresponding hip; the second triplet
    # is a knee guide (the solver normalises it after projecting off reach).
    legs=(
      [(1517,-.39,-.28,.28,-.06,-.67,.23),
       (1521,-.58,-.28,.19,-.18,-.6,.36),
       (1524,-.578,-.267,.177,-.23,-.032,.485),
       (1527,-.49,.226,.52,-.48,.37,-.26),
       (1530,-.21,.51,.36,-.44,.32,-.27),
       (1532,-.115,.253,-.097,-.19,-.173,-.413),
       (1536,-.32,.19,-.18,-.36,-.14,-.39),
       (1540,-.43,-.143,-.19,-.45,-.04,.26),
       (1544,-.397,-.408,.22,-.41,.13,.48),
       (1547,-.145,-.317,.263,-.39,.304,.493),
       (1550,-.321,-.36,.246,-.47,.274,.43),
       (1553,-.731,-.183,.087,-.451,.243,.188),
       (1558,-.766,-.073,.07,-.471,.26,-.063),
       (1563,-.793,.046,.16,-.384,.31,-.238)],
      [(1517,-.578,.48,-.126,-.43,.084,-.49),
       (1521,-.59,.312,-.34,-.03,.18,-.57),
       (1524,-.592,.05,-.254,-.346,.147,-.49),
       (1527,-.073,.522,.145,.41,.36,.21),
       (1530,.193,.642,.229,.471,.33,.115),
       (1532,.116,.627,.063,.167,.27,.401),
       (1536,.187,.422,-.18,.44,.08,-.22),
       (1540,.329,-.042,-.394,.49,.12,.08),
       (1544,.245,-.623,-.27,.36,-.29,.23),
       (1547,.012,-.843,-.15,.21,-.31,.537),
       (1550,-.219,-.627,-.197,-.18,-.13,.41),
       (1553,-.728,-.423,-.129,-.41,-.09,.39),
       (1558,-.704,-.374,-.136,-.33,.153,.17),
       (1563,-.625,-.295,-.228,-.21,.236,.014)])
    for sd,row in zip((-1,1),legs):
        v=spline(f,row)
        leg(s,c,sd,v[:3],v[3:],1.,19.+14.*beat(f,1538,1546,1550,1558)+4.*sd)
    # Elbow and wrist travel around, not through, the chest. The right
    # gauntlet follows its existing native COPY_TRANSFORMS Hand.R mount.
    right=spline(f,[
        (1517,.08,-.25,.28,.29,-.39,-.11),
        (1521,.263,-.274,.23,.09,-.39,-.13),
        (1524,.359,-.269,.026,.24,-.315,-.127),
        (1527,-.037,-.276,.279,.18,-.35,.063),
        (1530,-.409,.01,.11,-.298,-.356,.18),
        (1532,-.303,-.121,.143,-.167,-.274,-.057),
        (1536,-.063,-.42,.173,-.247,-.303,.109),
        (1540,-.24,-.282,.293,-.39,-.203,.15),
        (1544,-.419,.039,.221,-.31,-.139,-.15),
        (1547,-.348,.264,.098,-.337,.071,-.128),
        (1550,-.196,.269,.217,-.247,.104,-.039),
        (1553,-.153,.131,.258,-.251,-.073,.037),
        (1558,-.291,.281,.119,-.37,-.047,.06),
        (1563,-.382,.234,-.017,-.29,-.13,.08)])
    swing(s,c,-1,right[:3],right[3:],1.,(.67,.82,.89,.91,.55),(-.22,.63,.63))
    left=spline(f,[
        (1517,.39,.077,-.21,.15,.29,.04),
        (1521,.238,.349,-.19,-.041,.36,-.03),
        (1524,-.041,.574,.114,-.129,.352,.17),
        (1527,.13,.32,.295,.32,.21,.13),
        (1530,.193,.19,.143,.322,.048,.087),
        (1532,.012,.109,.029,.183,.261,.078),
        (1534,.057,.131,.157,.195,.167,.085),
        (1536,.098,.147,.203,.285,-.061,.012),
        (1540,.237,-.21,.282,.319,-.059,.026),
        (1544,-.129,-.142,.349,.139,-.237,.038),
        (1547,-.395,-.087,.248,.079,-.191,.193),
        (1550,-.214,.138,.311,.119,-.221,.252),
        (1553,.162,.135,.226,.267,-.163,.037),
        (1558,.408,.039,-.083,.261,-.193,.064),
        (1563,.529,.102,-.138,.233,-.234,.052)])
    swing(s,c,1,left[:3],left[3:],1.,(.11,.26,.31,.37,.29))
    guard=beat(f,1528,1531,1533,1537)
    if guard:
        s.wrist(1,c.q@V(-.734,-.317,-.261),c.q@V(.14,.238,.953),guard)
        s.fingers(1,(.329,.469,.537,.593,.332),6.4,guard)
    snap=ease(f,1551,1558)
    s.wrist(1,c.q@V(.98,.16,-.334),c.q@V(0.,.89,.32),snap)
    s.fingers(1,(.076,.85,.881,.091,.217),11.6,snap)
    if f>=1524:
        e=tow(lines,f,old,s.end('Hand.L'))
        out['cord_frames']+=1
        out['max_bind_mm']=max(out['max_bind_mm'],e*1000.)


def breakout(s,h,c):
    f=c.f
    if f<=1213:
        # Do not displace the boom inside the window or the shoulder contacts.
        # Follow the falling hips a fraction later than the shoulders, then
        # whip down after them. The aperture transit was already solved in R2.
        surge=beat(f,1174,1183,1186,1196)
        impact=beat(f,1200,1207,1209,1218)
        if surge or impact:
            prop=Quaternion(X,radians(1.44*surge+7.7*impact))
            q=c.q@prop@Quaternion(Z,radians(-1.93*surge-6.05*impact))
            c.write(q=q,l=c.l*(1.+.076*surge+.142*impact))
        w=beat(f,1177,1183,1184,1188)
        if w:
            swing(s,c,1,(.112,.413,.143),(.318,.289,.105),.79*w,(.31,.37,.46,.48,.52))
            swing(s,c,-1,(-.31,.325,.108),(-.317,.19,-.169),.69*w,(.6,.69,.66,.61,.55))
        w=beat(f,1206,1210,1213,1217)
        if w:
            # One heel hangs back in the opening on the follow-through.
            leg(h,c,-1,(-.533,-.739,.547),(-.325,-.36,-.652),w*.61,26.)
        return
    if f<=1293:
        surge=beat(f,1200,1207,1209,1218)
        if surge:
            q=c.q@Quaternion(X,radians(7.7*surge))@Quaternion(Z,radians(-6.05*surge))
            c.write(q=q,l=c.l*(1.+.142*surge))
        if f<1217:
            leg(h,c,-1,(-.533,-.739,.547),(-.325,-.36,-.652),
                .61*beat(f,1206,1210,1213,1217),26.)
        turn=beat(f,1214,1219,1223,1234)
        if turn:
            # Left calf clears the sill before the right. One foot breaks
            # the line toward the camera instead of the mirrored frog kick.
            high=spline(f,[
                (1214,.063,.508,.86,.39,.12,-.53),
                (1218,.206,.853,.676,.513,.31,-.436),
                (1223,.048,1.074,.409,.414,.463,-.316),
                (1228,-.381,.74,.491,.049,.436,-.319),
                (1234,-.596,.28,.549,-.134,.29,-.546)])
            low=spline(f,[
                (1214,-.44,-.218,.67,-.45,-.397,-.29),
                (1219,-.397,.216,.65,-.34,.43,-.33),
                (1223,-.221,.352,.729,-.45,.566,.065),
                (1228,.134,.779,.68,-.32,.42,.36),
                (1234,.389,.67,.693,-.171,.59,.051)])
            leg(h,c,1,high[:3],high[3:],.85*turn,36.)
            leg(h,c,-1,low[:3],low[3:],.84*turn,18.)
        if 1227<=f<=1273:
            # Both hand-to-hand web terminals are fixed in world space.
            # The free shoulder and hips are allowed to circle those points.
            w=beat(f,1227,1240,1251,1269)
            load=beat(f,1231,1242,1245,1255)
            release=beat(f,1244,1250,1254,1264)
            backbone(s,c,-8.*w-5.*load,18.*load-12.*release,15.*w,6.*load)
            spine=spline(f,[(1227,0.,0.,0.),(1235,-7.,11.,-11.),
                             (1243,4.,9.,-7.),(1250,6.,2.,6.),
                             (1257,-10.,-13.,13.),(1273,0.,0.,0.)])
            backbone(h,c,*spine,lead=-3.8*load)
            if load:
                tilt=align(h.rot('Neck')@Z,c.q@V(-.026,.82,-.31))
                h.rotate('Neck',tilt@h.rot('Neck'),min(.7,.39/max(.001,tilt.angle))*load)
            if w:
                # Compression resolves into two almost parallel extensions;
                # shins and toes align only four frames after the ribcage.
                leg(s,c,-1,(-.829,.059+.019*load,.052),(-.343,.31,.31),w,36.)
                leg(s,c,1,(-.79,.071+.076*release,-.144),(-.4,.224,-.29),w*.985,34.)
                swing(s,c,1,(-.34,-.129,-.193),(-.333,-.253,.081),
                      .76*w,(.15,.19,.21,.32,.28))
            if load or release:
                kick=spline(f,[(1232,.556,.21,.378),(1243,.793,.614,.053),
                              (1249,.43,-.861,.39),(1255,.311,-.934,.146)])
                leg(h,c,-1,kick,(.61,.022,-.45),max(.91*load,.74*release),16.)
                leg(h,c,1,(.112,-.514-.374*release,-.628),(-.261,-.217,-.437),
                    max(.87*load,.77*release),25.)
                swing(h,c,1,(-.574,-.094+.154*load,.045),(-.328,-.482,.114),
                      .68*load,(.216,.239,.35,.39,.288))
        dx,dy,tilt,zoom=spline(f,[
            (1214,0.,0.,0.,1.),(1218,-22.,65.,-10.2,1.088),
            (1221,-16.,32.,-6.3,1.048),(1224,-12.,16.,-1.2,1.021),
            (1229,-7.,2.,-.53,1.),(1237,1.,1.,-1.,.985),
            (1243,1.,2.,-.31,1.023),(1249,-12.,9.,-3.16,1.013),
            (1255,-11.,7.,-2.48,1.014),(1269,1.,3.,-.32,1.),
            (1280,0.,0.,0.,1.)])
        if f<1280:gate(c,h.at('Pelvis'),dx,dy,tilt,zoom)
        return
    if f<=1338:
        # The collar, jaw and bracing fingers remain untouched. Both boots
        # swing left during the lift, the near one briefly faces the lens.
        lift=beat(f,1297,1305,1309,1316)
        if lift:
            leg(s,c,-1,(-.567,-.235,.34),(-.355,.15,.465),lift*.87,14.)
            leg(s,c,1,(-.446,-.176,-.379),(-.378,.182,.087),lift*.82,23.)
        w=beat(f,1313,1318,1325,1333)
        if w:
            kicked=spline(f,[
                (1313,-.343,-.523,.256,-.254,-.118,.43),
                (1317,-.334,-.329,.453,-.327,.181,.432),
                (1320,-.281,.044,.277,-.143,.081,.548),
                (1323,-.234,-.666,.241,-.217,-.197,.379),
                (1326,-.104,-.725,.043,-.148,-.311,.418),
                (1333,-.206,-.606,.027,-.279,-.212,.381)])
            slow=spline(f,[(1314,-.162,-.716,-.233),(1319,-.139,-.537,.026),
                           (1321,-.145,-.571,.077),(1324,-.169,-.762,.008),
                           (1332,.041,-.708,-.051)])
            leg(s,c,-1,kicked[:3],kicked[3:],.991*w,-9.+34.*ease(f,1320,1324))
            leg(s,c,1,slow,(-.1,-.377,.367),.89*w,23.)
        x,y,roll,z=spline(f,[
            (1294,0.,0.,0.,1.),(1306,1.,9.,4.4,.91),
            (1309,4.,11.,4.7,.876),(1316,-6.,8.,-1.,.91),
            (1320,-14.,.3,-4.7,.931),(1324,-12.,9.,-3.,.964),
            (1333,-4.,-2.,-1.2,1.),(1338,0.,0.,0.,1.)])
        gate(c,h.skull(),x,y,roll,z)
        return
    if f<=1374:
        # The index, middle finger and thumb keep exact contacts. Narrow the
        # splay of only the two trailing fingers before the cut.
        narrow=ease(f,1366,1372)
        if narrow:
            held={k:s.local(k).copy() for k in s.r.rest
                  if k.endswith('.L') and k.startswith(('Index.','Middle.','Thumb.'))}
            s.fingers(1,(.11,.13,.155,.217,.24),3.85,.7*narrow)
            for k,q in held.items():s.setq(k,q)
        x,y,roll,z=spline(f,[
            (1339,0.,0.,0.,1.),(1348,5.,-3.,1.3,1.052),
            (1355,3.,-1.,-.7,.991),(1360,-2.,3.,2.2,.985),
            (1362,-8.,-1.,-1.8,1.03),(1366,2.,2.,.88,1.016),
            (1373,4.,6.,2.38,.973),(1374,6.,5.,2.15,.978)])
        gate(c,s.skull(),x,y,roll,z)
        return
    # The hand lets go at 1378. Delay the scissor until the fall is clear.
    trail=beat(f,1381,1386,1388,1392)
    if trail:
        old=s.skull()
        backbone(s,c,10.*trail,11.*trail,15.*trail,5.*trail)
        s.move(old-s.skull())
        across=spline(f,[(1381,.44,-.192,.127),(1385,.24,.061,.337),
                        (1387,.215,.25,.356),(1391,.467,.301,.137)])
        leg(s,c,1,across,(.369,.025,.195),.93*trail,3.)
        leg(s,c,-1,(.16,-.804,.115),(.046,-.46,.446),.87*trail,25.)
        swing(s,c,1,(.415,.223,-.117),(.282,-.016,-.195),.86*trail,
              (.18,.218,.297,.344,.298))
    if f>=1381:
        # Push the tower farther right without panning the departing figure.
        gate(c,s.skull(),2.*trail,-1.*trail,1.15*trail,1.-.027*trail,rise=.24*trail)
        h.wrist(-1,c.q@V(-.94,.164,-.136),c.q@V(-.03,.945,.132),.913*trail)
        h.fingers(-1,(.102,.131,.135,.147,.238),4.6,.824*trail)


def inversion(s,h,c,lines,out):
    f=c.f
    if f<=1516:
        # Raise the far gauntlet into the light beside, not across, the
        # mask. The near hand is the receiver line's fixed terminal.
        arc=beat(f,1393,1403,1420,1438)
        reach=beat(f,1424,1442,1472,1496)
        away=beat(f,1488,1502,1508,1515)
        backbone(s,c,-11.*arc+8.*reach+12.*away,-14.*arc+17.*reach-21.*away,
                 17.*arc+8.*reach+13.*away,-6.*arc+3.6*reach-8.*away,side=1)
        if arc or reach or away:
            # Torso torque, then the actor anticipates the floating catch.
            eye=beat(f,1439,1454,1474,1491)
            s.rotate('Head',s.rot('Head')@R(8.*arc-12.*eye,2.7*eye,-4.*eye+6.*away))
            w=beat(f,1425,1436,1443,1454)
            if w:
                leg(s,c,1,(.31,.423,.288),(.423,.03,.266),.82*w,23.)
                leg(s,c,-1,(-.41,.51,-.219),(-.276,.411,.179),.74*w,26.)
            if reach:
                swing(s,c,-1,(-.061,.246,-.283),(-.321,.323,-.167),.65*reach,
                      (.6,.72,.784,.79,.58),(.55,.47,.06))
            if away:
                leg(s,c,-1,(-.615,-.177,.14),(-.211,-.342,.283),.83*away,31.)
                leg(s,c,1,(-.501,.324,-.21),(-.154,.37,-.19),.74*away,21.)
        # Re-place only the unbraced hand. The elbow reads in silhouette as
        # the fist drives through towards the device, then drops on the miss.
        hover=beat(f,1409,1427,1491,1511)
        if hover:
            fist=spline(f,[
                (1410,-.636,-.172,.238,-.527,-.062,-.158),
                (1433,.046,-.716,.384,-.333,-.397,.021),
                (1453,.072,-.502,.467,-.385,-.193,.153),
                (1466,.04,-.237,.661,-.376,-.035,.26),
                (1475,.263,-.138,.693,-.361,-.083,.172),
                (1486,.058,-.326,.545,-.334,-.093,.156),
                (1506,-.427,-.531,.363,-.493,-.259,-.133)])
            swing(h,c,-1,fist[:3],fist[3:],.943*hover,
                  (.547,.695,.799,.824,.572),(-.179,.78,-.143))
            h.fingers(-1,(.843,.88,.91,.936,.752),3.5,beat(f,1454,1462,1473,1491))
        if reach:
            h.rotate('Head',h.rot('Head')@R(-4.,2.7,-4.6),.87*reach)
        x,y,roll,z=spline(f,[
            (1392,0.,0.,0.,1.),(1409,5.,-3.,.3,1.018),
            (1433,-3.,-1.,-.7,1.051),(1454,-1.,-3.,-1.1,1.055),
            (1466,15.,.5,-2.49,1.045),(1474,8.,4.,-1.08,1.029),
            (1491,1.,2.,.36,1.016),(1508,1.,-2.,.8,1.012),(1516,0.,0.,0.,1.)])
        gate(c,s.skull(),x,y,roll,z)
    elif f<=1563:
        freefall(s,c,lines,out)
    else:
        # The cable bends at 55% along Hand.L; neither that knuckle nor the
        # wall anchor can drift. Delay the finger cascade relative to the palm.
        caught=beat(f,1573,1584,1587,1598)
        if caught:
            h.rotate('Head',h.rot('Head')@R(6.,-4.,-5.),.64*caught)
        if 1577<=f<=1594:
            u=beat(f,1577,1582,1590,1594)
            bends=[.079+.764*ease(f,1586.3,1590.65),.073+.813*ease(f,1585.85,1590.5),
                   .092+.817*ease(f,1585.3,1589.64),.133+.77*ease(f,1585.,1589.),
                   .267+.587*ease(f,1586.5,1591.2)]
            h.fingers(1,bends,12.4-8.97*ease(f,1585,1590),u)
        x,y,roll,z=spline(f,[
            (1564,0.,0.,0.,1.),(1574,6.,0.,-1.74,.972),
            (1580,-2.,1.,.14,.943),(1585,-10.,7.,.91,.942),
            (1588,-5.,6.,1.9,.962),(1595,4.,2.,.57,1.003),(1600,0.,0.,0.,1.)])
        gate(c,h.skull(),x,y,roll,z,rise=2.12*caught)


def pivot(a,c,turn,yaw,sd=-1):
    """Rotate the whole actor around the upper-arm socket. Exact downstream
    lock is stronger than matching a pole on a near-straight tethered arm."""
    key='UpperArm'+suf(sd)
    original=a.at(key);arm=a.rot(key)
    q=Quaternion(c.q@Z,radians(turn))@Quaternion(a.rot('Chest')@Z,radians(yaw))
    a.rotate('Pelvis',q@a.rot('Pelvis'))
    a.rotate(key,arm)
    a.move(original-a.at(key))


def head_orbit(h,c,weight,tight=False):
    """Move the camera around the near eye, not around the wall.
    This opens the skyline behind the ear and changes shoulder parallax;
    since neither actor nor brow strand is transformed the cheek remains
    compressed against the very same piece of masonry."""
    if weight<.0001:return
    w=weight
    # Metric right cornea in the existing rig's rest space.
    local=V(-.076,-.2678,2.5917)-h.r.rest['Head'].translation
    eye=h.at('Head')+h.rot('Head')@(local*h.world.to_scale().x)
    p=c.uv(eye)
    if p is None:return
    if tight:
        yaw,tilt,roll,dx,dy,zoom=11.8,.21,4.34,-5.3,.78,.978
    else:
        yaw,tilt,roll,dx,dy,zoom=2.15,-2.43,-1.65,-2.1,-3.32,1.017
    q=c.q@Quaternion(Y,radians(yaw*w))@Quaternion(X,radians(tilt*w))
    q=q@Quaternion(Z,radians(roll*w))
    mm=c.l*(1.+(zoom-1.)*w)
    k=p.z*c.width/(960.*mm)
    v=V((p.x+2.*dx*w-480.+960.*c.sx)*k,
        (200.5-p.y-2.*dy*w+960.*c.sy)*k,-p.z)
    c.write(eye-q@v,q,mm)


def lattice(s,h,c):
    f=c.f
    if f<=1616:
        # No braid attached yet. The gauntlet sweeps below the chin before
        # the shoulder takes the weight, rather than punching upward at entry.
        a=1.-ease(f,1603,1609)
        if a:
            swing(s,c,-1,(-.274,-.219,.232),(-.237,-.088,-.015),
                  .97*a,(.22,.47,.58,.57,.45),(-.31,.53,.57))
            swing(s,c,1,(-.041,-.458,.21),(.059,-.271,-.192),a*.85,
                  (.29,.61,.66,.68,.45))
            pivot(s,c,-4.*a,15.*a)
            s.rotate('Head',s.rot('Head')@R(-4.,-7.,7.),a)
        w=beat(f,1601,1606,1610,1616)
        if w:
            leg(s,c,-1,(-.687,-.144,-.153),(-.357,-.267,.38),.84*w,26.)
            leg(s,c,1,(-.396,-.572,.244),(-.193,-.314,.46),.87*w,32.)
        x,y,r,z=spline(f,[
            (1601,7.,-39.,5.,1.037),(1603,6.,-29.,4.7,1.032),
            (1606,2.,-7.,1.6,1.017),(1610,0.,0.,0.,1.),(1616,0.,0.,0.,1.)])
        gate(c,s.skull(),x,y,r,z)
    elif f<=1660:
        w=beat(f,1621,1630,1635,1639)
        if w:
            backbone(s,c,-5.2*w,9.*w,5.*w,4.*w,keep_both=True)
            leg(s,c,1,(.672,.14,-.218),(.267,.247,.169),.66*w,31.)
            leg(s,c,-1,(.479,-.45,-.184),(.401,-.146,.266),.71*w,31.)
        w=beat(f,1642,1647,1650,1657)
        if w:
            backbone(s,c,9.*w,-12.*w,17.*w,5.*w,keep_both=True)
        # Window clearances take priority here: no camera displacement.
    elif f<=1695:
        w=beat(f,1661,1665,1670,1676)
        if w:
            pivot(s,c,-8.*w,-11.*w)
            backbone(s,c,-7.*w,11.*w,6.*w,2.*w)
            leg(s,c,-1,(.767,-.32,.062),(.451,-.223,.234),.89*w,30.)
            leg(s,c,1,(.48,.127,-.247),(.168,-.23,-.215),.90*w,22.)
            swing(s,c,1,(-.219,.372,-.203),(.113,.225,.147),.74*w,
                  (.21,.25,.293,.37,.31))
        w=beat(f,1672,1676,1684,1692)
        if w:
            # The near foot tucks first while the far calf continues around
            # the blind corner. Opposite arcs prevent a silhouette merger.
            v=spline(f,[
                (1672,.585,-.071,-.096,.654,-.312,.057),
                (1676,.445,.344,-.07,.51,-.211,.291),
                (1680,-.09,.508,.218,.284,.13,-.261),
                (1684,.237,-.35,.349,.503,-.09,.067),
                (1689,.412,.06,.143,.612,.298,-.133),
                (1693,.708,.08,-.102,.78,.13,-.154)])
            leg(s,c,1,v[:3],(.371,.41,.113),.73*w,24.)
            leg(s,c,-1,v[3:],(.437,-.21,-.214),.72*w,27.)
        if f<=1674:
            # Framing belongs to the entry arc, not the departing boot.
            entry=beat(f,1660,1665,1667,1674)
            gate(c,s.skull(),10.*entry,-11.*entry,-1.7*entry,1.-.026*entry)
    elif f<=1718:
        # No changes to giant or actual knots in any of the wall inserts.
        head_orbit(h,c,ease(f,1697,1708))
    elif f<=1790:
        return  # the POV countdown, including the spinning lens, is indivisible
    elif f<=1816:
        w=beat(f,1790,1796,1811,1819)
        gate(c,h.at('Chest'),3.*w,3.*w,.94*w,1.+.048*w)
    elif f<=1844:
        head_orbit(h,c,ease(f,1817,1825),True)
    elif f<=1873:
        w=beat(f,1850,1857,1861,1866)
        if w:
            backbone(s,c,8.*w,13.*w,-6.*w,-5.*w)
            leg(s,c,1,(.611,.067,-.186),(.289,-.149,-.27),.78*w,21.)
            leg(s,c,-1,(.748,-.241,.142),(.321,-.378,.23),.88*w,31.)
            swing(s,c,1,(.483,.031,-.06),(.212,.17,.21),.82*w,
                  (.19,.29,.35,.39,.293))
    else:
        # A low inside loop. Close the thigh against the ribs before opening
        # the far knee; throw both boots through on different radii. At the
        # end the actor is almost horizontal, with the arm still on the knot.
        turn,twist,roll,curl=spline(f,[
            (1874,0.,2.,0.,4.),(1877,1.,7.,-1.,12.),
            (1880,6.,24.,-8.,18.),(1883,8.,31.,-11.,24.),
            (1885,2.,23.,-13.,22.),(1887,-13.,8.,-4.,9.),
            (1889,-18.,-8.,2.,-6.),(1892,-21.,-15.,6.,-7.),
            (1894,-8.,-9.,3.,0.)])
        pivot(s,c,turn,twist)
        backbone(s,c,roll,roll*-.46,curl,-.33*curl)
        tuck=beat(f,1875,1879,1884,1888)
        if tuck:
            swing(s,c,1,(.328,.351,.097),(-.218,.166,.181),.953*tuck,
                  (.118,.31,.279,.216,.243))
            s.rotate('Head',s.rot('Head')@R(11.,6.,1.),.8*tuck)
        near=spline(f,[
            (1874,.009,-.543,.08,.336,-.29,.26),
            (1878,.253,-.271,.207,.433,-.08,.14),
            (1881,.206,-.196,.214,.414,-.118,.136),
            (1884,.219,-.151,.23,.428,.052,.166),
            (1886,.583,.296,.112,.452,.25,.261),
            (1888,.613,.213,.18,.391,-.112,.247),
            (1891,.721,.156,-.249,.411,-.014,.22),
            (1894,.482,.164,-.629,.213,.36,.057)])
        far=spline(f,[
            (1874,-.212,-.573,-.117,.039,-.37,-.444),
            (1878,.375,-.216,-.113,.466,.05,-.164),
            (1881,.432,-.087,-.208,.395,.168,-.277),
            (1884,.381,.054,-.237,.352,.223,-.271),
            (1886,.206,.401,-.168,.371,.274,-.218),
            (1888,.202,.739,-.109,.401,.286,-.182),
            (1891,.472,.459,-.387,.413,.275,.137),
            (1894,.221,.298,-.669,.316,.103,-.071)])
        leg(s,c,-1,near[:3],near[3:],.989,21.+15.*tuck+8.*ease(f,1884,1887))
        leg(s,c,1,far[:3],far[3:],.941,24.+9.*ease(f,1886,1890))
        x,y,tilt,z=spline(f,[
            (1874,-1.,-2.,-.7,1.),(1880,9.,7.,-2.6,1.035),
            (1883,19.,5.,-3.85,1.064),(1885,9.,1.,-2.,1.053),
            (1888,-1.,-24.,1.06,.942),(1890,-1.,-18.,1.28,.963),
            (1892,-7.,-11.,.5,1.031),(1894,-1.,-2.,.21,1.011)])
        gate(c,s.at('Pelvis'),x+4.*tuck,y,tilt,z,rise=2.45*tuck)


def dorsal(s,c,amount,turn,limit):
    """Expose the back as a counterpoint to the gauntlet. Find the shortest
    twist about the actual spine rather than assuming a screen-space left."""
    ray=unit(c.p-s.at('Chest'))
    up=s.rot('Chest')@Z;back=s.rot('Chest')@Y
    view=planar(ray,up)
    angle=degrees(atan2(up.dot(back.cross(view)),back.dot(view)))
    pivot(s,c,turn,amount*max(-limit,min(limit,angle)))


def ray(c,x,y,d):
    k=d*c.width/(c.l*480.)
    return c.p+c.q@V((x-240.+480.*c.sx)*k,(100.25-y+480.*c.sy)*k,-d)


def hook(s,c,w):
    """Bring the ribcage under the loaded elbow, not over the head.
    Search a small family of 3-D orientations about the fixed ram joint.
    The shoulder lies on the upper-arm sphere; neither the radius nor
    the prop can move. Cost combines angular prior with two framing marks."""
    if w<=.0001:return
    a=s.at('UpperArm.R');b=s.at('Forearm.R')
    arm=s.rot('UpperArm.R');bracer=s.rot('Forearm.R')
    mask=s.skull();hip=s.at('Pelvis')
    hp=c.uv(hip);mp=c.uv(mask)
    if hp is None or mp is None:return
    old=mask-hip;span=(a-b).length
    best=1e10;pick=None
    # Reference silhouette at peak load. The body is foreshortened
    # vertically because the lower back is moving over the camera.
    for z in (-.57,-.43,-.29,-.14,.01,.13):
        target=ray(c,162.,113.,max(1.24,hp.z+z))
        for up in (.04,.27,.45,.62):
            high=ray(c,173.,28.,max(1.55,hp.z+z+up))
            steer=align(old,high-target)
            for deg in (-24.,-12.,0.,12.,24.):
                q=Quaternion(unit(high-target),radians(deg))@steer
                pt=(target+high-q@(hip+mask-a*2.))*.5
                anchor=b+unit(pt-b)*span
                mark=c.uv(anchor+q@(mask-a));belt=c.uv(anchor+q@(hip-a))
                pad=c.uv(anchor)
                if mark is None or belt is None or pad is None:continue
                cost=((mark.x*.5-173.)**2+1.6*(mark.y*.5-28.)**2+
                      .84*(belt.x*.5-162.)**2+1.35*(belt.y*.5-113.)**2+
                      .49*(pad.x*.5-145.)**2+1.2*max(0.,42.-pad.y*.5)**2+
                      .041*deg**2+131.*z*z+480.*(anchor-a).length_squared)
                if cost<best:
                    best=cost;pick=(q,anchor)
    if pick is None:return
    turn,anchor=pick
    rot=Quaternion((1.,0.,0.,0.)).slerp(turn,w)
    s.rotate('Pelvis',rot@s.rot('Pelvis'))
    # The new shoulder is blended on the sphere, not linearly through it.
    s.rotate('UpperArm.R',arm.slerp(align(a-b,anchor-b)@arm,w))
    s.rotate('Forearm.R',bracer)
    s.move(b-s.at('Forearm.R'))


def gravity(s,h,c):
    f=c.f
    if f<=2227:
        wind=beat(f,2187,2193,2196,2203)
        dive=beat(f,2196,2200,2203,2208)
        if wind or dive:
            # R2 left a wide air-running stride here. Compress both heels
            # behind the near thigh before they fan apart below the lens.
            backbone(s,c,-9.*wind+4.*dive,16.*wind-13.*dive,9.*wind,4.*wind)
            a=spline(f,[
                (2188,-.434,-.241,.16,-.287,.118,.261),
                (2194,-.109,-.035,.496,-.21,-.178,.288),
                (2197,-.146,-.179,.461,-.184,-.23,.114),
                (2202,-.196,-.638,.181,-.311,-.226,.24),
                (2207,-.533,-.482,.097,-.241,-.134,.321)])
            b=spline(f,[
                (2188,.013,-.417,-.286,.127,-.279,.193),
                (2194,-.171,-.354,.218,-.197,-.236,.387),
                (2197,-.139,-.464,.116,-.273,-.416,.229),
                (2202,.337,-.561,-.216,.128,-.224,.331),
                (2207,.506,-.354,-.097,.243,-.144,.256)])
            leg(s,c,-1,a[:3],a[3:],max(.934*wind,.82*dive),24.)
            leg(s,c,1,b[:3],b[3:],max(.902*wind,.73*dive),32.)
            swing(s,c,1,(.243,-.133,.21),(.129,-.321,-.019),.68*wind,
                  (.273,.47,.52,.59,.307))
        drag=beat(f,2193,2205,2217,2227)
        if drag:
            leg(h,c,-1,(.459,-.627,-.371),(-.178,-.537,.489),drag*.76,21.)
            leg(h,c,1,(.546,-.351,-.475),(.517,.213,.372),drag*.59,29.)
        x,y,roll,z=spline(f,[
            (2188,-1.,1.,1.,.998),(2195,3.,4.,1.36,.991),
            (2200,3.,2.,4.18,1.03),(2205,6.,-2.,3.2,1.032),
            (2214,2.,4.,1.82,1.045),(2222,0.,1.,.73,1.02),(2227,0.,0.,0.,1.)])
        if f<=2197:
            gate(c,s.at('Chest'),x,y,roll,z)
        elif f<2205:
            # A continuous rack across the gap; a hard switch of pivot moves
            # the skyline by several degrees as the near subject flies out.
            anchor=s.at('Chest').lerp(h.at('Chest'),ease(f,2197,2205))
            gate(c,anchor,x,y,roll,z)
        else:gate(c,h.at('Chest'),x,y,roll,z)
        return
    if f<=2291:
        # The prop and the live line use separate sockets. Turn through the
        # free shoulder only before the silk takes the weight at 2266.
        w=beat(f,2227,2233,2238,2247)
        if w:
            dorsal(s,c,.77*w,-7.4*w,30.)
            backbone(s,c,-7.*w,-14.*w,9.*w,4.*w)
            leg(s,c,-1,(.636,.091,.15),(.36,.22,.24),.78*w,27.)
            leg(s,c,1,(.582,-.103,-.17),(.481,.142,-.171),.84*w,33.)
            swing(s,c,1,(.068,-.214,-.246),(.231,-.275,.18),w*.72,
                  (.423,.573,.632,.674,.382))
        duck=beat(f,2245,2253,2257,2265)
        if duck:
            backbone(s,c,14.*duck,18.*duck,20.*duck,6.*duck)
            leg(s,c,1,(-.473,-.442,-.232),(-.171,-.169,-.427),.73*duck,31.)
            leg(s,c,-1,(-.341,-.104,.339),(-.271,-.218,.104),.86*duck,23.)
        launch=beat(f,2264,2271,2274,2280)
        line=beat(f,2272,2277,2280,2286)
        if launch or line:
            backbone(s,c,11.*launch-11.*line,9.*launch-13.*line,
                     7.*launch+11.*line,5.*line,keep_both=True)
            a=spline(f,[
                (2264,-.497,-.35,.03,-.264,.11,.353),
                (2271,-.672,-.318,-.165,-.34,-.07,.29),
                (2278,-.121,-.731,-.173,-.173,-.31,.19),
                (2284,-.248,-.429,-.09,-.41,-.141,.15)])
            b=spline(f,[
                (2264,-.241,-.274,.253,-.183,-.343,.113),
                (2271,-.326,-.379,.259,-.267,-.334,.139),
                (2278,.092,.116,-.512,.238,-.316,-.246),
                (2284,.169,-.443,.223,.22,-.178,.29)])
            leg(s,c,-1,a[:3],a[3:],max(.72*launch,.94*line),32.)
            leg(s,c,1,b[:3],b[3:],max(.72*launch,.91*line),27.)
            s.rotate('Head',s.rot('Head')@R(-8.,-6.,4.),line*.84)
        x,y,roll,z=spline(f,[
            (2228,0.,0.,0.,1.),(2236,-4.,-5.,1.9,1.016),
            (2246,2.,2.,.59,1.013),(2259,-3.,2.,-2.1,1.072),
            (2269,0.,1.,2.2,1.008),(2278,8.,1.,4.94,.976),
            (2285,1.,0.,3.12,1.009),(2291,-4.,2.,1.1,1.01)])
        gate(c,s.at('Chest'),x,y,roll,z)
        return
    if f<=2310:
        load=beat(f,2291,2297,2303,2307)
        peak=beat(f,2301,2305,2306,2309)
        if f<2309:
            # The rigid combination Forearm.R/Hand.R is never re-solved.
            # Retract the opposite shoulder; let the belt come around last.
            dorsal(s,c,.7*load+.22*peak,3.*load-2.*peak,24.)
            backbone(s,c,6.*load-9.*peak,13.*load-11.*peak,7.*load+5.*peak,
                     4.*load-4.2*peak)
            hook(s,c,.976*beat(f,2302,2306,2306.02,2309))
            swing(s,c,1,(.158,-.316,-.327),(.276,-.217,.173),max(.53*load,.78*peak),
                  (.627,.709,.764,.762,.563))
            s.rotate('Head',s.rot('Head')@R(7.,-4.,3.),max(load,peak)*.81)
        a=spline(f,[
            (2292,-.33,-.592,.317,-.384,-.368,.243),
            (2299,-.463,-.659,.247,-.287,-.434,.312),
            (2305,-.412,-.638,.229,-.33,-.189,.226),
            (2307,-.393,-.656,.158,-.29,-.29,.11),
            (2309,.217,-.698,.077,.227,-.281,.091)])
        b=spline(f,[
            (2292,.202,-.391,-.221,.337,-.133,.271),
            (2298,.22,-.614,-.232,.423,-.217,.313),
            (2303,.185,-.511,.02,.459,-.166,.222),
            (2306,.441,-.355,.173,.614,-.374,.158),
            (2307,.13,-.472,.126,.448,-.193,.116),
            (2309,-.168,-.712,-.077,-.248,-.327,-.021)])
        leg(s,c,-1,a[:3],a[3:],max(.77*load,.87*peak),27.)
        ankle,pole=V(*b[:3]),V(*b[3:])
        if peak:
            pivot=s.at('Thigh.L')
            ankle=ankle.lerp(c.q.inverted()@(ray(c,235.,192.,1.79)-pivot),.74*peak)
            pole=pole.lerp(c.q.inverted()@(ray(c,263.,181.,1.81)-pivot),.77*peak)
        leg(s,c,1,ankle,pole,max(.72*load,.975*peak),25.+9.*peak)
        # The free fist of the inbound giant must break the building's
        # silhouette *before* electrical contact. Return completely to the
        # old collision solution for 2309 and later, including all arcs.
        ready=beat(f,2295,2301,2306,2309)
        if ready:
            v=spline(f,[
                (2295,-.443,-.466,-.234,-.429,-.159,-.269),
                (2301,-.652,-.213,.235,-.528,-.413,-.075),
                (2306,-.574,.053,.378,-.31,-.331,.073),
                (2308,-.402,-.357,.158,-.345,-.298,.028)])
            swing(h,c,-1,v[:3],v[3:],ready*.976,(.2,.268,.34,.421,.314))
            leg(h,c,1,(.706,-.239,-.43),(.411,-.363,.139),.66*ready,27.)
            leg(h,c,-1,(.291,-.684,-.469),(.081,-.374,.327),.71*ready,26.)
        x,y,roll,z=spline(f,[
            (2292,0.,0.,0.,1.),(2298,4.,3.,1.69,1.027),
            (2302,5.,4.,1.13,1.029),(2306,-1.,12.,-1.7,1.037),
            (2308,-1.,-1.,-1.14,1.019),(2310,0.,0.,0.,1.)])
        gate(c,s.at('Hand.R'),x,y,roll,z)
        return
    # Through the blast: no changes at all to the giant, and none above
    # the belt on Spider. Palm, crown, index, ram and arcs all stay attached.
    kick=beat(f,2311,2315,2318,2325)
    if kick:
        leg(s,c,-1,(-.31,-.688,.185),(-.154,-.316,.278),.93*kick,30.)
        leg(s,c,1,(-.21,-.251,-.22),(-.282,.012,.32),.87*kick,18.)
    fall=beat(f,2321,2326,2329,2335)
    if fall:
        leg(s,c,1,(.316,-.654,-.111),(.306,-.164,.218),.68*fall,31.)
        leg(s,c,-1,(-.097,-.314,.209),(-.317,-.146,.23),.76*fall,18.)
    x,y,r,z,pitch=spline(f,[
        (2311,-1.,2.,-.1,1.009,.72),(2314,-2.,4.,-.55,.997,4.7),
        (2317,-4.,5.,-1.8,.984,6.25),(2322,-4.,2.,-1.37,.989,5.44),
        (2327,-3.,0.,-.26,.984,2.4),(2333,-1.,0.,.1,1.,.02),
        (2341,0.,0.,0.,1.,0.)])
    gate(c,s.at('Chest'),x,y,r,z,rise=pitch)


def protected(take,f,s,h):
    """Report both ends of each rigid segment, not only a fist centroid."""
    pts={}
    def watch(a,bones):
        role='H' if a.r.giant else 'S'
        for bone in bones:
            if bone not in a.r.rest:continue
            pts[role+'/'+bone]=a.at(bone)
            pts[role+'/'+bone+'/tip']=a.end(bone)
    if take=='Breakout':
        if 1188<=f<=1226:watch(s,BOTH)
        if 1225<=f<=1293:watch(s,RIGHT);watch(h,RIGHT)
        if f<1227 or 1274<=f<=1381:watch(h,BOTH)
        if f>1381:watch(h,LEFT);pts['H/throw-wrist']=h.at('Hand.R')
        if 1294<=f<=1377:
            watch(s,BOTH+('Head','Neck','Index.03.L','Middle.03.L','Thumb.03.L'))
    elif take=='Inversion':
        if f<=1516:
            watch(s,LEFT)
            watch(h,LEFT+('Foot.L','Foot.R'))
        if f>=1564:watch(h,BOTH+('Foot.L','Foot.R'))
    elif take=='Lattice':
        if 1617<=f<=1660:watch(s,BOTH)
        if (1661<=f<=1695) or (1845<=f<=1894):watch(s,RIGHT)
        watch(h,BOTH+('Chest','Head','Foot.L','Foot.R'))
    elif take=='Gravity':
        watch(s,RIGHT+('Index.01.R',))
        if 2266<=f<=2286 or 2325<=f<=2339:watch(s,LEFT)
        watch(h,('Chest','Head'))
        pts['H/shoulder']=h.at('UpperArm.R')
        if f>=2309:watch(h,BOTH+('Foot.L','Foot.R'))
    return pts


def jitter(a,b):
    return degrees(2.*atan2(sqrt(max(0.,1.-min(1.,abs(a.dot(b)))**2)),
                            min(1.,abs(a.dot(b)))))


def polish(rows,cuts):
    # The silhouette changes quickly. Suppress only a single-sample
    # branch flip with close, agreeing neighbours on the SAME free chain.
    # Never edit torso, cable, planted feet or any hand in this operation.
    fixes=[]
    for f,pair in rows.items():
        if f in cuts or f+1 in cuts or f-1 not in rows or f+1 not in rows:continue
        for i,p in enumerate(pair):
            prev=rows[f-1][i];nxt=rows[f+1][i]
            for k in sorted(p.dirty & prev.dirty & nxt.dirty):
                if not k.startswith(('Thigh.', 'Shin.', 'Foot.')):continue
                a,q,b=prev.local(k),p.local(k),nxt.local(k)
                if jitter(a,b)>51.:continue
                mid=a.slerp(b,.5)
                if min(jitter(a,q),jitter(q,b))>73. and jitter(mid,q)>86.:
                    fixes.append((p,k,mid))
    for p,k,q in fixes:p.setq(k,q,.87)
    return len(fixes)


def measure(c,s,h):
    def pixel(v):
        p=c.uv(v)
        if p is not None:return [round(p.x*.5,2),round(p.y*.5,2),round(p.z,3)]
        return None
    return {k:pixel(v) for k,v in [
        ('mask',s.skull()),('belt',s.at('Pelvis')),('R',s.at('Hand.R')),
        ('L',s.at('Hand.L')),('elbow',s.at('Forearm.R')),('shoulder',s.at('UpperArm.R')),
        ('Rk',s.at('Shin.R')),('Lk',s.at('Shin.L')),
        ('Rb',s.at('Foot.R')),('Lb',s.at('Foot.L')),('jaw',h.skull()),
        ('H',h.at('Chest')),('reach',h.at('Hand.R'))]}


def throws(scene,witness,bank,first,last,out):
    """Re-time two actual detached pieces, not an occluding camera layer.
    Use one world-space crossing mark, preserve the release and outgoing
    tracks. Both pieces are separate freely falling meshes with their own
    extrusion, normals, roughness and shutter velocity in the original set."""
    out['loose_solids']=[]
    for term,lo,f,hi,goal in [
        ('Mullion / tumbling edge 00',1213,1218,1224,(195.,116.,2.47)),
        ('A2 · 46 / Parted column',2235,2259,2276,(257.,103.,6.596))]:
        if f not in witness:continue
        obj=next((ob for ob in scene.objects if ob.type=='MESH' and
                  ' '.join(ob.name.split()).startswith(term)),None)
        if obj is None or obj.parent or len(obj.constraints):
            out['preserved'].append('unavailable free solid: '+term);continue
        t=bank(obj)
        if not t.ok or ('location',0) not in t.curves:
            out['preserved'].append('solid not in direct world motion: '+term);continue
        c=witness[f];p=Vector(t.read('location',f,obj.location))
        shift=ray(c,*goal)-p
        if shift.length>8.:
            out['preserved'].append('unexpected origin: '+term);continue
        turn=None
        if f==1218 and obj.rotation_mode=='XYZ':
            from mathutils import Euler
            r=Euler(t.read('rotation_euler',f,obj.rotation_euler),'XYZ')
            a=r.to_quaternion()@Z
            b=c.q@unit(V(.546,.817,.268))
            turn=align(a,b if a.dot(b)>0. else -b)
        if f==2259 and obj.rotation_mode=='QUATERNION':
            a=t.qread('rotation_quaternion',f,obj.rotation_quaternion)@X
            b=c.q@unit(V(-.193,.958,.224))
            turn=align(a,b if a.dot(b)>0. else -b)
        for j in range(max(first,lo),min(last,hi)+1):
            w=beat(j,lo,f,f,hi)
            base=Vector(t.read('location',j,obj.location))
            t.push('location',j,base+shift*w,obj.location)
            if turn is not None and obj.rotation_mode=='QUATERNION':
                r=t.qread('rotation_quaternion',j,obj.rotation_quaternion)
                q=Quaternion((1.,0.,0.,0.)).slerp(turn,w)
                t.push('rotation_quaternion',j,q@r,obj.rotation_quaternion)
            elif turn is not None:
                r=Euler(t.read('rotation_euler',j,obj.rotation_euler),'XYZ')
                q=Quaternion((1.,0.,0.,0.)).slerp(turn,w)
                v=(q@r.to_quaternion()).to_euler('XYZ',r)
                t.push('rotation_euler',j,v,obj.rotation_euler)
        out['loose_solids'].append([obj.name,f,round(shift.length,5),list(goal)])


def apply(scene,ctx):
    take=ctx['take']
    if take not in CASES:return {}
    flag='R3 / ballistic / '+take
    if scene.get(flag):return {'take':take,'preserved':['already baked']}
    lo,hi=CASES[take]
    first=max(lo,scene.frame_start,int(ctx.get('start',lo)))
    last=min(hi,scene.frame_end,int(ctx.get('end',hi)))
    if first>last:return {}
    saved=scene.frame_current;fraction=scene.frame_subframe
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],
                 key=lambda a:a[0])
    cuts={f for f,_ in marks}
    out={'take':take,'actors':[],'preserved':[],'range':[first,last],
         'baked_frames':0,'camera_frames':0,'frames_per_cut':{},'keys':0,
         'cord_frames':0,'cords':0,'locked_points':0,'max_bind_mm':0.,'marks':{}}
    banks={}
    def bank(obj):
        if obj not in banks:banks[obj]=Tracks(obj,first,last,cuts)
        return banks[obj]
    cast=find_cast(scene,bank,out)
    if 0 not in cast or 1 not in cast:
        out['preserved'].append('missing one of the two direct armatures')
        return out
    lines=cords(scene,bank) if take=='Inversion' else ()
    returns=();pickup=()
    if take=='Inversion':
        if first<=1481 and last>=1455:
            pickup=cords(scene,bank,'retrieve')
            for f in range(max(1455,first),min(last,1481)+1):
                if not pickup:break
                hand=cast[0].pose(f).end('Hand.L')
                for b,m,pts in pickup:
                    path,base=pts[0]
                    if (m@Vector(b.read(path,f,base)[:3])-hand).length>.001:
                        pickup=()
                        break
            out['receiver_cords']=len(pickup)
            out['receiver_frames']=0
            if not pickup:out['preserved'].append('S26 receiver retained: no verified terminal')
        out['cord_candidates']=len(lines)
        # Validate all fibres first, before writing a single key. A rig
        # variant that doesn't have this bind receives the locked pass.
        for f in range(max(first,1524),min(last,1563)+1):
            p=cast[0].pose(f).end('Hand.L')
            if not lines:break
            for b,m,pts in lines:
                path,base=pts[0]
                shift=(m@Vector(b.read(path,f,base)[:3])-p).length
                if shift>.001:
                    out['cord_refused']=[f,round(shift,6),b.ob.name]
                    lines=()
                    break
        out['cords']=len(lines)
        if not lines:out['preserved'].append('S27 original wrist retained: no verified line bind')
        if last>=1576 and first<=1598:
            returns=loop_strands(scene,bank,cast[1])
            out['return_cords']=len(returns)
            out['return_frames']=0
            if not returns:out['preserved'].append('S28 original wrist retained: no verified hinge')
    poses={};witness={};held={}
    for f in range(first,last+1):
        entry=next(((start,o) for start,o in reversed(marks) if start<=f),
                   (first,scene.camera))
        start,ob=entry
        if not ob:continue
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable or ob.rotation_mode!='QUATERNION':
            note='preserved camera '+ob.name
            if note not in out['preserved']:out['preserved'].append(note)
            continue
        original=(c.p.copy(),c.q.copy(),c.l)
        s,h=cast[0].pose(f),cast[1].pose(f)
        held[f]=protected(take,f,s,h)
        if take=='Inversion':inversion(s,h,c,lines,out)
        elif take=='Lattice':lattice(s,h,c)
        elif take=='Breakout':breakout(s,h,c)
        elif take=='Gravity':gravity(s,h,c)
        if pickup and 1455<=f<=1481:
            error=receiver(c,s,pickup)
            out['max_bind_mm']=max(out['max_bind_mm'],1000.*error)
            out['receiver_frames']+=1
            after=protected(take,f,s,h)
            for key in tuple(held[f]):
                if key.startswith(('S/Forearm.L','S/Hand.L')):
                    held[f][key]=after[key]
        if returns and 1576<=f<=1598:
            error=pull(c,h,returns)
            out['max_bind_mm']=max(out['max_bind_mm'],1000.*error)
            out['return_frames']+=1
            # Only the left hinge is re-solved, so all body and right-hand
            # guards remain on the pre-solve marks. Validate its new world
            # pose against the four independently read-back knots below.
            after=protected(take,f,s,h)
            for key in tuple(held[f]):
                if key.startswith(('H/Forearm.L','H/Hand.L')):
                    held[f][key]=after[key]
        if f in WITNESS:witness[f]=c
        changed=((c.p-original[0]).length>.00001 or
                 abs(c.q.dot(original[1]))<.9999999 or abs(c.l-original[2])>.00001)
        if changed:out['camera_frames']+=1
        if s.dirty or h.dirty:out['baked_frames']+=1
        if changed or s.dirty or h.dirty:
            key=str(start)
            out['frames_per_cut'][key]=out['frames_per_cut'].get(key,0)+1
        poses[f]=(s,h)
    throws(scene,witness,bank,first,last,out)
    out['pole_corrections']=polish(poses,cuts)
    def validate(f,a,b):
        marks=protected(take,f,a,b)
        for name,p in held[f].items():
            drift=(p-marks[name]).length*1000.
            out['max_bind_mm']=max(out['max_bind_mm'],drift)
            if drift>.55:
                raise ValueError(('Ballistic: socket displacement, mm',take,f,name,drift))
    for f,(s,h) in poses.items():
        validate(f,s,h)
        out['locked_points']+=len(held[f])
        if s.dirty:s.write()
        if h.dirty:h.write()
    out['keys']=sum(b.commit() for b in banks.values())
    # Read back the committed F-curves. This catches missing axis channels,
    # stale guards or a copied action pointing at an unexpected slot.
    for f in poses:
        s,h=cast[0].pose(f),cast[1].pose(f)
        validate(f,s,h)
        if f in witness:out['marks'][str(f)]=measure(witness[f],s,h)
        if pickup and 1455<=f<=1481:
            hand=s.end('Hand.L')
            for b,m,pts in pickup:
                path,base=pts[0]
                drift=(m@Vector(b.read(path,f,base)[:3])-hand).length*1000.
                out['max_bind_mm']=max(out['max_bind_mm'],drift)
                if drift>.55:raise ValueError(('Ballistic: receiver readback, mm',f,drift))
        if lines and 1524<=f<=1563:
            hand=s.end('Hand.L')
            for b,m,pts in lines:
                path,base=pts[0]
                drift=(m@Vector(b.read(path,f,base)[:3])-hand).length*1000.
                out['max_bind_mm']=max(out['max_bind_mm'],drift)
                if drift>.55:raise ValueError(('Ballistic: line readback, mm',f,drift))
        if returns and 1576<=f<=1598:
            knot=hinge(h,f)
            for b,m,pts in returns:
                path,base=pts[0]
                drift=(m@Vector(b.read(path,f,base)[:3])-knot).length*1000.
                out['max_bind_mm']=max(out['max_bind_mm'],drift)
                if drift>.55:raise ValueError(('Ballistic: return hinge readback, mm',f,drift))
    out['max_bind_mm']=round(out['max_bind_mm'],6)
    if out['keys']:scene[flag]=True
    scene.frame_set(saved,subframe=fraction)
    return out

