"""Climbing unit: S38, 42–44 and 52. Assets are entirely procedural except the two appended mesh actors and device."""
from pathlib import Path
import sys,json,time,numpy as np,bpy
here=Path(__file__).resolve().parent;base=here.parent
sys.path.insert(0,str(base.parent/'Unit'))
from atelier import *
import dress as d,city,wall
from math import exp,sqrt
catalog={'Arrival':{38:(1895,1923,'Landing')},
         'Collapse':{42:(2028,2066,'Holding on'),43:(2067,2123,'Tearaway'),44:(2124,2187,'Shear')},
         'Tether':{52:(2518,2566,'Dead weight')}}
a=d.options();title=a.cut or 'Collapse'
shots=catalog[title];series={r['frame']:r for r in json.loads((here/'blocking.json').read_text())}
f0=min(o[0] for o in shots.values());f1=max(o[1] for o in shots.values())
s=d.scene(title+'   /   Wall unit',f0,f1,-.237,.362)
s.cycles.volume_step_rate=3.75;s.cycles.volume_max_steps=144
s['Camera labels']='Absolute source frames. All actors, webs, building fragments and low clouds are geometry or procedural shaders.'
s['Stage coordinates']='Z up, facade runs along X; positive Y is the building interior. Dimensions in metres.'
cam=d.optics(s,d.folder('00   /   Apertures',s.collection),shots,series)
if not a.no_cast:
    looks={'Jaw':[(1895,.56),(1902,.81),(1912,.26),(1923,.51),(2028,.42),(2036,.09),(2044,.44),(2050,.12),(2054,.68),(2056,.921),(2063,.44),(2066,.283),(2074,.12),(2094,.43),(2104,.51),(2113,1.),(2119,.86),(2187,.49),(2518,.81),(2534,.441),(2546,.672),(2566,.913)],
           'Lids':[(1895,.41),(1906,.27),(1918,.16),(2028,.32),(2039,.07),(2056,.517),(2066,.274),(2112,.43),(2125,.17)],
           'Gaze':[(1895,-.43),(1912,.64),(1921,.31),(2028,-.51),(2037,-.831),(2049,-.613),(2059,.642),(2066,-.49),(2079,-.635),(2094,.288),(2112,.72)],
           'Brow':[(1895,.55),(1908,.86),(1923,.76),(2028,.791),(2039,.932),(2059,.724),(2066,.851),(2100,.64),(2116,.981)]}
    vis={0:[(f0,f1)] if title!='Tether' else [],1:[(f0,2109),(2110,2187)] if title=='Collapse' else [(f0,f1)]}
    drive=[(1895,.482,.167,.21,.73,.047),(1912,.65,.04,.28,.753,.13),(1922,.6,.03,.341,.74,.062),(2028,.684,.169,.457,.713,.089),(2055,.38,.104,.14,.641,.016),(2064,.57,.04,.231,.745,.031),(2116,.52,.053,.132,.713,.083),(2187,.34,.08,.03,.68,.013)]
    rigs=d.actors(s,d.folder('01   /   Climbing unit',s.collection),here/'motions.npz',vis,[2028,2067,2124,2518],looks,drive)
# Weathering specific to the fall: bump stays in undeformed mesh space.
    for m in bpy.data.materials:
        if not m.name.startswith(('H  /  Moss','H  /  Tension','H  /  Sage','S  /  Tailored','S  /  Crimson')) or not m.use_nodes:continue
        human=m.name.startswith('H')
        for q in m.node_tree.nodes:
            if q.type=='BSDF_PRINCIPLED':
                q.inputs['Roughness'].default_value=.481 if human else .416
                q.inputs['Specular IOR Level'].default_value=.296 if human else .287
            if q.type=='BUMP':
                q.inputs['Strength'].default_value=min(.78,q.inputs['Strength'].default_value*(2.2 if human else 1.46))
                q.inputs['Distance'].default_value*=1.61 if human else 1.18
