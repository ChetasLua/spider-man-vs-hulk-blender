"""Modeled ceiling, source-angle breach, support stone, roof rails, conduits and broken pier."""
from shot import *
from quarry import Scree,stone
import tendon
def palette(c):
    return [stone(k,c,tone) for k,tone in [
       ('Penthouse | wet cement',(.053,.061,.072)),('Penthouse | mortar',(.137,.139,.144)),
       ('Penthouse | chalk',(.21,.211,.226)),('Penthouse | smoked ceramic',(.045,.051,.057)),
       ('Penthouse | powder',(.082,.088,.097)),('Penthouse | yellowed plaster',(.16,.115,.081))]]
def pocket(c,mats,rng):
    # Match the incoming and outgoing actors' supporting slope.
    contour=[(-.68,-.54),(-.19,-.526),(.14,-.389),(.291,-.271),(.356,-.201),(.488,-.042),
             (.562,.094),(.698,.293),(.699,.484),(.548,.595),(.311,.637),(-.483,.562),(-.649,.407)]
    v=[];f=[];n=len(contour)
    for j in range(2):
        for i,(x,y) in enumerate(contour):
            z=.55+.412*(x-.372)
            v.append((x,y,z-.218 if j==0 else z))
    f.extend([tuple(reversed(range(n))),tuple(range(n,n+n))])
    for j in range(n):f.append((j,(j+1)%n,n+(j+1)%n,j+n))
    o=mesh(c,'Rubble | receiving wedge',v,f,mats[3],False)
    b=o.modifiers.new('Split perimeter','BEVEL');b.width=.017;b.segments=2
    o['Support']='z = .55 + .412*(x − .372) • Z up / city −X'
    props=Scree(mats,rng)
    props.block((-1.114,.114,-.283),(5.192,6.636,.477),(0.,0.,0.),3,.041,4)
    for j in range(173):
        x=rng.uniform(-2.388,.366);y=rng.uniform(-1.241,1.343)
        if -.462<y<.55 and x>-.62:continue
        u=rng.uniform(.069,.327)
        z=rng.uniform(-.046,.041)
        if y<-.201 and x<-.55:z+=.098
        props.block((x,y,z),(u,u*rng.uniform(.529,1.133),u*rng.uniform(.37,1.11)),rng.uniform(-57.,57.,3),
            int(rng.integers(0,5)),.19,3)
    for j in range(19):
        x=rng.uniform(-.822,-.589);y=rng.uniform(-1.334,-.529)
        u=rng.uniform(.026,.178)
        props.block((x,y,.168+u*.241),(u*1.831,u*1.212,u),rng.uniform(-57,57,3),int(rng.integers(0,5)),.166,2)
    # Collapsed sill occluding the low corner of the shot. Keep others' stage RNG independent.
    cap_rng=np.random.default_rng(2284)
    sill=Scree(mats,cap_rng)
    for x in np.arange(-20.,981.,26.):
        if 482.<x<657.:continue
        y=(469. if x<367. else 493.)+cap_rng.uniform(-18.,12.)
        d=cap_rng.uniform(1.56,2.11)
        h=cap_rng.uniform(.091,.237)
        sill.block(CUE[2829].p(x,y,d),(h*1.17,h*.91,h),cap_rng.uniform(-44,44,3),int(cap_rng.choice([0,3,3,3,4])),.21,3)
    sill.build('Floor | crumpled window sill',c)
    group=props.build('Floor | broken footings',c)
    return [o,group]
