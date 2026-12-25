"""FirstStrike  /  third action pass.

Frame 195–410 only. A two-actor stop with loaded heels; a reverse on the
ankle catch; two opposed sweeps, a failed third blow and a shoulder vault.
All units metres, degrees or half-gate dailies marks. Keys are written to the
existing rigs and cameras; no runtime solver, scene geometry or image data.
"""
from math import radians, sin, cos, sqrt
from mathutils import Quaternion
from movement import (X,Y,Z,V,R,unit,align,planar,limit,sat,ease,beat,chain,suf,
                      Tracks,Camera,find_cast)
from ballistic import spline, basis, measure, gate, leg

B=R(-70.2011)
O=V(0.,.17,0.)
SIDES=(-1,1)
MARKS={195,208,219,239,244,252,263,269,270,272,274,275,277,280,282,285,
       286,288,290,293,295,298,300,303,306,308,310,312,314,316,318,320,
       323,327,330,336,340,346,356,363,368,375,381,386,395,403,409,410}


def ray(c,x,y,z,mm=None):
    t=z*c.width/(480.*(mm if mm is not None else c.l))
    return V((x-240.+480.*c.sx)*t,(100.25-y+480.*c.sy)*t,-z)


def fingers(a,sd,k,w=1.,spread=None):
    if w<=.0001:return
    if spread is None:spread=8.5-6.75*k
    a.fingers(sd,(k*.86,k*.964,k,k*1.06,.094+.68*k),spread,w)


def glove(a,sd,axis,dorsal,curl,w=1.,spread=None):
    """No palm can fold back through its own forearm."""
    if w<=.0001:return
    name=suf(sd)
    n=unit(a.at('Hand'+name)-a.at('Forearm'+name))
    d=unit(axis)
    if d.dot(n)<.28:d=unit(n*.28+planar(d,n)*.96)
    a.wrist(sd,d,dorsal,w)
    fingers(a,sd,curl,w,spread)


def stop(f,c,s,h):
    # Retain all four steps/footprints; only carry the upper mass. His right
    # shoulder drops on the advance, with the chin trailing the leading heel.
    yaw,lean,bank,look,lower,grip=spline(f,[
        (195,-9., 1., -6., -7., 3.,.97),
        (201,-8., 2., -7., -5., 6.,.78),
        (209,-7., 3., -8., -5., 7.,.21),
        (217,-5., 1., -7., -2., 6.,.35),
        (226,-2., 4., -4.,  1., 5.,.38),
        (239, 2., 3., -3.,  1., 1.,.54),
        (251,-3., 7., -3., -2.,-3.,.84),
        (262,-2.,10., -4., -4.,-6.,.94),
        (269,-3.,12., -3., -5.,-6.,.97)])
    spine,thorax,nape,face=(h.rot(k) for k in ('Spine','Chest','Neck','Head'))
    h.rotate('Spine',spine@R(yaw*.54,lean*.67,bank*.68))
    h.rotate('Chest',thorax@R(yaw,lean,bank))
    h.rotate('Neck',nape@R(.5*look,.48*lower,.61*bank))
    h.rotate('Head',face@R(look,lower,.29*bank))
    # A relaxed elbow must not become a ramrod when the fist closes.
    wind=beat(f,196,212,218,238)
    close=ease(f,229,269)
    for sd in SIDES:
        sh=h.at('UpperArm'+suf(sd))
        early=1.-ease(f,198,221)
        expand=beat(f,224,235,242,259)
        dx=.371+.128*wind+.081*expand-.068*close
        dy=-.17-.097*close-.112*wind*sd
        dz=-.81+.075*wind+.036*close-.114*early+(.114*close if sd<0 else 0.)
        h.ik(sd,False,sh+V(sd*dx,dy,dz),sh+V(sd*.86,.26,-.37),rebuild=True)
        glove(h,sd,V(sd*(.11+.194*wind),-.218,-.91),
              V(sd,-.22,.093),grip+(sd<0)*.021)
    # The near elbow tucks in at the hip, then the mask rises toward the
    # advancing figure. The hand nearest the lens never crosses the belt.
    a=beat(f,196,211,222,245)
    brace=ease(f,234,269)
    s.rotate('Spine',s.rot('Spine')@R(2.6*a,2.2*brace,-3.8-2.*brace))
    s.rotate('Chest',s.rot('Chest')@R(-2.-7.*brace,1.6*a,-1.4*brace))
    s.rotate('Head',s.rot('Head')@R(-2.*a,-2.6-.88*brace,1.9))
    for sd in SIDES:
        sh=s.at('UpperArm'+suf(sd))
        near=sd>0
        tip=V(-sd*(.054 if near else .087),.073 if near else -.047,
              -.503-.035*brace if near else -.554)
        s.ik(sd,False,sh+tip,sh+V(-.275*sd,-.114,-.21),.77,rebuild=True)
        glove(s,sd,V(.034*sd,.094,-.83),V(-sd,.15,.084),
              .43+.104*brace+.077*near,.83)
    # Short, bounded orbit: align the two eyes without moving either root.
    # The change of relative scale is produced by real parallax.
    u,v,x,y,zoom,roll=spline(f,[
        (195,243.,28.,207.,66.,1.067,-1.05),
        (208,241.,31.,201.,66.,1.062,-1.26),
        (219,242.,30.,200.,64.,1.049,-1.63),
        (239,245.,38.,211.,60.,1.029,-1.61),
        (252,248.,44.,217.,56.,1.019,-1.74),
        (269,251.,45.,224.,55.,1.014,-1.95)])
    pivot=h.skull()
    d=c.uv(pivot).z
    lens=c.l*zoom
    r=ray(c,u,v,d,lens)
    delta=s.skull()-pivot
    q=c.q@Quaternion(Z,radians(roll))
    # Residual of second actor in the near plane; limit excursions at the
    # end of the shot when the two depth planes almost coincide.
    b=q.inverted()@delta
    g=ray(c,x,y,d-b.z,lens)-(r+b)
    z=max(.71,b.z)
    turn=max(-.158,min(.079,-g.x/z))
    tilt=max(-.126,min(.065,g.y/z))
    q=q@Quaternion(Y,turn)@Quaternion(X,tilt)
    c.write(pivot-q@r,q,lens)


