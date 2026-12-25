"""GX hard-surface wrist module: metric, origin at the wrist, fingers point along +X."""
from forge import *
import random
ASSET='GX | Wrist module'
CONTROLLER='GX | CONTROL'
def alloys():
    global Au,Sun,Brass,Steel,Chrome,Iron,Paint,Dark,Seal,Black,Slot,Dust,Grit,LED,Power,Hot,Spark
    Au=material('GX 01 / burnished brass',(.524,.309,.124),.889,.328,.65,.000061,864,.135)
    Sun=material('GX 02 / pale gilt edges',(.767,.553,.267),.933,.281,.38,.000039,780,.087)
    Brass=material('GX 03 / oxide copper',(.294,.127,.047),.83,.37,.68,.000057,740)
    Steel=material('GX 04 / machine nickel',(.309,.349,.369),.883,.257,.37,.000042,621)
    Chrome=material('GX 05 / hard chrome',(.647,.703,.712),.964,.173,.34,.000031,720)
    Iron=material('GX 06 / blackened steel',(.079,.096,.109),.817,.316,.584,.000046,775,.18)
    Paint=material('GX 07 / midnight lacquer',(.031,.046,.061),.67,.339,.531,.000041,681,.218)
    Dark=material('GX 08 / shadow bronze',(.076,.057,.044),.78,.447,.61,.000034,763)
    Seal=material('GX 09 / compression pad',(.021,.024,.026),.14,.539,.679,.000063,948)
    Black=material('GX 10 / black socket',(.004,.006,.009),.245,.448)
    Slot=material('GX 11 / harness',(.009,.012,.016),.221,.422,.422,.00008,1732)
    LED=material('GX 12 / status phosphor',(.018,.086,.106),.317,.201,coating=.472,glow=((.009,.956,.84),.18))
    Power=material('GX 13 / discharge contacts',(.045,.217,.181),.539,.261,glow=((.013,.98,.834),0.))
    Hot=material('GX 14 / ionized air',(.039,.796,.786),.028,.25,glow=((.016,.999,.778),0.))
    Spark=material('GX 15 / hot fleck',(.845,.333,.064),.04,.33,glow=((1.,.328,.053),0.))

def gx_controls(c):
    root=empty(CONTROLLER,c,None,size=104,display='CIRCLE')
    root.rotation_mode='XYZ'
    root['Axes']='METRES  /  +X fingertips  /  +Z back of hand  /  0 wrist'
    data=[
    ('deploy','Extend the knuckle carriage by up to 94 mm.',
     [(1075,0),(1144,0),(1148,.14),(1152,.68),(1155,1.),(1159,.26),(1163,.031),(1166,0),
      (1900,0),(1912,0),(2258,0),(2280,.46),(2289,1.),(2495,.29),(2555,.23),(2578,.18),
      (2597,.94),(2604,1.),(2680,1.),(2753,.89),(2796,.61),(2802,.16),(2812,.06)]),
    ('jaw','Counter-rotate the two armoured jaws about the punch axis.',
     [(1075,0),(1146,0),(1151,.17),(1154,.74),(1157,1.),(1165,.94),(1175,.27),(1196,.07),
      (1901,.04),(1912,.035),(2258,.06),(2288,0),(2560,.04),(2596,.11),(2665,.16),
      (2695,.08),(2755,.047),(2796,.031),(2801,.71),(2812,.13)]),
    ('grip','Spring apart the cuff lips, brake pad and retention yokes.',
     [(1075,.015),(1142,.015),(1147,.13),(1152,.93),(1154,1.),(1158,.39),(1163,.01),(1171,.0),
      (1905,0),(2289,.095),(2579,.04),(2601,.054),(2766,.025),(2799,.68),(2806,.55),(2826,.04)]),
    ('panel','Backlight the status plates.',
     [(1075,.015),(1145,.025),(1150,.17),(1153,.49),(1158,.93),(1166,.81),(1912,.94),
      (2269,.796),(2291,1.),(2560,.845),(2596,1.),(2758,1.),(2800,1.),(2809,.035),(2840,0.)]),
    ('charge','Arc intensity, emitter brightness and light spill.',
     [(1075,0.),(1164,0.),(1912,0.),(2228,0.),(2263,.0),(2277,.062),(2283,.21),(2286,.57),(2289,.95),
      (2291,1.),(2303,.32),(2333,.052),(2448,.028),(2536,.045),(2567,.192),(2579,.34),(2587,.61),
      (2597,.859),(2604,.945),(2654,.46),(2687,.722),(2737,.948),(2759,.716),(2783,.842),
      (2793,.881),(2798,1.),(2801,1.),(2804,.12),(2809,0.),(2828,0.)])]
    for k,desc,points in data:
        prop(root,k,points[0][1],0.,1.,desc)
        key(root,'["'+k+'"]',points)
    root.animation_data.action.name='GX | 01   Cuff → catch → charge'
    emit_driver(LED,root,'.057+3.56*panel',['panel'])
    emit_driver(Power,root,'.006+9.7*pow(charge,1.82)',['charge'])
    emit_driver(Hot,root,'23.1*pow(charge,1.61)',['charge'])
    emit_driver(Spark,root,'34.*charge*charge',['charge'])
    return root

