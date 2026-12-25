"""The lunge, room and falling-sparks negative. No projective / movie / photo inputs."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Unit'))
from atelier import *
import dress as d,city,finish as paint,wall
import numpy as np
from math import exp
a=d.options()
data=json.loads((here/'stage.json').read_text())
allT={int(j):v for j,v in data['takes'].items()}
tag=a.cut or 'Collision'
shots={j:v for j,v in allT.items() if (j>=53)==(tag=='Rush')}
frames={r['frame']:r for r in data['data']}
first,last=min(q[0] for q in shots.values()),max(q[1] for q in shots.values())
s=d.scene(tag+'    /    The west rooms',first,last,-.171,.32)
s['Cinematography']='Gauntlet passages. Continuous frame numbering at 24/1.001. Rigs, particles, webbing and skyline are native CG.'
s.cycles.volume_step_rate=3.75;s.cycles.volume_max_steps=144
master=s.collection
camera=d.optics(s,d.folder('00    /    Tracks',master),shots,frames)
if tag=='Collision':
    camera[49].data.clip_start=2.96
    camera[51].data.clip_start=2.243
    camera[51].data.dof.use_dof=True;camera[51].data.dof.focus_distance=3.31;camera[51].data.dof.aperture_fstop=4.16
    live={0:[(2342,2389)],1:[(2342,2517)]}
else:
    live={0:[(2567,2666)],1:[(2606,2666)]}
    cam=camera[53];cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=6.5
    d.track(cam.data.dof.id_data,'dof.focus_distance',[2567,2575,2589,2605],[4.01,3.01,2.17,1.371])
if not a.no_cast:
    seq={'Jaw':[(2342,.66),(2352,.97),(2367,.56),(2389,.43),(2397,.31),(2405,.796),(2416,.36),(2423,.26),(2438,.567),(2449,.897),(2455,.23),(2467,.761),(2582,.42),(2624,.53),(2644,.926),(2654,.721),(2666,.433)],
         'Lids':[(2342,.67),(2352,.79),(2368,.324),(2408,.28),(2448,.427),(2452,.577),(2467,.29),(2606,.37),(2642,.17)],
         'Gaze':[(2342,-.2),(2368,-.21),(2389,.47),(2405,.53),(2418,-.28),(2456,.11),(2608,-.32),(2648,-.66),(2666,.439)],
         'Brow':[(2342,.612),(2456,.879),(2666,.714)]}
    device=[(2342,.7,.09,.11,.74,.921),(2351,.74,.21,.12,.751,.73),(2354,.34,.19,.22,.643,.62),(2367,.31,.12,.042,.472,.41),(2389,.211,.04,.041,.568,.187),(2567,.239,.26,.14,.616,.41),(2574,.466,.261,.11,.681,.691),(2584,.752,.331,.23,.791,.921),(2599,.961,.112,.18,.892,.826),(2605,.97,.159,.379,.923,.989),(2613,.912,.362,.224,.713,.981),(2631,.931,.252,.318,.763,.723),(2656,.991,.167,.182,.681,.837),(2666,.961,.23,.128,.76,1.)]
    rigs=d.actors(s,d.folder('01    /    Company',master),here/'motion.npz',live,[2390,2468,2567,2606],seq,device,live[0])
    for m in bpy.data.materials:
        if not m.name.startswith(('H  /  Moss','H  /  Sage','H  /  Tension','S  /  Midnight','S  /  Tailored','S  /  Crimson')) or not m.use_nodes:continue
        for q in m.node_tree.nodes:
            if q.type=='BUMP':
                q.inputs['Strength'].default_value=min(.82,q.inputs['Strength'].default_value*1.73)
                q.inputs['Distance'].default_value*=1.53
suits=paint.Inventory();kit=wall.Kit()
c=d.folder('02    /    West rooms',master);ex=d.folder('03    /    Hudson',master)
weather=d.folder('04    /    Daylight',master);effects=d.folder('05    /    Shear and silk',master)
city.base_world(s,.212,1.721,True)
def setlight():
    b=Batch('West room   /    footprint',c)
    b.box((0,-3.83,-.156),(18.3,17.466,.294),suits.aggregate[1])
    b.box((0,-1.83,-.892),(21.3,17.466,.294),suits.aggregate[2])
    for i in range(18):
        for j in range(15):
            b.box((-8.76+.983*i,3.17-1.063*j,-.033),(.979,1.058,.061),C([suits.idle,suits.idle,suits.tread,suits.aggregate[1]]))
    b.box((0,3.67,-.322),(18.,.746,.619),suits.portland)
    b.box((0,-4.46,5.076),(18.6,17.8,.413),suits.aggregate[1])
    b.box((0,-10.711,2.445),(18.02,.28,5.25),suits.dark)
    for xx in (-8.416,8.416):
        b.box((xx,-3.854,2.43),(.298,15.441,5.256),suits.teal)
    for x in [-7.6,-6.22,-5.2,-4.93,-4.831,4.821,4.92,5.276,6.32,7.6]:
        b.box((x,3.286,2.421),(.176,1.114,5.212),C([suits.teal,suits.aggregate[3],suits.iron]))
        b.box((x,2.723,2.431),(.059,.053,4.964),suits.silver)
    for y in [-10.345,-7.574,-5.143,-2.014,.94,3.412]:
        b.box((0.,y,4.863),(16.642,.347,.261),suits.iron)
        for xx in (-8.121,8.12):
            b.box((xx,y,2.348),(.402,.512,4.811),suits.patina)
    if tag=='Collision':
        city.light(weather,'Book    /    giant','AREA',(-2.617,-5.321,3.636),321.,(1.,.876,.789),(3.441,2.117),(.041,-.61,1.801))
        city.light(weather,'Ledge    /    edge','AREA',(1.817,.386,.653),86.,(.781,.928,1.),(1.31,.612),(.03,-1.,.56))
    for side in [-1,1]:
        p=4.923*side
        b.box((6.673*side,3.383,2.531),(3.49,.733,5.041),suits.portland)
        for _ in range(83):
            pos=Vector((p+U(-.269,.31),U(2.715,3.61),U(.071,4.97)))
            b.chip(pos,(U(.14,.721),U(.153,.616),U(.108,.61)),C(suits.grit),(R(),R(),R()),6)
    b.finish()
    b=Batch('Foyer   /   return mouldings',c,.0025)
    for i in range(-5,6):
        x=1.386*i
        b.box((x,-10.478,2.414),(1.29,.115,4.81),suits.teal if i%4 else suits.black)
        for u in [-.631,-.606,.606,.631]:
            b.box((x+u,-10.387,2.417),(.018,.192,4.85),suits.steel)
        for z in [.265,1.471,3.812,4.337]:b.box((x,-10.337,z),(1.297,.21,.03),suits.iron)
        if i%3==2:
            b.box((x,-10.221,2.387),(.271,.276,.526),suits.black)
            b.box((x,-10.064,2.428),(.146,.178,.354),suits.bulb)
            for z in (2.229,2.492,2.606):b.box((x,-9.953,z),(.188,.046,.026),suits.copper)
            city.light(weather,'Amber   /   cove','POINT',(x,-9.874,2.473),12.,(1.,.431,.157),.186)
    for x in [-3.461,3.938]:
        b.box((x,-8.81,2.41),(.57,.49,4.924),suits.patina)
        for i in range(9):b.box((x+.061*i-.237,-8.54,2.396),(.026,.081,4.826),suits.iron)
    b.finish()
    for i in range(38):
        x=U(-5.476,5.932);p=Vector((x,3.069,5.376))
        tip=p+Vector((U(-.81,.89),U(-.87,.88),U(-2.361,-.681)))
        cable('Shear   /   loose reinforcement',[p,p.lerp(tip,.381)+Vector((-.174,.113,.051)),p.lerp(tip,.786)+Vector((.063,.087,.046)),tip],U(.006,.029),C([suits.steel,suits.copper,suits.iron]),c)
    for side in [-1,1]:
        b=Batch('Masonry   /   pillow',c)
        for i in range(296):
            y=U(-9.739,3.871)
            x=U(1.67,5.242)*side
            radius=U(.079,.817)
            z=.136*abs(x)+U(-.34,.21)
            if tag=='Collision' and x<0:z*=.017;radius*=.255
            b.chip((x,y,z),(radius*1.656,radius,radius*.791),C(suits.grit),(U(-.45,.893),U(-.989,.869),R()*3),6)
        b.finish()
    paint.rubble(c,suits,'Marble dust   /   floor',4073,(-3.77,3.88),(-9.618,3.487),.296,z=.001,lo=.013,grain=2.13)
    paint.rubble(c,suits,'Breaking light   /   quartz',4861,(-2.34,2.46),(-7.47,3.51),.116,z=.003,lo=.008,grain=1.64,glass=True)
    paint.rubble(c,suits,'Chippings   /   macro',2136,(-1.31,1.94),(-2.722,.017),.043,z=.002,lo=.005)
    city.district(ex,frames[2630 if tag=='Rush' else 2418],levels=[(114,4,2.493,486.,.836),(121,7.,5.312,353.,.713),(126,9.,7.34,263.,.682),(142,18.,9.823,178.,.486),(175,22.,14.273,114.,.33),(214,42.,24.12,87.,.146)],x0=-256,x1=866,energy=.682,street=True)
    city.light(weather,'Rim   /   West sun','SUN',(-6.411,7.631,3.114),3.16,(.936,.99,1.),9.7,(.61,-.134,.314))
    city.light(weather,'Light box   /   west','AREA',(-2.817,4.288,3.219),1323.,(.687,.863,.958),(6.349,3.116),(.724,-1.18,1.317))
    city.light(weather,'Bounce   /   right','AREA',(5.612,-1.163,2.536),134.,(.497,.676,.747),3.016,(.21,-1.18,1.619))
    city.light(weather,'Wrap   /   silver','AREA',(-4.407,-4.41,3.079),113.,(.489,.762,.874),(2.478,4.169),(.147,-.883,1.914))
    city.light(weather,'Floor light   /   left','AREA',(-2.516,1.337,.642),186.,(.641,.866,.979),(2.755,.641),(-.162,-1.684,.178))
    city.light(weather,'Breach   /   reflection','AREA',(-.419,-5.359,3.311),51.,(.657,.876,.958),4.772,(.16,-7.15,1.221))
    if not a.no_air:
        for i in range(6):
            p=Vector((U(-5.048,4.173),U(-3.48,2.714),U(.118,1.816)))
            ob=city.wind(effects,'Air   /   %02d'%i,p,(5.852,6.232,4.633),(.418,.526,.574),U(.108,.231) if tag=='Collision' else U(.176,.367),U(-.37,.49),.024,3.134)
            for f in (first,first+(last-first)//2,last):
                dt=(f-first)/24.
                ob.location=p+Vector((.262*cos(i),-.428,.097*sin(i*.771)))*dt;d.k(ob,'location',f)
def tension(j,start,end):
    col=d.location(f'S{j}    /    Strain',effects,[(start,end)])
    roots=[('chest',(-2.63,4.021,-.18)),('boot',(.813,4.88,.13)),('boot',(-.551,5.271,-.131)),('wrist',(-.361,5.38,-.443)),('heel',(1.66,5.232,-.411))]
    if j==51:roots=[('boot',(-1.254,4.611,1.121)),('heel',(-.911,4.73,.771))]
    fil=glow('Silver tension   /   '+str(j),(.81,.89,.96),.987 if j!=51 else .561)
    for key,p in roots:
        for i in range(4):
            curve=bpy.data.curves.new('Spun strand','CURVE');curve.dimensions='3D';curve.bevel_depth=U(.0012,.0043)
            curve.resolution_u=3;curve.bevel_resolution=1;curve.materials.append(fil if i==0 else suits.clear)
            spline=curve.splines.new('POLY');spline.points.add(10)
            shift=Vector((U(-.08,.092),U(-.121,.112),U(-.046,.068)))
            fs=list(range(start,end+1,2))
            if fs[-1]!=end:fs.append(end)
            for n,pt in enumerate(spline.points):
                u=n/10;path=[]
                for f in fs:
                    r=Vector(frames[f][key])+shift;v=r.lerp(Vector(p),u)
                    v.z+=.004*sin(n*1.63+f*.814+i)*sin(u*pi);v.x+=.016*sin(8*u+i)*sin(pi*u)
                    path.append((*v,1.))
                pt.radius=1.-.581*u
                d.channels(curve,pt.path_from_id('co'),fs,path)
            obj('Web    /    '+key,curve,col)
    if j==51:
        for key in ['boot','heel']:
            for v in range(4):
                ctl=obj('Binding   /   '+key,None,col)
                for f in range(start,end+1):
                    ctl.location=frames[f][key];d.k(ctl,'location',f)
                pts=[(.137*cos(q*.31),.174*sin(q*.31),.017+.074*v+.015*sin(q*.582+v)) for q in range(27)]
                strand=cable('Winding   /   '+key,pts,U(.0017,.0034),fil,col,True,.38);strand.parent=ctl
def land(j):
    col=d.location('Shatter   /   take '+str(j),effects,[(2342,2389)])
    for i in range(167):
        size=U(.126,.684) if i<=33 else U(.034,.183)
        b=Batch('Pavement   /   #'+str(i+1),col)
        if i%5:
            b.chip((0.,0.,0.),(size*1.77,size*1.011,size),C(suits.grit),(R(),R(),R()),6)
        else:
            b.box((0.,0.,0.),(size*.87,size*.211,size*1.62),C(suits.grit))
            b.box((0.,-.124*size,0.),(.74*size,.063*size,.892*size),suits.steel)
        ob=b.finish()
        f0=U(2340.,2349.);root=Vector((U(-2.061,2.677),U(2.241,4.39),U(.261,4.71)))
        vel=Vector((U(-3.743,2.11),U(-12.691,-4.59),U(-5.931,2.17)))
        spin=Vector((U(-2.,4.),U(-6.,6.),U(-3.,4.)))
        for f in range(2338,2392,3):
            t=max(0.,(f-f0)/24.)
            u=root+t*vel-Vector((0.,0.,4.906*t*t))
            if u.z<size*.312:
                u.z=size*.312+abs(sin(14*t))*min(.231,.121*abs(u.z-size*.312))*exp(-2.7*t)
                u.y+=t*t*1.523
            ob.location=u;ob.rotation_euler=spin*t;d.k(ob,'location',f);d.k(ob,'rotation_euler',f)
    flare=glow('Friction   /   magnesium',(1.,.457,.114),14.)
    for k in range(26):
        b=Batch('Friction   /   '+str(k),col)
        for i in range(23):
            pt=Vector((U(-.341,.336),U(-.73,.58),U(-.49,.29)))
            b.pole(pt,pt+Vector((U(-.051,.021),-.078,.052)),.004,.001,flare,4)
        ob=b.finish();hit=I(2350,2358);d.live(ob,[(hit,hit+6)])
        for f in [hit,hit+8]:
            ob.location=Vector((0,-1.977,.238))+Vector((U(-.37,.411),U(-.42,.471),U(.07,.38)))*(f-hit)
            d.k(ob,'location',f)
    beam=city.light(col,'Flare   /   concrete','POINT',(-.341,-1.382,.782),0.,(1.,.457,.14),.51)
    d.track(beam.data,'energy',[2349,2353,2354,2358,2362],[0.,731.,906.,72.,0.])
    if not a.no_air:
        for i in range(4):
            ob=city.wind(col,'Plaster   /   cloud'+str(i),(U(-1.494,1.61),U(-1.739,2.288),1.133),(5.26,5.812,3.447),(.401,.483,.498),.121,.416,.025,4.34)
            d.keys(ob,'scale',[(2341,.417,.316,.619),(2354,1.,1.,1.),(2388,1.48,1.51,1.19)])
def electric(early):
    col=d.location('Power up    /    close' if early else 'Power up    /    recoil',effects,live[0])
    light=city.light(col,'GX   /   light on fingers','POINT',(0.,0.,0.),18.,(.031,.838,1.),.174)
    energy=([(2342,94.),(2349,71.),(2356,126.),(2366,61.),(2389,19.)] if early else [(2567,6.),(2576,18.),(2581,21.),(2593,12.),(2606,39.),(2616,57.),(2632,24.),(2651,14.),(2666,14.)])
    d.track(light.data,'energy',[f for f,_ in energy],[e for _,e in energy])
    bolt=glow('Arc   /   cyan',(.266,.933,.962),6.41)
    ctrl=obj('GX    /    corona',None,col);fs=list(range(live[0][0][0],live[0][0][1]+1))
    for ob in [ctrl,light]:d.channels(ob,'location',fs,[frames[f]['chip'] for f in fs],cuts=[2606])
    for i in range(10):
        theta=U(-pi,pi)
        chain=[Vector((.091*cos(theta+.34*p),.072+.033*sin(theta*2+p),.102*sin(theta+.34*p)))+Vector((U(-.017,.017),U(-.017,.017),U(-.017,.017))) for p in range(7)]
        ob=cable('Arc    /    '+str(i),chain,U(.0017,.0049),bolt,col,False,.16);ob.parent=ctrl
        for f in fs[::2]:
            size=U(.16,1.342);ob.scale=(size,)*3;ob.rotation_euler.y=.13*(f-first)+i*.3
            d.k(ob,'scale',f);d.k(ob,'rotation_euler',f)
setlight()
if not a.no_fx:
    for j,(x,y,label) in shots.items():
        if j in (49,50,51,54):tension(j,x,y)
        if j==49:land(j)
    electric(tag=='Collision')
d.glowstage(s,.931,.467,2.161)
hero,fs=(2454,[2454,2381,2354,2413,2490]) if tag=='Collision' else (2602,[2602,2578,2617,2632,2656])
d.publish(s,a,here.parent/(tag+'.blend'),hero,fs)