def reverse(f,c,s,h):
    # The ankle socket is upstream of this reverse. Twist only from the
    # lumbar joint up, so both the hidden hand and the planted leg survive.
    twist,arch,roll,head=spline(f,[
        (270,-7.,-2.,  3.,  1.),
        (272, 4.,-8., -2., 14.),
        (274,14.,-8., 11., -5.),
        (275,20.,-7.,  2.,-13.),
        (277,20., 8.,-16., -3.),
        (280,14.,11., -3.,  7.),
        (285, 2., 4.,  3.,  2.)])
    thorax=s.rot('Chest')
    s.rotate('Spine',s.rot('Spine')@R(.61*twist,.63*arch,.77*roll))
    s.rotate('Chest',thorax@R(twist,arch,roll))
    s.rotate('Head',s.rot('Head')@R(head,-3.91,3.2))
    # As the lower leg is caught the knee becomes visible above the
    # hip/ankle chord. Swing both bones as one unit ABOUT that line,
    # preserving the clamped instep, heel, toes and planted opposite foot.
    caught=beat(f,273,275,275,278)
    if caught:
        thigh,shin,foot=(s.rot(n) for n in ('Thigh.R','Shin.R','Foot.R'))
        hinge=unit(s.at('Foot.R')-s.at('Thigh.R'))
        wheel=Quaternion(hinge,radians(-54.*caught))
        s.rotate('Thigh.R',wheel@thigh)
        s.rotate('Shin.R',wheel@shin)
        s.rotate('Foot.R',foot)
    # Elbows react before the hands. At 272 the right forearm crosses the
    # ribs; by 277 both gloves drag below the head through the whip-pan.
    a=spline(f,[
        (270,.147,-.461,.143,-.49,-.26,.19,.54),
        (272,.141,-.271,.062,-.63,.19,-.11,.49),
        (274,-.371,.108,.265,-.44,-.09,.14,.26),
        (275,-.404,.039,.233,-.43,-.11,.11,.17),
        (277,-.473,-.105,.212,-.36,-.52,.06,.21),
        (280,-.371,-.427,.161,-.43,-.49,.11,.28),
        (282,-.161,-.521,.142,-.34,-.51,.13,.22),
        (285,-.116,-.484,.135,-.27,-.49,.21,.24)])
    b=spline(f,[
        (270, .271,-.229,-.231,.44,-.21,-.33,.36),
        (272, .474,-.117,-.113,.43,-.18,-.31,.27),
        (274, .338, .124,-.166,.47,-.13,-.29,.21),
        (275, .021, .176,-.089,.43,-.12,-.18,.19),
        (277,-.372,-.172, .203,.23,-.41,-.27,.19),
        (280, .356,-.422,-.104,.35,-.47,-.23,.29),
        (282, .202,-.494,-.059,.33,-.42,-.26,.25),
        (285, .107,-.494, .083,.23,-.44,-.28,.23)])
    for sd,curve in [(-1,a),(1,b)]:
        sh=s.at('UpperArm'+suf(sd))
        v=c.q@V(*curve[:3])
        s.ik(sd,False,sh+v,sh+c.q@V(*curve[3:6]),rebuild=True)
        end=s.at('Hand'+suf(sd))-s.at('Forearm'+suf(sd))
        glove(s,sd,unit(end)+unit(v)*.51,c.q@V(sd*.81,.23,.71),curve[6])
    # Leave a glance of just the wrists to the right of the frame at the top
    # of the whip. R2 cut off both hands and held the head instead.
    target=s.skull().lerp(.5*(s.at('Hand.L')+s.at('Hand.R')),ease(f,275,280))
    x,y,z,bank=spline(f,[
        (270,222.,48.,1.05, 1.),
        (272,218.,34.,1.07,6.),
        (274,168.,62.,1.13,8.),
        (275,117.,91.,1.29,5.),
        (277,172.,138.,1.27,6.),
        (278,226.,127.,1.28,13.),
        (280,352.,86.,1.28,21.),
        (282,437.,61.,1.22,31.),
        (284,571.,-18.,1.13,40.),
        (285,668.,-69.,1.07,44.)])
    gate(c,target,x,y,bank,z,True)
    # The elbow reaches camera-left before the palm crosses the abdomen.
    # These are depth cues for the actual two-bone chain, not a wrist shift.
    w=beat(f,270,272,272,274)
    if w:
        goal=c.p+c.q@ray(c,168.,157.,1.382)
        pole=c.p+c.q@ray(c,112.,106.,1.496)
        s.ik(-1,False,goal,pole,w,rebuild=True)
        glove(s,-1,c.q@V(.57,-.54,.28),c.q@V(-.16,.57,.73),.52,w)