kit=wall.Kit()
sets=d.folder('02   /   Architecture',s.collection);weather=d.folder('03   /   Weather',s.collection)
city.base_world(s,.241 if title!='Tether' else .27,1.833,storm=True)
sun=city.light(weather,'Sunlight   /   from west','SUN',(-6.71,-15.61,22.8),1.17,(1.,.934,.862),12.3,(0.,0.,0.))
fill=city.light(weather,'Outdoor bounce','SUN',(5.12,-2.917,-.841),.186,(.519,.786,1.),63.,(0.,0.,0.))
city.light(weather,'On the cornice   /   window return','AREA',(.717,-.493,4.976),61.,(.742,.856,.963),3.81,(-.104,-.96,1.847))
city.light(weather,'Cold cut   /   kicker','AREA',(-2.177,-2.442,3.188),278.,(.542,.769,.976),2.3,(.128,-.657,1.767))
if title=='Collapse':
    city.light(weather,'Camera right   /   pale bounce','AREA',(2.461,-2.172,3.181),47.,(.937,.982,1.),2.76,(.28,-1.016,1.935))
    city.light(weather,'West return   /   shoulder','AREA',(.662,-4.111,2.661),31.,(.997,.966,.86),1.121,(.037,-.933,1.894))
    city.light(weather,'Silver   /   broken panels','SUN',(-7.83,-1.861,3.735),.756,(.88,.939,1.),13.56,(0,0,0))
elif title=='Arrival':
    cam[38].data.dof.use_dof=True;cam[38].data.dof.focus_distance=2.527;cam[38].data.dof.aperture_fstop=3.32
    city.light(weather,'Sunlit grit   /   flare','AREA',(-1.98,-1.899,3.97),446.,(1.,.919,.846),2.017,(.17,-1.68,2.371))
    trim=Batch('Return   /   entry edge',sets)
    trim.box((-1.051,.402,.497),(.677,.632,6.282),kit.dark)
    trim.finish()
else:
    city.light(weather,'South   /   sun patch','AREA',(-10.89,-5.677,-12.521),2612.,(1.,.967,.87),6.61,(-2.64,0,-10.611))
    city.light(weather,'Crest   /   hot edge','AREA',(3.617,-6.89,-4.52),1095.,(1.,.958,.883),3.674,(0,-1.48,-5.476))
    city.light(weather,'Rib   /   crest','AREA',(-7.66,-2.88,3.686),781.,(.919,.939,1.),2.919,(-6.,0.,-.44))
wire=solid('Threads   /   pearl',(.571,.62,.644),.373,.196)
pearl=glow('Threads   /   cloud reflection',(.821,.918,.983),1.12)
def line(c,label,frames,controls,width,mat,tip=.31):
    curve=bpy.data.curves.new(label,'CURVE');curve.dimensions='3D';curve.bevel_depth=width
    curve.bevel_resolution=1;curve.resolution_u=4;curve.use_fill_caps=True;curve.materials.append(mat)
    n=len(controls[0]);spl=curve.splines.new('POLY');spl.points.add(n-1)
    for j,p in enumerate(spl.points):
        p.radius=1.-j/(n-1)*(1.-tip)
        d.channels(curve,p.path_from_id('co'),frames,[(*pt[j],1.) for pt in controls])
    return obj(label,curve,c)