def cuff(c,root):
    # Wide axial wrist sleeve. The bore stays open all the way through.
    q=Forge()
    q.loop((-33,0,0),X,106,(55,51),(60.4,57.8),Slot,72)
    q.loop((-81.6,0,0),X,10.8,(53.8,50.5),(63.3,59.7),Seal,72)
    q.loop((15.9,0,0),X,6,(54.,50.5),(62,59),Seal,72)
    q.bake('01 | Inner wrist lining',c,root,.85)
    q=Forge()
    for x in range(-77,19,13):
        q.loop((x,0,0),X,1.6,(54.8,50.4),(55.9,52.7),Dark,48)
    for a in range(0,360,45):
        n=V((0,cos(rad(a)),sin(rad(a))))
        p=V((-34,0,0))+n*(53.+2*cos(rad(a))**2)
        q.box(p,(74,4,18),Seal,R(x=a))
    q.bake('02 | Internal comfort ribs',c,root,.48)
    q=Forge()
    q.loop((-38,0,0),X,91,(59,56),(65.4,62.5),Iron,72)
    q.loop((-81.2,0,0),X,6.5,(58.6,55.8),(67.2,64.8),Sun,72)
    q.loop((-72.3,0,0),X,5.6,(62.1,59.9),(67.,64.4),Dark,72)
    q.loop((-30,0,0),X,74,(62.,58.),(67.,64.7),Au,72)
    q.loop((-3.1,0,0),X,6.4,(64.,60.),(69.1,66.),Sun,72)
    q.loop((5.9,0,0),X,7.2,(62.,60.),(68.,65.),Brass,72)
    q.loop((13.2,0,0),X,7.6,(58.,55.),(68.,64.),Iron,72)
    q.bake('03 | Cuff • rolled brass datum',c,root,.73)
    q=Forge()
    for a,b in [(37,143),(213,327)]:
        q.loop((-38,0,0),X,60,(65.,63.),(68.6,66.4),Au,32,a,b)
        for x in [-65.,-12.]:
            q.loop((x,0,0),X,1.8,(67.,65.),(69.,66.85),Sun,32,a,b)
    for sign in [-1,1]:
        q.loop((-41,0,0),X,62,(65.,63.),(68.1,66.),Iron,17,sign*90+59,sign*90+121)
        q.loop((-41,0,0),X,61,(66.,64.),(68.08,65.8),Dark,20,sign*90+118,sign*90+149)
        for j in range(14):
            a=sign*90+119+j*2.21
            q.loop((-43,0,0),X,45,(67.,64.),(69.31,67.16),Brass,2,a,a+1.24)
    q.bake('04 | Perforated mantle • grooved sectors',c,root,.27,2)
    # Two telltales remain readable from opposite ends of the insert.
    for sgn,label in [(1,'A'),(-1,'B')]:
        b=R(x=sgn*19.)
        p=V((-46,0,0))
        def screen(v):return p+b@V((v[0],v[1]*sgn,v[2]))
        q=Forge()
        q.box(screen((0,67,-3)),(62,10,48),Dark,b)
        q.box(screen((0,71,-2)),(59,8,44),Au,b)
        q.box(screen((0,75,1.8)),(52,3.3,30.8),Sun,b)
        q.box(screen((0,76,1.8)),(49.5,3.9,28.5),Paint,b)
        q.bake('05.'+label+' | Status • bezel',c,root,.89)
        q=Forge()
        q.box(screen((0,78.14,1.8)),(46.2,1.,25),LED,b)
        # Vented pins pair beneath the telltale.
        for xp in [-21,-10]:q.bolt(screen((xp,75,-18)),b@(Y*sgn),3,1.25,Iron,Black)
        for x in [5,10,15,20]:
            q.box(screen((x,75.25,-18)),(3,.74,2.3),Brass,b)
        for j in range(5):
            q.box(screen((14-j*4.74,78.69,-5.31)),(2.6,.095,1.04),Steel,b)
        q.bake('06.'+label+' | Status • glass and reset ports',c,root,.17,2)
    q=Forge()
    for side in [-1,1]:
        for a in [46,133,224,315]:
            n=V((0,cos(rad(a)),sin(rad(a))))
            q.bolt(V((-37+side*19,0,0))+n*(66.5+cos(rad(a))**2*1.79),n,2.49,1.23,Steel,Black)
    q.bake('07 | Tamper sockets',c,root,.24,2)

