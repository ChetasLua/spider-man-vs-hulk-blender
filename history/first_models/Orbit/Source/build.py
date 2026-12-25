"""Physical aerial stage • full size cast, trajectory, camera, tackle & set • 4.5 LTS."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Unit'))
from atelier import *
import numpy as np
import dress as d,city,wall
a=d.options();tag=a.cut or 'Inversion'
blocks={'Inversion':(26,28,[1439,1486,1545,1579]),'Breakout':(22,25,[1209,1244,1315,1354,1387]),'Lattice':(29,37,[1611,1644,1685,1711,1745,1801,1836,1854,1885])}
A,B,hero=blocks[tag]
stage=json.loads((here/'orbit.json').read_text());cuts={int(k):v for k,v in stage['shots'].items() if A<=int(k)<=B}
rows={v['frame']:v for v in stage['data']};first=cuts[A][0];last=cuts[B][1]
s=d.scene(tag+'     /     High wire',first,last,-.213,.267)
master=s.collection
cams=d.optics(s,d.folder('00   /   Camera team',master),cuts,rows)
s['Input']='Full-scale camera, cast, building and Manhattan canopy. No projection, photos or video.'
s['Rig']='Select Spider-Man or Hulk skeleton, Pose mode. Device is parented to the right hand. Instant edits at numbered markers.'
F=list(range(first,last+1))
motion=np.load(here/'orbit.npz');inds=(motion['frames']>=first)&(motion['frames']<=last)
np.savez_compressed(here/(tag+'.npz'),frames=motion['frames'][inds],poses=motion['poses'][inds])
live={0:[(first,last)],1:[(first,last)]}
if tag=='Inversion':live={0:[(1392,1563),(1587,1600)],1:[(1392,1516),(1564,1600)]}
if tag=='Lattice':live={0:[(1601,1695),(1719,1816),(1845,1894)],1:[(1661,1718),(1791,1844),(1874,1894)]}
expr={nm:[(f,amp+.23*sin(f*hz)) for f in range(first,last+6,5)] for nm,amp,hz in [('Jaw',.543,.213),('Lids',.316,.373),('Brow',.681,.147),('Gaze',-.013,.126)]}
device=[(first,.36,.27,.016,.286,.214),(1442,.37,.33,.116,.743,.42),(1479,.788,.164,.49,.817,.583),(1513,.859,.173,.114,.494,.977),(1560,.44,.113,.161,.797,.668),(1631,.361,.438,.192,.961,.745),(1703,.221,.663,.194,.467,.18),(1816,.361,.237,.226,.437,.411),(1894,.55,.213,.267,.633,.673)]
if tag!='Inversion':device=[(first,.72,.34,.28,.663,.41),(last,.39,.26,.167,.47,.231)]
if not a.no_cast:d.actors(s,d.folder('01    /   Company',master),here/(tag+'.npz'),live,[q[0] for q in cuts.values()][1:],expr,device,live[0])
k=wall.Kit()
room=d.folder('02   /   Northeast corner',master);cityset=d.folder('03   /   Manhattan',master);lighting=d.folder('04   /   Bounce and sun',master);fx=d.folder('05   /   Traces and glass',master)
city.base_world(s,.517,1.271)
city.light(lighting,'Honey   /   cloudbreak','SUN',(-17.,-21.,13.31),2.157,(1.,.863,.762),13.4,(0.,0.,0.))
city.light(lighting,'Blue   /   pavement','SUN',(7.,-13.,-12.),.416,(.571,.771,1.),37.,(0.,0.,0.))
city.light(lighting,'Edge   /   rooftop','SUN',(12.,7.,19.),2.46,(1.,.948,.841),9.,(0.,0.,0.))
city.light(lighting,'Mirror   /   east','AREA',(2.,-7.,4.),387.,(.68,.841,.943),(3.6,7.7),(-1.,-.31,.514))
def street():
    b=Batch('Park    /    paths',cityset)
    green=[substance('Canopy   /   '+str(i),col,.83,.0,1.73,.16,.613) for i,col in enumerate([(.081,.133,.056),(.076,.107,.062),(.137,.181,.091),(.128,.146,.087),(.166,.151,.063),(.11,.126,.073)])]
    pond=solid('Lake   /   spring',(.061,.137,.171),.327,.421)
    b.box((0,-11.,-147.),(1034,797,4.1),k.dark)
    b.box((0,-60.,-143.81),(179,148,2.6),green[1])
    b.box((0,-78.,-142.249),(46,52,1.14),pond,(0.,0.,.251))
    for i in range(2704):
        x=U(-91.,91.);y=U(-137.,-2.)
        if ((x+.31*(y+75))/20.)**2+((y+76.)/25.)**2<1:continue
        if abs((x+44.67*sin(.031*y))%42.-21.)<.718:continue
        r=U(1.117,4.74)
        b.chip((x,y,-141.464+U(-1.41,1.03)),(r*1.231,r*1.23,r*.673),C(green),(U(-.215,.36),U(-.334,.17),R()),6)
    for i in range(-24,24):
        for j in range(-25,15):
            x=i*17.2;y=j*16.76
            if abs(x)<94. and -145.<y<4.:continue
            if abs(x)<22. and 0.<y<22.:continue
            h=U(16,124) if abs(x)+abs(y)>120 else U(18,61)
            w,t=U(7.31,14.138),U(8.12,14.21);z=h-145.
            b.box((x,y,z-h*.5),(w,t,h),C([k.mid,k.light,k.dark,k.clay,k.steel,k.dark,k.duct]))
            b.box((x,y,z+.04),(w+.41,t+.41,.21),k.mid)
            b.box((x,y,z+.087),(w-.47,t-.47,.22),k.dark)
            for a0 in range(I(2,7)):b.box((x+U(-2.6,2.6),y+U(-2.6,2.66),z+.41),(U(.51,2.),U(.74,3.411),.77),C([k.silver,k.steel,k.mid]))
            if abs(x)+abs(y)<194.:
                for z0 in range(0,int(h),4):b.box((x,y,z-2.-z0),(w+.07,t+.07,1.622),C(k.glass))
    b.finish()
    b=Batch('Boulevard   /   yellow cabs',cityset)
    taxi=solid('NYC yellow',(.711,.361,.016),.32,.28)
    for i in range(436):
        y=U(-167.,-2.);x=C([-94.,-91.,91.,94.])+U(-.47,.44)
        b.box((x,y,-143.31),(1.665,3.7,1.219),C([taxi,k.dark,k.silver,k.steel]))
    b.finish()
street()
core=wall.facade(room,k,'Central   /   limestone',range(-6,6),range(-6,7),broken=(lambda x,z:abs(x)<=1 and z==0) if tag=='Breakout' else None,detailed=True,shafts=[-5,2])
wall.facade(room,k,'Drop   /   limestone',range(-36,-6),range(-6,7),dim=True,detailed=False,shafts=[-5,2])
wall.facade(room,k,'Roof   /   limestone',range(6,27),range(-6,7),detailed=False,shafts=[-5,2])
if tag=='Lattice':
    for ob in core:d.live(ob,[(1601,1616),(1661,1718),(1791,1844),(1874,1894)])
def web(name,fc,start,end,key,target,width,mat,n=4):
    batch=d.location(name,fx,[(start,end)])
    fs=list(range(start,end+1,2))
    if fs[-1]!=end:fs.append(end)
    for i in range(n):
        data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=width*U(.41,1.191);data.bevel_resolution=1;data.materials.append(mat)
        spline=data.splines.new('POLY');spline.points.add(13)
        for p,pt in enumerate(spline.points):
            v=p/13.;jit=Vector((U(-.041,.041),U(-.021,.021),U(-.043,.043)))*sin(v*pi)
            values=[]
            for f in fs:
                r=rows[f];x=Vector(r[key]);y=Vector(r[target]) if isinstance(target,str) else Vector(target)
                loc=x.lerp(y,v)+jit;loc.z-=sin(v*pi)*(fc+.013*cos(4.*v+f*.66+i))
                values.append((*loc,1.))
            d.channels(data,pt.path_from_id('co'),fs,values)
        obj(name,data,batch)
silk=glow('Silk    /    stretched',(.731,.848,.939),.961)
if tag=='Inversion':
    web('Trophy   /   retrieve',.03,1442,1495,'palm','prize',.0039,silk,4)
    web('Web    /    arrest',.058,1524,1563,'palm',(-2.,-.163,2.71),.014,silk,3)
    web('Web    /    redirection',.051,1564,1600,'hook','palm',.011,silk,5)
    trophy=Batch('Trophy    /   transmitter',fx,.0024)
    amber=glow('GX    /    internal',(1.,.413,.071),6.42)
    trophy.box((0.,.0,.0),(.201,.076,.239),k.silver)
    for i in range(7):trophy.box((0.,-.043,.027*i-.078),(.186,.039,.018),k.steel if i%2 else k.duct)
    for loc in (-.119,.119):trophy.pole((loc,0.,-.121),(loc,0.,.143),.033,.031,k.silver)
    trophy.pole((0.,0.,-.121),(0.,0.,-.203),.064,.031,amber,16)
    o=trophy.finish();d.live(o,[(1431,1492)])
    fs=list(range(1431,1494));d.channels(o,'location',fs,[rows[f]['prize'] for f in fs])
    d.keys(o,'rotation_euler',[(1431,4.,-3.,1.),(1447,2.,3.,4.),(1467,1.,5.23,2.673),(1493,.93,8.3,-1.)])
    for j in (26,28):
        c=cams[j];c.data.dof.use_dof=True;c.data.dof.aperture_fstop=9.1
        ff=list(range(cuts[j][0],cuts[j][1]+1));d.track(c.data,'dof.focus_distance',ff,[rows[f]['focus'] for f in ff])
    city.district(cityset,rows[1574],name='South',levels=[(97,6,3.6,364.,.68),(133,22,8.7,246.,.51)],x0=-370,x1=820,energy=.861)
if tag=='Breakout':
    passage=d.location('A   /   interior glazing',room,[(1168,1228)])
    frame=Batch('Muntins    /   shatter gap',passage,.003)
    light=glow('Frost    /    crosstown windows',(.623,.861,.924),1.77)
    frame.box((0.,2.871,3.519),(7.88,5.631,.31),k.concrete)
    for i in range(-4,5):
        x=.87*i
        frame.box((x,4.988,1.66),(.736,.08,3.27),light if i%3!=0 else k.black)
        for h in range(7):frame.box((x,4.878,.07+.51*h),(.798,.08,.041),k.duct)
        for v in (-.41,.41):frame.box((x+v,4.867,1.661),(.091,.18,3.417),k.iron)
    for a1 in (-1,1):
        frame.box((a1*3.643,2.413,1.692),(.721,5.,3.38),k.dark)
        frame.box((a1*2.77,2.431,1.637),(.49,.73,3.36),k.steel)
        for u in range(4):frame.box((a1*(2.711+.037*u),2.,1.622),(.031,.21,3.391),k.silver)
    for x in (-3.4,-2.746,-1.71,1.71,2.746,3.4):
        frame.box((x,.074,1.711),(.11,.154,3.479),k.silver)
        for z in [.446,1.325,2.16,3.039]:frame.box((x,.099,z),(.73,.097,.061),k.steel)
    frame.finish()
    city.light(passage,'West   /   practical','AREA',(-.417,4.631,2.117),132.,(.626,.743,1.),(3.21,1.983),(.172,.576,1.21))
    sun=city.light(passage,'White   /   release','POINT',(-.241,.174,1.719),3.,(.662,.781,1.),.714)
    d.track(sun.data,'energy',[1199,1201,1207,1211,1215],[0.,23.,486.,171.,0.])
    glass=solid('Green    /    shard',(.171,.341,.452),.109,.881)
    for i in range(167):
        b=Batch('Break   /   %03d'%i,passage)
        r=U(.081,.372) if i%7 else U(.197,.512)
        for q in range(3):
            x=U(-.217,.228);y=U(-.18,.214)
            b.slab([(x,y),(x+.72*r,y+.13*r),(x+.691*r,y+1.236*r),(x-.012*r,y+U(.11,.73)*r)],-.003,.003,C([k.ice,k.glass[4],glass,k.silver]))
        ob=b.finish();f0=I(1200,1207)
        root=Vector((U(-1.51,1.54),U(-.061,.061),U(.211,3.018)))
        vel=Vector((U(-3.327,4.928),U(-18.44,-3.172),U(-4.618,6.408)))
        spin=Vector((U(-9,9),U(-13.,11.),U(-16.,18.)))
        for f in range(f0,f0+33,4):
            t=max(0.,(f-f0)/24.)
            ob.location=root+vel*t-Vector((0.,0.,4.903*t*t));ob.rotation_euler=Vector((1.57,0.,0.))+spin*t
            d.k(ob,'location',f);d.k(ob,'rotation_euler',f)
    web('Counterpull   /   level 28',.106,1225,1293,'palm','hook',.014,silk,4)
    for o in wall.facade(room,k,'Impact   /   windows',range(0,1),range(-1,2),detailed=True):d.live(o,[(1294,1391)])
    city.district(cityset,rows[1385],name='Lower Manhattan',levels=[(96,8,2.41,382.,.673),(114,14,5.871,252.,.51),(143,21,8.372,146.,.37),(178,18,12.1,103.,.214)],x0=-370,x1=810,energy=.79)
if tag=='Lattice':
    for j in [30,33,36]:
        start,end,_=cuts[j];c=d.location('Interior    /    '+str(j),room,[(start,end)])
        b=Batch('High rise    /    threshold',c,.003)
        ice=glow('Half blind   /   '+str(j),(.639,.843,.976),1.871)
        for x in [-10.21,10.21]:b.box((x,4.564,2.156),(.619,13.,5.14),k.dark)
        b.box((0.,4.511,-.182),(21.11,12.351,.341),k.dark)
        b.box((0.,5.714,4.31),(21.11,14.339,.487),k.duct)
        for x in range(-6,7):
            pos=x*1.641
            if j!=33 or x not in [-1,0,1]:
                b.box((pos,.044,1.944),(.076,.216,4.26),k.steel)
                b.box((pos+.11,.04,1.944),(.049,.163,4.24),k.silver)
                for m in range(8):b.box((pos+.81,.06,.132+.514*m),(1.57,.124,.053),k.steel)
                if j==30:b.box((pos+.83,-.449,1.74),(1.625,.031,3.561),ice)
                if j==36:b.box((pos+.83,-4.449,1.74),(1.67,.031,5.93),ice)
            if x%3==1:
                for v in [.16,4.7,9.4]:
                    b.box((pos,v,2.05),(.476,.631,4.115),k.dark)
                    b.box((pos-.188,v+.382,2.05),(.047,.074,4.115),k.silver)
        for x in [-7.871,-5.731,-3.57,3.759,5.68,7.52]:
            for y in [1.79,4.06,6.59]:
                b.box((x,y,.711),(1.672,.836,.086),k.steel)
                for side in [-.731,.73]:b.box((x+side,y,.349),(.053,.661,.711),k.duct)
                b.box((x,y,.909),(.084,.118,.474),k.steel)
                b.box((x,y,1.248),(.767,.059,.493),k.duct,(.12,0.,0.))
                b.box((x,y-.584,.46),(.637,.528,.079),k.black)
                b.box((x,y-.817,.761),(.521,.066,.62),k.steel,(.23,0.,0.))
        for z in (1.1,1.7,2.4):
            b.box((6.112,1.67,z),(1.197,.521,.592),k.silver)
        for x in (-7.,-3.86,-.2,3.45,6.98):
            for y in (1.71,4.83,8.,11.2):b.box((x,y,4.011),(1.44,.163,.116),ice)
        b.finish()
        city.light(c,'Sky   /   service desk','AREA',(0.,-1.64,2.671),729.,(.671,.847,.982),(14.3,3.4),(0.,2.717,1.032))
        city.light(c,'Window   /   return','AREA',(-5.031,7.42,3.87),154.,(.811,.91,.926),(3.5,1.9),(1.31,1.614,1.121))
        for k0 in range(7):
            startp=Vector((-5.11+1.714*k0,.197,.324+R()*1.23));tip=startp+Vector((U(-3.,3.748),-.066,1.726))
            cable('Fine line   /   sill',[startp,startp.lerp(tip,.5)+Vector((0.,.11,-.14)),tip],.009,silk,c)
        if j in (30,33):
            for i in range(67):
                b=Batch('Fragment   /   '+str(i),c)
                radius=U(.018,.155)
                for n in range(4):
                    x=U(-.4,.4);z=U(-.3,.3)
                    b.slab([(x,z),(x+radius,z),(x+radius*.541,z+1.41*radius)],-.003,.003,C([k.silver,k.ice,k.light]))
                o=b.finish();f0=I(1766,1773) if j==33 else I(1622,1633)
                d.live(o,[(f0,end)])
                p=Vector((U(-1.51,1.71),.117,1.934+U(-1.,1.41)))
                v=Vector((U(-3.71,3.771),U(-6.75,8.87),U(-4.,3.172)))
                rot=Vector((U(-21,17),U(-14.,8.),U(-18.,14.)))
                for f in (f0,f0+7,f0+12,f0+23):
                    t=(f-f0)/24.;o.location=p+v*t-Vector((0.,0.,4.901*t*t));o.rotation_euler=rot*t
                    d.k(o,'location',f);d.k(o,'rotation_euler',f)
    for name,start,end in [('Arrest',1661,1695),('Level',1791,1816),('Climb',1874,1894)]:
        web(name,.031,start,end,'palm','cap',.006,silk,5)
        web('Lariat    /   '+name,.064,start,end,'palm','chest',.009,silk,3)
    for a1,b1 in [(1696,1718),(1791,1844),(1874,1894)]:
        for h in (1.,-1.):
            web('Tension   /   crown',.063,a1,b1,'cap',(h*.971,-.197,2.314),.006,silk,5)
            web('Tension   /   arms',.058,a1,b1,'hook',(h*1.114,-.196,-.97),.009,silk,4)
            web('Tension   /   body',.041,a1,b1,'chest',(h*1.461,-.18,1.531),.005,silk,6)
    clock=d.folder('06   /   countdown die',master)
    led=glow('Countdown   /   orange',(1.,.337,.051),4.3)
    bg=solid('Countdown   /   matte',(.018,.008,.002),.411)
    digits=['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg']
    sets={'a':(0.,1.,0),'b':(.56,.52,1),'c':(.56,-.52,1),'d':(0.,-1.,0),'e':(-.56,-.52,1),'f':(-.56,.52,1),'g':(0.,0.,0)}
    for fi,fe,txt in [(1719,1734,'003'),(1735,1758,'002'),(1759,1782,'001'),(1783,1790,'000')]:
        b=Batch('Die    /    '+txt,clock,.00024)
        b.box((.0,.073,-.502),(.097,.034,.001),bg)
        for i,ch in enumerate(txt):
            x=(i-1)*.029
            for key in digits[int(ch)]:
                xx,yy,vert=sets[key];b.box((x+xx*.012,.073+yy*.012,-.5),(.0024,.01,.001) if vert else (.011,.0024,.001),led)
        o=b.finish();o.parent=cams[33];d.live(o,[(fi,fe)])
    city.district(cityset,rows[1603],name='West   /   roof',levels=[(88,6,2.5,391.,.68),(123,13,3.85,241.,.47),(156,19,6.973,185.,.41),(211,27,11.814,128.,.29)],x0=-440,x1=980,energy=.86)
    city.district(cityset,rows[1834],name='South   /   roof',levels=[(87,6,3.1,421.,.76),(131,19,6.3,231.,.51),(177,18,11.,134.,.41)],x0=-391,x1=645,energy=.91)
d.glowstage(s,.631,.322,2.14)
d.publish(s,a,here.parent/(tag+'.blend'),hero[1],hero)