def dress(sc):
    rng=np.random.default_rng(846116)
    c=col(sc,'03   /   Support and tower')
    stoneware=palette(c);shell=pocket(c,stoneware,rng)
    dark=g.material('Framing | charred channel',(.019,.028,.034),.317,.641,1.14,.00041,939.)
    metal=g.material('Framing | oxide',(.072,.048,.042),.686,.426,.762,.00057,594.)
    rubber=g.material('Framing | hanging lead',(.008,.011,.011),.031,.539,.759,.00019,641.)
    rim=g.material('Framing | ash white',(.177,.213,.227),.401,.514,.748,.00029,378.)
    q=g.Forge()
    # Outer edges of the opening, 3.40 m soffit shared with the main stage.
    q.box((-2735,420,3431),(128,6411,147),dark)
    q.box((-2801,420,3483),(12,6401,112),rim)
    for x in np.arange(-2.641,1.298,.46):
        # Leave a real hole for the detachable section.
        inner=-1.731<x<-.271
        for y,w in ([(-2.397,1.876),(2.216,2.854)] if inner else [(.075,6.79)]):
            q.box((1000*x,1000*y,3454),(56,1000*w,112),dark)
            q.box((1000*x,1000*y,3393),(86,1000*w,9.4),metal)
    for y in np.arange(-3.27,3.784,.642):
        inner=-1.49<y<.919
        for x,w in ([(-2.27,.697),(.5,1.416)] if inner else [(-.719,3.964)]):
            q.box((1000*x,1000*y,3461),(w*1000.,46,93),dark)
            q.box((1000*x,1000*y,3407),(w*1000.,68,14.),metal)
    frame=q.bake('Penthouse | perimeter and coffer rails',c,width=2.35,segs=2)
    plenum=Scree(stoneware,rng)
    for i,x in enumerate(np.arange(-2.485,1.274,.46)):
        for j,y in enumerate(np.arange(-3.11,3.711,.642)):
            if -1.825<=x<=-.202 and -1.543<y<1.01:continue
            plenum.block((x,y,3.561),(.48,.657,.162),rng.uniform(-1.31,1.31,3),
                5 if j>7 else (3 if j%3 else 0),.057,3)
    for j in range(134):
        x=rng.uniform(-2.731,.613);y=rng.uniform(.917,3.57)
        w=rng.uniform(.047,.311)
        plenum.block((x,y,rng.uniform(3.387,3.547)),(w,w*rng.uniform(.45,1.792),w*rng.uniform(.171,.793)),
            rng.uniform(-36.,32.,3),int(rng.integers(0,6)),.193,3)
    concrete=plenum.build('Penthouse | interrupted return',c)
    pier=Scree(stoneware,rng)
    # A distant wall buttress seen above the raised head and the chipped jamb nearer the lens.
    for x,y,depth,width,z,angle,j in [
      (-2.91,2.267,.751,.657,1.703,0.,0),(-2.594,2.461,.261,.754,1.661,0.,1),
      (-2.387,3.201,.364,1.431,1.668,0.,3),(-1.498,3.118,1.373,.439,1.655,0.,4),
      (-2.519,1.926,.323,.234,2.813,-11.,1),(-2.135,3.17,.471,.417,1.45,16.,1)]:
        height=3.308 if z<2. else 1.067
        pier.block((x,y,z),(depth,width,height),(angle,0.,3.),j,.113,4)
    for j in range(94):
        x=rng.uniform(-2.861,-2.61);y=rng.uniform(1.919,2.331);z=rng.uniform(.134,3.314)
        w=rng.uniform(.047,.267)
        pier.block((x,y,z),(w,w*1.301,w*rng.uniform(.432,1.438)),rng.uniform(-31.,23.,3),
            int(rng.integers(0,5)),.172,3)
    walls=pier.build('Pier | fractured precast columns',c,.0018)
    rail=g.Forge()
    ref=CUE[2829]
    for x0,y0,d0,x1,y1,d1,w,h in [
        (819,496,1.621,925,182,1.739,78,64),(904,514,1.69,1007,195,1.84,53,51),
        (472,477,1.661,931,403,1.731,64,46),(-118,404,3.52,147,361,3.63,41,36),
        (64,374,3.588,93,499,3.531,36,31),(-129,433,3.322,170,417,3.346,35,38)]:
        a=ref.p(x0,y0,d0)*1000.;b=ref.p(x1,y1,d1)*1000.
        rail.beam(a,b,w,h,dark)
        rail.beam(a+X*(w*.471),b+X*(w*.471),w*.071,h*1.068,metal)
    splinters=rail.bake('Frame | broken window struts',c,width=2.1,segs=2)
    wiring=g.Forge()
    # Shaped U loops pin both ends to the soffit, with some exposed copper.
    for j in range(47):
        x=rng.uniform(-2.811,-2.19)
        y=rng.uniform(-.29,2.431) if j>=5 else rng.uniform(-3.018,-2.637)
        a=V((x,y,3.468));d=V((rng.uniform(.17,.681),rng.uniform(-.64,.54),-.041))
        amp=rng.uniform(.269,.787)
        for k in range(25):
            t=k/24.;p=a+d*t-Z*(amp*math.sin(math.pi*t)**.783)
            p.x+=.027*math.sin(7.166*t+j)
            p.y+=.007*math.cos(11.*t+j)
            if k:wiring.pin(old*1000.,p*1000.,rng.uniform(3.5,6.2),rubber if j%5 else metal,7)
            old=p
    for j in range(19):
        x,y,z=rng.uniform(-2.871,-2.41),rng.uniform(1.86,2.091),rng.uniform(.981,3.21)
        a=V((x,y,z))*1000.;b=a+V((rng.uniform(-57,184),rng.uniform(-231,-69),rng.uniform(-121,217)))
        wiring.pin(a,b,5.7,metal,7)
    wires=wiring.bake('Fascia | conduit, rebar, hanging power',c,width=0.,recalc=False)
    print('SET',sum(o['Pieces'] for o in (concrete,walls,shell[1])),flush=True)
    return shell,[concrete,frame],[walls]