def fibers(c,j,a,b):
    anchors=[]
    if j==38:
        anchors=[('spine',(-2.12,-.202,2.377)),('back',(-1.815,.19,3.461)),('spine',(1.78,-.04,2.893))]
    if j in (42,43):
        anchors=[('hand',(2.61,-.18,2.239)),('back',(5.29,-.21,2.257)),('ankle',(3.21,-.228,.611)),
                 ('kk',(1.96,-.12,1.17)),('spine',(3.811,-.142,2.21)),('spine',(-2.192,-.357,2.462)),
                 ('ankle',(4.141,-.127,-2.516))]
    if j==52:
        anchors=[('ankle',(-.42,-.541,-5.09)),('ankle',(1.014,-1.611,-4.41)),('hand',(-1.24,-.611,-4.076)),
                 ('kk',(-.79,-1.17,-6.189)),('spine',(.617,-.861,-5.912)),('ankle',(1.743,-.871,-7.271))]
    n=0
    for label,point in anchors:
        p=Vector(point)
        for i in range(3 if j!=38 else 2):
            end=p+Vector((U(-.22,.22),U(-.03,.017),U(-.189,.189)))
            start=Vector((U(-.12,.15),U(-.121,.13),U(-.222,.083)))
            samples=[];fs=list(range(a,b+1,2))
            if fs[-1]!=b:fs.append(b)
            phase=U(-2.4,2.4)
            for f in fs:
                u=Vector(series[f][label])+start
                v=end+Vector((U(-.002,.002),U(-.002,.002),U(-.002,.002)))
                if j==43 and f>2109:
                    tension=min(1.,(f-2109)/14.)
                    v+=Vector((-.5,-1.194,-2.78))*(tension*tension)
                if j==52:v.z+=.197*sin(f*.176+phase*.087)
                if j==38:u.y-=.061
                pts=[]
                for z in range(11):
                    amount=z/10.;env=sin(pi*amount)
                    bend=Vector((.005*cos(f*.71+phase),.008*sin(amount*14.+phase*2.),-.007+sin(z*.83+phase+f*.34)*.005))
                    pts.append(u.lerp(v,amount)+bend*env)
                samples.append(pts)
            width=U(.00085,.0021) if j!=52 else U(.014,.024)
            line(c,f'Tension    /    {j} – {n:02d}',fs,samples,width,pearl if i in (0,3) else wire,.632);n+=1
        if j in (42,43):
            # The palm-sized silk roots divide over the exterior skin and mullions.
            x,y,z=point
            for i in range(21):
                end=p+Vector((U(-.27,.27),U(-.013,.033),U(-.27,.27)))
                v=p+Vector((U(-.121,.16),-.269,U(-.012,.061)))
                cable('Anchor   /   fanned silk',[v,v.lerp(end,.57)+Vector((.027,.031,.022)),end],.0032,wire,c,True,.18)
