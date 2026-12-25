"""Broken hall, machined props and a wet stone deck. All mesh surfaces are procedural."""
from forge import *
import random, numpy as np

def paint():
    global tile,grout,slab,stone,cement,mortar,black,cast,flank,iron,metal,bronze,wood,glass,sky,glint,plaster,ash,light,salt
    grout=material('Atrium | dark joint',(.009,.011,.012),0,.71)
    tile=material('Atrium | rain-polished basalt',(.012,.023,.023),.194,.347,1.16,.00073,593.,.263)
    cement=material('Atrium | chipped concrete',(.107,.112,.104),.071,.64,.94,.00093,173)
    stone=material('Atrium | grit',(.056,.067,.073),.08,.597,.69,.00134,195)
    slab=material('Atrium | stair limestone',(.143,.146,.119),.085,.432,.87,.00055,180)
    plaster=material('Atrium | painted stone',(.129,.154,.136),.057,.639,.7,.00098,123)
    mortar=material('Atrium | ceramic',(.088,.113,.106),.122,.465,.715,.00067,136)
    black=material('Atrium | black rubber',(.014,.022,.028),.16,.451,.702,.000127,480)
    cast=material('Atrium | powder coat',(.039,.053,.059),.69,.322,.674,.00023,414)
    flank=material('Atrium | phosphate',(.019,.025,.027),.65,.428,.407,.00012,443)
    iron=material('Atrium | steel',(.192,.236,.241),.778,.379,.714,.00019,480)
    metal=material('Atrium | raw edge',(.39,.435,.421),.82,.286,.59,.000079,782)
    bronze=material('Atrium | warm alloy',(.223,.126,.063),.731,.322,.593,.000272,689)
    wood=material('Atrium | scattered timber',(.149,.087,.052),0,.744,.63,.00063,169)
    glass=material('Atrium | blue cullet',(.246,.376,.395),.849,.19,.389,.0001,1041)
    ash=material('Atrium | carbonized',(.017,.019,.017),.113,.82,.47,.00032,450.)
    salt=material('Atrium | dust',(.316,.351,.325),.12,.544)
    sky=material('Atrium | winter glazing',(.316,.383,.406),.033,.527,glow=((.802,.937,.905),4.8))
    light=material('Atrium | tungsten',(.407,.206,.103),.07,.429,glow=((1.,.417,.118),4.6))
    glint=material('Atrium | fractured quartz',(.461,.506,.488),.283,.512)
    n=tile.node_tree.nodes;lk=tile.node_tree.links.new;bs=n.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.215
    if hasattr(sky.cycles,'emission_sampling'):sky.cycles.emission_sampling='NONE'
    n2=sky.node_tree.nodes;wire=sky.node_tree.links.new
    p=n2.new('ShaderNodeLightPath');p.location=(-770,178)
    r=n2.new('ShaderNodeMath');r.operation='MULTIPLY_ADD';r.location=(-460,178)
    r.inputs[1].default_value=4.63;r.inputs[2].default_value=.175
    wire(p.outputs['Is Camera Ray'],r.inputs[0])
    wire(r.outputs[0],n2.get('Principled BSDF').inputs['Emission Strength'])
    obj=next(q for q in n if q.type=='TEX_COORD')
    coarse=n.new('ShaderNodeTexNoise');coarse.location=(-1219,-350)
    coarse.inputs['Scale'].default_value=4.3;coarse.inputs['Detail'].default_value=7.4
    coarse.inputs['Roughness'].default_value=.715
    lk(obj.outputs['Object'],coarse.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.location=(-870,-506)
    ramp.color_ramp.elements[0].position=.391;ramp.color_ramp.elements[0].color=(.125,.125,.125,1)
    ramp.color_ramp.elements[1].position=.579;ramp.color_ramp.elements[1].color=(.576,.576,.576,1)
    lk(coarse.outputs['Fac'],ramp.inputs[0]);lk(ramp.outputs[0],bs.inputs['Roughness'])
    sub=n.new('ShaderNodeMath');sub.location=(-503,-524);sub.operation='SUBTRACT';sub.inputs[0].default_value=.58
    lk(ramp.outputs[0],sub.inputs[1]);lk(sub.outputs[0],bs.inputs['Coat Weight'])
    # Wet channels on the window side of the floor; the opposite side loses the reflections.
    diffuse=n.new('ShaderNodeBsdfDiffuse');diffuse.location=(345,-120)
    diffuse.inputs['Color'].default_value=(.0069,.0138,.0118,1.)
    diffuse.inputs['Roughness'].default_value=.76
    mix=n.new('ShaderNodeMixShader');mix.location=(712,126)
    dist=n.new('ShaderNodeSeparateXYZ');dist.location=(-641,-847)
    lk(obj.outputs['Object'],dist.inputs[0])
    grad=n.new('ShaderNodeMapRange');grad.location=(-385,-837)
    grad.inputs[1].default_value=.026;grad.inputs[2].default_value=.61
    grad.inputs[3].default_value=.837;grad.inputs[4].default_value=.137
    lk(dist.outputs[0],grad.inputs[0])
    blend=n.new('ShaderNodeMath');blend.location=(42,-689);blend.operation='MULTIPLY'
    lk(grad.outputs[0],blend.inputs[0])
    for f,v in [(1075,.0),(1119,.0),(1120,1.),(1150,1.)]:
        blend.inputs[1].default_value=v
        blend.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    cross=n.new('ShaderNodeMapRange');cross.location=(-397,-1101)
    cross.inputs[1].default_value=.948;cross.inputs[2].default_value=1.418
    cross.inputs[3].default_value=.0;cross.inputs[4].default_value=.925
    lk(dist.outputs[1],cross.inputs[0])
    shade=n.new('ShaderNodeMath');shade.operation='MULTIPLY_ADD';shade.location=(14,-964)
    lk(cross.outputs[0],shade.inputs[0]);lk(blend.outputs[0],shade.inputs[2])
    for f,v in [(1075,1.),(1119,1.),(1120,0.),(1150,0.)]:
        shade.inputs[1].default_value=v;shade.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    lk(shade.outputs[0],mix.inputs[0]);lk(bs.outputs[0],mix.inputs[1]);lk(diffuse.outputs[0],mix.inputs[2])
    out=n.get('Material Output');out.location=(998,142);lk(mix.outputs[0],out.inputs[0])
def deck(c):
    q=Forge()
    q.box((0,4300,-72),(15600,23600,81),grout)
    for i in range(-7,8):
        for j in range(-8,15):
            q.box((i*957+84,j*957+105,-16.5),(955.,955.,33.),tile)
    q.bake('10 | Staggered wet slabs',c,width=.589,segs=2,recalc=False)
def shards(c,center):
    rng=np.random.default_rng(60819)
    for mode,N,extent,s0,s1 in [('Backdrop',2749,(1.4,2.56),3.8,34.6),('Grit',19511,(1.2,1.1),.75,8.82),('Chips',4246,(2.18,2.33),3.1,15.2),('Masonry',773,(4.1,5.97),17.,176.)]:
        q=Forge()
        for _ in range(N):
            x,y=rng.uniform(-extent[0],extent[0]),rng.uniform(-extent[1],extent[1])
            x+=center.x;y+=center.y
            if mode=='Backdrop':
                y-=3.23
                if y>-.543:continue
            if mode=='Grit':
                if rng.random()<.38:
                    y=center.y+rng.normal(.009,.177)
                    x=center.x+rng.normal(-.119,.445)
            if (x-.322)**2+(y-.998)**2<.0145 and rng.random()<.879:continue
            if mode=='Chips' and (x-.33)**2+(y-1.01)**2<.069:continue
            if mode=='Masonry':
                y+=1.25
                if abs(x)<1.68 and y<4.9:continue
                if .02<x<1.21 and 4.9<=y<7.21:continue
            r=s0+(s1-s0)*rng.random()**2.16
            h=r*rng.uniform(.19,.786)
            w=r*rng.uniform(.28,1.26)
            centre=Vector((1000*x,1000*y,0.))
            mat=rng.choice([stone,cement,glass,iron,salt,black,ash,glint],p=[.159,.109,.136,.158,.046,.198,.146,.048])
            if mode=='Backdrop':
                h*=.42
                mat=ash if x>.315 else (stone if mat.name.endswith('grit') else flank)
            p=[];k=int(rng.integers(3,6))
            phase=rng.uniform(-pi,pi)
            for i in range(k):
                a=phase+i*TAU/k+rng.uniform(-.35,.35)
                p.append(centre+V((cos(a)*r,sin(a)*w,rng.uniform(-.16,.178)*h)))
            h0=V((rng.uniform(-.39,.39)*r,rng.uniform(-.39,.39)*w,h))
            f0=rng.uniform(.316,.973)
            p.extend([centre+h0+(v-centre)*f0+rng.uniform(-.27,.31)*h*Z for v in p[:k]])
            fs=[tuple(range(k-1,-1,-1)),tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]
            q.put(p,fs,mat)
        q.bake('11 | Scree   •   '+mode,c,width=0,recalc=False)

def baton(c,p,q,name,bodydiam=23.5):
    p,q=V(p)*1000,V(q)*1000;d=unit(q-p);L=(q-p).length
    f=Forge()
    def tube(a,b,r,m):
        f.pin(p+L*a*d,p+L*b*d,r,m,32)
    tube(.0,1.,bodydiam*.485,cast)
    tube(.0,.602,bodydiam,black)
    tube(.012,.034,bodydiam*1.04,metal)
    tube(.027,.047,bodydiam*1.061,iron)
    tube(.125,.36,bodydiam*1.049,flank)
    tube(.38,.565,bodydiam*1.03,flank)
    tube(.59,.639,bodydiam*1.013,metal)
    tube(.641,.709,bodydiam*.745,black)
    tube(.709,.744,bodydiam*.666,iron)
    tube(.751,.876,bodydiam*.578,flank)
    tube(.879,.903,bodydiam*.579,black)
    tube(.965,1.,bodydiam*.59,black)
    for a in [.112,.131,.302,.335,.382,.542,.567,.577,.665,.674]:
        tube(a,a+.0024,(1.08 if a<.6 else .779)*bodydiam,cast)
    return f.bake(name,c,width=.44,segs=2)

def redress(o,a,b,t,u):
    # The set was dressed differently on the two reverse angles.
    # Fit the same rigid solid in each camera, with a hard position cut only at 1120.
    rot=(b-a).rotation_difference((u-t).normalized()).to_matrix()
    for f,r,p in [(1075,rot,t-rot@a),(1119,rot,t-rot@a),(1120,Matrix.Identity(3),O),(1150,Matrix.Identity(3),O)]:
        o.location=p;o.rotation_euler=r.to_euler()
        o.keyframe_insert(data_path='location',frame=f)
        o.keyframe_insert(data_path='rotation_euler',frame=f)
    for cur in o.animation_data.action.fcurves:
        for k in cur.keyframe_points:k.interpolation='CONSTANT'
def scattered(c,project):
    a,b=project(145,345,.026,'B'),project(457,428,.026,'B')
    q=baton(c,a,b,'20 | Carbon patrol stick',25)
    redress(q,a,b,project(688,425,.026),project(1045,479,.026))
    baton(c,project(332,322,.023,'B'),project(558,341,.023,'B'),'21 | Extension baton',25)
    a,b=project(489,367,.014,'B'),project(557,361,.014,'B')
    q=baton(c,a,b,'22 | Bent handgrip',15)
    redress(q,a,b,project(378,352,.014),project(528,361,.014))
    # Reverse angle stubs and an abandoned runner.
    q=Forge()
    def bar(a,b,r,m):
        q.pin(project(*a,r*.001)*1000,project(*b,r*.001)*1000,r,m,30)
    bar((259,252),(369,232),8.4,iron)
    bar((618,230),(776,222),14.9,flank)
    for a,b,r,m in [((593,256),(803,302),18,iron),((640,265),(702,282),20,cast),((693,287),(789,306),15,black)]:
        v=project(*a,r*.001)*1000;u=project(*b,r*.001)*1000
        q.beam(v,u,r*2.,r*1.55,m)
    q.bake('23 | Lost tools • reverse angle',c,width=.94,segs=2)
    q=Forge()
    # Broken aluminum frame beyond the cuff, from the S19 POV.
    base=project(86,270,0)*1000
    for dx,dy in [(-27,0),(25,5)]:
        a=base+V((dx,dy,9));b=base+V((dx-123,dy-17,325))
        q.beam(a,b,29,21,iron)
        q.beam(a+V((8,12,0)),b+V((8,12,0)),9,12,metal)
    a=base+V((-198,14,211));b=base+V((50,31,38))
    q.beam(a,b,34,27,cast)
    for i in range(8):
        q.bolt(a.lerp(b,(i+.5)/9)+V((0,18,0)),Y,4.2,2.,black,iron)
    hub=project(201,264,.049)*1000
    q.disk(hub,Y,79,52,iron);q.disk(hub+Y*41,Y,7,44,black)
    q.box(hub+V((26,44,-10)),(98,28,55),cast,R(z=-21))
    q.box(hub+V((13,61,-6)),(31,8,23),metal)
    q.disk(hub+V((12,68,-5)),Y,6,11.2,bronze)
    q.bake('24 | Fallen truss',c,width=1.45,segs=2)
    detail_truss(c,project)
    # Brass canister and a low equipment case.
    q=Forge()
    p=project(736,303,.062,'B')*1000
    q.pin(p,p+V((500,-340,8)),63,bronze)
    q.pin(p-V((19,-12,0)),p,68,cast)
    q.disk(p+V((495,-336,8)),V((.77,-.562,0)),25,67,metal)
    q.box((1630,7880,221),(836,587,430),iron)
    q.box((1630,7880,442),(852,605,46),cast)
    for x in [1310,1935]:
        q.box((x,7582,234),(42,26,416),metal)
        q.box((x,7565,374),(64,27,80),black)
    q.box((1630,7562,387),(168,23,49),flank)
    q.bake('25 | Case and vented canister',c,width=4.4)
def stairs(c):
    q=Forge()
    x=-1392;w=2260
    for i in range(16):
        h=(i+1)*175
        q.box((x,8660+i*310,h*.5),(w,309,h),slab)
        q.box((x,8506+i*310,h-14),(w+6,44,28),cement)
    q.box((x,14640,2650),(w,2790,300),slab)
    q.box((-2600,11220,1390),(173,5780,2770),mortar)
    q.box((-2611,11249,4270),(197,5860,3120),plaster)
    q.box((-221,10095,351),(94,3650,696),cast)
    q.box((-194,11720,1268),(125,3150,1810),mortar)
    q.beam((-199,8420,751),(-199,13530,3580),87,96,wood)
    q.beam((-2602,8396,788),(-2602,13537,3593),61,67,iron)
    for i in range(11):
        q.box((-200,8560+i*468,447+i*261),(45,57,720),iron)
    q.bake('30 | Main flight • sixteen cut stone treads',c,width=6,segs=2)
    q=Forge()
    rng=random.Random(32)
    for j in range(16):
        z=(j+1)*175
        for k in range(rng.randint(4,12)):
            left=j%3 or k%2
            p=V((x+(-1 if left else 1)*(w*.5-rng.uniform(66.,379.)),8518+j*310+rng.uniform(62.,207.),z+7.))
            q.box(p,(rng.uniform(22,157),rng.uniform(21,137),rng.uniform(16,64)),rng.choice([stone,ash,cement,mortar,plaster]),R(rng.uniform(-12,17),rng.uniform(-8,12),rng.uniform(-70,31)))
        for k in range(4):
            q.box((x+rng.uniform(-1021,909),8517+j*310+rng.uniform(17,59),z+1),(rng.uniform(71,236),rng.uniform(3,12),2),iron)
        q.box((-192,8513+j*310,z+288),(113,315,577),mortar)
        q.box((-187,8513+j*310,z+552),(124,319,51),iron)
    q.beam((-206,8396,691),(-206,13535,3598),108,64,iron)
    q.bake('30b | Ballast • stair coping and broken fragments',c,width=2.6,segs=2)
    q=Forge()
    for x0 in [-3560,3550]:
        q.box((x0,5530,2800),(127,6210,5516),plaster)
        for y0 in range(4300,8260,516):
            q.box((x0-88*(x0/abs(x0)),y0,3380),(37,29,5543),mortar)
    q.box((-3120,5650,2080),(163,327,4160),mortar)
    q.box((-2960,7590,2211),(203,517,4422),cast)
    q.bake('30c | Window splays and negative fill',c,width=3.2,segs=2)
    q=Forge()
    q.box((0,13000,5140),(8300,210,5930),mortar)
    q.box((-3279,13150,2075),(1730,427,5830),plaster)
    q.box((-245,12420,1090),(1390,179,2410),mortar)
    q.box((3010,12420,1090),(2560,179,2410),mortar)
    q.box((1020,12420,2277),(2420,194,243),mortar)
    q.box((3641,8220,2620),(330,8080,5320),plaster)
    q.box((-3660,8250,2510),(268,5770,5140),mortar)
    q.box((0,6840,6110),(11600,15000,255),plaster)
    q.bake('31 | Landing and upper shell',c,width=8,segs=2)
    q=Forge()
    for x,y in [(-2740,7370),(-4630,5410),(3020,8140),(3860,5045)]:
        q.box((x,y,2910),(484,500,5810),plaster)
        q.box((x,y,647),(508,527,1293),cast)
        q.box((x,y,1282),(566,589,87),iron)
        q.box((x,y,84),(616,637,156),iron)
        for j in range(7):
            q.box((x-173+j*56,y-251,2790),(19.,25.,5010),mortar)
        for j in range(5):
            q.box((x-196+j*91,y-269,627),(17.,15.,970),iron)
    q.bake('32 | Pier shafts and flutes',c,width=5.8,segs=2)
    q=Forge()
    def win(x,y,z,w,h,a):
        m=R(z=a)
        def box(v,size,mat):q.box(V((x,y,z))+m@V(v),size,mat,m)
        box((0,71,0),(w,29,h),sky)
        for i in [-1,1]:
            box((i*w*.5,0,0),(75,106,h+77),cast)
            box((0,0,i*h*.5),(w+53,116,74),cast)
        for k in range(1,4):box(((k/4-.5)*w,8,0),(24,71,h),iron)
        for k in range(1,6):box((0,8,(k/6-.5)*h),(w,72,23),iron)
    win(-926,12830,3915,1166,2793,0.)
    win(1110,12910,998,1466,2440,0.)
    win(3339,5771,2151,2650,4212,-90)
    win(-3340,6820,2011,1780,4268,90)
    q.bake('33 | Daylight • north glazing and landings',c,width=2.7,segs=2)
    q=Forge()
    # Broken bracing and winter window silhouettes.
    rng=random.Random(73)
    for left in [-1,1]:
        x=left*3036
        for j in range(6):
            y=4135+j*374
            p=V((x+rng.uniform(-189,136),y,124+rng.uniform(-14,116)))
            q.beam(p,p+V((rng.uniform(-944,375)*left,rng.uniform(150,1710),rng.uniform(116,778))),62,52,cast if j%2 else iron)
            q.beam(p,p+V((rng.uniform(-1080,652)*left,rng.uniform(-836,202),rng.uniform(31,326))),77,68,flank)
        for j in range(8):
            q.box((x-left*137,5402+j*172,229),(236,191,441+rng.uniform(-55,71)),black)
        for j in range(16):
            p=V((x-left*rng.uniform(35,585),rng.uniform(4710,6950),rng.uniform(76,186)))
            q.box(p,(rng.uniform(286,531),rng.uniform(338,902),rng.uniform(139,473)),[stone,cement,cast,flank,ash][j%5],R(x=rng.uniform(-24,24),y=rng.uniform(-26,21),z=rng.uniform(-64,87)))
    q.beam((-2396,4310,90),(-2971,5430,2816),113,108,flank)
    q.beam((-2516,4310,72),(-3151,5430,2840),35,39,cast)
    q.beam((1346,5661,181),(2981,4682,517),84,72,cast)
    q.beam((1948,5767,520),(2990,4753,617),63,55,iron)
    q.box((-3172,4903,315),(670,1082,672),black,R(y=6,z=19))
    q.box((2880,5290,324),(617,1699,641),flank,R(x=-6,z=7))
    for j in [0,1]:
        u=V((3230,4760+j*199,90));v=V((3120,6750+j*199,3180))
        q.beam(u,v,72,94,iron)
        for i in range(36):
            q.box(u.lerp(v,(i+.5)/36)-X*38,(21,43,45),black,R(x=-27))
    q.beam((3100,3968,1980),(3000,6744,861),73,63,cast)
    q.bake('34 | Bent steel supports',c,width=3)
    q=Forge()
    for x,y,z in [(-2070,8110,2692),(2303,8710,2732),(2337,11120,1107),(-3427,5356,1354)]:
        q.box((x,y,z),(159,105,289),bronze)
        q.box((x,y-60,z),(110,39,201),light)
        q.box((x,y-61,z+100),(155,74,33),cast)
        q.box((x,y-61,z-97),(154,71,27),cast)
        point('Atrium | Sconce',c,(x*.001,y*.001-.16,z*.001),9.,.17,(1.,.48,.192))
    q.bake('35 | Sconces',c,width=5.,segs=2)
def illumination(c,P):
    area('Day | Stair head',c,(-1.12,12.6,4.8),(-1.5,7.34,.32),337,2.7,(.65,.789,1.),2.4)
    area('Day | Lateral keys',c,(3.12,5.38,2.8),(.39,5.67,.39),306,3.56,(.661,.881,.944),2.7)
    area('Day | Reverse',c,(-3.16,4.87,3.2),(-.89,4.2,.7),171,2.3,(.611,.816,.95),3.5)
    area('Day | Portal',c,(1.0,11.9,1.4),(.7,6.33,.58),116,1.53,(.79,.963,1.),2.6)
    area('Day | Soft ceiling',c,(.03,2.7,4.3),(.25,.96,.0),69,4.8,(.671,.813,.952),2.8)
    area('Day | Silver kick',c,(-.52,1.17,.84),P,2.16,.76,(.549,.815,1.),.229)
    area('Day | Rubbed edge',c,(1.06,.504,.71),P,4.21,.974,(.896,.846,.651),.312)
    area('Day | Upper cuff reflection',c,(.41,1.76,.79),P,3.57,.876,(.756,.911,1.),.17)
    area('Day | West glass',c,(1.47,1.821,.413),P,3.07,.51,(.468,.821,.920),.275)
    area('Day | Stunt fill',c,(.42,3.26,2.5),(.7,6.4,1.31),4.9,1.25,(.61,.794,.859),1.35)
    area('Day | Rim',c,(.126,.032,.388),P,1.53,.359,(.612,.899,.935),.496)
    area('Day | Slope',c,(2.44,9.573,1.93),(1.42,12.4,1.446),28.4,1.736,(.53,.77,.841),1.11)
    area('Day | Streak',c,(2.991,3.911,1.33),(1.02,.98,0.),44.,1.521,(.681,.932,.901),.82)
    area('Day | High contrast',c,(2.22,7.364,1.82),(.63,6.4,1.15),153,1.013,(.449,.816,.958),1.36)
    area('Day | Shaft',c,(-1.26,9.052,3.29),(-1.97,11.8,1.48),86.,.85,(.74,.918,1.),2.45)
    for o in c.objects:
        if o.type!='LIGHT':continue
        n=o.name.split('| ')[-1]
        if n in ['Silver kick','Rubbed edge','Upper cuff reflection','West glass','Soft ceiling','Rim']:
            energy=o.data.energy
            weight={'Silver kick':.608,'Rubbed edge':.873,'Upper cuff reflection':.716,'West glass':2.42,'Soft ceiling':.174,'Rim':1.63}[n]
            for f,power in [(1075,energy),(1119,energy),(1120,energy*weight),(1150,energy*weight)]:
                o.data.energy=power;o.data.keyframe_insert(data_path='energy',frame=f)
    # S19 has a cool edge strip raking across the broken glass and warm glints on the wet slab.
    accents=[('Cold glass',(.19,.352,.33),(.269,.981,.05),15.48,1.37,(.623,.897,1.),.175),
             ('East edge',(.936,.795,.41),(.591,.953,.052),6.4,.63,(.58,.823,1.),.093),
             ('Glint',(.71,1.09,.637),(.424,1.16,.138),3.5,.344,(.78,.983,1.),.057),
             ('Side alley',(-.246,.892,.343),(-.176,1.03,.011),3.23,.235,(.441,.842,1.),.187),
             ('Back wash',(.42,-.847,1.731),(.093,-.016,.02),24.5,2.846,(.489,.88,.94),.718),
             ('Distant wash',(.26,-2.68,1.17),(.14,-1.69,.084),4.27,2.143,(.493,.723,.817),.764),
             ('Rear practical',(-.86,-1.45,.92),(-.27,-1.66,.037),1.8,.386,(.922,.435,.205),.372),
             ('Right edge',(-.29,.428,.52),(-.32,.035,.04),5.55,.611,(.327,.633,.714),.299),
             ('Lift',(-.524,.261,.31),(-.283,.584,.056),1.72,.29,(.659,.791,.919),.11),
             ('Tungsten',(-.484,.822,.291),(-.412,1.21,.073),2.16,.081,(1.,.346,.078),.533)]
    for n,pos,tgt,w,a,rgb,b in accents:
        o=area('Scan | '+n,c,pos,tgt,w,a,rgb,b)
        for f,power in [(1075,w),(1119,w),(1120,0.),(1150,0.)]:
            o.data.energy=power;o.data.keyframe_insert(data_path='energy',frame=f)
def stage(scene,project,center,rot):
    paint()
    a=col('02  /  Wet aggregate',scene.collection)
    deck(a);shards(a,center)
    scattered(col('03  /  Lost gear',scene.collection),project)
    stairs(col('04  /  Landing • north hall',scene.collection))
    illumination(col('05  /  Daylight',scene.collection),center)


def detail_truss(c,project):
    from insert import A_CAM
    # Project onto a pair of real depth planes in the collapsed frame.
    def p(x,y,dy=0.):
        v=project(x,y,0.)-A_CAM
        return 1000*(A_CAM+v*((.589+dy-A_CAM.y)/v.y))
    q=Forge()
    for start,end,w in [((-22,60),(103,219),31),((30,70),(79,162),14),((1,111),(53,264),44),((51,192),(117,132),23),((102,132),(192,170),31),((159,140),(184,44),19),((118,200),(24,300),14)]:
        a,b=p(*start),p(*end)
        q.beam(a,b,w,w*.81,iron);q.beam(a+14*Y,b+14*Y,w*.441,w*.416,metal)
        for j in range(8):
            q.box(a.lerp(b,(j+.25)/8)+Y*16,(w*.327,4.,w*.236),black,R(y=27))
    for z in [1,-1]:
        a=p(4,239+23*z,.033)
        q.beam(a,p(178,232+19*z,.033),16,18,cast)
    hub=p(168,166,.027)
    q.disk(hub,Y,37,27.4,iron,32);q.disk(hub+Y*22,Y,12,15.61,flank,32)
    q.bolt(hub+Y*29,Y,6.53,3.4,metal,cast)
    q.beam(hub,p(226,108,.031),16.,19.,iron)
    q.beam(hub,p(201,207,.03),19.,12.,flank)
    edge=project(297,157,.073)*1000;v=project(395,157,.073)*1000
    q.beam(edge,v,17.,11.,iron)
    q.beam(v,v-74*Z,17.,12.,cast)

    for j in range(19):
        q.disk(project(730+2.8*j,184,.0235)*1000,X,6.4,23.5 if j in (0,11,17) else 21.36,iron if j in [0,11,17] else flank)
    q.bake('24b | Ruptured struts • drillings',c,width=.7,segs=2)
    q=Forge()
    # Shallow storage bay beyond the fallen rail, cut open opposite the main landing.
    q.box((480,-2572,516),(6120,476,1060),flank)
    q.box((324,-2195,361),(760,346,728),black)
    q.box((881,-2186,326),(75,334,655),iron)
    q.box((391,-2178,653),(1083,354,48),iron)
    rng=random.Random(87)
    for i in range(44):
        x=rng.uniform(-1343,-131)
        y=rng.uniform(-2199,-1774)
        q.box((x,y,rng.uniform(15,84)),(rng.uniform(175,371),rng.uniform(33,83),rng.uniform(22,57)),rng.choice([wood,flank,cast,ash]),R(rng.uniform(-22,22),rng.uniform(-22,22),rng.uniform(-55,32)))
    q.bake('24d | Shuttered return bay',c,width=2.2,segs=2)
    q=Forge()
    for layer in range(5):
        path=[]
        for j in range(38):
            u=j/37.
            if layer:
                v=p(83+176*u,270+15*sin(2*pi*u+layer*1.77)+4*layer,.238+.028*cos(layer+u*5))
            else:
                v=p(65+188*u,91+117*u+84*(u**1.29)+25*sin(pi*3*u),.092+.055*sin(u*TAU))
            if path:q.pin(path[-1],v,4.2 if not layer else 3.1,black,8)
            path.append(v)
    q.bake('24c | Harness • five twisted cables',c,width=.0,recalc=False)