def weight(f,h):
    # Save the stage's actual R2 foot placements, including the step across
    # frame at 302. Work in the intersection of the two hip-reach spheres.
    # The knee pole moves with the body but the sole doesn't skate on impact.
    if f>=358:return
    shoes={}
    for sd in SIDES:
        a,b,d=chain(sd,True)
        site=h.at(d)
        length=(h.at(a)-h.at(b)).length+(h.at(b)-site).length
        shoes[sd]=(site,h.rot(d),length,h.at(b))
    x,y,z,yaw,lean,bank,look,nod,tilt=spline(f,[
        (286,-.15,.145,1.201, -5., -7.,20., -2., 8.,  7.),
        (289,-.11,.126,1.187,  9., -3.,22., 10.,13.,  4.),
        (291,-.07,.123,1.132, 19., 15.,19., 21.,28.,  6.),
        (293, .07,.139,1.056, 26., 49.,12., 22.,55.,  3.),
        (295, .16,.146, .914, 27., 80., 6., 14.,69.,  1.),
        (297, .16,.125, .883, 23., 72., 4., 18.,58.,  1.),
        (300, .11,.149,1.103, 19., 29.,10., 29.,31., -2.),
        (303, .04,.186,1.179, 12., -6.,15., 37.,11.,  3.),
        (306,-.04,.199,1.154,  9.,  5.,21., 21.,22.,  5.),
        (308,-.02,.151,1.037, -5., 33.,11.,  5.,36.,  4.),
        (310, .01,.113, .902, -6., 71., 3.,-14.,57.,  1.),
        (312, .03,.081, .825, -5., 73., 4.,-13.,51.,  6.),
        (314, .08,.094, .934, -7., 44., 7.,-11.,29.,  4.),
        (316, .16,.129,1.043,-11., 18.,11., -7., 5., -2.),
        (319, .19,.141, .956,-29., -5.,13.,-18., 1.,  6.),
        (323, .21,.176, .881,-48.,-11.,23.,-21.,12., 18.),
        (325, .18,.153, .859,-35., -1.,22., -8.,20., 17.),
        (327, .14,.112, .804,-12., 23.,12.,  6.,37., 11.),
        (330, .19,.093, .735,  8., 66., 9.,  3.,59.,  4.),
        (332, .20,.101, .711, 10., 68., 6.,  2.,62.,  2.),
        (336, .22,.117, .771,  6., 57., 5., -6.,46.,  3.),
        (341, .19,.131, .809,  3., 51., 5.,-12.,29.,  6.),
        (346, .14,.151, .776, -1., 54., 6.,-18.,30.,  9.),
        (353, .09,.177, .765, -6., 51., 8.,-23.,36.,  9.),
        (358, .04,.168, .802,-11., 49., 9.,-22.,34.,  8.)])
    w=1.-ease(f,341,358)
    a,b,d=B@R(.59*yaw,.52*lean,.43*bank),B@R(yaw,lean,bank),B@R(look,nod,tilt)
    targets={'Pelvis':a,'Spine':a.slerp(b,.63),'Chest':b,'Neck':b.slerp(d,.46),'Head':d}
    old={k:h.rot(k) for k in targets}
    for k in targets:h.rotate(k,old[k].slerp(targets[k],w))
    h.move((O+B@V(x,y,z)-h.at('Pelvis'))*w)
    for turn in range(8):
        residual=0.
        for sd in SIDES:
            ankle,_,length,_=shoes[sd]
            reach=h.at('Thigh'+suf(sd))-ankle
            delta=limit(reach,length-.003)-reach
            if delta.length>1.e-6:
                h.move(delta)
                residual+=delta.length
        if residual<.00001:break
    for sd in SIDES:
        ankle,ori,_,knee=shoes[sd]
        pole=h.at('Pelvis')+h.rot('Pelvis')@V(sd*.793,-.812,-.274)
        h.ik(sd,True,ankle,knee.lerp(pole,w),rebuild=True)
        h.rotate('Foot'+suf(sd),ori)


def pan(f,c,s,h):
    # View heights follow the three *separate* compressions. A descending
    # camera cannot follow the fist all the way down — it loses the hit,
    # catches up, then finds him inspecting his empty hand in the dust.
    hx,hy,tilt,yaw,bank,mm=spline(f,[
        (286,275., 34., .217,-.082,-2.15,32.6),
        (290,298., 61., .222,-.078,-1.56,32.3),
        (294,332.,127., .221,-.080,-.97,32.3),
        (295,333.,139., .215,-.082,-.31,32.3),
        (298,323.,117., .221,-.077,-.85,32.2),
        (300,308., 77., .221,-.075,-.78,32.2),
        (303,301., 59., .214,-.078,-.67,32.2),
        (306,298., 63., .204,-.081,-.89,32.2),
        (309,294., 92., .183,-.067,-1.46,32.4),
        (310,293.,121., .146,-.058,-2.26,32.6),
        (312,288.,117., .103,-.052,-1.89,32.9),
        (316,307., 45., .059,-.051,-1.62,33.1),
        (320,317., 15., .011,-.042,-1.07,33.3),
        (323,333.,  9.,-.019,-.037, .16,33.4),
        (325,334., 21.,-.049,-.033, .87,33.4),
        (327,327., 45.,-.039,-.028,-.91,33.4),
        (330,330., 62.,-.028,-.021,-.78,33.4),
        (332,326., 69.,-.019,-.018, .32,33.4),
        (336,325., 57.,-.007,-.020,-.36,33.4),
        (340,319., 47., .008,-.024,-.11,33.4),
        (346,316., 39., .016,-.031, .28,33.3),
        (356,297., 56., .039,-.042, .36,33.1),
        (363,274., 58., .087,-.052,-.11,32.9),
        (368,264., 54., .111,-.067,-.71,32.8),
        (375,273., 59., .134,-.077,-1.07,32.8),
        (381,286., 63., .164,-.079,-1.01,32.8),
        (386,291., 65., .17,-.074,-.89,32.7),
        (395,304., 84., .136,-.06,-.83,32.6),
        (403,323., 94., .144,-.053,-.73,32.6),
        (410,361.,109., .183,-.057,-.71,32.6)])
    pivot=h.skull()
    if f>=380:
        x,y=spline(f,[(380,236.,68.),(386,211.,37.),(391,211.,35.),
                      (395,221.,40.),(399,248.,44.),(403,278.,48.),
                      (406,311.,52.),(409,344.,54.),(410,353.,55.)])
        mix=ease(f,380,393)
        pivot=pivot.lerp(s.skull(),mix)
        hx+=(x-hx)*mix
        hy+=(y-hy)*mix
    depth=c.uv(pivot).z
    yaw-=.054*beat(f,285,292,355,387)
    c.aim(pivot,B@V(yaw,1.,tilt),depth,mm,2.*hx,2.*hy,bank)