def held(c):
    # Broken masonry is balanced in two diverging ropes, not a rigidly placed texture.
    ctrl=obj('Mass   /   suspended centre',None,c);ctrl.empty_display_size=.16
    for f in range(2518,2568,3):
        ctrl.location=(.122*cos(.184*f),.059*sin(.22*f),.153*sin(.176*f))
        ctrl.rotation_euler=(.023*cos(.167*f),.023*sin(.227*f),-.068*cos(.147*f))
        d.k(ctrl,'location',f);d.k(ctrl,'rotation_euler',f)
    main=Batch('Old wall   /   counterweight',c)
    trim=Batch('Old wall   /   broken mullions',c)
    for i in range(108):
        p=Vector((U(-1.797,1.916),U(-1.94,-.623),U(-12.,-2.376)))
        size=U(.261,1.122)
        if i<23:
            rot=(U(-.86,.67),U(-1.461,1.36),U(-.48,.34))
            x,z=U(.41,1.271),U(1.692,3.46)
            main.box(p,(x,U(.27,.751),z),C(kit.grains),rot)
            basis=Euler(rot).to_matrix()
            for j in range(11):
                u=p+basis@Vector((x*U(-.51,.55),U(-.46,-.21),z*U(-.54,.51)))
                main.chip(u,(U(.081,.32),U(.092,.48),U(.08,.39)),C(kit.grains),(R(),R(),R()),5)
            for j in [-1,1]:
                w=p+basis@Vector((j*.353*x,-.173,z*.47))
                trim.pole(w,w+basis@Vector((U(-.31,.37),U(-.29,.29),U(.28,.89))),.021,.016,kit.iron,6)
            if i%4==0:
                for j in range(8):
                    u=p+basis@Vector((0.,-.417,-z*.435+j*z*.123))
                    trim.box(u,(x+.131,.136,.051),kit.silver,rot)
                trim.box(p+basis@Vector((x*.471,-.396,.0)),(.14,.123,z),kit.steel,rot)
        else:main.chip(p,(size*1.66,size*.837,size),C(kit.grains),(R()*2,R()*2,R()*2),6)
    main.finish().parent=ctrl;trim.finish().parent=ctrl
    for i in range(45):
        left=U(-1.2,.4);b=U(-12.14,-3.36)
        p=Vector((U(-1.541,1.62),-.52,b))
        r=Vector((U(-1.723,1.95),-2.382,b+U(-1.42,.77)))
        mid=(p+r)*.5+Vector((U(-.46,.46),-.387,-.416))
        wire_object=cable('Suspended    /    %02d'%i,[p,mid,r],U(.007,.019),wire,c,True,.764)
        wire_object.parent=ctrl
    void=Batch('Hole   /   caps',c)
    void.box((0.,3.236,-.281),(7.941,6.761,.56),kit.mid)
    void.box((0.,5.916,2.053),(9.141,.283,4.82),kit.black)
    void.box((0.,2.953,4.17),(8.747,7.241,.46),kit.concrete)
    void.box((-4.063,3.16,1.85),(.426,6.687,4.584),kit.dark)
    void.box((4.083,3.12,1.81),(.523,6.911,4.211),kit.dark)
    for i in range(39):
        void.box((-4.117+i*.215,2.506,-.014),(.198,5.84,.071),C([kit.steel,kit.concrete,kit.dark,kit.basalt]))
    for sign in [-1,1]:
        for i in range(119):
            size=U(.068,.564)
            z=U(.0,3.909)
            v=Vector((sign*U(3.49,4.186),U(-.471,.632),z))
            if i%3==2:v=Vector((sign*U(2.156,3.91),U(-.391,2.54),U(.071,.492)))
            elif i%7==0:v=Vector((sign*U(.68,3.86),U(-.49,.294),U(-.23,.021)))
            void.chip(v,(size*1.26,size*.932,size*1.35),C(kit.grains),(R(),R(),R()),6)
            if i%5==0:
                v0=Vector((sign*U(3.591,4.042),.073,z));end=v0+Vector((-sign*U(.17,.716),U(-.86,.073),U(-.835,.137)))
                void.pole(v0,end,U(.015,.037),.019,C([kit.steel,kit.iron,kit.silver]))
        for i in range(8):
            void.box((sign*U(3.17,3.83),U(-.38,.572),U(.28,2.451)),(U(.086,.46),.341,U(1.34,2.86)),C(kit.grains),(U(-.35,.42),U(-.631,.681),U(-.53,.482)))
        for i in range(3):
            void.box((sign*(1.837+1.316*i),3.143,1.7),(.19,1.12,3.71),kit.dark)
    void.finish()
    for i in range(47):
        r=Vector((U(-1.691,1.269),U(-.62,1.494),U(-.06,.451)))
        q=Vector((U(-1.76,1.741),U(-2.43,-.73),U(-5.48,-2.946)))
        cable('Crest   /   filament',[r,(r+q)*.5+Vector((U(-.091,.087),-.181,-.151)),q],U(.0061,.014),C([wire,pearl,wire]),c,True,.43)
    if not a.no_air:
        city.wind(c,'Hole   /   haze',(.61,.08,1.674),(12.,5.656,6.793),(.38,.46,.468),.174,.117,.018,2.864)
    city.light(c,'Hole   /   downlight','AREA',(-1.,-1.51,2.981),47.,(.636,.836,.941),1.81,(0.,1.673,1.226))
