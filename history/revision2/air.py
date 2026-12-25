"""Hand-animated aerial unit: foreground rotation and freely thrown relay, two-subject
optical solve, arrest and rear three-quarter reversal. No camera textures or projections.
"""
from math import radians, sin, cos, sqrt, pi
from mathutils import Matrix,Quaternion,Vector
from movement import R, V, X, Y, Z, unit, planar, ease, rail, beat, Tracks, Rig, Camera, find_cast
import bpy
def axis_frame(up,toward):
    z=unit(up);x=unit(z.cross(toward));y=z.cross(x)
    return Matrix((x,y,z)).transposed().to_quaternion()
def dual(A,B,d,u,v,p,t,L,roll):
    # A & B on the same sensor, while keeping the source focal plane thickness.
    ray1=V((u-240)/L,(100.5-v)/L,-1);ray2=V((p-240)/L,(100.5-t)/L,-1)
    x=ray1*d;D=B-A;g=ray2.dot(x)
    z=(g+sqrt(max(0.,g*g-ray2.length_squared*(x.length_squared-D.length_squared))))/ray2.length_squared
    y=ray2*z
    w=unit(D);s=unit(y-x)
    T=Matrix((w,planar(Z,w),w.cross(planar(Z,w)))).transposed()
    C=Matrix((s,planar(Y,s),s.cross(planar(Y,s))))
    q=Quaternion(w,radians(roll))@(T@C).to_quaternion()
    return A-q@x,q
def focus(c,d,ap=12.5):
    dof=c.ob.data.dof;dof.focus_object=None;dof.use_dof=True;dof.aperture_fstop=ap
    c.d.push('dof.focus_distance',c.f,(d,),(dof.focus_distance,))