def coat(sc,joists,pier,control):
    finish.calibrate(sc,joists,[(2841,SRC/'Joists2841.png',(0,69,960,449),.756,1.)],control,'Canopy',base=True)
    finish.calibrate(sc,pier,[(2829,SRC/'Pier2829.png',(593,107,960,470),.787,1.)],control,'Exposed wall',base=True)
def light(sc):
    c=col(sc,'07   /   Air and window spill')
    w=bpy.data.worlds.new('Window | mist');sc.world=w;w.use_nodes=True
    t=w.node_tree;n=t.nodes;n.clear();lk=t.links.new
    def N(kind,x,y):o=n.new('ShaderNode'+kind);o.location=(x,y);return o
    tc=N('TexCoord',-1696,181)
    scale=N('VectorMath',-1453,5);scale.operation='MULTIPLY';scale.inputs[1].default_value=(1.057,1.32,2.62)
    lk(tc.outputs['Generated'],scale.inputs[0])
    noise=N('TexNoise',-1221,54);noise.inputs['Scale'].default_value=1.07;noise.inputs['Detail'].default_value=3.84
    lk(scale.outputs[0],noise.inputs[0])
    sep=N('SeparateXYZ',-1240,331);lk(tc.outputs['Generated'],sep.inputs[0])
    amt=N('Math',-988,199);amt.operation='MULTIPLY_ADD';amt.inputs[1].default_value=-.247
    lk(noise.outputs[0],amt.inputs[0]);lk(sep.outputs['Z'],amt.inputs[2])
    v=N('Math',-806,191);v.operation='MULTIPLY_ADD';v.inputs[1].default_value=.24
    lk(sep.outputs['Y'],v.inputs[0]);lk(amt.outputs[0],v.inputs[2])
    cr=N('ValToRGB',-567,264)
    ramp=cr.color_ramp;ramp.interpolation='EASE'
    ramp.elements[0].position=.011;ramp.elements[0].color=(.911,.984,.872,1.)
    ramp.elements[1].position=.84;ramp.elements[1].color=(.186,.397,.472,1.)
    ramp.elements.new(.37).color=(.567,.739,.742,1.);lk(v.outputs[0],cr.inputs[0])
    ray=N('LightPath',-544,-92)
    power=N('Math',-161,-34);power.operation='MULTIPLY_ADD';power.inputs[1].default_value=.938;power.inputs[2].default_value=.056
    lk(ray.outputs['Is Camera Ray'],power.inputs[0])
    bg=N('Background',47,181);lk(cr.outputs[0],bg.inputs[0]);lk(power.outputs[0],bg.inputs[1])
    out=N('OutputWorld',325,173);lk(bg.outputs[0],out.inputs[0])
    for tag,point,aim,p,size,tint in [
        ('Sun rim',(-5.396,-2.59,3.917),(-1.94,.015,2.221),322.,2.454,(.837,.971,.939)),
        ('Open sky',(-4.814,2.314,2.791),(-2.,.0,2.167),125.,2.782,(.409,.629,.713)),
        ('Floor bounce',(-.496,-1.77,.653),(-1.673,.0,2.574),29.,2.79,(.417,.612,.751)),
        ('Sensor fill',(1.901,-.687,1.84),(-2.31,.0,1.78),31.1,3.976,(.459,.606,.733))]:
        g.area('Window | '+tag,c,point,aim,p,size,tint)

