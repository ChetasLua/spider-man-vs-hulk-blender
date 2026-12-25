"""RUSH / chamber and breach, S53–54. Blender 4.5 LTS.
After charge. Key the existing armatures and the original perspective lenses.
All geometry is stationary scenery, articulated machinery, or three-dimensional
dust and sparks. No reference inputs, screen geometry or playback scripts.
"""
from math import pi, sin, cos, radians, sqrt
from random import Random
import bpy
from mathutils import Vector, Quaternion, Euler
import atrium as A
from movement import (X,Y,Z,V,R,Tracks,Camera,find_cast,unit,limit,suf,ease,beat,sat)
from charge import hand,foot,object_id,guide,find_fx,lines,sparks_origin

def flow(t,rows):
    """Slope-limited cubic; a travelling wrist doesn't stop at each inbetween."""
    if t<=rows[0][0]:return rows[0][1:]
    if t>=rows[-1][0]:return rows[-1][1:]
    i=next(k for k in range(len(rows)-1) if t<=rows[k+1][0])
    a,b=rows[i:i+2];h=b[0]-a[0];s=(t-a[0])/h
    def tangent(j,k):
        m=rows[j]
        l=rows[max(0,j-1)];r=rows[min(j+1,len(rows)-1)]
        if j==0 or j+1==len(rows):return (r[k]-l[k])/(r[0]-l[0])
        left=(m[k]-l[k])/(m[0]-l[0]);right=(r[k]-m[k])/(r[0]-m[0])
        return 2*left*right/(left+right) if left*right>0 else 0.
    return tuple(a[k]+s*s*(3-2*s)*(b[k]-a[k])+h*s*(1-s)*(
        (1-s)*tangent(i,k)-s*tangent(i+1,k)) for k in range(1,len(a)))

def path(t,rows):return V(*flow(t,rows))

def focus(c,d,stop):
    lens=c.ob.data
    lens.clip_start=.027
    lens.clip_end=max(1210.,lens.clip_end)
    lens.dof.use_dof=True
    lens.dof.aperture_fstop=stop
    c.d.push('dof.focus_distance',c.f,(d,),(lens.dof.focus_distance,))

def gather(f,s,c):
    # The hand on the ground bears the shoulder. Twist through the sternum
    # only after the forearm leaves the flagstones; hold both eye highlights.
    hip=s.at('Pelvis').copy()
    bend=1-ease(f,2574,2588)
    hip.x+=.072*bend
    ya,pitch,bank,chin,glance=flow(f,[
        (2567,174,54,12,6,179),(2573,171,53,13,8,178),
        (2577,157,49,10,9,176),(2582,134,40,5,9,174),
        (2587,116,34,1,10,176),(2595,106,29,-2,10,178),
        (2600,104,26,-3,9,179),(2605,103,26,-3,10,180)])
    s.body(hip,s.rot('Pelvis'),R(ya,pitch,bank),R(glance,chin,-3.+4*ease(f,2584,2605)))
    # Carry the old sole positions, guiding the near knee out of the
    # camera ray to open the triangle formed by calf, boot and brass cuff.
    for sd in (-1,1):
        dst=V(.742,-6.432,.083) if sd<0 else V(-.43,-7.157,.084)
        k=V(.631,-6.526,.54) if sd<0 else V(-.383,-6.506,.42)
        foot(s,sd,dst,k,142 if sd<0 else 204,2.)
    sh=s.at('UpperArm.L')
    planted=V(-.168,-6.421,.065)
    hand(s,1,planted,sh+V(-.33,-.247,-.111),V(-.071,.828,-.357),
        V(-.15,.21,.89),(.113,.137,.153,.179,.23),10.)
    # The first dolly settles on the knurled edge and both eye rims.
    dx,up,d,l,u,v=flow(f,[
        (2567,.093,-.223,3.849,29.3,241,87),
        (2571,.067,-.192,3.505,29.5,240,86),
        (2576,.038,-.158,3.015,29.9,239,85),
        (2582,.01,-.099,2.397,30.5,235,82),
        (2587,-.016,-.041,2.038,32.2,229,80),
        (2593,-.033,.014,1.739,33.8,225,78),
        (2597,-.041,.048,1.579,34.95,223,75),
        (2600,-.045,.062,1.47,35.65,221,75),
        (2605,-.056,.082,1.359,36.84,219,73)])
    c.aim(s.skull(),V(dx,-1.,up),d,l,2*u,2*v,-.82+.57*ease(f,2567,2583))
    focus(c,d-.036,2.78)
    # Rotation of the emitter is independent of the elbow plane. It
    # starts on its rim, then rolls to show the full side of the carriage.
    arm=s.at('UpperArm.R')
    x,y,dz=flow(f,[(2574,196,147,-.054),(2578,185,134,.003),
            (2582,170,104,.067),(2587,182,88,.094),
            (2590,186,81,.102),(2593,188,79,.092),
            (2597,186,78,.107),(2601,185,77,.119),(2605,184,76,.127)])
    goal=V(.466,-6.376,.188).lerp(guide(c,x*2,y*2,d+dz),ease(f,2573,2581))
    axis=path(f,[(2567,.631,.767,-.314),(2575,.692,.701,-.313),
        (2582,.847,.457,-.177),(2587,.947,.153,-.078),
        (2593,.956,.212,.015),(2598,.947,.222,.014),(2605,.933,.255,-.009)])
    pole=arm+V(.277,-.424,-.162+.318*ease(f,2575,2592))
    hand(s,-1,goal,pole,axis,V(.009,-.193,.986),.944,4.,False)