def event(c,frame,px,py,depth,velocity,scale,part=0,far=False):
    center=d.locate(series[frame],px,py,depth)
    slab=Batch('Rupture   /   %04d . %03d'%(frame,part),c)
    if part%5==0:
        slab.box((0,0,0),(scale*.749,scale*.44,scale*1.37),C(kit.grains))
        slab.box((0,-.289*scale,0),(.626*scale,.143*scale,1.227*scale),C([kit.light,kit.mid]))
        if scale>.256:
            for j in range(9):
                q=Vector((U(-.392,.381)*scale,U(-.417,.27)*scale,scale*.683))
                slab.chip(q,(U(.096,.42)*scale,U(.072,.246)*scale,U(.08,.336)*scale),C(kit.grains),(R(),R(),R()),5)
            p=Vector((scale*.238,-.106*scale,.627*scale))
            slab.pole(p,p+Vector((U(-.196,.317),.019,U(.157,.72))),.014,.011,kit.iron)
    else:slab.chip((0.,0.,0.),(scale*1.31,scale*.942,scale*.836),C(kit.grains),None,I(5,8))
    ob=slab.finish();spin=Vector((U(-2.,2.),U(.42,4.86),U(-2.6,2.51)))
    phi=Vector((U(-1.17,1.48),U(-1.67,1.184),U(-.571,.481)))
    for f in range(2119 if far else 2062,2196 if far else 2130,5):
        t=(f-frame)*1001/24000.;ob.location=center+velocity*t-Vector((0.,0.,4.903*t*t))
        ob.rotation_euler=phi+spin*t
        d.k(ob,'location',f);d.k(ob,'rotation_euler',f)
    return ob
