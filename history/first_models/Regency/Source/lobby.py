"""Regency / burned-out lift lobby (S17, look-back in S19). World origin is on the lift wall.
The sightline through the west lift is held open in all three rear chambers. Z is up.
"""
from finish import *
from city import light,wind
import dress as d
from math import floor,exp,atan,cos,sin,pi
import numpy as np
def panel(b,p,q,w,h,t,m):
    # Quarter-matched parquet on both leaves of the lift doors, with raised central lozenges.
    x,y,z=p
    b.box(p,(w,t,h),m)
    for side in [-1,1]:
        b.box((x+side*(w*.5-.025),y-.014,z),(.018,t+.025,h-.038),q.bronze)
        b.box((x,y-.014,z+side*(h*.5-.037)),(w-.045,t+.024,.019),q.bronze)
        b.box((x+side*(w*.5-.042),y-.032,z),(.005,t+.007,h-.104),q.copper)
    for j in range(4):
        a=z+(j-1.5)*h*.224
        dx=w*.354;dz=h*.106
        pt=[(x,y-.516*t,a+dz),(x+dx,y-.516*t,a),(x,y-.516*t,a-dz),(x-dx,y-.516*t,a),(x,y-.516*t-.014,a)]
        for k in range(4):
            b.mesh(pt,[(k,4,(k+1)%4)],q.bronze if k%2 else m)
def elevators(col,k,x):
    b=Batch('Lobby   /   elevator leaves',col)
    b.box((x,.161,1.022),(1.434,.102,2.054),k.dark)
    for a in [-1,1]:
        b.box((x+a*.609,-.04,.999),(.137,.163,1.997),k.bronze)
        b.box((x+a*.648,-.137,.999),(.031,.031,1.997),k.bronze)
        b.box((x+a*.55,-.059,.937),(.039,.116,1.866),k.iron)
        b.box((x+a*.519,.014,.938),(.038,.081,1.841),k.copper)
        panel(b,(x+a*.251,.046,.944),k,.496,1.824,.047,k.rose)
        b.box((x+a*.014,.006,.94),(.018,.094,1.811),k.bronze)
    for j,(z,r,m) in enumerate([(1.965,.091,k.bronze),(1.931,.061,k.bronze),(1.896,.038,k.iron),(1.86,.035,k.copper)]):
        b.box((x,-.04+j*.008,z),(1.358-j*.099,.178-.012*j,r),m)
    for i in range(4):
        b.box((x,-.054+i*.044,.014),(1.069,.032,.022),k.steel)
    b.finish()
def fixtures(col,k):
    # Position indicators, prism glasses, switch banks, riser and radiator.
    b=Batch('14th floor    /    switch banks',col,.0016)
    for sign0 in [-1,1]:
        x=1.07*sign0
        b.box((x,-.006,2.254),(.136,.027,.083),k.brass)
        b.box((x,-.024,2.254),(.076,.012,.046),k.dark)
        b.box((x,-.017,2.123),(.243,.042,.058),k.bronze)
        b.box((x,-.043,2.123),(.165,.009,.057),k.brass)
        for z in [-1,1]:
            x1=x+z*.032
            b.mesh([(x1-.024,-.052,2.123-z*.021),(x1+.024,-.052,2.123-z*.021),(x1,-.052,2.123+z*.021)],[(0,1,2)],k.bulb if z==sign0 or sign0==1 else k.dim)
        u=.315*sign0
        b.box((u,-.023,.959),(.082,.054,.261),k.bronze)
        b.box((u,-.052,.967),(.064,.009,.212),k.brass)
        for j in range(2):
            y=.929+.05*j
            b.pole((u,-.049,y),(u,-.068,y),.019,.016,k.black,12)
            b.pole((u,-.064,y),(u,-.071,y),.012,.0115,k.led,14)
    b.box((.001,-.047,1.723),(.116,.161,.314),k.bronze)
    b.box((0.,-.144,1.731),(.083,.084,.253),k.bulb)
    for z in [1.59,1.87]:
        b.box((.0,-.13,z),(.132,.157,.027),k.brass)
    for x in [-.053,.053]:
        b.box((x,-.186,1.73),(.009,.015,.285),k.bronze)
    for z in [1.635,1.72,1.807]:
        b.box((0.,-.191,z),(.114,.013,.005),k.copper)
    for z in [.059,.487]:
        b.pole((-.285,-.121,z),(.282,-.121,z),.027,.027,k.iron,12)
    for i in range(13):
        x=(i-6)*.041
        b.box((x,-.116,.271),(.022,.128,.427),k.iron)
        b.pole((x,-.159,.068),(x,-.159,.481),.015,.015,k.iron,9)
        for z in [.065,.473]:b.pole((x,-.186,z),(x,-.062,z),.015,.015,k.iron)
    for sgn in [-1,1]:
        b.box((sgn*.203,-.142,.038),(.044,.096,.071),k.black)
        b.pole((sgn*.281,-.126,.128),(sgn*.37,-.126,.128),.024,.019,k.copper)
        b.pole((sgn*.358,-.127,0),(sgn*.358,-.127,.138),.015,.015,k.iron)
    for x in [1.916,1.971]:
        b.pole((x,-.067,.014),(x,-.067,2.983),.018,.018,k.tan,12)
        for z in [.024,.592,1.94,2.71]:
            b.pole((x,-.067,z),(x,-.067,z+.031),.024,.024,k.bronze,12)
    b.finish()
    # Flecks and shell scars on the old paint. Each crater has a chalk lip and dark center.
    b=Batch('Fired clay   /   wall divots',col)
    for j in range(78):
        x=U(-1.963,1.962);z=U(.43,2.641)
        if z<2.016 and .384<abs(x)<1.742:continue
        for i in range(I(2,11)):
            r=U(.003,.021);x0=x+U(-.083,.083);z0=z+U(-.086,.086)
            b.chip((x0,-.005,z0),(r*1.54,.012,r*1.61),k.tan,(R()*.16,R(),R()*.26),5)
            b.chip((x0,-.011,z0),(r,.007,r*1.1),C([k.bronze,k.iron,k.portland,k.grit[1]]),(R()*.2,R(),R()*.11),5)
    b.finish()
    for i in [-1,1]:
        sign(col,'Floor '+str(i),'14', (1.07*i,-.032,2.254),.028,k.dim)