def windmill(f,s):
    # Descent, underhand return, broad second sweep, elbow-led cocking.
    # Displacements are world metres from the glenoid, not pixels. Out at
    # 2607 the fist is nearer than the face; at 2615 it passes behind him.
    a=s.at('UpperArm.R')
    old=s.at('Hand.R');oldq=s.rot('Hand.R')
    rel=path(f,[
        (2606,.191,-.219,.204),(2607,.397,-.299,.179),
        (2608,.493,-.183,.079),(2609,.517,-.038,-.071),
        (2611,.345,.173,-.317),(2613,.155,.334,-.338),
        (2615,.061,.396,-.239),(2617,.079,.269,-.267),
        (2619,.132,-.044,-.424),(2620,.209,-.164,-.242),
        (2621,.292,-.188,.041),(2622,.319,-.067,.246),
        (2623,.257,.136,.316),(2624,.228,.31,.185),
        (2625,.204,.377,-.023),(2627,.113,.293,-.367),
        (2630,.039,.06,-.371),(2633,.012,.264,-.217),
        (2636,.203,.063,-.344),(2638,.391,.063,-.154),
        (2640,.412,.171,.051),(2643,.296,.261,.087),
        (2646,.217,.317,.038),(2649,.179,.282,-.037),
        (2652,.147,.16,-.104),(2655,.042,.067,-.094),
        (2658,-.071,-.077,.022),(2661,-.099,-.044,.212),
        (2664,-.043,.021,.287),(2666,.03,.172,.347)])
    axis=path(f,[
        (2606,.864,-.164,.208),(2607,.945,-.231,.147),
        (2608,.893,-.102,-.127),(2611,.173,.582,-.644),
        (2615,-.339,.764,-.279),(2617,-.141,.71,-.493),
        (2619,.105,.158,-.948),(2620,.509,-.286,-.63),
        (2621,.794,-.381,.147),(2622,.873,.147,.315),
        (2623,.628,.589,.386),(2625,.098,.609,-.663),
        (2628,-.057,.435,-.796),(2631,-.111,.702,-.618),
        (2634,.094,.691,-.327),(2636,.313,.418,-.636),
        (2638,.711,.361,-.357),(2641,.909,.255,-.086),
        (2644,.917,.286,-.061),(2647,.798,.371,-.227),
        (2651,.814,.236,-.328),(2655,.876,.245,-.186),
        (2658,.914,.227,.042),(2661,.738,.453,.33),
        (2664,.512,.56,.463),(2666,.111,.717,.571)])
    pole=path(f,[
        (2606,.396,-.318,.003),(2608,.366,-.462,.163),
        (2611,.399,-.336,-.079),(2616,.201,-.382,-.251),
        (2619,.146,-.452,-.14),(2622,.267,-.381,-.103),
        (2625,.341,-.236,.157),(2630,.214,-.375,-.106),
        (2634,.32,-.317,-.159),(2638,.271,-.359,-.019),
        (2644,.238,-.331,.176),(2651,.242,-.375,.185),
        (2655,-.151,-.398,.018),(2658,-.337,-.336,.118),
        (2662,-.294,-.257,-.133),(2666,.363,-.322,.147)])
    # Keep the heavy mechanism clear of the near cheek in profile.
    goal=a+rel
    clear=beat(f,2651,2658,2662,2666)
    if clear:
        eye=s.skull()
        goal.y=min(goal.y,eye.y-.297*clear)
    hand(s,-1,goal,a+pole,axis,V(.11,-.511,.816),.944,3.6,False)
    # Match the outgoing native socket on the last exposure before contact.
    if f>=2664:
        mix=ease(f,2663,2666)
        s.ik(-1,False,s.at('Hand.R').lerp(old,mix),
             a+V(.487,-.347,.287),mix,rebuild=True)
        s.rotate('Hand.R',oldq,mix)

def counter(f,s):
    # Keep the free arm mostly in silhouette against the body, then fan
    # the fingers beyond the head as the last foot falls away.
    sh=s.at('UpperArm.L')
    dr=path(f,[
        (2606,-.143,.184,-.469),(2611,-.078,.396,-.203),
        (2615,-.163,-.198,-.317),(2619,.017,.333,-.306),
        (2623,-.045,.297,-.269),(2626,-.076,.14,-.339),
        (2629,-.374,-.219,-.278),(2632,-.374,-.293,-.284),
        (2634,-.19,-.339,-.201),(2637,.117,.317,-.218),
        (2642,.17,.414,.176),(2646,.314,.359,.269),
        (2650,.503,.174,.242),(2654,.508,.155,.162),
        (2657,.399,.303,.033),(2660,.046,.411,-.187),
        (2663,-.228,.163,-.298),(2666,-.307,-.19,-.354)])
    reach=beat(f,2641,2649,2655,2662)
    pole=sh+V(-.253,-.337,-.278+.351*beat(f,2626,2632,2634,2637))
    pole=pole.lerp(sh+V(.051,.383,-.151),reach)
    hand(s,1,sh+dr,pole,dr+Z*.085*reach,V(-.412,.473,.553),
         .386-.271*reach,7.+6.*reach)

def pursue(f,s,h):
    # Twist over fixed hips and painted sole marks. The second stride is
    # braced toward camera right, not a square-on star pose.
    q=flow(f,[(2606,115,28,-5),(2608,129,35,-7),(2611,147,51,-5),
        (2615,153,47,-4),(2619,161,37,-6),(2622,158,26,-8),
        (2625,162,32,-3),(2629,188,24,4),(2633,197,20,5),
        (2636,177,21,1),(2640,156,15,-5),(2644,151,11,-4),
        (2648,141,6,0),(2652,126,-4,3),(2656,118,-12,5),
        (2660,104,-13,1),(2664,91,-9,-7),(2666,102,-7,-8)])
    head=s.rot('Head');weight=1.-ease(f,2660,2666)
    s.rotate('Spine',s.rot('Pelvis').slerp(R(*q),.58),weight)
    s.rotate('Chest',R(*q),weight)
    s.rotate('Neck',s.rot('Chest').slerp(head,.52),weight)
    s.rotate('Head',head)
    # As the right knee rises, turn the sole inwards. Do not move a
    # planted boot or modify the takeoff and landing curves at the cuts.
    airborne=beat(f,2639,2647,2662,2666)
    if airborne:
        p=s.at('Pelvis')
        dst=s.at('Foot.R')+V(.065,-.236,.049)*airborne
        pole=p+V(.548,.342,.235)
        s.ik(-1,True,dst,pole,airborne,rebuild=True,keep_tip=True)
        s.rotate('Foot.R',R(117,23,9),airborne)
    counter(f,s)
    windmill(f,s)
    # The giant stays low a few frames after the runner is upright. Save
    # the old hands/ankles and recompute all affected web roots afterwards.
    crouch=1.-ease(f,2625,2639)
    down=beat(f,2633,2640,2650,2660)
    if crouch+down>0:
        head=h.rot('Head')
        arms=[(sd,h.at('UpperArm'+suf(sd)),h.at('Hand'+suf(sd)),h.rot('Hand'+suf(sd))) for sd in (-1,1)]
        # Keep his brow over his leading foot as he bears down. The
        # counter-turn avoids a sideways lens whip in the reverse angle.
        turn=flow(f,[(2606,11.),(2615,8.),(2622,-4.),(2629,-5.),
                     (2635,9.),(2640,16.),(2646,13.),(2650,7.),(2655,-1.),(2660,0.)])[0]
        h.rotate('Chest',R(turn)@h.rot('Chest')@R(0,10*crouch+3*down,0))
        h.rotate('Neck',h.rot('Chest').slerp(head,.41))
        h.rotate('Head',head@R(0,27*crouch+8*down,0))
        for sd,base,pt,grip in arms:
            a=h.at('UpperArm'+suf(sd))
            dst=pt+(a-base)*.72+V(-sd*(.159*crouch+.077*down),-.047,.018)
            dst.z=max(.389,dst.z)
            h.ik(sd,False,dst,a+V(sd*.369,.362,-.288),1.-ease(f,2653,2660),rebuild=True)
            h.rotate('Hand'+suf(sd),grip)