def reach(c,h,sd,x,y,ahead,pole,axis,dorsal,grip,w=1.,margin=.008):
    """Closest reachable wrist target on the staging ray. Depth is measured
    ahead of each animated shoulder. Never enlarge the hinge or torso."""
    key=suf(sd)
    sh=h.at('UpperArm'+key)
    el=h.at('Forearm'+key)
    r=(sh-el).length+(h.at('Hand'+key)-el).length-margin
    v=c.q@ray(c,x,y,1.)
    t=(sh-c.p).dot(v)/v.length_squared
    u=r*r-(sh-c.p-t*v).length_squared
    half=sqrt(max(0.,u/v.length_squared))
    goal=c.p+v*max(t-half,min(t+half,c.uv(sh).z-ahead))
    goal.z=max(goal.z,.245 if sd<0 else .218)
    h.ik(sd,False,goal,sh+c.q@V(*pole),w,rebuild=True)
    glove(h,sd,c.q@V(*axis),c.q@V(*dorsal),grip,w)


def hands(f,c,h):
    w=1.
    # Down right, up and over, down left; the wrist unwinds on the last
    # lift. The lower arm is pinned by the ribcage for three frames as the
    # shoulders revolve. Only THEN does the empty fist reappear.
    a=spline(f,[
      #     x    y depth     elbow pole       palm direction     closure
        (286,184.,108.,.34, -.68,-.58,.09,  -.29,.85,.27, .79),
        (288,169.,52.,.47,  -.77,-.41,.14,  -.27,.96,.18, .81),
        (290,193.,24.,.59,  -.71,-.24,.23,   .33,.91,.11, .83),
        (292,269.,81.,.78,  -.55, .37,.32,   .55,-.48,.47,.86),
        (294,302.,185.,.73, -.43, .05,.23,   .52,-.74,.29,.88),
        (295,295.,231.,.54, -.34,-.35,.17,   .43,-.81,.18,.89),
        (297,288.,226.,.51, -.47,-.33,.25,   .58,-.76,.14,.88),
        (299,270.,157.,.63, -.59, .29,.31,   .72,-.40,.43,.85),
        (300,253.,98.,.72,  -.64, .37,.34,   .93,-.18,.32,.83),
        (302,274.,11.,.65,  -.67, .45,.11,   .94,.18,.22, .81),
        (304,259.,-9.,.51,  -.74, .52,-.08,  .81,.27,.29, .79),
        (306,246.,-1.,.57,  -.78, .45,.11,   .85,-.22,.49,.78),
        (308,207.,78.,.79,  -.67, .24,.41,  -.59,-.34,.72,.81),
        (310,141.,204.,.76, -.44, .01,.42,  -.85,-.40,.31,.83),
        (311,138.,234.,.58, -.31,-.14,.35,  -.83,-.42,.24,.87),
        (312,141.,248.,.59, -.27,-.18,.33,  -.72,-.62,.19,.88),
        (313,152.,219.,.47, -.24,-.22,.14,  -.61,-.69,.22,.87),
        (315,187.,149.,.34, -.37,-.42,.16,  -.66,-.21,.33,.86),
        (316,225.,102.,.24, -.31,-.57,.17,  -.51,-.17,.19,.82),
        (317,233.,71.,-.08, -.38,-.41,.17,  -.41,.49,-.24,.68),
        (319,258.,68.,-.67, -.41,-.21,.07,  -.15,.58,-.51,.31),
        (321,271.,64.,-.82, -.42,-.22,.11,  -.16,.71,-.31,.43),
        (323,260.,39.,-.68, -.44,-.24,.09,  -.44,.77,-.12,.69),
        (326,247.,28.,-.11, -.59, .24,.04,  -.12,.84,.39,.91),
        (327,260.,22.,.29,  -.61, .46,.08,   .24,.73,.54,.94),
        (328,255.,55.,.67,  -.61, .49,.18,   .13,-.36,.87,.95),
        (330,230.,203.,.63, -.49,-.08,.37,  -.19,-.88,.31,.97),
        (332,227.,209.,.58, -.45,-.23,.25,  -.18,-.94,.22,.96),
        (336,225.,189.,.61, -.55,-.29,.26,   .29,-.57,.59,.92),
        (340,231.,163.,.63, -.67,-.43,.19,   .41,-.11,.71,.48),
        (346,225.,145.,.75, -.61,-.72,.23,   .71,.39,.42,.21),
        (356,206.,140.,.71, -.64,-.67,.29,   .77,.51,.39,.23),
        (363,181.,139.,.63, -.69,-.54,.32,   .79,.29,.47,.25),
        (368,179.,145.,.58, -.73,-.37,.32,   .82,-.16,.44,.34),
        (375,166.,107.,.57, -.76, .01,.19,   .74,-.42,.38,.31),
        (381,152.,119.,.41, -.63, .06,.19,   .37,-.82,.29,.27),
        (386,148.,141.,.31, -.55, .07,.19,  -.13,-.83,.19,.32),
        (391,205.,147.,.49, -.48,-.09,.23,  -.21,-.81,.25,.37),
        (395,288.,151.,.59,  .21,-.14,.32,  -.07,-.84,.27,.34),
        (399,355.,162.,.49,  .51,-.17,.31,  -.22,-.77,.31,.49),
        (403,400.,158.,.35,  .62,-.07,.21,  -.13,-.82,.29,.63),
        (409,442.,176.,.19,  .67,-.08,.14,   .12,-.83,.23,.68),
        (410,447.,182.,.13,  .67,-.11,.12,   .14,-.86,.19,.66)])
    inspect=beat(f,332,342,367,383)
    reach(c,h,-1,*a[:3],a[3:6],a[6:9],(-.83,.15,.127+.81*inspect),a[9],w)
    b=spline(f,[
        (286,413.,117.,.412,.86,-.27,.21,.32),
        (290,374.,189.,.317,.27,-.81,.22,.51),
        (295,377.,221.,.301,.24,-.87,.24,.67),
        (299,365.,203.,.317,.19,-.89,.25,.59),
        (303,384.,149.,.341,.48,-.66,.29,.43),
        (306,379.,163.,.367,.36,-.72,.28,.39),
        (310,366.,222.,.388,.19,-.89,.27,.59),
        (315,374.,217.,.492,.22,-.87,.31,.47),
        (320,404.,142.,.771,.32,-.69,.45,.21),
        (323,416.,186.,.611,.13,-.87,.32,.27),
        (328,395.,196.,.473,.02,-.83,.26,.63),
        (332,385.,208.,.534,.01,-.78,.32,.76),
        (340,395.,195.,.587,-.11,-.82,.41,.67),
        (346,389.,193.,.547,-.21,-.87,.39,.57),
        (357,374.,184.,.404,-.18,-.81,.31,.44),
        (368,343.,168.,.327,-.28,-.82,.28,.38),
        (375,331.,153.,.302,-.42,-.68,.31,.33),
        (382,327.,131.,.232,-.19,-.77,.31,.34),
        (389,343.,139.,.091,.41,-.57,.29,.42),
        (395,268.,152.,-.31,-.19,-.79,.16,.48),
        (399,218.,158.,-.22,-.44,-.67,.13,.61),
        (403,202.,162.,.102,-.24,-.84,.15,.72),
        (409,240.,186.,.159,-.11,-.86,.13,.69),
        (410,246.,195.,.187,-.12,-.86,.21,.66)])
    flip=ease(f,389,401)
    reach(c,h,1,*b[:3],(.69-1.27*flip,.11-.3*flip,-.26),
          b[3:6],(.73-1.45*flip,.28,.63),b[6],w)