def walls(c,k):
    # Rear wall and lift openings. At x = −1.07 leave additional clearance for the blast liner.
    b=Batch('Regency   /   elevator bay',c)
    for x0,x1 in [(-2.04,-1.918),(-.217,.398),(1.732,2.06)]:
        x=(x0+x1)*.5
        b.box((x,.134,.561),(x1-x0,.267,1.122),k.teal)
        b.box((x,.134,1.591),(x1-x0,.266,.943),k.plaster)
        b.box((x,-.019,1.126),(x1-x0,.044,.014),k.bronze)
        b.box((x,-.018,.064),(x1-x0,.058,.128),k.black)
    b.box((1.031,.137,2.016),(2.50,.271,.061),k.plaster)
    b.box((.0,.136,2.573),(4.15,.267,1.028),k.plaster)
    b.box((.0,-.686,2.944),(4.343,1.75,.148),k.plaster)
    b.box((.0,-1.591,2.643),(5.861,.354,.527),k.teal)
    for s in [-1,1]:
        b.box((2.079*s,-.628,.562),(.163,1.778,1.125),k.teal)
        b.box((2.079*s,-.628,1.983),(.163,1.778,1.72),k.plaster)
        b.box((1.979*s,-.651,1.125),(.047,1.713,.016),k.bronze)
        b.box((1.969*s,-.656,.063),(.062,1.631,.123),k.black)
        b.box((2.964*s,-1.521,.562),(1.976,.469,1.125),k.teal)
        b.box((2.964*s,-1.521,1.931),(1.976,.469,1.614),k.plaster)
        b.box((2.981*s,-1.761,.065),(1.919,.054,.128),k.black)
        for i in range(7):
            base=1.226+.132*i
            b.box((s*1.936,-.754,base),(.104,1.206,.127),k.walnut)
            b.box((s*1.881,-.748,base-.048),(.063,1.247,.021),k.rose)
            b.box((s*1.857,-.748,base-.061),(.011,1.258,.009),k.brass)
            for j in range(6):
                y=-.273-.188*j
                b.box((s*1.875,y,base),(.017,.181,.093),k.bronze)
                b.box((s*1.861,y,base+.012),(.015,.082,.022),k.brass)
                b.box((s*1.85,y,base+.012),(.006,.065,.015),k.tan)
                b.pole((s*1.872,y,base-.019),(s*1.856,y,base-.019),.008,.008,k.iron,8)
        b.box((s*1.931,-.733,2.139),(.203,1.336,.042),k.walnut)
        b.box((s*1.917,-.73,2.164),(.237,1.38,.019),k.rose)
    b.finish()
    b=Batch('Outer hall   /   walnut ribs',c)
    for side in [-1,1]:
        b.box((3.731*side,-5.46,1.561),(.182,7.54,3.282),k.rose)
        for j in range(108):
            y=-1.883-j*.066
            b.box((3.608*side,y,1.478),(.075,.039,3.416),C([k.walnut,k.walnut,k.rose]))
        for z in [.24,.54,1.17,2.65]:
            b.box((3.574*side,-5.439,z),(.138,7.126,.042),k.rose)
            b.box((3.493*side,-5.439,z+.014),(.031,7.125,.008),k.brass)
    b.box((0.,-5.32,3.287),(7.811,7.318,.214),k.dark)
    b.finish()
    b=Batch('Notice plaques',c,.002)
    b.box((2.267,-1.779,.857),(.436,.024,.279),k.rose)
    b.box((2.267,-1.796,.857),(.392,.016,.237),k.bronze)
    b.box((2.128,-1.795,1.232),(.081,.051,.112),k.copper)
    b.box((-2.323,-1.774,1.441),(.423,.032,.331),k.tan)
    b.box((-2.323,-1.796,1.548),(.401,.021,.093),k.teal)
    b.finish()
    sign(c,'Sprinkler plaque','SPRINKLERS\nTHROUGHOUT\nBUILDING',(2.267,-1.809,.857),.045,k.tan)
    sign(c,'Fire beacon','FIRE',(2.128,-1.822,1.232),.026,k.white)
    sign(c,'Night desk','24 HOUR',(-2.323,-1.812,1.548),.041,k.tan)
    sign(c,'Security plaque','RECORDING IN PROGRESS\nALL VISITORS REPORT\nTO RECEPTION',(-2.323,-1.796,1.412),.022,k.iron)
    elevators(c,k,1.07)
    fixtures(c,k)