def chase_camera(f,s,h,c):
    # One moving dolly. Place the two actors by parallax, not by separately
    # translating them. A longer focal length compresses the last three metres.
    d,mm,u,v,hu,up,roll=flow(f,[
        (2606,1.59,28.22,194,101,225,.023,.39),
        (2607,1.624,28.35,197,99,225,.023,.29),
        (2611,1.828,28.1,201,90,226,.021,-.45),
        (2615,2.021,27.85,210,68,229,.025,-.72),
        (2619,2.221,27.8,197,46,233,.028,-.61),
        (2622,2.379,27.93,202,54,236,.031,-.36),
        (2625,2.574,28.2,212,55,239,.032,.06),
        (2629,2.87,28.4,217,68,241,.034,.47),
        (2633,3.064,28.55,210,68,243,.035,.65),
        (2636,3.212,28.79,202,65,246,.036,.67),
        (2640,3.343,29.13,203,59,245,.035,.58),
        (2644,3.489,29.47,203,43,244,.034,.19),
        (2647,3.614,29.68,202,34,244,.033,-.07),
        (2650,3.739,29.83,201,29,243,.032,-.13),
        (2654,3.812,29.88,200,26,242,.034,-.22),
        (2658,3.884,29.99,201,20,241,.037,-.27),
        (2662,3.944,30.09,200,17,241,.038,-.31),
        (2666,3.983,30.13,201,14,241,.039,-.34)])
    near=s.skull()
    far=h.skull()
    # Aim about a centre just inside the neck so the giant can still turn
    # his head freely. A small amount of lateral chase is all that's needed.
    centre=far.lerp(h.at('Neck'),.362)
    a=centre-near
    yaw=(a.x+(u-240)*d*36/(mm*480)-(hu-240)*(a.y+d)*36/(mm*480))/max(.81,a.y)
    dolly=flow(f,[(2606,-.11),(2615,-.066),(2623,-.031),(2630,-.019),
              (2638,-.057),(2644,-.068),(2650,-.011),(2658,.079),(2666,.102)])[0]
    yaw=max(-.159,min(.139,.58*yaw+.42*dolly))
    c.aim(near,V(yaw,1,up),d,mm,2*u,2*v,roll)
    focus(c,d+.143+.48*ease(f,2626,2655),5.32)

def surfaces():
    # Grain is measured in untransformed object metres on each construction
    # batch. The chipped faces are distinct from weathered outer faces.
    A.mat('Soot','28282b',.82,.014,'0c1014',(8.,8.,15.))
    A.mat('Plaster','61594f',.76,.03,'29282b',(13.,9.,17.))
    A.mat('Aggregate','524d48',.83,.014,'1c2023',(17.,13.,15.))
    A.mat('Fossil','7f7668',.82,.023,'3c4146',(13.,14.,14.))
    A.mat('Coal','373834',.88,.013,'17191c',(12.,8.,17.))
    A.mat('Red clay','6b4030',.79,.01,'3d2a23',(14.,13.,23.))
    A.mat('Stone return','5a5146',.71,.02,'252522',(8.,18.,2.7))
    A.mat('Lamp back','120f0e',.54,.48)
    A.mat('Carved line','26221d',.61,.43)
    A.mat('Cascade bronze','805537',.51,.76,'3f3020',(14.,9.,1.4))
    A.mat('Struck iron','353338',.72,.47,'151619',(3.,12.,10.))
    A.mat('Patina','475554',.54,.62)
    A.mat('Opaline','ffbc73',.326,.026,em=2.67,lamp_col='ff8c36')
    A.mat('Fogged amber','d49246',.48,.058,em=1.62,lamp_col='ff8530')
    A.mat('Porcelain','8e8582',.437,.126,'5c5b54',(5.,6.,2.),em=.264)

def chip(b,r,p,d,m,ang=(0.,0.,0.),scar=None):
    # A broken triangular prism with unequal shoulders and a chipped bevel.
    l,w,h=d;rot=Euler(ang).to_matrix();base=Vector(p)
    facets=r.randint(4,7)
    off=r.random()*pi
    ring=[]
    for i in range(facets):
        angle=off+2*pi*(i+r.uniform(-.127,.127))/facets
        radius=r.uniform(.78,1.13)
        ring.append((cos(angle)*l*.5*radius,sin(angle)*w*.5*radius))
    coords=[]
    slope=r.uniform(-.21,.21)
    for j,z in enumerate((-.46,.19,.47)):
        for i,(x,y) in enumerate(ring):
            k=r.uniform(.79,.99) if j!=1 else 1.
            ht=z+r.uniform(-.06,.06)+slope*x/max(.001,l)
            coords.append(base+rot@V(k*x,k*y,h*ht))
    v=b.push(coords)
    b.poly([v+i for i in reversed(range(facets))],m)
    b.poly([v+2*facets+i for i in range(facets)],scar or m)
    for j in range(2):
        for i in range(facets):
            k=v+j*facets+i;t=v+j*facets+(i+1)%facets
            material=scar if scar and j and i%2 else m
            b.poly((k,t,t+facets,k+facets),material)