def stage(s,f,h,c,fx,rec):
    # The acceleration of the fall and real separation to the wall are retained.
    anchor=s.skull();other=h.skull()
    u,v,d,hu,hv,phi,pitch,twist,roll,lens=rail(f,[
        (1392,98,38,1.77,323,41,127,.15,-18,1.4,47),
        (1398,105,123,1.97,338,44,219,.51,-7,2.1,47),
        (1407,145,173,2.22,343,48,271,.21,13,2.8,47),
        (1418,176,184,2.14,356,50,287,.12,27,3.3,46),
        (1432,172,161,2.17,361,63,293,.04,24,3.9,45.5),
        (1443,179,131,2.21,365,66,309,.13,14,4.3,45.5),
        (1453,188,109,2.24,363,71,321,.09,11,4.3,45.5),
        (1466,195,101,2.163,375,72,330,.02,6,4.2,45.5),
        (1476,202,96,2.19,380,60,337,-.03,7,4.7,45.2),
        (1486,209,84,2.10,389,59,340,-.06,-6,5.2,45.7),
        (1498,252,61,1.78,387,55,363,-.01,-26,4.2,44),
        (1506,305,62,1.59,335,94,393,.17,-14,2.,40),
        (1512,173,76,1.12,294,103,404,.43,-12,0.,38),
        (1516,-96,108,1.19,289,138,427,.26,12,-3.,35)])
    L=480*lens/c.width
    cam,q=dual(anchor,other,d,u,v,hu,hv,L,roll)
    c.write(cam,q,lens);focus(c,d,10.9)
    def point(x,y,z):
        return cam+q@V((x-240)*z/L,(100.5-y)*z/L,-z)
    def bodyaxis(angle,k):return axis_frame(V(cos(radians(angle)),sin(radians(angle)),pitch+k),V(0,0,1))
    thorax=q@bodyaxis(phi,.0)@Quaternion(Z,radians(twist+27*beat(f,1408,1421,1488,1509)))
    hips=q@bodyaxis(phi-14.,-.135)@Quaternion(Z,radians(twist+8.))
    # Look across the front of the mask at the flying mechanism. Let the
    # lenses find it several frames before the extended wrist crosses it.
    mask=q@bodyaxis(phi+8,0)@Quaternion(Z,radians(14*beat(f,1427,1457,1487,1506)))@Quaternion(X,radians(4))
    s.body(None,hips,thorax,mask);s.move(anchor-s.skull())
    # Articulated legs preserve the cylinder of the tumble.
    root=s.at('Pelvis');rush=beat(f,1480,1498,1505,1514)
    for side in (-1,1):
        offset=V(side*(.289+.122*sin(f*.094)),-.34+.54*rush,-.79+.17*side)
        s.ik(side,True,root+hips@offset,root+hips@V(.491*side,-.77,-.377),rebuild=True)
    # Two wrist arcs. Radius limited by actual upper/lower arm rest lengths.
    wx,wy,b=rail(f,[(1392,211,12,.14),(1400,6,176,.21),(1412,164,131,.36),(1419,178,92,.37),(1431,195,56,.31),(1443,145,83,.18),(1453,126,116,.35),(1466,119,165,.378),(1477,147,156,.383),(1486,196,169,.309),(1497,193,108,.156),(1507,188,88,.201),(1516,98,211,.14)])
    ex,ey=rail(f,[(1392,220,14),(1406,50,209),(1428,58,168),(1441,78,144),(1457,14,144),(1467,37,132),(1486,97,144),(1516,60,183)])
    s.ik(1,False,point(wx,wy,d-b),point(ex,ey,d-.126),rebuild=True)
    ax,ay=rail(f,[(1392,1,-1),(1403,-1,-.43),(1418,.51,1.),(1432,.79,.57),(1442,.23,.75),(1453,.91,.55),(1466,.63,-.783),(1477,.1,-1),(1486,.84,.51),(1503,-.33,.86),(1516,-.66,.46)])
    s.wrist(1,q@V(ax,ay,.48),q@V(-.25,-.34,-1.))
    s.fingers(1,(.107,.093,.127,.174,.183),16.)
    s.fingers(1,(.621,.897,.936,.923,.782),4.,beat(f,1421,1431,1445,1458))
    s.fingers(1,(.065,.78,.805,.129,.26),10.,beat(f,1457,1466,1478,1486))
    dx,dy=rail(f,[(1392,189,-52),(1400,159,23),(1411,166,47),(1420,98,56),(1435,69,56),(1453,127,32),(1466,126,17),(1482,137,14),(1497,131,31),(1506,167,84),(1516,19,80)])
    s.ik(-1,False,point(dx,dy,d+.212),point(dx-33,dy-91,d+.456),rebuild=True)
    s.wrist(-1,q@V(-.149,.18,-.37),q@V(1.,0.,.4))
    if 1431<=f<=1493:
        x,y,r=rail(f,[(1431,234,32,3.12),(1443,244,42,2.42),(1453,218,37,1.76),(1466,261,39,1.02),(1476,274,78,.752),(1486,289,53,.88),(1493,279,9,1.39)])
        relay=point(x,y,r*d)
        fx['relay'][f]=relay;fx['cam'][f]=q
        fx['catch'][f]=(s.end('Hand.L'),relay)
    reach=beat(f,1391,1395,1402,1418)
    grab=beat(f,1457,1470,1485,1503)
    # The giant is held on a single granite grip, his torso squaring to the lens.
    a=h.skull();old=h.at('Hand.L')
    yaw=-7.+13*sin((f-1392)*.051);w=R(yaw,7.-9*reach,3.+4.*grab)
    h.body(None,R(yaw-3,2.,-8.),w,R(yaw-6.,-7.+14*grab,8.))
    h.move(a-h.skull())
    target=V(.711,-.184,2.243)
    h.ik(1,False,target,h.at('UpperArm.L')+V(.73,.118,.33),rebuild=True)
    h.wrist(1,V(-.211,.213,1.),-Y)
    h.fingers(1,(.294,.19,.21,.262,.263),9.)
    base=h.at('Pelvis')
    foot=h.at('Thigh.L');h.ik(1,True,base+V(.48,.295,-.91+.226*grab),foot+V(.39,-.72,-.215),rebuild=True)
    h.ik(-1,True,base+V(-.513,.38,-1.15),base+V(-.35,-.67,-.42),rebuild=True)
    hp=h.at('UpperArm.R')
    hand=hp+q@V(-.16-.65*reach+.81*grab,-.81+.45*reach+.572*grab,.263+.32*reach+.226*grab)
    h.ik(-1,False,hand,hp+q@V(-.53,-.67,.074),rebuild=True)
    h.wrist(-1,q@V(-.3,-.44+grab*.52,.42),q@V(0,1.,-.3))
    h.fingers(-1,(.66,.875,.914,.92,.913),2.)
    h.fingers(-1,(.13,.11,.21,.32,.35),12.,reach)
    if f in (1392,1409,1431,1466,1486,1505):
        rec['positions'].append((f,[round(t,3) for t in cam],[round(t,2) for t in c.uv(s.skull())],[round(t,2) for t in c.uv(h.skull())]))
    h.write();s.write()