def decking(c,k,xs,ys,side=.63,split=0):
    grout=Batch('Floor    /    pointing',c)
    grout.box(((xs[0]+xs[1]-1)*side*.5,(ys[0]+ys[1]-1)*side*.5,-.082),((xs[1]-xs[0])*side,(ys[1]-ys[0])*side,.139),k.iron)
    grout.finish()
    b=Batch('Floor    /    wet tiles',c,.0015)
    for x in range(*xs):
        for y in range(*ys):
            p=Vector((x*side,y*side,-.027+U(-.00042,.00042)))
            if split and abs(x)==split:m=k.algae
            elif not split:m=C([k.school,k.idle,k.school])
            else:m=k.school if R()<.92 else k.idle
            b.box(p,(side-.0034,side-.0037,.0526),m)
    b.finish()
def rear(c,k):
    b=Batch('Cable well   /   chase',c)
    for i in range(10):
        y=.393+i*.56;z=U(2.23,2.484);w=U(.931,1.044)
        b.box((-1.07,y,-.064),(2.225,.633,.114),k.iron)
        b.box((-1.07,y,z+.167),(2.413,.611,.174),k.iron)
        b.box((-1.07,y,z),(2.067,.078,.153),k.black)
        for sign in [-1,1]:
            x=-1.07+w*sign
            b.box((x+sign*.174,y,1.169),(.226,.619,2.35),k.black)
            b.box((x,y,1.163),(.051,.131,2.43),k.steel,(U(-.03,.031),U(-.081,.081),0))
            b.box((x+.073*sign,y,1.151),(.188,.087,2.419),k.iron)
            for h in [.113,.38,1.671,2.]:
                b.box((x,y,h),(.036,.642,.047),C([k.steel,k.high,k.iron]))
            if i in [1,4,6,8]:
                b.box((x-sign*.044,y,.92),(.017,.042,.782),k.led)
        if i%3==0:b.box((-1.07,y,z-.041),(.884,.092,.014),k.led)
    b.box((-1.07,5.88,1.37),(3.08,.149,3.01),k.dark)
    b.finish()
    for i in range(13):
        sign=C([-1,1]);x=-1.07+sign*U(.901,1.02)
        path=[(x+U(-.08,.09),.31+.271*j,2.146-.781*(.5+.5*cos(.763*j+i))*R()) for j in range(19)]
        cable('Lift   /   loose power',path,U(.005,.022),C([k.silver,k.iron,k.black]),c)