def collapse(c,j):
    if j==43:
        seam=Batch('Cavern   /   unreleased core',c)
        seam.box((5.406,.72,-.11),(2.847,.762,7.25),kit.basalt)
        seam.box((5.431,.32,-.07),(2.622,.272,7.12),kit.dark)
        for n in range(436):
            side=C([-1.,1.])
            y=U(-.111,.213);size=U(.048,.324)
            pos=(5.452+side*U(1.144,1.356),y,U(-3.56,3.56))
            seam.chip(pos,(size*1.61,size,size*.956),C(kit.grains+[kit.duct,kit.duct]),(R(),R(),R()),6)
        seam.finish()
        # One lintel wipes the view followed by two ribbons of fine masonry.
        event(c,2081,123,81,5.171,Vector((-2.31,-6.61,-22.49)),2.14,0)
        event(c,2081,264,96,5.996,Vector((-.5,-8.93,-21.16)),2.841,5)
        for n in range(241):
            f=I(2079,2123);px=U(251.,431.);py=U(45,181.)
            if f>2110:px=U(79.,452.);py=U(-42.,206.)
            sc=U(.056,.198) if n>14 else U(.245,.758)
            depth=U(2.84,7.797)
            v=Vector((U(-3.66,2.345),U(-4.361,-.694),U(-9.154,-3.077)))
            ob=event(c,f,px,py,depth,v,sc,n+17)
            if f>2104:d.live(ob,[(max(f-9,2105),2123)])
        for g in range(11):
            embers=Batch('Spall    /    %02d'%g,c)
            begin=I(2077,2118)
            pt=Vector((U(1.44,6.16),U(-.823,-.456),U(.18,3.49)))
            for n in range(104):
                size=U(.007,.082)
                embers.chip((U(-1.14,1.22),U(-.38,.227),U(-1.69,1.83)),(size*1.62,size*.641,size),C(kit.grains+[kit.ice,kit.silver]),(R(),R(),R()),4)
            ob=embers.finish();vel=Vector((U(-.86,.92),U(-.861,-.38),U(-6.16,-2.13)))
            for f in range(begin-7,begin+26,4):
                dt=(f-begin)/24.;ob.location=pt+vel*dt-Vector((0.,0.,4.903*dt*dt))
                ob.rotation_euler=(dt*.65,dt*.147,-dt*.16)
                d.k(ob,'location',f);d.k(ob,'rotation_euler',f)
            d.live(ob,[(begin-6,2123)])
        if not a.no_air:
            for i in range(7):
                thick=i>2;pt=Vector((U(3.51,5.13),U(-.226,-.106),U(.552,1.677)))
                if thick:pt.x-=U(.48,2.178)
                smoke=city.wind(c,'Storm   /   %d'%i,pt,(U(1.341,2.24),U(.482,.658) if not thick else U(.972,1.36),U(2.54,4.147)),(.226,.276,.284),U(2.972,4.217),U(-.27,.16),.123,4.448)
                onset=I(2107,2112) if thick else I(2080,2093)
                for f,amount in [(onset-3,.002),(onset+1,.355),(onset+8,1.),(onset+17,1.281 if thick else 1.114),(onset+56,1.426 if thick else 1.218)]:
                    smoke.scale=(amount,)*3;smoke.location=pt+Vector((-.556,-.324 if thick else -.015,-.952))*((f-onset)/13.)
                    d.k(smoke,'location',f);d.k(smoke,'scale',f)
    if j==44:
        hollow=Batch('Missing floors   /   severed beam grid',c)
        hollow.box((-3.729,3.14,1.2),(1.618,6.114,16.711),kit.basalt)
        for q in range(7):
            z=-7.042+q*3.52
            hollow.box((1.414,1.371,z),(8.61,2.94,.373),kit.dark)
            for i in range(16):
                hollow.chip((U(-2.418,5.331),U(-.693,.163),z+U(-.45,.176)),(U(.134,.713),U(.15,.83),U(.23,.93)),C(kit.grains),(R(),R(),R()),5)
        hollow.finish()
        for n in range(193):
            frame=I(2124,2186);spot=U(256.,338.)
            v=Vector((U(-5.2,7.),U(-3.9,-.36),U(-18.46,-5.73)))
            size=U(.64,1.72) if n<24 else U(.044,.317)
            event(c,frame,spot,U(-57.,184.),U(74.,95.),v,size,n,True)
        # Smaller fragments travel in loose cohorts; several speeds give independent parallax.
        for g in range(24):
            chips=Batch('Dust stream   /   %02d'%g,c)
            p=d.locate(series[2161],U(263.,365.),U(-24.,117.),U(66.,78.))
            for q in range(176):
                size=U(.048,.258)*U(.3,1.)
                chips.chip((U(-9.,9.),U(-5.7,5.1),U(-13.1,9.56)),(size*1.15,size*.941,size*.56),C(kit.grains+[kit.ice]),(R(),R(),R()),4)
            ob=chips.finish();v=Vector((U(-1.452,1.674),U(-4.16,-1.12),U(-13.4,-4.91)))
            for f in range(2120,2196,10):
                dt=(f-2161)/24.;ob.location=p+v*dt-Vector((0.,0.,dt*dt*2.914))
                ob.rotation_euler=(.143*dt,.221*dt,-.06*dt)
                d.k(ob,'location',f);d.k(ob,'rotation_euler',f)
        if not a.no_air:
            for i in range(15):
                loc=Vector((U(-4.31,21.71),U(-3.392,-.38),U(-2.46,10.61)))
                fog=city.wind(c,'Plume   /   %02d'%i,loc,(U(5.,12.),U(6.386,10.914),U(7.1,17.283)),C([(.312,.257,.232),(.232,.276,.301),(.418,.373,.347)]),U(.261,.634),U(-.43,.35),.042,4.547)
                v=Vector((U(-.144,.31),U(-2.069,-1.126),U(-6.143,-1.761)))
                for f in (2120,2136,2161,2189):
                    t=(f-2124)/63.;fog.location=loc+v*t;fog.scale=(.33+1.241*t,)*3
                    d.k(fog,'location',f);d.k(fog,'scale',f)