def candelabra(b,col,x,y,z,scale,major):
    # Cast, tapered glass cup, crimped lip, gilt foot and socket.
    p=V(x,y,z);u=scale
    b.box(p+V(0,-.109*u,-.041*u),(.182*u,.056*u,.469*u),'Lamp back')
    b.rod(p+V(0,-.095*u,-.186*u),p+V(0,0,-.186*u),.018*u,'Cascade bronze')
    b.rod(p-Z*.248*u,p-Z*.137*u,.019*u,'Cascade bronze',12,.049*u)
    b.rod(p-Z*.146*u,p+Z*.136*u,.046*u,'Opaline' if major else 'Fogged amber',18,.113*u)
    for t,radius in [(-.151,.054),(-.118,.053),(.133,.121)]:
        b.rod(p+Z*t*u,p+Z*(t+.018)*u,radius*u,'Cascade bronze',18)
    for sign in (-1,1):
        b.rod(p+V(sign*.042,.017,-.134)*u,p+V(sign*.107,.043,.135)*u,.005*u,'Carved line')
    A.lamp(col,A.ALL,'Flame • west gallery',p+Y*.113*u,None,
        (12.8 if major else 5.36)*u*u,(1.,.457,.179),.146*u,'POINT')
    haz='Lamp haze' if major else 'Lamp penumbra'
    A.mist(col,A.ALL,haz,p,(u*.386,u*.293,u*.524))

def gallery(col,r):
    A.volume('Lamp haze','ff9447',.649,.026,fall=2.33)
    A.volume('Lamp penumbra','ffa35e',.452,.019,fall=2.81)
    b=A.Batch(col,'Recessed lobby • fluted limestone and battered lifts',bevel=.004)
    # Dark return, line of amber practicals and a column on a nearer plane.
    b.box((-.012,-11.266,2.11),(14.94,.181,4.42),'Soot')
    for i in range(-4,5):
        x=i*1.331
        b.box((x,-11.13,1.411),(.958,.07,2.732),'Lamp back')
        for sign in (-1,1):
            b.box((x+.487*sign,-11.09,1.523),(.032,.066,3.016),'Struck iron')
    for x in [-3.553,1.605,4.714]:
        y=-9.543 if x==1.605 else -10.616
        b.box((x,y-.317,2.271),(1.866,.62,4.573),'Stone return')
        b.box((x,y+.03,.135),(1.926,.159,.227),'Carved line')
        b.box((x,y+.037,2.635),(.871,.115,2.511),'Carved line')
        b.box((x,y+.107,2.637),(.754,.039,2.383),'Stone return')
        b.box((x,y+.038,.764),(.847,.092,1.14),'Lamp back')
        b.box((x,y+.103,.74),(.752,.027,1.106),'Stone return')
        for sd in (-1,1):
            b.box((x+sd*.712,y+.073,2.112),(.462,.214,4.314),'Stone return')
            for i in range(9):
                bx=x+sd*(.528+i*.046)
                b.box((bx,y+.18,2.152),(.024,.057,4.333),
                    'Stone return' if i<8 else 'Cascade bronze')
            b.box((x+sd*.456,y+.078,2.151),(.052,.193,4.321),'Carved line')
        candelabra(b,col,x,y+.293,1.897,1.116,True)
    for x in (-2.026,-.579,.627,3.86):
        candelabra(b,col,x,-10.923,1.647,.797,False)
    # Damaged metal barrier, with diagonal posts in front of the flutes.
    for i in range(5):
        x=1.701+.372*i
        b.bar((x,-8.341,.061),(x+.049*i,-8.57,1.063),.027,.031,'Patina')
    for z in (.402,.722,1.021):
        b.bar((1.689,-8.49,z),(3.509,-8.452,z+.062),.027,.041,'Struck iron')
    b.bar((1.962,-8.46,.03),(2.5,-8.523,1.079),.03,.024,'Patina')
    b.bar((-.67,-8.717,.049),(-1.53,-8.195,.478),.082,.049,'Patina')
    b.bar((-2.705,-8.449,.584),(-.839,-8.712,.264),.068,.11,'Struck iron')
    b.finish()
    # At the lens-left edge, a pair of leaning uprights makes a foreground
    # wipe as the camera dollies towards the mask. These clear the reverse.
    b=A.Batch(col,'Powdered handrail • torn upright',bevel=.002)
    b.rod((2.057,-7.043,.0),(2.264,-7.069,2.615),.024,'Porcelain',12)
    b.rod((2.119,-7.118,.038),(2.31,-7.141,2.687),.012,'Patina',9)
    b.bar((2.155,-7.079,.834),(2.948,-7.024,.911),.049,.055,'Struck iron')
    b.finish()