def lobby_desk(c,k):
    b=Batch('Reception   /   brass counter',c,.0031)
    b.box((2.353,-3.428,.492),(1.482,2.943,.944),k.rose)
    b.box((2.367,-3.391,.028),(1.601,3.061,.105),k.black)
    b.box((2.326,-3.408,1.005),(1.626,3.049,.122),k.walnut)
    b.box((2.334,-3.417,1.069),(1.661,3.086,.041),k.brass)
    b.box((2.331,-3.414,1.094),(1.666,3.063,.031),k.tread)
    for j in range(10):
        z=.151+.057*j
        b.box((1.592,-3.419,z),(.064,2.952,.034),k.grain)
        b.box((2.355,-4.941,z),(1.494,.084,.036),k.grain)
    for j in range(6):
        b.box((1.582,-4.881+j*.573,.494),(.098,.067,.951),k.walnut)
    for x,y,az in [(1.827,-2.991,-.391),(2.371,-4.384,-.097)]:
        q=Matrix.Rotation(az,3,'Z');p=Vector((x,y,1.133))
        b.box(p,(.312,.171,.036),k.black,q)
        b.box(p+q@Vector((0.,-.006,.136)),(.063,.036,.288),k.steel,q)
        b.box(p+q@Vector((0.,.027,.282)),(.541,.046,.347),k.black,q)
        b.box(p+q@Vector((0.,0.,.272)),(.223,.067,.216),k.rubber,q)
        b.box(p+q@Vector((0.,.059,.282)),(.506,.017,.309),k.glass,q)
        for i in range(18):
            b.box(p+q@Vector((-.184+.021*i,-.006,.392)),(.009,.017,.029),k.iron,q)
        cable('Reception   /   power lead',[p+q@Vector((.063,-.052,.202)),p+Vector((-.08,-.071,.064)),p+Vector((-.12,-.212,.0)),p+Vector((-.533,-.21,-.081)),p+Vector((-.613,-.252,-.743))],.0043,k.rubber,c)
    for j in range(113):
        p=Vector((U(1.606,2.95),U(-4.839,-2.059),1.133))
        sz=U(.031,.124)
        if j%7==0:
            b.box(p,(.183,.231,.007),C([k.tan,k.paper,k.pale]),(0.,0.,U(-2.82,2.813)))
        else:b.chip(p,(sz,sz*.937,sz*.658),C(k.grit),(R(),R(),R()),5)
    b.finish()
    b=Batch('Reception   /   warped sheet metal',c)
    pts=[]
    for i in range(26):
        for j in range(9):
            p=Vector((1.431+.075*i,-4.993-U(.0,.098)-.023*j,.073*j))
            p.y+=.044*cos(i*1.713)+.113*cos(i*.363)
            if j==8:p.z+=U(-.107,.086)
            pts.append(p)
    faces=[]
    for i in range(25):
        for j in range(8):
            idx=i*9+j;faces.append((idx,idx+9,idx+10));faces.append((idx,idx+10,idx+1))
    b.mesh(pts,faces,k.patina);b.finish()
    b=Batch('Reception   /   broken blinds',c)
    org=Vector((2.179,-5.423,.379));rot=Euler((-.181,-.161,.234)).to_matrix()
    for i in range(11):b.box(org+rot@Vector((0.,0.,.077*(i-5))),(.814,.105,.046),k.iron,rot)
    for s in [-1,1]:b.box(org+rot@Vector((s*.397,0.,0.)),(.057,.153,.867),k.steel,rot)
    b.finish()
def guard(c,k):
    # A bent wire bin and the struts of an abandoned equipment rack.
    objm=metal_fan(c,'Guard   /   waste basket',(-2.887,-4.763,.081),.192,.571,k.iron,28,4,1.31,.005,Matrix.Rotation(.847,3,'Y'))
    b=Batch('Guard    /    fallen station',c)
    p=Vector((-1.927,-4.633,.047))
    for i in range(7):
        delta=Vector((U(-.58,.71),U(-.418,.438),U(.816,1.19)))
        q=p+delta
        b.rail(p,q,.039,.043,k.steel)
        for j in range(13):
            b.rail(p+delta*(j/19.+.1),p+delta*(j/19.+.126),.044,.046,k.black)
    for i in range(17):
        x=-.85+i*.083
        p0=p+Vector((x,.02,.926+.51*sqrt(max(0.,1.-x*x))))
        p1=p+Vector((x+.089,.03,.926+.51*sqrt(max(0.,1.-(x+.089)**2))))
        b.rail(p0,p1,.037,.068,k.steel)
    q=Euler((-.093,.007,-.471)).to_matrix()
    p=Vector((-1.638,-2.29,.313))
    b.box(p,(1.24,.626,.469),k.black,q)
    b.box(p+q@Vector((0.,-.321,.0)),(1.117,.026,.367),k.rubber,q)
    for s in [-1,1]:
        b.box(p+q@Vector((.59*s,0.,.036)),(.051,.71,.47),k.steel,q)
        b.box(p+q@Vector((0.,-.354,.198*s)),(1.257,.023,.014),k.brass,q)
        b.pole(p+q@Vector((.463*s,-.314,-.184)),p+q@Vector((.463*s,-.376,-.184)),.097,.097,k.iron,20)
    b.finish()
    for i in range(5):
        start=U(-3.361,-.582);x=U(-3.02,-1.717)
        cable('Station   /   conduit',[(x+.29*sin(j*.582+i),start-j*.201,.019+abs(.073*cos(j*1.13))*(1.-j/15.)) for j in range(15)],U(.006,.017),C([k.black,k.copper,k.iron]),c)