def floor_clear(s):
    # Small-radius support volumes, not axis-aligned mesh bounds. These stay
    # stable when motion blur samples the frame between two impacts.
    checks=[s.skull().z-.111,s.at('Pelvis').z-.124,s.at('Chest').z-.132]
    for sd in SIDES:
        for n,r in [('UpperArm',.073),('Forearm',.047),('Hand',.041),
                    ('Thigh',.082),('Shin',.069),('Foot',.081)]:
            checks.append(s.at(n+suf(sd)).z-r)
        checks.append(s.end('Hand'+suf(sd)).z-.026)
    return min(checks)


def heave(f,c,s,h):
    if f>324:return
    # Swing follows a measured three-dimensional arc around the actual
    # gripping palm, not around the image centre. Offset in metres from the
    # grip, then an UNWRAPPED thoracic angle, pitch into the lens, twist,
    # differential hip roll and delayed chin. The first contact occurs
    # below frame right, the next sweep crosses left very near the lens.
    x,y,z,roll,dive,turn,lag,chin=spline(f,[
        (286,-.045, .232,-.241, 125.,-.46,-17.,-26.,-12.),
        (288,-.258, .464,-.226, 134.,-.09,-13., -8.,-14.),
        (290,-.163, .254,-.427, 112.,-.13,  7.,-24.,  1.),
        (292, .307, .284,-.271,  47., .17, 28.,-38., 14.),
        (294, .644, .167, .129,   1., .29, 42.,-16., 21.),
        (295, .719,-.055, .162, -12., .18, 54.,  5., 13.),
        (297, .635,-.137, .144,  -8., .07, 42.,-14.,-12.),
        (299, .603,-.382, .213, -27., .14, 21.,-25.,-18.),
        (300, .584,-.523, .236, -42., .22,  8.,-11.,-14.),
        (302, .608,-.352, .246, -59., .26, -7., -2., -9.),
        (304, .581,-.189, .184, -71., .17,-22., 21., -6.),
        (306, .291, .141,-.081, -49.,-.18,-33.,  9., -1.),
        (308, .052, .304, .463, -17., .21,-39.,-31., 14.),
        (310, .078, .529, .338,  51., .19,-49.,-35., 15.),
        (311,-.391, .377, .299, 109., .14,-53.,-42., 13.),
        (312,-.623,-.197, .171, 174., .08,-47.,-27.,  7.),
        (313,-.516, .116, .136, 183.,-.13,-28.,-17.,  5.),
        (314,-.296, .271, .065, 190.,-.27, -7., -2.,  6.),
        (316, .031, .564,-.183, 209.,-.224,  7.,-12., 12.),
        (317, .016, .542,-.217, 242.,-.31, 13.,-24.,  8.),
        (319, .178, .391,-.508, 306.,-.29, 35.,-19., -3.),
        (321, .277, .225,-.672, 354.,-.12, 42.,-11.,-14.),
        (324, .264, .118,-.386, 401., .04, 51.,  4., -5.)])
    q=c.q
    def up(angle):
        a=radians(angle)
        return q@basis(V(cos(a),sin(a),dive),Z)
    a=up(roll+lag)@R(turn-10.,4.,-3.)
    b=up(roll)@R(turn+8.,-4.,1.)
    d=up(roll+chin)@R(turn+19.,-9.,-4.)
    anchor=h.end('Hand.R')
    root=anchor+q@V(x,y,z)
    # The mask escapes behind the far shoulder at 319 while the empty
    # raised hand is still accelerating. Keep his depth, not the old ankle.
    if f>316:
        p=V(*spline(f,[
            (316,-.78,-.527,1.917),(317,-.663,-.104,2.073),
            (318,-.541,.422,1.991),(319,-.313,.813,1.653),
            (320,-.065,1.043,1.167),(322,-.046,1.129,.618),
            (324,.141,.926,.307)]))
        root=root.lerp(O+B@p,ease(f,316,318))
    s.body(root,a,b,d)

    # Free side folds around the clamp on the first lift. The toe then
    # catches up to the pelvis two exposures after the shoulder reversal.
    free=spline(f,[
        (286, .248,-.271,.112, .266,-.482,.268, 17.),
        (290,-.317,-.568,.113,-.521,-.116,.172, 21.),
        (293,-.422,-.106,.387,-.241,-.441,.191, 31.),
        (295,-.431,-.084,.314,-.364,-.031,.357, 19.),
        (299,-.163, .292,.404,-.442,-.119,.133, 16.),
        (303,-.182, .484,.513,-.568, .097,.203, 31.),
        (306,-.347, .236,.189,-.527,-.171,.146, 28.),
        (309,-.155,-.286,.495, .151,-.271,.391, 29.),
        (311, .369,-.339,.155, .139,-.319,.478, 26.),
        (313, .364, .068,-.162,.331, .146,.391, 19.),
        (316,-.035,-.697,.074,-.241,-.362,.397, 23.),
        (319,-.393,-.417,.163,-.237,-.592,.134, 32.),
        (323,-.191,-.287,.168, .184,-.264,.341, 21.)])
    leg(s,c,1,free[:3],free[3:6],1.,free[6])
    for sd in SIDES:
        # One arm starts close to the chest and unwraps as the body whips
        # by. Follow-through is staggered to avoid a mirrored diving pose.
        t=f-(.72 if sd>0 else 0.)
        vx,vy,vz,p,g=spline(t,[
            (286,.261,-.103,.179,.355,.37),
            (290,.241,-.015,.312,.361,.29),
            (294,.311, .156,.368,.472,.21),
            (296,.246, .311,.307,.551,.31),
            (299,.227, .359,.323,.416,.27),
            (303,.364, .163,.352,.367,.17),
            (306,.269, .301,.204,.384,.25),
            (310,.213, .392,.303,.341,.18),
            (312,.281, .176,.394,.592,.31),
            (316,.189, .453,.194,.347,.24),
            (319,.251, .341,.254,.389,.35),
            (324,.253,-.291,.313,.338,.57)])
        sh=s.at('UpperArm'+suf(sd))
        dr=b@V(vx*sd,-vz,vy+.076*sd)
        bend=b@V(sd*p,.165,-.183)
        if sd<0:
            early=1.-ease(f,286,291)
            dr=dr.lerp(q@V(-.166,-.19,.213),early)
            bend=bend.lerp(q@V(-.36,-.361,-.07),early)
            dr=dr.lerp(q@V(.046,-.444,.147),beat(f,313,316,317,320))
        else:
            dr=dr.lerp(q@V(.226,-.387,.152),beat(f,302,306,307,311))
            dr=dr.lerp(q@V(-.126,-.471,.141),beat(f,313,316,317,320))
        s.ik(sd,False,sh+dr,sh+bend,rebuild=True)
        glove(s,sd,dr,b@V(sd,.161,.127),g+.054*sd)
    pole=V(*spline(f,[
        (286, .271,-.353,.363),(290, .114,-.413,.417),
        (294,-.233, .353,.287),(299,-.125,-.194,.417),
        (303,-.396,-.228,.384),(306,-.364,-.188,.317),
        (308,-.312,-.381,.378),(310,.364,-.221,.278),
        (312,.317,.224,.238),(314,-.211,.221,.398),
        (316,.314,-.231,.357),(320,.237,-.313,.307)]))
    if f<=316:
        # Position the body over the ankle, maintaining the exact grip
        # through the floor reaction. Clamp horizontal reach, not scale.
        hip=s.at('Thigh.R')
        r=(s.at('Shin.R')-hip).length+(s.at('Foot.R')-s.at('Shin.R')).length-.006
        for _ in range(5):
            v=s.at('Thigh.R')-anchor
            v.z=min(r-.009,max(-r+.009,v.z))
            flat=limit(V(v.x,v.y,0.),sqrt(max(.0001,r*r-v.z*v.z)))
            v=flat+Z*v.z
            if v.length<.34:v=unit(v)*.34
            s.move(anchor+v-s.at('Thigh.R'))
            leg(s,c,-1,tuple(q.inverted()@(-v)),tuple(pole),1.,23.)
            s.move(anchor-s.at('Foot.R'))
            s.rotate('Foot.R',B@R(-19.,1.,-2.),1.-ease(anchor.z,.103,.328))
            gap=floor_clear(s)
            if gap>=-.001:break
            # Carry the body, then refit the tibia around the same point.
            if s.at('Foot.R').z<.082:break
            s.move(-Z*gap)
        s.move(anchor-s.at('Foot.R'))
    else:
        leg(s,c,-1,(-.189,-.473,.252),tuple(pole),1.,16.)
        if f>=320:
            original=s.r.pose(f)
            t=ease(f,319,325)
            for key in sorted(s.dirty):
                if key!='root':s.setq(key,original.local(key),t)
            s.move((original.at('Pelvis')-s.at('Pelvis'))*t)
            s.move(q@V(-.403,.112,-.298)*beat(f,320,322,323,325))
        s.move(Z*max(0.,-floor_clear(s)))