def fracture(col,r):
    # The wall is thick enough to see the return and the broken jamb.
    b=A.Batch(col,'West exposure • split lintel and stub wall',bevel=.009)
    b.box((-6.27,2.387,2.33),(2.35,1.184,4.681),'Aggregate')
    b.box((-5.309,1.717,2.41),(.564,.26,4.839),'Stone return')
    for i in range(10):
        z=.196+.442*i
        b.box((-5.076,1.925,z),(.161+r.uniform(-.07,.11),.662,.423),'Coal')
        if i<4:
            chip(b,r,(-4.991,1.857,z),(.86,.641,.507),'Aggregate',
                (r.uniform(-.51,.51),r.uniform(-.35,.35),r.uniform(-.62,.62)),'Plaster')
    for x,z in [(-4.57,.831),(-4.74,1.226),(-4.43,1.453)]:
        b.rod((-5.318,1.87,z+.151),(x,1.42,z),.025,'Struck iron',7)
    # Tilted channel over the left-hand pile, a diagonal kicked brace below.
    p=V(-3.977,-2.334,.837);q=V(-1.457,-2.556,.734)
    b.bar(p,q,.116,.057,'Struck iron')
    b.bar(p+.089*Z,q+.089*Z,.084,.039,'Coal')
    b.bar(p+.042*Z,q+.042*Z,.029,.087,'Struck iron')
    for x,z in [(-3.178,.822),(-2.144,.769),(-1.783,.753)]:
        b.bar((x-.147,-2.396,.009),(x,-2.491,z),.084,.093,'Struck iron')
        b.rod((x,-2.538,z),(x,-2.563,z),.019,'Patina',7)
    b.bar((-4.,-2.513,.636),(-1.697,-2.334,.151),.096,.074,'Coal')
    b.bar((2.261,2.345,.173),(4.185,1.954,.673),.097,.223,'Coal')
    b.finish()
    b=A.Batch(col,'Spalled masonry • crushed border and tumbled bricks')
    rock=('Aggregate','Coal','Plaster','Soot','Aggregate','Coal')
    for sd in (-1,1):
        for i in range(211):
            y=r.uniform(-8.929,3.417)
            x=sd*r.uniform(1.136,3.624)
            if y< -7.33:x*=.987
            w=sat((abs(x)-1.085)/2.14)
            height=.123+.216*w+.344*w*sat((y+4.5)*.21)
            d=r.uniform(.148,.557)*(.784+w*.443)
            z=r.uniform(.012,height)
            # Piles form strata; major stones get half-buried footings.
            if i%2==0 or abs(x)<1.578:z=d*.123
            if y< -7.3:z*=.58
            if z>d*.216:
                chip(b,r,(x,y,z*.38),(d*1.111,d*.89,z*1.17),r.choice(rock))
            chip(b,r,(x,y,z),(d,d*r.uniform(.51,1.193),d*r.uniform(.279,.637)),r.choice(rock),
                (r.uniform(-.77,.77),r.uniform(-.517,.517),r.uniform(-2.6,2.6)),
                r.choice(rock) if i%3 else 'Fossil')
    for i in range(157):
        x=r.uniform(-2.4,2.8);y=r.uniform(-8.54,-6.069)
        if abs(x)<.872 and y> -7.349:continue
        d=r.uniform(.116,.391)
        chip(b,r,(x,y,.034),(d,d*.62,d*.379),r.choice(['Red clay','Aggregate','Fossil']),
             (r.uniform(-.38,.38),r.uniform(-.286,.286),r.uniform(-pi,pi)),'Red clay' if i%4 else None)
    for i in range(1741):
        x=r.uniform(-2.51,2.549);y=r.uniform(-8.161,3.236)
        if abs(x)<.799 and y< -6.26:continue
        sz=r.uniform(.012,.102)*(1 if abs(x)>1.021 else .541)
        chip(b,r,(x,y,.061*sz),(sz,sz*r.uniform(.344,.951),sz*r.uniform(.197,.561)),
             r.choice(rock),(.0,.115,r.uniform(-pi,pi)))
    b.finish()

def estuary(scene,col,r,report):
    # Six rows from the first build sit up at eye level. Descend into the
    # valley and retain the taller silhouettes below the new urban fabric.
    for o in scene.objects:
        key=object_id(o)
        if o.type=='MESH' and key.startswith('Hudson / '):
            try:depth=(486.,353.,209.,147.,114.,87.)[int(key.split('/')[-1])]
            except (IndexError,ValueError):continue
            o.delta_location.z-=depth*.119+9.4
        if key=='Shear / loose reinforcement':
            o.delta_location.z+=.163
    # Colour shifts with depth from individual luminous windows to cool
    # far haze. Building heights are absolute; no camera-driven geometry.
    for key,colr,em in [('West face','718494',.409),('Marble face','b8b4ab',.486),
            ('Sky glass','93a8ba',.495),('Mullion','535c6e',.343),
            ('Gleam','f9e2bb',1.13),('Reflect','dad7cb',.862),
            ('Asphalt','747c84',.328),('Slate roof','626e7c',.401),
            ('Marine layer','a5adb4',.742),('Distant haze','a3abb1',.612),
            ('Distant sun','c9c8c2',.838)]:
        A.mat(key,colr,.576,.123,em=em)
    A.mat('Calm water','c8d0d1',.293,.231,'687f93',(.093,.653,.06),em=.735)
    water=A.Batch(col,'Hudson • tidal inlet and floodplain')
    water.box((0.,322.,-23.471),(838.,561.,2.),'Asphalt')
    water.box((-48.,349.,-22.48),(42.,442.,.196),'Calm water',(0.,0.,-.129))
    water.finish()
    b=A.Batch(col,'Hudson • terraces • glass returns and sunk downtown')
    roof=['Marble face','West face','Sky glass','Slate roof']
    count=0
    for j,y in enumerate([516,432,351,286,237,196,161,132,108,91,74,61]):
        x=-y*.974
        while x<y*.94:
            w=r.uniform(.009,.036)*y
            x+=w+r.uniform(.003,.014)*y
            depth=y+r.uniform(-.042,.04)*y
            if depth>126. and abs(x-(-48.+(depth-349)*.129))<21.:continue
            far=j<4
            floors=r.uniform(.216,.935)
            # Roofline is lowest at near water. Leave the river opening.
            cap=-22.18+floors*(18.06 if j<4 else 13.04 if j<8 else 12.02)
            if j>7 and r.random()<.126:cap+=3.49
            if j<3:cap=min(-5.95,cap)
            h=cap+22.58;d=w*r.uniform(.712,1.379)
            k=r.choice(['Distant haze','Marine layer','Distant sun']) if far else r.choice(roof)
            b.box((x,depth,cap-.5*h),(w,d,h),k)
            flank='Distant sun' if far else r.choice(['Marble face','Reflect','Gleam','Sky glass'])
            # Return around a corner in brighter curtain wall or pale limestone.
            b.box((x+.39*w,depth-.502*d,cap-.493*h),(.206*w,.029*d,.96*h),flank)
            if r.random()<.613:
                b.box((x+.05*w,depth,cap+.036*w),(.568*w,.69*d,.15*w),k)
                if not far and r.random()<.34:
                    b.box((x,depth,cap+.27*w),(.037*w,.034*w,.53*w),'Mullion')
            if j>=4:
                for i in range(1,5):
                    b.box((x+(i*.174-.517)*w,depth-.529*d,cap-h*.499),
                          (.026*w,.021*d,.964*h),r.choice(['Mullion','West face','Reflect']))
                if j>=6:
                    for a in range(1,10):
                        b.box((x-.026*w,depth-.535*d,cap-h*(a*.097)),
                            (.878*w,.021*d,.014*h),r.choice(['Mullion','Slate roof','Reflect']))
            count+=1
    b.finish()
    report['city_buildings']=count

