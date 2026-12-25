"""Author the two native armature performances and the changing tether paths."""
from shot import *
import kinetic
from kinetic import chain,side,Cast,rotate
import tendon
# Body root, chest pitch and cant, head angle and the bearing of the hips.
ROOTS=[
(2829,-2.12,.036,1.347,11.,11.,9.,88.),(2830,-2.139,.019,1.359,6.,8.,-6.,86.),
(2831,-2.169,-.036,1.361,1.,4.,-19.,84.),(2832,-2.196,-.069,1.393,-3.,.0,-31.,83.),
(2833,-2.163,-.086,1.436,-4.,-1.,-42.,84.),(2834,-2.156,-.104,1.449,-2.,-2.,-47.,87.),
(2836,-2.157,-.142,1.473,.61,-3.,-53.,89.),(2838,-2.157,-.164,1.461,3.,-3.,-51.,90.),
(2840,-2.122,-.134,1.397,9.,-1.,-23.,90.),(2841,-2.103,-.119,1.314,13.,-.5,3.,91.),
(2842,-2.076,-.106,1.242,17.,.0,16.,92.),(2843,-2.037,-.113,1.181,23.,.0,25.,92.),
(2844,-1.972,-.143,1.122,31.,-2.,34.,91.),(2845,-1.917,-.187,.984,44.,-4.,44.,90.),
(2846,-1.821,-.153,.837,59.,-5.,59.,90.),(2847,-1.716,-.113,.704,68.,-4.,72.,89.),
(2848,-1.649,-.059,.677,72.,-2.,74.,89.)]
R_TRACK=[
(2829,-1.574,-.938,2.111,.18,-.176,-.793,.887),
(2830,-1.751,-1.21,2.939,.0,-.24,.91,.073),
(2831,-1.662,-1.024,3.122,.47,-.041,.793,.096),
(2832,-1.54,-.96,3.194,.619,-.011,.681,.16)]
L_TRACK=[
(2829,-1.39,.968,1.456,.176,.141,-.941,.493),
(2830,-1.493,1.117,1.802,-.114,.511,-.766,.391),
(2831,-1.58,1.221,2.28,.059,.598,-.402,.251),
(2832,-1.43,1.201,2.715,.147,.127,.932,.128),
(2833,-1.347,.991,2.959,.35,-.267,.856,.014),
(2834,-1.319,.64,3.12,.466,-.277,.88,.018),
(2835,-1.38,.454,3.216,.671,-.142,.713,.18)]
def interaction(q,s):
    f=q.f;phase=2833 if s<0 else 2836
    if f<phase:
        x,y,z,h,k,l,c=interp(R_TRACK if s<0 else L_TRACK,f)
        w=V((x,y,z));d=unit((h,k,l));dorsal=unit((-1.,.193*s,.112))
    else:
        w=q.socket(s);d=q.tilt@unit((-.714,-s*.094,.749))
        dorsal=q.tilt@unit((-1.,s*.087,-.773))
        c=interp([(phase,.423),(2838,.842),(2842,.962),(2845,.893),(2846,.686),(2847,.21),(2848,.077)],f)[0]
        if f>=2847:
            # The forearms lose contact as the slab overtakes the camera.
            target=V((-.614,s*.684,1.973 if f==2847 else 1.667))
            w=w.lerp(target,.48 if f==2847 else .94)
            d=d.lerp(unit((.814,s*.119,-.597)),.43 if f==2847 else .97).normalized()
    return w,d,dorsal,c