def carry(f,c,s,h):
    """Lead the turn with the shoulders rather than the pelvis.

    At the vault both characters share one moving contact frame. Cache
    each planted glove in *ribcage* coordinates; re-fit the upper-arms to
    those exact sockets after the lean. The two heels stay on their marks.
    """
    w=beat(f,378,386,402,410)
    if w<=.0001:return
    q0=h.rot('Chest')
    pivot=h.at('Chest')
    holds={}
    for sd in SIDES:
        a,b,d=chain(sd,False)
        p,e,t=s.at(a),s.at(b),s.at(d)
        holds[sd]=(q0.inverted()@(t-pivot),q0.inverted()@s.rot(d),
                   (p-e).length+(e-t).length,e)
    yaw,pitch,lean,sy,sz,rider=spline(f,[
        (378,11.,34.,9., .363,.053,36.),
        (382,41.,41.,5., .505,.033,46.),
        (386,61.,56.,3., .645,.012,53.),
        (391,87.,61.,1., .657,.018,57.),
        (395,114.,59.,-3., .641,.035,56.),
        (399,140.,56.,2., .581,.049,51.),
        (403,162.,49.,5., .539,.071,48.),
        (407,174.,43.,9., .498,.103,44.),
        (410,177.,38.,9., .469,.116,42.)])
    q=B@R(yaw,pitch,lean)
    gaze=B@R(yaw+13.,pitch+4.,.52*lean)
    target={'Spine':h.rot('Pelvis').slerp(q,.64),'Chest':q,
            'Neck':q.slerp(gaze,.48),'Head':gaze}
    orig={n:h.rot(n) for n in target}
    for n,t in target.items():h.rotate(n,orig[n].slerp(t,w))
    q=h.rot('Chest')
    pivot=h.at('Chest')
    # Keep the smaller actor's gaze independent while the centre of mass
    # traverses the shoulder. He folds on the way up, not after the turn.
    pose=[B@R(yaw-5.,rider-17.,-6.),B@R(yaw+4.,rider+7.,-3.),
          B@R(yaw+9.,rider-15.,3.)]
    root=s.at('Pelvis').lerp(pivot+q@V(.019,sy,sz),w)
    a,b,d=[s.rot(k).slerp(t,w) for k,t in zip(('Pelvis','Chest','Head'),pose)]
    s.body(root,a,b,d)
    # As the kid gets his balance, his trunk takes a shorter path than the
    # giant's. Aim the belt and mask together, never turning the head alone.
    # The shoulder constraints below take precedence over the lead.
    take=beat(f,379,385,397,404)
    if take:
        x,y,z,dx,dy,dz=spline(f,[
            (379,-.386,.043,-.419,-.298,-.553,-.351),
            (386,-.794,.257,-.418,-.229,-.577,-.351),
            (391,-.807,.389,-.199,-.226,-.464, .388),
            (395,-.708,.539,-.034,-.316,-.383, .447),
            (399,-.537,.519, .086,-.169,-.358, .551),
            (404,-.097,.494, .232,-.093,-.315, .579)])
        goal=h.skull()+c.q@V(x,y,z)
        seat=goal+c.q@V(dx,dy,dz)
        turn=align(s.skull()-root,goal-seat)
        qlead=Quaternion((1.,0.,0.,0.)).slerp(turn,.87*take)
        s.rotate('Pelvis',qlead@s.rot('Pelvis'))
        s.move(((seat-root)*.31+(goal-s.skull())*.69)*take)
    for _ in range(32):
        err=0.
        for sd,(mark,rot,r,el) in holds.items():
            v=s.at('UpperArm'+suf(sd))-(pivot+q@mark)
            delta=limit(v,r-.0012)-v
            if delta.length>1.e-6:
                s.move(delta)
                err+=delta.length
        if err<.00001:break
    for sd,(mark,rot,r,el) in holds.items():
        pole=el.lerp(pivot+q@V(sd*.591,.269,.693),w)
        s.ik(sd,False,pivot+q@mark,pole,rebuild=True)
        s.rotate('Hand'+suf(sd),q@rot)
    if any((s.at('Hand'+suf(sd))-(pivot+q@v[0])).length>.0002 for sd,v in holds.items()):
        # A different rig can have shorter forearms. Preserve the original
        # relative mount in that case, rather than scale either limb.
        old=s.r.pose(f)
        h0=h.r.pose(f)
        for key in sorted(s.dirty):
            if key!='root':s.setq(key,old.local(key))
        delta=q@q0.inverted()
        s.rotate('Pelvis',delta@old.rot('Pelvis'))
        s.move(pivot+delta@(old.at('Pelvis')-h0.at('Chest'))-s.at('Pelvis'))