def weather(scene):
    # Reshape the existing all-direction world shader into broad cloud banks.
    # The same sky illuminates materials and is visible in their reflections.
    world=scene.world
    if world is None or world.library or not world.use_nodes:return
    nt=world.node_tree
    for n in list(nt.nodes):
        if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
            v=n.inputs[1].default_value
            if 4.5<v[2]<6.:
                n.inputs[1].default_value=(.81,.797,2.46)
        if n.type=='TEX_NOISE':
            if not n.inputs['Detail'].is_linked:n.inputs['Detail'].default_value=3.26
            if not n.inputs['Roughness'].is_linked:n.inputs['Roughness'].default_value=.491
        if n.type!='VALTORGB':continue
        for el in n.color_ramp.elements:
            red,green,blue,alpha=el.color
            light=.273*red+.616*green+.111*blue
            w=ease(light,.406,.781)
            el.color=(max(.047,light*(.697+.397*w)),
                      max(.064,light*(.858+.219*w)),
                      max(.078,light*(.969+.035*w)),alpha)

def finish(nt,p,name,fac,bias=0.):
    inp=p.inputs.get(name)
    if not inp:return
    if not inp.is_linked:
        inp.default_value=max(0.,min(1.,inp.default_value*fac+bias))
    else:
        n=A.node(nt,'Math','West • '+name,p.location.x-190,p.location.y-290-132*len([k for k in nt.nodes if k.name.startswith('West •')]))
        n.operation='MULTIPLY_ADD'
        n.inputs[1].default_value=fac;n.inputs[2].default_value=bias
        nt.links.new(inp.links[0].from_socket,n.inputs[0])
        nt.links.new(n.outputs[0],inp)

def attenuate(nt,p,val):
    sock=p.inputs['Base Color']
    if sock.is_linked:
        damp=A.node(nt,'MixRGB','Powder • diffuse',p.location.x-205,p.location.y+151)
        damp.blend_type='MULTIPLY';damp.inputs[0].default_value=1.
        damp.inputs[2].default_value=(*val,1.)
        nt.links.new(sock.links[0].from_socket,damp.inputs[1])
        nt.links.new(damp.outputs[0],sock)
    else:sock.default_value=tuple(sock.default_value[i]*val[i] for i in range(3))+(1.,)

def substrate(scene,report):
    # Make floor and rubble less mirror-like without touching shared visor,
    # web or machinery materials. Keep pre-existing bump and variation.
    copies={}
    for o in scene.objects:
        tag=object_id(o)
        if o.type!='MESH' or o.library:continue
        if tag not in ('West room / footprint','Foyer / return mouldings','Masonry / pillow',
            'Marble dust / floor','Breaking light / quartz','Chippings / macro'):continue
        for slot in o.material_slots:
            m=slot.material
            if not m or not m.use_nodes:continue
            if tag=='Foyer / return mouldings' and ('Tungsten' in m.name or 'filament' in m.name):continue
            if m not in copies:
                k=m.copy();k.name='Eroded • '+m.name
                copies[m]=k
                tree=k.node_tree
                for p in list(tree.nodes):
                    if p.type!='BSDF_PRINCIPLED':continue
                    finish(tree,p,'Coat Weight',.081)
                    finish(tree,p,'Roughness',.342,.549)
                    finish(tree,p,'Metallic',.537)
                    finish(tree,p,'Specular IOR Level',.263,.011)
                    finish(tree,p,'Transmission Weight',.242)
                    attenuate(tree,p,(.49,.477,.442) if 'Dust' in m.name else (.554,.538,.509))
            slot.link='OBJECT';slot.material=copies[m]
    report['mineral_surfaces']=len(copies)
    for m in list(bpy.data.materials):
        if m.library or not m.use_nodes:continue
        name=m.name
        if name.startswith('R2 · S / ') and any(x in name for x in ('Cowl','Structural knit','Compression','Dorsal insignia','Glove')):
            for p in list(m.node_tree.nodes):
                if p.type!='BSDF_PRINCIPLED':continue
                finish(m.node_tree,p,'Roughness',.759,.168)
                finish(m.node_tree,p,'Specular IOR Level',.818)
                if 'Dorsal' in name:attenuate(m.node_tree,p,(.489,.554,.593))
                elif 'Cowl' in name:attenuate(m.node_tree,p,(.788,.871,.923))

def practicals(scene,col,bank,first,last):
    for o in list(scene.objects):
        tag=object_id(o)
        if o.type!='LIGHT' or o.library or o.data.library:continue
        fac={'Floor light / left':.274,'Wrap / silver':.582,'Rim / West sun':.486,
             'Breach / reflection':.573,'Light box / west':.693,
             'Bounce / right':.603,'Amber / cove':.427}.get(tag)
        if fac is None:continue
        if tag=='Wrap / silver':o.data.color=(.688,.746,.792)
        b=bank(o.data)
        for f in range(first,last+1):
            w=b.read('energy',f,(o.data.energy,))[0]
            b.push('energy',f,(w*fac,),(o.data.energy,))
    # Narrow front bounce, warm top, and the cold return rolling across
    # the back in the reverse angle. No moving studio lights on the faces.
    for name,p,q,colr,wh,w1,w2 in [
        ('Broken plaster return',(.728,-4.918,1.987),(.152,-6.671,.92),(.919,.855,.778),(1.74,1.036),34.1,0.),
        ('Bronze kick',(1.708,-7.526,2.194),(.023,-6.611,.812),(1.,.657,.418),(.684,1.2),18.8,0.),
        ('High window seam',(-1.48,-4.74,2.976),(-.118,-6.384,1.012),(.641,.821,1.),(.504,1.86),8.2,23.8),
        ('Low north bounce',(-1.213,-7.748,.729),(-.346,-4.721,1.151),(.282,.577,.856),(2.063,.629),0.,18.4),
        ('Shield return',(2.064,-6.554,2.445),(.207,-4.578,1.714),(.431,.671,.848),(.697,2.211),0.,19.8),
        ('Edge of storm',(.367,1.373,3.482),(.11,-1.25,1.771),(.861,.928,1.),(1.833,.376),0.,98.8)]:
        l=A.lamp(col,A.ALL,name,p,q,w1,colr,wh)
        l.data.spread=radians(99)
        b=bank(l.data)
        for f in range(first,last+1):
            b.push('energy',f,(w1 if f<2606 else w2,),(w1,))