def other(f,s,h,c,fx,rec):
    if 1517<=f<=1563:
        u,v,d,roll=rail(f,[(1517,241,105,1.61,151),(1522,267,106,2.45,146),(1530,239,109,3.36,143),(1541,200,100,4.53,138),(1552,238,99,6.92,132),(1563,217,107,8.98,127)])
        target=s.at('Pelvis').lerp(s.skull(),.203)
        q=Quaternion(Z,radians(roll))@Quaternion(X,radians(2))@Quaternion(Y,radians(6))
        lens=31.2; p=target-q@V((u-240)*d*c.width/(480*lens),(100.5-v)*d*c.width/(480*lens),-d)
        c.write(p,q,lens);focus(c,d,16.)
        angle,yaw=rail(f,[(1517,7.,180.),(1525,-45.,183.),(1534,-132.,192.),(1544,-252.,307.),(1554,-301.,370.),(1563,-295.,427.)])
        bq=q@axis_frame(V(cos(radians(angle)),sin(radians(angle)),.371),Z)
        chest=bq@Quaternion(Z,radians(yaw))
        s.body(s.at('Pelvis'),chest@R(13,-13,-16),chest,chest@R(-12,17,7))
        for sd in (-1,1):
            root=s.at('Pelvis');s.ik(sd,True,root+chest@V(.348*sd,-.224,-.67-.225*sd),root+chest@V(.36*sd,-.571,-.44),rebuild=True)
        s.ik(-1,False,s.at('UpperArm.R')+q@V(-.483,.277,.098),s.at('UpperArm.R')+q@V(-.417,-.285,-.061),rebuild=True)
        s.write()
        if f>=1524:
            # Silk originates at the web shooter and carries the angular
            # momentum into the next shot. Spider reaches with the bare hand.
            arm=s.at('UpperArm.L')
            send=arm+q@V(.534,.13,-.134);s.ik(1,False,send,arm+q@V(.33,.46,-.113),ease(f,1521,1531))
            s.wrist(1,q@V(1.,.214,-.33),q@V(0.,1.,0.))
            s.fingers(1,(.071,.875,.849,.117,.214),12.)
            fx['arrest'][f]=(s.end('Hand.L'),V(-2.,-.163,2.71))
            s.write()
    if 1564<=f<=1600:
        # Cross to the trailing side of the giant, keeping one shoulder just outside frame.
        t=ease(f,1564,1596);drive=ease(f,1590,1600);draw=beat(f,1567,1582,1585,1598)
        h.body(V(-.143,-.792,.452+.146*drive),R(-112.,-9.,9.),R(-105.+11.*draw,12.+21.*draw,4.),R(-72.,14.+12.*draw,-9.))
        h.ik(-1,False,V(-.192,-.151,2.478),V(.423,-.147,1.969),rebuild=True)
        h.wrist(-1,V(.223,.21,.769),-Y)
        h.ik(1,True,V(.39,-.189,-.448),h.at('Pelvis')+V(-.466,.463,-.27),rebuild=True)
        h.ik(-1,True,V(-.32,-1.169,-.723),h.at('Pelvis')+V(-.445,-.534,-.27),rebuild=True)
        v=V(-1.,.161+.029*drive,-.094+.031*t)
        x=331+11*sin((f-1564)*.144)+32*drive
        c.aim(h.skull(),v,3.459-.22*t-.48*drive,29.8,2*x,128.+24*draw-99*drive,1.05-.78*t)
        focus(c,2.83-.48*drive,17.4)
        grip=h.at('UpperArm.L')
        goal=grip+V(.16*draw,-.583-.248*draw,-.855+.834*draw+.938*drive)
        h.ik(1,False,goal,grip+V(.382,-.274,-.58+.23*drive),rebuild=True)
        h.wrist(1,V(.03,-.97,.245+.49*drive),V(.65,-.1,.671))
        h.fingers(1,(.063,.071,.16,.263,.28),8.9)
        h.fingers(1,(.47,.868,.94,.92,.91),3.,ease(f,1582,1590))
        h.write()
        ramp=ease(f,1578,1586)
        hook=h.at('Hand.L').lerp(h.end('Hand.L'),.55)
        post=V(-.17,-.132,1.968)
        end=V(2.334,-4.302,-1.211)
        fx['redirect'][f]=(post,post.lerp(end,.419).lerp(hook,ramp),end)