def large(sc):
    a=Cast(sc,'Hulk',1.135,'01')
    webpins=[]
    for f in S:
        q=CUE[f];a.start()
        x,y,z,pitch,roll,nod,yaw=interp(ROOTS,f)
        pelvis=V((x,y,z))
        hiplift=.471 if f<2843 else .689
        hip=r(pitch*hiplift,roll*.34,yaw)
        a.put('Pelvis',pelvis,hip)
        chest=r(pitch,roll,yaw)
        a.put('Spine',a.origin('Spine'),r(pitch*.871,roll*.617,yaw))
        a.put('Chest',a.origin('Chest'),chest)
        a.put('Neck',a.origin('Neck'),r(.72*nod+.28*pitch,.65*roll,yaw+3.))
        a.put('Head',a.origin('Head'),r(nod,.61*roll,yaw+3.7))
        load=soft((f-2829.)/5.)*(1.-soft((f-2843.)/4.8))
        for s in [-1,1]:
            tag=side(s)
            first='Clavicle'+tag;w,d,back,curl=interaction(q,s)
            a.put(first,a.origin(first),chest@r(y=-s*load*9.7))
            shoulder=a.origin('UpperArm'+tag)
            pole=V((-2.511,1.713*s-.121,2.237+.2*load))
            if f>2843:pole=V((-1.983,1.451*s-.13,2.054-.236*(f-2843)))
            elbow=chain(shoulder,w,pole,a.length('UpperArm'+tag),a.length('Forearm'+tag))
            # Keep the forward bicep in the same longitudinal frame through the high reach.
            front=V((1.,-.24*s,.25))
            a.orient_limb('UpperArm'+tag,shoulder,elbow,front,13.*s)
            a.orient_limb('Forearm'+tag,elbow,w,front,-21.*s)
            a.hand(s,w,d,back,[curl*.77,curl*.871,curl,curl*1.01,curl*.49],spread=18.-curl*10.)
            upper='Thigh'+tag;shin='Shin'+tag
            p=a.origin(upper)
            foot=V((-2.21+.159*s,-.057+.581*s,.146))
            knee=chain(p,foot,V((-1.241,.817*s-.099,.481)),a.length(upper),a.length(shin))
            a.orient_limb(upper,p,knee,X,9.*s)
            a.orient_limb(shin,knee,foot,X,-3.*s)
            a.put('Foot'+tag,foot,r(z=90+12.*s))
        a.bake(f)
        webpins.append((a.origin('Chest'),chest,a.origin('Forearm.R'),a.origin('Forearm.L')))
    a.facial([(2829,.27,.92,.083,-.44),(2832,.54,.683,.31,.694),(2836,.891,.79,.32,.93),
        (2840,.717,.91,.367,.67),(2842,.409,.946,.619,.13),(2846,.698,.716,.887,-.537),(2848,.171,.38,.472,-.61)])
    a.end('Hulk | Reach, arrest and pull')
    ropes(a.collection,webpins)
    print('LARGE',len(a.collection.all_objects),'parts',flush=True)
    return a
SPIDER_HAND=[
# Left fist. Depth and screen bearing of the knuckle line; the hand ducks below the sill.
(2829,515,413,1.97, -12,-39,.049,.886),
(2830,511,421,1.96, -16,-40,.042,.797),
(2832,491,463,1.961,-12,-42,.051,.813),
(2834,479,498,1.939,-13,-47,.049,.732),
(2836,461,554,1.928,-19,-41,.061,.601),
(2841,473,644,1.916,-29,-39,.043,.482),
(2845,501,637,1.934,-39,-36,.072,.538),
(2847,480,614,1.931,-42,-43,.061,.347),
(2848,461,584,1.904,-38,-41,.074,.251)]
SPIDER_SECOND=[
# His opposite palm opens toward incoming fragments.
(2829,775,474,2.266,-32,-8,.027,.421),
(2830,770,485,2.269,-41,-1,.037,.441),
(2832,764,455,2.21,-47,-21,.037,.389),
(2834,738,483,2.206,-54,-24,.033,.337),
(2835,697,469,2.204,-54,-27,.031,.278),
(2837,684,498,2.137,-32,-46,.029,.238),
(2841,657,542,2.109,-17,-52,.018,.217),
(2843,648,515,2.111,-19,-54,.026,.163),
(2844,643,496,2.104,-9,-57,.027,.119),
(2845,639,479,2.076,-4,-56,.029,.089),
(2846,634,476,2.053,2,-56,.029,.081),
(2847,624,498,2.027,1,-54,.023,.158),
(2848,624,538,2.104,-4,-52,.047,.247)]
def small(sc):
    data=np.load(SRC/'continuity.npz')
    a=Cast(sc,'Spider-Man',float(data['scales'][0]),'02')
    tracks=np.asarray(data['actor0']);keys=data['bones'][0].tolist()
    for f in S:
        a.start();q=CUE[f]
        w=soft((f-2828.)/21.)
        for j,name in enumerate(keys):
            if name.startswith(('Index','Middle','Ring','Little','Thumb')):continue
            x,y=[Matrix(row.tolist()) for row in tracks[:,j]]
            anchor=a.rest[name].head_local
            # Interpolate each joint about its true centre, not the global origin.
            centre=(x@anchor).lerp(y@anchor,w)
            turn=x.to_quaternion().slerp(y.to_quaternion(),w).to_matrix()
            a.put(name,centre*a.scale,turn)
        for s,track in [(1,SPIDER_HAND),(-1,SPIDER_SECOND)]:
            x,y,d,u,v,dz,curl=interp(track,f)
            wrist=q.p(x,y,d);tag=side(s)
            shoulder=a.origin('UpperArm'+tag)
            pole=V((.117,-.643,.306)) if s>0 else V((.133,.659,.346))
            elbow=chain(shoulder,wrist,pole,a.length('UpperArm'+tag),a.length('Forearm'+tag))
            a.orient_limb('UpperArm'+tag,shoulder,elbow,Z,9.*s)
            a.orient_limb('Forearm'+tag,elbow,wrist,Z,-16.*s)
            direct=(q.p(x+u,y+v,d+dz)-wrist).normalized()
            a.hand(s,wrist,direct,-q.rot.col[1],[curl,curl+.03,curl+.05,curl+.071,curl*.69],15.1)
        a.bake(f)
    a.end('Spider-Man | recoil • cover')
    print('SMALL',len(a.collection.all_objects),'parts',flush=True)
    return a