def pulse(f):
    return flow(f,[
        (2567,.584),(2571,.471),(2574,.114),(2576,.013),
        (2578,.124),(2581,.926),(2583,.817),(2587,.608),
        (2590,.891),(2594,.757),(2597,.914),(2601,.807),(2605,.987),
        (2607,.793),(2611,.387),(2615,.847),(2619,.962),
        (2622,1.),(2626,.591),(2630,.173),(2636,.512),
        (2642,.242),(2648,.174),(2653,.299),(2659,.691),(2666,.93)])[0]

def charge_up(scene,col,bank,first,last,fx,report):
    outlet=next((o for o in scene.objects if object_id(o)=='GX • plasma origin'),None)
    if not outlet:return
    # Modulate the actual electrical mechanism. Its sliding jaws, pistons,
    # wrist socket and flash lights remain parented to the original rig.
    ctrl=fx[3]
    if ctrl and 'charge' in ctrl.ob:
        for f in range(first,last+1):
            w=pulse(f)
            ctrl.push('["charge"]',f,(w,),(ctrl.ob['charge'],))
    for o in list(scene.objects):
        if o.library:continue
        if o.parent==outlet and 'branching arc' in o.name:
            o.delta_scale=(.704,.773,.827)
        if o.name.startswith('GX • corona') and o.type=='LIGHT' and not o.data.library:
            o.data.color=(.047,.64,.819)
    m=next((m for m in bpy.data.materials if object_id(m)=='GX 14 / ionized air'),None)
    if m and m.use_nodes and not m.library:
        nt=m.node_tree
        for node in list(nt.nodes):
            if node.type not in ('EMISSION','BSDF_PRINCIPLED'):continue
            sock=node.inputs['Color' if node.type=='EMISSION' else 'Emission Color']
            mult=A.node(nt,'MixRGB','Filtered discharge',node.location.x-229,node.location.y+86)
            mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1.
            mult.inputs[2].default_value=(.119,.437,.533,1.)
            if sock.is_linked:nt.links.new(sock.links[0].from_socket,mult.inputs[1])
            else:mult.inputs[1].default_value=sock.default_value
            nt.links.new(mult.outputs[0],sock)
    # Two different path lengths of electrically lit dust: a compact gas
    # envelope around the metal and a wider, much fainter cloud of grit.
    for name,radius,offset,color,bright,den,fall in [
        ('Ion sheath',(.166,.189,.176),(.026,0.,0.),'5affef',2.489,.041,2.08),
        ('Blue scatter',(.688,.582,.591),(.125,.0,-.065),'4ec6fa',.216,.031,2.27)]:
        A.volume(name,color,bright,den,fall=fall)
        o=A.mist(col,A.ALL,name,offset,radius)
        o.parent=outlet
        b=bank(o)
        for f in range(first,last+1):
            k=pulse(f)**.714
            if f>=2606:k*=.911
            b.push('scale',f,(k,k,k),o.scale)
    # Thin branching filaments among the contacts. They spin around the
    # local barrel axis, with the existing shape-key lightning between them.
    A.mat('Teal contact','5effe5',.281,.096,em=4.86)
    A.mat('Flourish','96f9ff',.38,.227,em=6.77)
    rnd=Random(5322)
    tracer=A.Batch(col,'Discharge • contact hairs')
    for i in range(15):
        a=2*pi*i/15
        q=V(.011,.051*cos(a),.051*sin(a))
        tip=V(rnd.uniform(.025,.061),.017*cos(a+1.269),.015*sin(a+1.269))
        for j in range(1,7):
            u=j/6.
            p=V(.011,.051*cos(a),.051*sin(a)).lerp(tip,u)
            p+=V(rnd.uniform(-.007,.007),rnd.uniform(-.011,.011),rnd.uniform(-.012,.012))
            tracer.rod(q,p,.00047 if j<5 else .00032,'Flourish' if i%4==0 else 'Teal contact',5)
            q=p
    o=tracer.finish();o.parent=outlet
    b=bank(o)
    for f in range(first,last+1):
        k=sat(pulse(f)*1.84)
        b.push('scale',f,(k,k,k),o.scale)
        b.push('rotation_euler',f,(.216*(f-first)+.21*sin(1.77*f),0.,0.),o.rotation_euler)
    # A restrained cyan bounce on the floor at the hold, not a white orb.
    o=A.lamp(col,A.ALL,'Emitter • discharge spill',(.058,.0,-.017),None,.481,
        (.039,.702,1.),.103,'POINT')
    o.parent=outlet
    b=bank(o.data)
    for f in range(first,last+1):
        w=pulse(f)**1.72*(1.379 if f<2578 else .934 if f<2606 else .318)
        b.push('energy',f,(w,),(o.data.energy,))
    report['powered_socket']=outlet.name