def mechanism(o,scene):
    import atrium as A
    for title,clr,rough,metal,em in [('Palladium','c0c8c9',.259,.824,0.),('Axle','1e2629',.259,.797,0.),('Ceramic','555f64',.361,.447,0.),('Copper','a45c29',.364,.763,0.),('Lightwell','ff9f14',.293,.319,1.86),('Ice','54e6ff',.269,.2,1.67)]:
        A.mat(title,clr,rough,metal,em=em)
    b=A.Batch(scene.collection,'GX • magnetic coupler')
    def disk(a,z,rad,m,n=28):
        b.rod((0,0,a),(0,0,z),rad,m,n)
    disk(-.131,.113,.074,'Axle',32)
    for i in range(11):disk(-.106+i*.0143,-.10+i*.0143,.079,'Ceramic',32)
    for z in (-.128,.062,.088,.105):
        disk(z-.0039,z+.0039,.088,'Palladium',32)
    disk(.115,.127,.078,'Copper')
    disk(.127,.133,.066,'Lightwell')
    for i in range(8):
        a=i*pi/4+.196
        rad=.087;x,y=.088*cos(a),.088*sin(a)
        b.rod((x,y,-.131),(x,y,.084),.0086,'Palladium',8)
        b.rod((x,y,-.142),(x,y,-.123),.0151,'Ceramic',9)
        b.rod((x,y,-.146),(x,y,-.141),.0078,'Axle',6)
        b.rod((x,y,.071),(x,y,.118),.0156,'Palladium',9)
    disk(-.154,-.13,.061,'Palladium');disk(-.167,-.154,.046,'Axle');disk(-.174,-.165,.023,'Ice')
    for sd in (-1,1):
        b.box((0.,sd*.087,.059),(.131,.029,.11),'Ceramic')
        b.box((0.,sd*.107,.059),(.124,.015,.101),'Axle')
        b.box((0.,sd*.119,.067),(.091,.012,.072),'Lightwell')
        b.box((0.,sd*.121,.016),(.114,.015,.018),'Lightwell')
        for k in (-1,1):
            b.box((.063*k,sd*.092,.056),(.006,.047,.134),'Palladium')
            b.box((.021*k,sd*.079,-.053),(.019,.009,.046),'Copper')
    obj=b.finish();o.data=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
    o.scale=(.847,.847,.847)