def ropes(c,pins):
    bundle=[]
    for j,(p,m,er,el) in enumerate(pins):
        allpaths=[]
        for i in range(8):
            ang=np.linspace(-2.83,2.9,49)
            z=.331-(i*.077) if i<6 else (.361 if i==6 else .496)
            x=(.419 if i<3 else .352)*np.sin(ang)
            d=(-.294 if i<3 else -.232)*np.cos(ang)
            if i>=6:x*=1.082;d*=1.176
            path=np.asarray([p+m@V((a,b,z-.093*math.sin(r*.691+i)+.018*math.sin(4*r+j*.18))) for a,b,r in zip(x,d,ang)])
            tube=tendon.line(path,.00191+.00068*math.cos(i*4.12),5);allpaths.append(tube)
        for i in range(5):
            start=p+m@V((-.236+.147*i,-.271,.25-.106*(i%3)))
            if i==3:start=er+V((.033,.034,.094))
            if i==4:start=el+V((.039,-.037,.076))
            tail=V((-2.31+i*.103,-2.217+i*.166,.045))
            t=np.linspace(0.,1.,49)[:,None]
            path=(1-t)*np.asarray(start)+t*np.asarray(tail)
            path[:,2]-=.087*np.sin(t[:,0]*math.pi)*(.49+.29*math.sin(i+2.*j)+.12*i)
            allpaths.append(tendon.line(path,.00261 if i<3 else .00173,5))
        bundle.append(np.asarray(allpaths))
    m=g.material('Tension | webbing',(.354,.38,.346),.126,.48,.61,.00029,1411.,glow=((.461,.519,.443),.269))
    polys=[]
    for j in range(13):polys.extend(tuple(j*49*5+a for a in face) for face in rings(49,5,caps=True))
    o=mesh(c,'Web | tension bands',bundle[0],polys,m);samples(o,list(S),bundle)
def register(sc,a,control):
    objs=[o for o in a.collection.all_objects if o.type=='MESH' and not any(t in o.name for t in
        ('Web |','Nails','Sculpted hand','Soles','Hair','Locks','Brows','Brow','Vein','limbal','pupils'))]
    finish.calibrate(sc,objs,[
        (2829,SRC/'Giant2829.png',(189,69,659,470),[(2829,.956),(2830,.731),(2832,.413),(2835,.079),(2837,.0),(2848,.0)],.985),
        (2841,SRC/'Giant2841.png',(259,136,597,470),[(2829,.0),(2831,.0),(2834,.261),(2837,.598),(2841,.97),(2843,.571),(2845,.146),(2848,.0)],1.)
    ],control,'Thorax')