for j,(first,last,tag) in shots.items():
    col=d.location(f'{j}   /   '+tag,sets,[(first,last)])
    if j==38:
        city.district(col,series[1912],levels=[(-56,33,9.,216.,.562),(6,19,11.,165.,.437),(53,18,13.,116.,.391),(99,37,15.,87.,.29),(147,24,17.,72.,.23),(199,34,19.,52.,.19)],energy=.641,street=True)
    if j==42:
        wall.facade(col,kit,'Eastern rise',range(-2,5),range(-5,3),shafts=(-2,1),detailed=True)
    if j==43:
        wall.facade(col,kit,'Eastern rise',range(-5,6),range(-9,4),broken=lambda i,l:i==2 and l in [-1,0],shafts=(1,2),detailed=True)
    if j==44:
        wall.facade(col,kit,'Southern edge',range(-12,13),range(-9,12),broken=lambda i,l:-1<=i<=2 and -1<=l<=1,dim=True,shafts=(-1,3,7,9))
        wall.facade(col,kit,'Return',range(-12,13),range(0,18),offset=(31.234,1.358,0.),angle=90.,dim=True,shafts=(1,5,14))
        city.district(col,series[2161],levels=[(135,1.,1.823,579.,.81),(138,1.2,2.771,518.,.708),(142,1.8,2.871,440.,.623),(147,1.87,3.174,364.,.44),(152,2.1,4.683,312.,.383),(158,2.6,6.321,266.,.33),(164,3.,7.162,228.,.293),(171,3.9,8.481,193.,.241),(179,4.,8.687,163.,.226),(189,6.6,11.97,139.,.166),(201,9.,15.69,115.,.144),(218,13.,19.83,102.,.102)],x0=-61,x1=332,energy=.451,street=True)
    if j==52:
        wall.facade(col,kit,'Wound',range(-14,6),range(-22,5),broken=lambda i,l:abs(i)<=1 and l==0,shafts=(-3,3))
        wall.facade(col,kit,'Wound   /   return',range(-14,6),range(0,8),offset=(12.222,1.358,0.),angle=90.,dim=True)
        wall.facade(col,kit,'Pinnacles',range(-41,4),range(-7,8),offset=(27.51,19.966,-6.132),angle=0.,dim=True)
        wall.facade(col,kit,'Pinnacles   /   south',range(-39,4),range(-5,7),offset=(27.051,-3.292,-10.221),angle=-90.,dim=True)
        roof=Batch('Roof terrace   /   mechanicals',col)
        roof.box((27.71,15.21,-9.931),(21.31,23.406,.727),kit.concrete)
        for i in range(52):
            p=Vector((U(17.678,37.861),U(4.136,25.737),-9.181))
            roof.box(p,(U(.343,2.871),U(.527,3.42),U(.95,1.86)),C(kit.grains))
            roof.pole(p,p+Vector((0.,0.,1.12)),.41,.448,kit.steel)
        roof.finish();held(col)
        city.district(col,series[2546],levels=[(-17,11,15.64,128.,.37),(73,12,31.,102.,.28),(133,22,38.,81.,.23),(191,33,32.,67.,.09)],x0=189,x1=612,energy=.181,street=True)
    if not a.no_fx:
        if j in (38,42,43,52):fibers(col,j,first,last)
        if j in (43,44):collapse(col,j)
    print('LOCATION',j,len(bpy.data.objects),flush=True)
d.glowstage(s,.61,.423,2.528)
hero,proofs={'Arrival':(1912,[1912,1899,1923]),'Collapse':(2100,[2100,2047,2161,2115]),'Tether':(2546,[2546,2527])}[title]
d.publish(s,a,base/(title+'.blend'),hero,proofs)