def grips(c,root):
    for side,nm in [(1,'Dorsal'),(-1,'Ventral')]:
        origin=V((13,0,0))
        parent=empty('GX • '+nm+' brake',c,root,origin,10)
        drive(parent,'rotation_euler',1,root,str(-.37*side)+'*grip',['grip'])
        a,b=(4,176) if side==1 else (184,356)
        q=Forge()
        q.loop((46,0,0),X,67,(53.,47.),(58.7,53.2),Paint,44,a,b)
        q.loop((79,0,0),X,12,(52.8,46.),(64.5,59),Au,44,a,b)
        q.loop((86,0,0),X,3.6,(53.6,49.),(64.2,58.3),Sun,44,a,b)
        q.loop((73.2,0,0),X,5.1,(55.,48.),(63.2,58.6),Brass,44,a,b)
        q.loop((79,0,0),X,16,(51.,45.5),(54.,48.),Seal,44,a,b)
        q.bake('08 | '+nm+' • wrist brake',c,parent,.758,3,origin)
        q=Forge()
        for x in [21,28,37,46,55,64]:
            q.loop((x,0,0),X,2.5,(58.,52.),(60.4,55.),Iron,42,a,b)
        for lateral in [1,-1]:
            yp=lateral*52
            q.box((77,yp,31*side),(14,8.5,7),Steel,R(x=side*lateral*26))
            q.box((77,yp+lateral*3.5,33*side),(10.1,4.5,3.8),LED,R(x=side*lateral*26))
        q.bake('09 | '+nm+' • strain indicator',c,parent,.42,2,origin)
    for side in [-1,1]:
        label='R' if side<0 else 'L'
        q=Forge()
        loop=[(-7,-30),(42,-29),(71,-10),(78,14),(63,24),(25,29),(-11,19),(-18,-8)]
        q.plate(loop,side*60,19,Paint)
        q.plate([(-8,-17),(24,-20),(44,-15),(46,0),(19,22),(-5,18)],side*67.8,10,Iron)
        q.bake('10.'+label+' | Slotted armature root',c,root,2.57)
        q=Forge()
        for j in range(3):
            xp=-2+3*j;z=16-j*10.6
            q.pill((xp,side*75,z),(24+j*2,side*75,z-4),3.2,6.7,Au)
            q.bolt((24+j*2,side*78.4,z-4),side*Y,2.7,1.1,Steel,Black)
        for x,z,r in [(47,17,7.6),(61,13,5.4),(42,-6,4.7)]:
            q.disk((x,side*72,z),Y,7,r,Iron)
            q.disk((x,side*76,z),Y,1.87,r*.77,Black)
            q.bolt((x,side*77,z),side*Y,r*.545,1.24,Dark,Black)
        q.bake('11.'+label+' | Return clevis • three spring clips',c,root,.494)