def restring(scene,bank,fx,r):
    shots=[('retrieve','catch',.000673),('arrest','arrest',.00326),('redirection','redirect',.00163)]
    for o in list(bpy.data.objects):
        if o.type=='MESH' and 'transmitter' in o.name.lower() and 'trophy' in o.name.lower():
            for f,pt in fx['relay'].items():
                bank(o).push('location',f,pt,o.location)
            # Slender gold receiver and toothed steel rim. The exposed ventral face catches the sun.
            mechanism(o,scene);r['relay']=o.name
            mod=o.modifiers.new('GX / forged return','BEVEL');mod.width=.0025;mod.segments=3
            for f in range(1431,1494):
                phase=ease(f,1453,1466)
                z=-2.712+1.162*ease(f,1431,1466)-.621*ease(f,1464,1476)+1.681*ease(f,1480,1493)
                pitch=-1.35+.382*sin(f*.284)
                turn=.36+.119*sin(f*.331)
                p=Quaternion(Y,turn)@Quaternion(Z,z)@Quaternion(X,pitch)
                quat=fx['cam'][f]@p
                rot=quat.to_euler('XYZ')
                bank(o).push('rotation_euler',f,rot,o.rotation_euler)
        if o.type!='CURVE' or not o.data.splines:continue
        for key,ev,width in shots:
            if key not in o.name.lower():continue
            if ev=='redirect':
                o.animation_data_clear();o.hide_render=True;o.hide_viewport=True;continue
            cu=o.data;spl=cu.splines[0];num=len(spl.points)
            if num<4:continue
            if ev=='catch':
                for f,v in [(1442,0.),(1466,0.),(1470,.45),(1476,1.),(1493,1.)]:
                    bank(cu).push('bevel_factor_end',f,(v,),(1.,))
            cu.bevel_depth=width*(1.+.08*(r['strands']%3))
            for i,point in enumerate(spl.points):
                u=i/(num-1);path=point.path_from_id('co')
                for f,(a,b) in fx[ev].items():
                    sway=sin(u*pi)
                    t=r['strands']*2.399+u*7.21+f*.037
                    along=a.lerp(b,u)+sway*V(.009*cos(t),.008*sin(t),.007*sin(1.71*t)-.014)
                    local=o.matrix_world.inverted_safe()@along
                    bank(cu).push(path,f,(*local,1.),point.co)
            r['strands']+=1
    # Two explicitly separated lengths with a hinge point carried by the palm.
    material=bpy.data.materials.new('Orbit   /   corded pearl')
    material.use_nodes=True
    sh=material.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(.42,.49,.51,1.)
    sh.inputs['Roughness'].default_value=.375
    sh.inputs['Emission Color'].default_value=(.41,.49,.58,1.)
    sh.inputs['Emission Strength'].default_value=.369
    for part in range(2):
        for braid in range(2):
            cu=bpy.data.curves.new('Orbit  /  return line','CURVE')
            cu.dimensions='3D';cu.bevel_depth=.0027 if braid==0 else .0017
            cu.bevel_resolution=1;cu.materials.append(material)
            spl=cu.splines.new('POLY');spl.points.add(18)
            for i,pt in enumerate(spl.points):
                t=i/18.
                path=pt.path_from_id('co')
                for f,points in fx['redirect'].items():
                    ray=points[part].lerp(points[part+1],t)
                    phi=20.*t+braid*pi
                    ray+=V(.0029*cos(phi),.0031*sin(phi),-.017+.0031*cos(phi))*sin(pi*t)
                    bank(cu).push(path,f,(*ray,1.),pt.co)
            obj=bpy.data.objects.new(cu.name,cu);scene.collection.objects.link(obj)
            for f,v in [(1392,True),(1563,True),(1564,False),(1600,False)]:
                obj.hide_render=v;obj.hide_viewport=v
                for key in ('hide_render','hide_viewport'):obj.keyframe_insert(key,frame=f)
            r['strands']+=1
def apply(scene,ctx):
    if ctx['take']!='Inversion':return {}
    report={'positions':[],'preserved':[],'actors':[],'strands':0}
    markers=sorted([(m.frame,m.camera) for m in scene.timeline_markers if m.camera],key=lambda t:t[0])
    cuts={f for f,c in markers};banks={}
    def bank(k):
        if k not in banks:banks[k]=Tracks(k,1392,1600,cuts)
        return banks[k]
    cast=find_cast(scene,bank,report);fx={n:{} for n in ['catch','relay','redirect','arrest','cam']}
    for f in range(1392,1601):
        ob=next((c for n,c in reversed(markers) if n<=f),scene.camera)
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable:raise RuntimeError('Unlocked perspective camera required')
        if c.sx or c.sy:
            for key,old in [('shift_x',c.sx),('shift_y',c.sy)]:c.d.push(key,f,(0.,),(old,))
            c.sx=c.sy=0
        s=cast[0].pose(f);h=cast[1].pose(f)
        if f<=1516:stage(s,f,h,c,fx,report)
        else:other(f,s,h,c,fx,report)
    restring(scene,bank,fx,report)
    report['animated_parameters']=sum(b.commit() for b in banks.values())
    return report