def airborne(col,bank,origins,first,last,report):
    # Real tapered embers fly ballistically off the rim at each reversal.
    # A few pieces of clinker tumble beyond the opening under gravity too.
    r=Random(5489)
    A.mat('Copper sparks','ffac48',.264,.154,em=14.8)
    A.mat('Hot point','fff2b0',.295,.174,em=22.4)
    proto=A.Batch(col,'Spindle • falling sparks')
    proto.rod((0,0,-.024),(0,0,0),.00019,'Copper sparks',5,.00129)
    proto.rod((0,0,0),(0,0,.008),.00126,'Hot point',5,.00018)
    p=proto.finish();p.scale=(0.,0.,0.)
    count=0
    for tick,n in [(2579,8),(2582,13),(2589,7),(2596,10),(2604,7),
                   (2606,15),(2608,11),(2617,5),(2621,11),(2623,13),
                   (2626,5),(2636,4),(2644,5),(2651,6),(2657,11),(2663,9)]:
        for i in range(n):
            start=tick+r.randint(0,2)
            if start not in origins:continue
            src=origins[start]+V(r.uniform(-.026,.026),r.uniform(-.04,.04),r.uniform(-.038,.038))
            vel=V(r.uniform(-1.36,1.86),r.uniform(-.926,1.64),r.uniform(-.57,1.81))
            if start<2606:vel.x+=.921
            if 2606<=start<=2610:vel.x+=1.721
            life=r.randint(3,7)
            o=bpy.data.objects.new('Copper • %03d'%count,p.data);col.objects.link(o)
            o.rotation_mode='QUATERNION';o.scale=(0,0,0)
            b=bank(o);size=r.uniform(.38,1.213)
            for f in range(max(first,start-1),min(last,start+life+1)+1):
                t=(f-start)*.031
                pos=src+vel*t-Z*4.905*t*t
                q=unit(vel-Z*9.81*t).to_track_quat('Z','Y')
                k=size*beat(f,start-1,start,start+1,start+life)*ease(pos.z,.015,.041)
                b.push('scale',f,(k,k,k*.791),o.scale)
                b.push('location',f,pos,o.location)
                b.push('rotation_quaternion',f,q,o.rotation_quaternion)
            count+=1
    report['ballistic_embers']=count
    # Anchored volumes behind the portrait and over the lane, independent
    # of the camera. Fade smoothly inside the shell to avoid visible edges.
    for name,color,p,radii,em,density in [
        ('Foyer • warm hanging powder','b3a093',(.044,-7.813,1.162),(3.37,1.589,2.141),.021,.051),
        ('Floor • concrete smoke','829eac',(.671,-6.651,.244),(2.711,1.782,.858),.041,.077),
        ('Overcast • drift','708e9d',(-.241,-3.871,1.393),(4.41,3.116,2.642),.0097,.0163)]:
        A.volume(name,color,em,density,fall=1.91)
        o=A.mist(col,A.ALL,name,p,radii)
        # Wind moves the centre of each volume, not just the texture.
        b=bank(o)
        for f in range(first,last+1):
            a=(f-2567)*.01
            b.push('location',f,Vector(p)+V(-a*.363,a*.151,.137*a),o.location)
    # Light broken matter at the top of frame. Build it in three clusters
    # at different depths, with independent spins and rates of descent.
    for i in range(28):
        b=A.Batch(col,'Flying ash • %02d'%i)
        d=r.uniform(.011,.051)
        chip(b,r,(0,0,0),(d,d*.491,d*.316),r.choice(['Coal','Soot','Plaster']))
        o=b.finish();key=bank(o)
        a=V(r.uniform(-5.118,5.04),r.uniform(.899,5.207),r.uniform(2.147,6.421))
        vel=V(r.uniform(-.861,.342),r.uniform(.213,1.58),r.uniform(-1.21,.143))
        spin=V(r.uniform(-6,7),r.uniform(-8,6),r.uniform(-3,2))
        for f in range(max(2606,first),last+1):
            t=(f-2606)*.013
            pos=a+vel*t-Z*(4.905*t*t);pos.z=max(.017,pos.z)
            key.push('location',f,pos,o.location)
            key.push('rotation_euler',f,spin*t,o.rotation_euler)
        o.location=a

def apply(scene,ctx):
    if ctx['take']!='Rush':return {}
    if scene.get('West • leap'):return {'preserved':['already baked']}
    first=max(2567,int(scene.frame_start),int(ctx['start']))
    last=min(2666,int(scene.frame_end),int(ctx['end']))
    if last<first:return {}
    report={'actors':[],'preserved':[],'frames':0,'lines_baked':0,'gauntlet_frames':0,
            'keys':0,'marks':[],'units':'480 x 200.5 active gate; distances in m'}
    markers=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda k:k[0])
    cuts={k for k,o in markers}|{2606}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,first,last,cuts)
        return banks[o]
    cast=find_cast(scene,bank,report)
    if not (0 in cast and 1 in cast):raise RuntimeError('Rush requires both editable 49-bone actors')
    fx=find_fx(bank,report)
    now=scene.frame_current;sub=scene.frame_subframe
    origins={};closest=999.;grounded=0.
    for f in range(first,last+1):
        camera=next((o for k,o in reversed(markers) if k<=f),scene.camera)
        c=Camera(camera,bank(camera),bank(camera.data),f)
        if not c.usable or camera.rotation_mode!='QUATERNION':raise RuntimeError('Rush camera not on editable tracks')
        s=cast[0].pose(f);h=cast[1].pose(f)
        if f<=2605:gather(f,s,c)
        else:
            heels=[(p,b,p.at(b).copy()) for p in (s,h) for b in ('Foot.R','Foot.L') if p.at(b).z<.15]
            pursue(f,s,h)
            for p,b,prior in heels:grounded=max(grounded,(p.at(b)-prior).length)
            chase_camera(f,s,h,c)
            lines(f,54,h,fx,report)
        sparks_origin(f,s,fx,report)
        tip=s.at('Hand.R')
        # Actual travelling carriage and jaw tip, not the glove's fingertips.
        origins[f]=tip+unit(s.end('Hand.R')-tip)*.254
        if s.dirty:s.write()
        if h.dirty:h.write()
        for pt in (s.skull(),s.at('Chest'),tip,origins[f]):
            closest=min(closest,(c.p-pt).length)
        if f in (2567,2576,2582,2587,2597,2605,2607,2611,2615,2619,2622,2625,2629,2633,
                 2636,2640,2643,2646,2650,2654,2658,2662,2666):
            def uv(pt):
                v=c.uv(pt)
                return [round(v.x*.5,2),round(v.y*.5,2),round(v.z,3)] if v is not None else None
            report['marks'].append(dict(f=f,eye=[round(v,3) for v in c.p],head=uv(s.skull()),
                right=uv(tip),left=uv(s.at('Hand.L')),emitter=uv(origins[f]),elbow=uv(s.at('Forearm.R')),
                hulk=uv(h.skull()) if f>=2606 else None,knee=uv(s.at('Shin.R'))))
        report['frames']+=1
    report['held_heel_change_mm']=round(1000*grounded,4)
    report['closest_lens_centre_m']=round(closest,4)
    col=A.make_collection(scene,'53–54   /   West gallery • weather and fracture')
    substrate(scene,report)
    practicals(scene,col,bank,first,last)
    weather(scene)
    surfaces()
    r=Random(67661)
    gallery(col,r)
    fracture(col,r)
    estuary(scene,col,r,report)
    charge_up(scene,col,bank,first,last,fx,report)
    airborne(col,bank,origins,first,last,report)
    report['keys']=sum(b.commit() for b in banks.values())
    report['stage_objects']=len(col.objects)
    scene['West • leap']='Chamber and breach / 1'
    scene.frame_set(now,subframe=sub)
    return report