def punch(c,root):
    carriage=empty('GX • Deployment carriage',c,root,size=22)
    drive(carriage,'location',0,root,'.094*deploy',['deploy'])
    center=V((154.,0.,0.))
    for h,nm in [(1,'Upper'),(-1,'Lower')]:
        parent=empty('GX • '+nm+' jaw',c,carriage,center,18)
        drive(parent,'rotation_euler',1,root,str(-1.17*h)+'*jaw',['jaw'])
        drive(parent,'location',2,root,str(.009*h)+'*jaw',['jaw'])
        a,b=(1.,99.) if h>0 else (-99.,-1.)
        # Arced, open-backed lamination. Four replaceable contact shoes across each jaw.
        q=Forge()
        q.loop(center,Y,133.,53.,60.8,Paint,56,a,b,(X,Z))
        q.loop(center,Y,125.,50.8,55.2,Seal,56,a,b,(X,Z))
        q.loop(center,Y,137.,59.2,63.7,Brass,56,a,b,(X,Z))
        for side in [-1,1]:
            yy=side*66.
            q.loop(center+V((0,yy,0)),Y,5.6,53.,65.,Sun,48,a,b,(X,Z))
        q.bake('20 | '+nm+' • composite backing',c,parent,.59,3,center)
        q=Forge()
        for lane,y in enumerate([-50.7,-16.9,16.9,50.7]):
            y0=V((0,y,0))
            q.loop(center+y0,Y,32.4,62.,65.2,Au,42,a,b,(X,Z))
            for j in range(9):
                u=(2.5+j*10.7);v=u+9.2
                t0,t1=(u,v) if h==1 else (-v,-u)
                ma=Sun if j%3==2 else Au
                q.loop(center+y0,Y,31.67,64.6,70.55,ma,4,t0,t1,(X,Z))
        q.bake('21 | '+nm+' • 36 impact tiles',c,parent,.831,3,center)
        q=Forge()
        for lane,y in enumerate([-50.7,-16.9,16.9,50.7]):
            for j in range(9):
                a=h*(7.1+j*10.7)
                spin=R(y=-a)
                p=center+spin@V((70.54,y,0))
                if j in [3,4]:
                    q.box(p+spin@V((.41,0,3.34*h)),(1.3,12.8,3.77),Dark,spin)
                    q.box(p+spin@V((1.12,0,3.35*h)),(.33,10.24,1.71),Black,spin)
                    q.box(p+spin@V((.89,0,-2.0*h)),(1.82,5.2,5.5),Sun,spin)
                else:
                    q.box(p+spin@V((.22,0,1.25*h)),(1.31,28,3.2),Sun,spin)
                if j<7:
                    q.box(p+spin@V((-.39,0,-5.14*h)),(1.49,24,1.16),Power,spin)
        q.bake('22 | '+nm+' • induction slots and treads',c,parent,.254,2,center)
        for side in [-1,1]:
            lab=nm+'.'+('R' if side<0 else 'L')
            q=Forge()
            px=[(138,4),(143,28),(159,49),(173,53),(193,46),(211,28),(217,6),(214,2),(144,2)]
            q.plate([(x,z*h) for x,z in px],side*68.6,9,Paint)
            q.bake('23 | '+lab+' • side keeper',c,parent,1.84,3,center)
            q=Forge()
            pp=V((178.,side*74.,29*h))
            q.disk(pp,Y,6.,13.8,Dark)
            q.loop(pp+Y*(side*3),Y,4,7.6,12.8,Sun,40)
            q.disk(pp+Y*(side*4.24),Y,1.5,7.5,Black)
            q.disk(pp+Y*(side*5.24),Y,1.15,4.8,Dark,6,False)
            q.box((215,side*70,13.4*h),(19.,9.2,23.3),Iron)
            q.box((221,side*70,13.2*h),(12.8,12.9,22.5),Dark)
            q.bake('24 | '+lab+' • stop and annular hub',c,parent,.943,3,center)
            q=Forge()
            for j in range(7):
                q.box((228,side*70,(4.27+j*2.93)*h),(1.99,12.2,1.24),Steel)
            for x,z in [(156,13),(202,18),(164,39)]:
                q.bolt((x,side*73.2,z*h),side*Y,2.62,1.53,Steel,Black)
            q.bake('25 | '+lab+' • serrated edge',c,parent,.246,2,center)
    q=Forge()
    q.loop(center-12*X,X,16,(58.,48.),(63.2,53.2),Iron,56)
    q.loop(center-18*X,X,6,(56.,45.),(63.,53.7),Steel,56)
    for sg in [-1,1]:
        q.plate([(125,15),(142,29),(158,28),(168,10),(165,-24),(149,-39),(128,-28),(121,-8)],sg*63.8,16,Iron)
        q.pill((145,sg*63,5),(193,sg*63,1),7.2,6.6,Dark)
    q.bake('26 | Travelling piston yoke',c,carriage,1.42)
    return carriage