def mount(f,c,s,h):
    if f<378:return
    # The old soles were hanging below the giant's belt. Tuck each heel on
    # a different beat, hook over the lat, then plant the instep on the back.
    # This is solved in the rotating thoracic frame, never a camera lock.
    b=h.rot('Chest')
    pivot=h.at('Chest')
    for sd in SIDES:
        t=f-(1.85 if sd<0 else 0.)
        w=ease(t,378,389)
        if not w:continue
        x,y,z,dx,dy,dz,tip=spline(t,[
            (378,.448,.279,-.419, .611,.212,-.161, 39.),
            (386,.342,.218, .042, .629,.091, .218, 24.),
            (393,.348,.134, .161, .727,.186, .336, 26.),
            (399,.279,.161, .125, .653,.192, .197, 33.),
            (404,.283,.244, .077, .624,.223, .116, 31.),
            (410,.198,.284, .102, .591,.163, .151, 28.)])
        ankle=pivot+b@V(sd*x,y,z)
        knee=pivot+b@V(sd*dx,dy,dz)
        side=beat(f,386,392,396,400)
        rear=beat(f,395,402,406,411)
        knee+=c.q@V(.448*side+.064*sd*rear+.121*rear,
                    -.043*side-.197*rear+.13*rear*sd,.124*side+.069*rear)
        s.ik(sd,True,ankle,knee,w,rebuild=True)
        s.rotate('Foot'+suf(sd),b@R(-sd*54.,tip,-sd*4.),w)