def telescope(c,root,moving,nm,a,b,outer,rod,r,accent=False):
    a,b=V(a),V(b)
    lo=empty('GX '+nm+' • trunnion',c,root,a,8)
    hi=empty('GX '+nm+' • rod end',c,moving,b,8)
    lo_base,hi_base=lo,hi
    lo=empty('GX '+nm+' • sleeve tilt',c,lo_base,size=5)
    hi=empty('GX '+nm+' • shaft tilt',c,hi_base,size=5)
    for ob,to in [(lo,hi_base),(hi,lo_base)]:
        con=ob.constraints.new('DAMPED_TRACK');con.target=to;con.track_axis='TRACK_Z'
    q=Forge()
    q.pin((0,0,0),(0,0,outer),r,Seal if accent else Paint,42)
    for h,scale,w,ma in [(1,1.14,5,Iron),(8,1.084,5,Au),(outer-2,1.108,5,Steel),(outer-7,1.017,2.3,Sun)]:
        q.disk((0,0,h),Z,w,r*scale,ma,40)
    q.bake('31 | '+nm+' • pressure barrel',c,lo,.48)
    q=Forge()
    q.disk((0,0,4),Z,10,r*.978,Au,36)
    q.pin((0,0,1),(0,0,rod),r*.767,Chrome,42)
    q.disk((0,0,11),Z,2.4,r*.889,Iron,36)
    q.bake('32 | '+nm+' • polished rod',c,hi,.4)
    if accent:
        q=Forge()
        for j in range(16):
            q.disk((0,0,13+5*j),Z,1.24,r*1.008,Slot,28)
        q.bake('33 | '+nm+' • grip sleeve',c,lo,.102,2)
    return lo,hi

def arms(c,root,carriage):
    q=Forge()
    q.box((-11,0,68),(76,41,10),Paint)
    q.box((-14,0,76),(64,35,7),Dark)
    q.box((-12,0,84),(71,31,8),Au)
    q.box((-18,0,88),(49,28,2.6),Sun)
    for sign in [-1,1]:
        y=17*sign
        q.plate([(-35,70),(8,72),(47,76),(55,86),(52,97),(-15,97),(-39,91)],y,10.,Iron)
        q.plate([(-32,85),(-14,96),(42,96),(51,92),(54,79),(40,76),(-30,79)],23*sign,5.2,Au)
    q.bake('30 | Dorsal crown',c,root,1.65)
    q=Forge()
    for sgn in [-1,1]:
        y=25.9*sgn
        for j in range(3):q.box((24+5.4*j,y,85),(2.35,2.2,11),Sun,R(y=23))
        for j in [-24,-9,10]:
            q.bolt((j,y,88),sgn*Y,2.62,1.57,Iron,Black)
        q.disk((45,19*sgn,84),Y,12,8.55,Iron)
        q.bolt((45,sgn*25.3,84),sgn*Y,5.2,1.72,Steel,Dark)
        # Down-turned mounting struts from rail to sleeve.
        q.pill((17,sgn*13,82),(66,sgn*13,56),7,7.5,Steel)
    for x in [-17,23]:q.bolt((x,0,96),Z,3.38,1.11,Steel,Dark)
    q.disk((65,0,55),Y,52,7.4,Iron)
    q.bake('31 | Crown • guides and rivets',c,root,.424)
    q=Forge()
    q.disk((149,0,64),Y,47,10.9,Dark)
    for sg in [-1,1]:
        y=18.5*sg
        q.pill((122,y,71.5),(150,y,64),11,9.5,Au)
        q.bolt((149,sg*23.25,64),sg*Y,6.4,1.56,Steel,Black)
        q.bolt((123,sg*23.25,71.5),sg*Y,6.3,1.85,Iron,Black)
        q.box((142,sg*14,53),(20,11,14),Paint,R(y=12))
    q.bake('32 | Dorsal dogbone',c,carriage,.816)
    telescope(c,root,carriage,'Crown',(10,0,84),(137,0,68),108,119,14,True)
    for sg in [-1,1]:
        label='R' if sg<0 else 'L'
        a=V((2,sg*69.,-26))
        b=V((151,sg*68.,-24))
        telescope(c,root,carriage,label+' • lower',a,b,122,127,8.7,False)
        q=Forge()
        q.disk((3,sg*69,-26),Y,24,15.7,Paint)
        q.disk((3,sg*82,-26),Y,4.2,10.3,Steel)
        q.bolt((3,sg*84.5,-26),Y*sg,6.28,2.65,Iron,Black)
        q.pill((2,sg*72,-26),(21,sg*72,-4),11,14.4,Iron)
        q.bake('34.'+label+' | Lower support',c,root,1.13)
        q=Forge()
        q.disk(b,Y,21,10.,Au)
        q.disk(b+sg*11*Y,Y,3.,7.,Steel)
        q.bolt(b+Y*sg*12.6,Y*sg,4.2,1.53,Dark,Black)
        q.pill((150,sg*71,-24),(150,sg*71,6),10.6,12,Paint)
        q.bake('35.'+label+' | Universal joint',c,carriage,.72)
        # Sliding link: a nested strap connects two overlapping slotted bars.
        q=Forge()
        q.pill((19,sg*74,-2),(113,sg*74,5),15.7,16.4,Paint)
        q.pill((25,sg*82.3,-2),(101,sg*82.3,4.6),8.4,1.9,Iron)
        q.bake('36.'+label+' | Inboard scissor',c,root,1.53)
        q=Forge()
        q.pill((38,sg*75,0),(107,sg*75,5),5.6,17.,Black)
        q.pill((43,sg*83.6,.76),(105,sg*83.6,5.1),2.55,1.5,Steel)
        for j in range(3):
            q.box((39+j*6.6,sg*82,8.4),(2.49,3.1,9),Dark,R(y=-25))
        q.bake('37.'+label+' | Reciprocator track',c,root,.411)
        q=Forge()
        q.pill((-3,sg*78,0),(84,sg*78,1.),6.71,8.4,Dark)
        q.pill((74,sg*86,1),(150,sg*86,6.6),13.64,11.1,Iron)
        q.disk((150,sg*82,6.6),Y,27,17.1,Paint)
        q.disk((75,sg*90,1.16),Y,7,13.8,Paint)
        q.bake('38.'+label+' | Outboard scissor',c,carriage,1.74)
        q=Forge()
        for x,z,r,y in [(75,1.16,8.3,94.2),(150,6.6,9.72,96.1)]:
            pp=V((x,sg*y,z))
            q.loop(pp,Y,1.9,r+1.03,r+1.86,Dark,36)
            q.disk(pp,Y,3.57,r,Au,36)
            q.disk(pp+Y*(sg*1.85),Y,1.18,r*.78,Sun,26)
            q.bolt(pp+Y*(sg*2.45),sg*Y,r*.5,1.24,Au,Dark)
        q.pill((96,sg*91.6,2.92),(128,sg*91.6,5.02),4.5,2.17,Paint)
        q.bolt((109,sg*92.81,3.35),sg*Y,2.6,1.2,Dark,Black)
        q.bake('39.'+label+' | Bearing caps',c,carriage,.249,2)

def build():
    alloys()
    asset=col(ASSET)
    a=col('00  /  Motion',asset);root=gx_controls(a)
    cc=col('01  /  Forearm • sleeve and display',asset)
    cuff(cc,root)
    gp=col('02  /  Retention jaws',asset);grips(gp,root)
    kn=col('03  /  Knuckle • split crown',asset);head=punch(kn,root)
    ar=col('04  /  Double-action linkages',asset);arms(ar,root,head)
    fx=col('05  /  Pulse • filament cage',asset)
    from pulse import electricity
    electricity(fx,root,head,Hot,Spark)
    return asset,root