def locked(f,s,h):
    q={'h_'+n:getattr(h,m)(n) for n,m in [('Foot.R','at'),('Foot.L','at')]}
    for n in ('Foot.R','Foot.L'):
        q['h_toe'+n]=h.end(n)
        if f<=285:
            q['s_'+n]=s.at(n)
            q['s_toe'+n]=s.end(n)
    if f>=325:
        for n in ('Hand.R','Hand.L'):
            # From the shoulder vault on, preserve the relative 3-D bind.
            def lock(p):
                return h.rot('Chest').inverted()@(p-h.at('Chest')) if f>=378 else p
            q['s_'+n]=lock(s.at(n))
            q['s_end'+n]=lock(s.end(n))
    return q


def apply(scene,ctx):
    if ctx.get('take')!='FirstStrike':return {}
    flag='R3 / standoff'
    if scene.get(flag):return {'preserved':['already baked']}
    first=max(195,scene.frame_start,int(ctx.get('start',195)))
    last=min(410,scene.frame_end,int(ctx.get('end',410)))
    if first>last:return {}
    saved=scene.frame_current
    fraction=scene.frame_subframe
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],
                 key=lambda a:a[0])
    cuts={f for f,_ in marks}|{195,270,286,411}
    out={'take':'FirstStrike','actors':[],'preserved':[],'range':[first,last],
         'baked_frames':0,'camera_frames':0,'frames_per_cut':{},'keys':0,
         'locked_points':0,'max_bind_mm':0.,'max_clamp_mm':0.,'gripped_frames':0,
         'marks':{},'supports_mm':{}}
    banks={}
    def bank(obj):
        if obj not in banks:banks[obj]=Tracks(obj,scene.frame_start,scene.frame_end,cuts)
        return banks[obj]
    cast=find_cast(scene,bank,out)
    if 0 not in cast or 1 not in cast:
        out['preserved'].append('direct two-actor system unavailable')
        return out
    poses={}
    held={}
    witness={}
    for f in range(first,last+1):
        start,ob=next(((start,o) for start,o in reversed(marks) if start<=f),
                      (first,scene.camera))
        if not ob:continue
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable or ob.rotation_mode!='QUATERNION':
            note='preserved camera '+ob.name
            if note not in out['preserved']:out['preserved'].append(note)
            continue
        s,h=cast[0].pose(f),cast[1].pose(f)
        held[f]=locked(f,s,h)
        if f<270:stop(f,c,s,h)
        elif f<286:reverse(f,c,s,h)
        else:
            weight(f,h)
            carry(f,c,s,h)
            pan(f,c,s,h)
            hands(f,c,h)
            if f<=316 and h.end('Hand.R').z<.093:
                # Even with a closed fist on the floor the boot has volume.
                tip=h.at('Hand.R')
                delta=h.end('Hand.R')-tip
                dz=max(-.95*delta.length,.095-tip.z)
                dr=unit(V(delta.x,delta.y,0.),X)*sqrt(max(.00001,delta.length_squared-dz*dz))
                h.wrist(-1,dr+Z*dz,c.q@V(-.8,.12,.25))
            heave(f,c,s,h)
            mount(f,c,s,h)
        if f in MARKS:witness[f]=c
        poses[f]=(s,h)
        out['camera_frames']+=1
        if s.dirty or h.dirty:out['baked_frames']+=1
        key=str(start)
        out['frames_per_cut'][key]=out['frames_per_cut'].get(key,0)+1

    def verify(f,s,h):
        now=locked(f,s,h)
        for key,origin in held[f].items():
            drift=1000.*(now[key]-origin).length
            out['max_bind_mm']=max(out['max_bind_mm'],drift)
            if drift>.55:raise ValueError(('Standoff: moved socket mm',f,key,drift))
        if 275<=f<=316:
            clamp=1000.*(s.at('Foot.R')-h.end('Hand.R')).length
            out['max_clamp_mm']=max(out['max_clamp_mm'],clamp)
            if clamp>.55:raise ValueError(('Standoff: ankle grip mm',f,clamp))
    for f,(s,h) in poses.items():
        verify(f,s,h)
        out['locked_points']+=len(held[f])
        if 275<=f<=316:out['gripped_frames']+=1
        if s.dirty:s.write()
        if h.dirty:h.write()
    out['keys']=sum(b.commit() for b in banks.values())
    for f in poses:
        s,h=cast[0].pose(f),cast[1].pose(f)
        verify(f,s,h)
        if 286<=f<=324:out['supports_mm'][str(f)]=round(1000.*floor_clear(s),2)
        if f in witness:
            c=witness[f]
            rec=measure(c,s,h)
            def pix(p):
                u=c.uv(p)
                return [round(u.x/2.,2),round(u.y/2.,2),round(u.z,3)] if u else None
            rec.update({'grip':pix(h.end('Hand.R')),'HL':pix(h.at('Hand.L')),
                        'HR':pix(h.at('Forearm.R')),'c_height':round(c.p.z,3)})
            out['marks'][str(f)]=rec
    out['max_bind_mm']=round(out['max_bind_mm'],6)
    out['max_clamp_mm']=round(out['max_clamp_mm'],6)
    if out['keys']:scene[flag]=True
    scene.frame_set(saved,subframe=fraction)
    return out
