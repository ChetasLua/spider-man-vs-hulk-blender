"""Shot 26, second blocking. Runs after windlass.
The camera now stays square to the wall while Hulk is pinned to it, and Spider-Man
tumbles through the left half of the lens. All marks are 480 x 200 lens units."""
import bpy,math
from random import Random
from math import radians
from mathutils import Vector,Matrix,Quaternion
from movement import Tracks,Camera,find_cast,V,X,Y,Z,unit,suf,ease,beat
from ballistic import spline,basis
from hinge import beacon,line,hinge,voice
from windlass import cloud
from keyring import card,curves
import cc_rubble as K
A,B=1392,1516
# skull and hip of Hulk
HULK=[(1392,320,37,360,139),(1397,333,42,371,151),(1402,352,48,369,157),(1409,358,50,367,158),(1416,359,53,368,160),
 (1423,362,55,372,162),(1431,364,60,373,160),(1440,364,63,375,160),(1450,368,63,377,155),(1458,370,64,380,157),
 (1466,372,60,379,152),(1481,374,50,384,137),(1490,377,45,383,128),(1498,340,48,344,130),(1506,333,104,343,184),(1516,300,96,306,172)]
# Hulk's free (screen left) arm: wrist, forward reach, elbow
SWAT=[(1392,222,124,.75,260,122),(1397,206,120,.7,242,108),(1402,253,140,.62,262,106),(1409,271,152,.6,262,108),(1416,292,152,.6,271,110),
 (1423,304,160,.6,280,115),(1431,321,166,.62,290,124),(1440,334,160,.68,290,128),(1450,352,150,.74,306,130),(1458,360,136,.76,308,113),
 (1466,362,108,.76,310,104),(1481,365,104,.72,318,95),(1490,360,96,.7,318,88),(1498,300,70,.3,300,60),(1506,300,130,.3,290,118),(1516,268,120,.3,258,110)]
# skull x y depth | chest up | chest facing | pelvis up | skull up | skull facing
RED=[
 (1392,  85, 45,1.75, -.45,.30,.85,  .05,.95,-.3,  -.35,.55,.75,  -.30,.1,.95,   .10,1.,0.),
 (1397, 108,125,1.90,  .10,-.78,.60, .02,.60,.8,    .05,-.7,.6,    .05,-.95,.3,   0.,.25,.97),
 (1402, 140,163,2.00,  .42,-.88,.20, .45,.2,.87,    .25,-.95,.1,   .35,-.9,.15,   .1,.2,.97),
 (1409, 150,182,2.05,  .38,-.92,.10, .90,.2,.40,    .05,-1.,.05,   .45,-.87,.15,  .15,.15,.97),
 (1416, 160,180,2.08,  .40,-.90,.05, .94,.2,.28,    .02,-1.,.05,   .60,-.80,.1,   .1,.1,.97),
 (1423, 163,180,2.10,  .41,-.90,0.,  .94,.25,.24,    .05,-1.,0.,    .75,-.66,.05,  .05,0.,1.),
 (1431, 165,170,2.10,  .46,-.88,0.,  .92,.32,.24,   .08,-1.,0.,    .93,-.35,.0,   0.,-.08,1.),
 (1440, 175,138,2.10,  .60,-.80,0.,  .74,.45,.50,   .22,-.97,-.05, 1.,-.06,0.,    0.,-.05,1.),
 (1450, 182,112,2.10,  .78,-.62,.03, .42,.5,.76,    .40,-.91,-.1,  1.,.02,0.,     .02,0.,1.),
 (1458, 185,102,2.10,  .84,-.53,.05, .36,.48,.80,   .48,-.87,-.1,  1.,.06,0.,     .05,0.,1.),
 (1466, 190,102,2.10,  .85,-.51,.05, .32,.46,.83,   .52,-.85,-.1,  1.,.04,0.,     .08,0.,1.),
 (1481, 205, 95,2.08,  .86,-.49,.05, .30,.45,.84,   .58,-.81,-.1,  1.,.03,0.,     .1,.02,1.),
 (1490, 225, 87,2.02,  .88,-.46,.05, .28,.42,.86,   .68,-.73,-.05, 1.,.08,0.,     .1,.03,1.),
 (1498, 275, 53,1.90,  .97,.15,.12,  .05,.22,.97,   1.,.02,.02,    .80,.58,.1,    .02,-.05,1.),
 (1506, 318, 65,1.80,  .80,.48,.2,  -.05,-.15,.98,  .72,.40,-.3,   .96,.25,0.,   -.08,-.1,1.),
 (1512, 306, 56,1.08,  .74,.60,.3,   .25,-.45,.86,  .72,.55,.1,    .92,.2,.35,    .15,-.65,.75),
 (1514,  90, 10, .95,  .74,.60,.3,   .25,-.45,.86,  .72,.55,.1,    .92,.2,.35,    .15,-.65,.75),
 (1516,-1700,-60,1.3,  .74,.60,.3,   .25,-.45,.86,  .72,.55,.1,    .92,.2,.35,    .15,-.65,.75)]
# wrist x y, depth beside the shoulder, elbow x y
LEFT=[(1392,-20,108,-.05,40,85),(1397,20,142,-.3,-12,100),(1402,122,186,-.38,34,140),(1409,140,138,-.42,45,112),(1416,166,108,-.40,80,120),
 (1423,186,92,-.36,110,146),(1431,177,74,-.36,106,150),(1440,138,88,-.38,76,176),(1450,112,112,-.40,16,184),(1458,104,160,-.28,20,158),
 (1466,124,156,-.28,82,138),(1481,160,156,-.26,118,140),(1490,206,180,-.24,150,140),(1498,214,96,-.36,234,182),(1506,226,96,-.34,306,166),(1512,262,196,-.2,330,220),(1514,40,190,-.2,110,200),(1516,-1750,120,-.2,-1680,130)]
RIGHT=[(1392,232,-8,.05,192,48),(1397,196,6,.15,206,58),(1402,156,46,.08,196,96),(1409,152,52,.10,190,104),(1416,146,64,.12,178,106),
 (1423,130,68,.28,152,110),(1431,116,72,.28,142,106),(1440,90,52,.26,128,92),(1450,98,24,.22,142,62),(1458,88,4,.22,138,50),
 (1466,104,0,.22,142,40),(1481,100,4,.22,134,34),(1490,110,8,.18,138,28),(1498,114,34,-.08,142,-8),(1506,210,78,-.38,150,30),(1512,24,16,0.,84,62),(1514,-210,10,0.,-150,50),(1516,-2000,-70,0.,-1940,-30)]
# left hand direction, back of the hand, five curls
GLOVE=[(1392,-.9,-.35,.1, 0.,.5,.85, .3,.35,.4,.45,.3),(1397,.7,-.5,.3, .3,.6,.7, .15,.2,.22,.3,.2),(1402,.9,.1,.2, .1,.5,-.8, .2,.25,.3,.35,.25),
 (1409,.88,-.22,.3, .1,.35,-.93, .05,.12,.16,.12,.08),(1416,.97,.14,.15, .1,-.45,-.88, .1,.16,.2,.3,.12),(1423,.62,.76,.1, .5,-.55,.55, .25,.42,.5,.2,.2),
 (1431,.45,.88,.1, .62,-.38,.68, .84,.9,.92,.92,.7),(1440,.42,.9,.1, .66,-.34,.68, .8,.86,.88,.88,.6),(1450,.35,.92,.15, .6,-.3,.7, .45,.5,.55,.55,.3),
 (1458,.96,-.24,.1, .1,-.25,-.96, .04,.86,.88,.06,.18),(1466,.88,-.42,.12, .1,-.2,-.97, .04,.86,.88,.06,.18),(1481,.93,-.28,.12, .08,-.2,-.97, .04,.86,.88,.06,.18),
 (1490,.94,-.1,.15, .08,-.22,-.97, .04,.8,.84,.06,.2),(1498,-.15,.95,.2, .5,.1,.85, .3,.36,.42,.46,.3),(1506,-.5,.8,.3, .3,.4,.85, .4,.46,.5,.55,.35),(1516,.5,.5,.3, .3,.4,.85, .4,.46,.5,.55,.35)]
# right ankle, depth, knee | left ankle, depth, knee
LEGS=[(1392,150,40,.45,176,96, 190,222,.25,178,150),(1397,70,-70,.4,120,-60, 156,120,.6,196,62),(1402,236,-70,.3,190,-24, -30,-100,.3,40,-80),
 (1409,262,-100,.25,206,-20, 0,-190,.25,20,-95),(1440,280,-90,.25,212,-24, -20,-190,.25,-10,-90),(1450,150,-150,.25,130,-70, -120,-120,.2,-50,-50),
 (1466,-20,-150,.2,60,-80, -190,-70,.2,-90,-30),(1490,-60,-90,.15,20,-60, -200,-10,.15,-80,20),(1498,-150,30,-.1,-50,8, -160,130,-.1,-40,124),
 (1506,-8,72,-.15,150,44, 32,176,-.12,262,176),(1512,-140,100,-.1,-10,60, -120,230,-.1,10,190),(1514,-290,130,-.1,-160,90, -270,260,-.1,-140,220),(1516,-2140,90,-.1,-2010,50, -2120,220,-.1,-1990,180)]
def cv(c,v):return c.q@V(*v)
def body(c,s,f):
    r=spline(f,RED);x,y,d=r[:3];U,F,P,HU,HF=[r[3+3*i:6+3*i] for i in range(5)]
    chest=basis(cv(c,U),cv(c,F));hip=basis(cv(c,P),cv(c,F));head=basis(cv(c,HU),cv(c,HF))
    s.body(None,hip,chest,head);s.move(beacon(c,x,y,d)-s.skull())
    for sd,T in((1,LEFT),(-1,RIGHT)):
        x,y,dz,ex,ey=spline(f,T);up=line(c,s.at('UpperArm'+suf(sd)))
        if up is None:continue
        hinge(s,c,sd,False,beacon(c,x,y,max(.35,up.z+dz)),(ex,ey),-.05 if sd>0 else .08)
    g=spline(f,GLOVE);s.wrist(1,cv(c,g[:3]),cv(c,g[3:6]));s.fingers(1,g[6:11],10.)
    fore=unit(s.at('Hand.R')-s.at('Forearm.R'));s.wrist(-1,fore,cv(c,(.3,.2,.9-1.8*ease(f,1484,1497))));s.fingers(-1,(.3,.4,.46,.5,.4),9.)
    r=spline(f,LEGS)
    for sd,(x,y,dz,ex,ey) in((-1,r[:5]),(1,r[5:])):
        t=line(c,s.at('Thigh'+suf(sd)))
        if t is None:continue
        hinge(s,c,sd,True,beacon(c,x,y,max(.4,t.z+dz)),(ex,ey),-.2)
        s.rotate('Foot'+suf(sd),s.rot('Shin'+suf(sd))@Quaternion(X,radians(24.)))
def square(c,h,q,f):
    """Aim: skull and hips on their marks. In-plane lean goes to the spine, distance to the dolly."""
    sx,sy,hx,hy=spline(f,HULK);want=V(hx-sx,-(hy-sy),0.);d=8.7
    for i in range(7):
        k=h.skull();c.p=k;c.q=q;c.write(p=k-(beacon(c,sx,sy,d)-c.p),q=q)
        a,b=line(c,h.skull()),line(c,h.at('Pelvis'));have=V(b.x-a.x,-(b.y-a.y),0.)
        d*=(have.length/want.length)**.9
        ang=math.atan2(have.x*want.y-have.y*want.x,have.dot(want));t=Quaternion(q@Z,ang)
        turn=[(key,t@h.rot(key)) for key in('Pelvis','Spine','Chest')]
        for key,v in turn:h.rotate(key,v)
    return d
def pinned(c,h,f,anchor):
    old=h.at('Hand.L')
    hu=cv(c,(-.02+.05*ease(f,1440,1470),1.,.12));look=spline(f,[(1392,-.28,-.12,.95),(1431,-.3,-.16,.94),(1450,-.42,-.25,.87),(1466,-.46,-.27,.85),(1481,-.22,-.22,.95),(1498,-.45,-.1,.88),(1516,-.4,.1,.9)])
    h.rotate('Head',basis(hu,cv(c,look)),.94)
    x,y,dz,ex,ey=spline(f,SWAT);up=line(c,h.at('UpperArm.R'))
    hinge(h,c,-1,False,beacon(c,x,y,up.z-dz),(ex,ey),.04)
    fore=unit(h.at('Hand.R')-h.at('Forearm.R'));h.wrist(-1,fore,cv(c,(-.55,.35,.75)))
    k=ease(f,1396,1403);h.fingers(-1,(.12+.72*k,.2+.7*k,.26+.66*k,.3+.62*k,.2+.5*k),9.-4.*k)
    # the buried hand: one point on the wall until the block tears loose
    p=anchor
    if f<1403:p=anchor.lerp(beacon(c,416,14,line(c,anchor).z),1.-ease(f,1390,1403))
    if f>1484:
        sh=line(c,h.at('UpperArm.L')).z
        u=spline(f,[(1484,440,28,0.),(1490,438,24,.1),(1494,440,2,.45),(1498,398,72,.85),(1506,372,150,.8),(1516,330,120,.6)])
        p=p.lerp(beacon(c,u[0],u[1],sh-u[2]),ease(f,1484,1491))
    sh=line(c,h.at('UpperArm.L'));t=line(c,p);hinge(h,c,1,False,p,((sh.x+t.x)*.5+4.,(sh.y+t.y)*.5+13.),.05)
    h.wrist(1,unit(h.at('Hand.L')-h.at('Forearm.L')),cv(c,(.05,.5,.86)));h.fingers(1,(.36,.42,.46,.5,.4),9.)
    # thighs open once the camera drops under him
    w=ease(f,1432,1452);hip=line(c,h.at('Pelvis'))
    for sd,kx,ky,ax,ay in((1,34.+12.*w,38.-22.*w,46.-6.*w,104.-30.*w),(-1,-24.-9.*w,46.-12.*w,-26.+2.*w,112.-32.*w)):
        th=line(c,h.at('Thigh'+suf(sd)))
        hinge(h,c,sd,True,beacon(c,hip.x+ax,hip.y+ay,th.z+.05+.1*w),(hip.x+kx,hip.y+ky),-.3-.35*w)
        h.rotate('Foot'+suf(sd),h.rot('Shin'+suf(sd))@Quaternion(X,radians(26.)))
def strands(s,bank):
    found=[]
    def take(o,w):
        if o.type!='CURVE' or not o.data.splines or o.data.splines[0].type!='POLY':return
        t=bank(o.data)
        if t.ok:found.append((t,w,[(p.path_from_id('co'),tuple(p.co)) for p in o.data.splines[0].points],o))
    for o in s.objects:
        v=K.shown(o)
        if v and (v[0]>B or v[1]<A):continue
        if o.instance_type=='COLLECTION' and o.instance_collection and 'retrieve' in o.name.lower():
            base=o.matrix_world@Matrix.Translation(-o.instance_collection.instance_offset)
            for q in o.instance_collection.all_objects:take(q,base@q.matrix_world)
        elif o.type=='CURVE' and not o.parent and 'arrest' not in o.name.lower() and 'return line' not in o.name.lower():take(o,o.matrix_world.copy())
    return found
def move(s,out):
    tr={};cuts={1392,1517,1564}
    def bank(o):
        if o not in tr:tr[o]=Tracks(o,1392,1600,cuts)
        return tr[o]
    cast=find_cast(s,bank,out);cam=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)[0][1]
    core=next(o for o in s.objects if 'transmitter' in o.name.lower());ct=bank(core);rp='rotation_quaternion' if core.rotation_mode=='QUATERNION' else 'rotation_euler'
    web=strands(s,bank);out['strands']=[(o.name,len(p)) for t,w,p,o in web]
    def C(f):return Camera(cam,bank(cam),bank(cam.data),f)
    remap=lambda f:max(f,spline(f,[(1392,1414.),(1402,1416.),(1416,1421.),(1430,1430.5),(1431,1431.)])[0]) if f<1431 else f
    # solve the anchor first
    c=C(1431);h=cast[1].pose(1431);square(c,h,c.q.copy(),1431)
    r=beacon(c,466,47,1.)-c.p;anchor=c.p+r*((-.33-c.p.y)/r.y);out['anchor']=[round(v,3) for v in anchor];ref=c
    tr.clear();cast=find_cast(s,bank,out);web=strands(s,bank);ct=bank(core)
    poses=[];cams={};late=[]
    for f in range(A,B+1):
        c=C(f);p0,q0=c.p.copy(),c.q.copy();g=remap(f);lo=int(g)
        q=C(lo).q.slerp(C(min(lo+1,B)).q,g-lo) if f<1431 else q0
        s0=cast[0].pose(f);near=s0.end('Hand.L');h=cast[1].pose(f)
        d=square(c,h,q,f);pinned(c,h,f,anchor)
        T=Matrix.Translation(c.p)@c.q.to_matrix().to_4x4()@(Matrix.Translation(p0)@q0.to_matrix().to_4x4()).inverted()
        body(c,s0,f)
        c.d.push('dof.focus_distance',f,(spline(f,RED)[2]*1.12,),(cam.data.dof.focus_distance,))
        loc=T@Vector(ct.read('location',f,core.location));ox,oy=spline(f,[(1470,0.,0.),(1481,20.,-13.),(1490,18.,25.),(1498,18.,25.)]);lc=line(c,loc);off=c.back(2.*ox,2.*oy,lc.z) if lc else V(0.,0.,0.);loc=loc+off;ct.push('location',f,loc,core.location)
        if rp=='rotation_quaternion':ct.push(rp,f,T.to_quaternion()@ct.qread(rp,f,core.rotation_quaternion),core.rotation_quaternion)
        else:
            from mathutils import Euler
            e=(T.to_quaternion()@Euler(ct.read(rp,f,core.rotation_euler),core.rotation_mode).to_quaternion()).to_euler(core.rotation_mode,out.get('_e') or core.rotation_euler);out['_e']=e;ct.push(rp,f,e,core.rotation_euler)
        late.append((f,s0,near,T,off))
        poses+=[s0,h];cams[f]=(c.p.copy(),c.q.copy(),c.l)
        if f in(1392,1402,1416,1431,1458,1481,1498,1506):out.setdefault('eye',{})[f]=[round(v,2) for v in(*c.p,d,c.l)]
    out.pop('_e',None)
    # a limb never flips over in one frame: carry it across on the short arc
    L=('UpperArm.L','Forearm.L','Hand.L');Q=('UpperArm.R','Forearm.R','Hand.R');G=('Thigh.R','Shin.R','Foot.R')
    for who,ks,a,b in((0,L,1392,1397),(0,Q,1392,1397),(0,L,1397,1402),(0,G,1397,1402),(0,L,1489,1498),(0,Q,1489,1498),(0,Q,1506,1512),(1,('Hand.L',),1490,1502)):
        for k in ks:
            u,v=poses[2*(a-A)+who].local(k).copy(),poses[2*(b-A)+who].local(k).copy()
            for f in range(a+1,b):poses[2*(f-A)+who].setq(k,u.slerp(v,(f-a)/(b-a)))
    for f,s0,near,T,off in late:
        goal=s0.end('Hand.L')
        for t,w,pts,o in web:
            inv=w.inverted_safe();P=[w@Vector(t.read(a,f,b)[:3]) for a,b in pts];hh=[t.read(a,f,b)[3] for a,b in pts]
            flip=(P[-1]-near).length<(P[0]-near).length;n=len(P)-1;gap=min((P[0]-near).length,(P[-1]-near).length)
            for i,(a,b) in enumerate(pts):
                k=i/n;k=1.-k if flip else k
                q1=T@P[i]+off*k
                if gap<.25:q1=q1+(goal-T@near)*(1.-k)
                t.push(a,f,(*(inv@q1),hh[i]),b)
    jump=[]
    for who in(0,1):
        run=poses[who::2]
        for f,(a,b) in enumerate(zip(run,run[1:]),A+1):
            for k in('Head','Chest','UpperArm.L','Forearm.L','Hand.L','UpperArm.R','Forearm.R','Hand.R','Thigh.L','Shin.L','Thigh.R','Shin.R'):
                q=math.degrees(a.rot(k).rotation_difference(b.rot(k)).angle);q=min(q,360-q)
                if q>30:jump.append((round(q),f,'SH'[who],k))
    out['jump']=sorted(jump,reverse=True)[:26]
    for p in poses:p.write()
    voice(s,cast[1].ob,bank,out,[(1392,.86,.30,.95),(1397,.97,.32,1.),(1402,1.,.36,1.),(1409,.95,.30,1.),(1416,.78,.28,1.),(1423,.60,.24,1.),(1431,.50,.24,1.),(1440,.48,.3,1.),(1450,.46,.42,1.),(1458,.30,.3,1.),(1466,.2,.24,.98),(1490,.2,.22,.95),(1498,.5,.3,1.),(1516,.6,.3,1.)],(A,B))
    out['keys']=sum(t.commit() for t in tr.values());return cam,cams,anchor,ref
def rubble(s,col,out,cam,cams,anchor,ref):
    # retire the first version of the wall burst; shot 27 keeps its own pieces
    gone=0
    for o in list(s.objects):
        if any(k in o.name for k in('Ballistic spall','Fracture lip','Receiver dust','Cold spray')):
            v=K.shown(o)
            if v and v[1]<=B:bpy.data.objects.remove(o,do_unlink=True);gone+=1
    rng=Random(2611);u=rng.uniform
    dark=K.stone('Torn block',(.012,.014,.017),(.050,.055,.062));mid=K.stone('Broken face',(.035,.038,.042),(.11,.115,.12));pale=K.stone('Thrown block',(.055,.058,.06),(.19,.19,.185),5.)
    class L:pass
    def at(f,x,y,d):
        c=L();c.p,c.q,c.l=cams[f];c.sx,c.sy,c.width=ref.sx,ref.sy,ref.width
        from movement import Camera as Q
        c.back=lambda du,dv,d:Q.back(c,du,dv,d);return beacon(c,x,y,d)
    D=(anchor-ref.p).length
    # crushed socket round the buried hand
    for i in range(46):
        a=u(0,2*math.pi);r=u(.18,1.)**.7;k=u(.10,.30)*(1.25-.5*r)
        o=K.place(col,'Socket',K.chunk(rng,k,.55),dark if i%4 else mid,A,B)
        o.location=anchor+V(.12+.95*r*math.cos(a),u(-.02,.22),.95*r*math.sin(a)+.05);o.rotation_euler=(u(0,6),u(0,6),u(0,6))
    # slow cloud of pieces drifting off the wall
    for i in range(240):
        big=i%11==0;k=u(.06,.12) if big else u(.010,.042)
        x,y=(u(412,500),u(-15,165)) if i%5 else (u(385,480),u(-20,30))
        p=at(1431,x,y,D*u(.90,1.0));o=K.place(col,'Drift',K.chunk(rng,k,.45),dark if i%6 else mid,A,B)
        fly=V(u(-.05,.16),u(-.16,-.01),u(-.12,.05));K.fly(o,[A-1,B+1],p,fly,V(u(0,6),u(0,6),u(0,6)),V(u(-1.,1.),u(-1.,1.),u(-1.,1.)),0.,1431)
    # the block he tears out and throws
    k=.37;o=K.place(col,'Torn-out block',K.chunk(rng,k,.8,4),pale,1436,1511)
    hand=anchor+V(.16,-.18,.06)
    for f in range(1435,1513):
        if f<=1488:p=hand+V(0.,-.05,.02)*ease(f,1455,1488)
        else:
            x,y,d=spline(f,[(1488,462,40,D-.3),(1494,452,6,8.0),(1498,428,20,6.1),(1502,376,50,4.9),(1506,330,72,3.7),(1511,322,64,1.9)]);p=at(min(f,B),x,y,d)
            if f<1493:p=hand.lerp(p,ease(f,1487,1493))
        t=max(0.,f-1489)/24.;o.location=p;o.rotation_euler=(.4+3.1*t,.7+4.3*t,.2-2.2*t)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    # and what is left of it after it hits
    hit=at(1511,322,64,2.3)
    for i in range(170):
        big=i%9==0;k=u(.07,.17) if big else u(.008,.05);o=K.place(col,'Burst',K.chunk(rng,k,.5),(pale,mid,dark)[i%3],1509+i%3,B)
        v=cams[1512][1]@V(u(-5.,5.),u(-3.5,3.5),u(-9.,1.5));K.fly(o,list(range(1508,1518)),hit,v*u(.4,1.),V(u(0,6),u(0,6),u(0,6)),V(u(-8,8),u(-8,8),u(-8,8)),3.)
    for i in range(120):
        f=1510+i%2;k=u(.05,.16) if i%5==0 else u(.012,.05);d=u(1.9,6.);p=at(1516,u(60,480),u(-10,205),d*(1.+k));o=K.place(col,'Burst field',K.chunk(rng,k,.5),(pale,mid,mid)[i%3],f,B)
        K.fly(o,list(range(f-1,1518)),p,cams[1516][1]@V(u(-2.5,2.5),u(-2.,2.),u(-1.5,2.)),V(u(0,6),u(0,6),u(0,6)),V(u(-8,8),u(-8,8),u(-8,8)),3.,1516)
    cloud(col,'CC wall dust',tuple(anchor+V(-.35,-.75,.25)),(2.5,1.0,2.3),(.33,.37,.41),.42,[(1392,1.7),(1402,1.25),(1431,.6),(1466,.4),(1516,.4)],(A,B),(-.1,-.25,-.4))
    cloud(col,'CC body dust',tuple(at(1397,335,120,7.2)),(1.9,.6,1.7),(.36,.41,.46),.20,[(1392,1.2),(1400,.7),(1416,.25),(1430,0.)],(A,1430),(.1,-.2,-.5))
    cloud(col,'CC burst dust',tuple(at(1514,300,90,3.4)),(2.4,1.6,2.0),(.55,.60,.63),.55,[(1507,0.),(1510,.6),(1513,1.4),(1516,1.8)],(1508,B),(0.,0.,-.2))
    out['retired']=gone
def only26(pin,a,b):
    pin.default_value=a;pin.keyframe_insert('default_value',frame=B);pin.default_value=b;pin.keyframe_insert('default_value',frame=B+1)
    for fc in pin.id_data.animation_data.action.fcurves:
        if fc.data_path==pin.path_from_id('default_value'):
            for q in fc.keyframe_points:q.interpolation='CONSTANT'
def paint(s,out):
    from lightbook import opower
    for m in bpy.data.materials:
        if m.use_nodes and m.name.startswith('GX'):opower(m,.07)
    # one quarry for the whole wall: the three stones differed by a factor of four
    base={'Limestone':1.,'Silver oyster':1.10,'Weathered limestone':.86}
    for m in bpy.data.materials:
        k=m.name.split('/')[-1].strip().split('.')[0]
        if 'Ashlar' in m.name and k in base and m.use_nodes:
            nt=m.node_tree;n=nt.nodes.get('Color Ramp.002')
            if not n:continue
            z=nt.nodes.new('ShaderNodeValToRGB');z.location=n.location+Vector((0,-260));nt.links.new(n.inputs[0].links[0].from_socket,z.inputs[0])
            while len(z.color_ramp.elements)<6:z.color_ramp.elements.new(.5)
            for e,o,v in zip(z.color_ramp.elements,[q.position for q in n.color_ramp.elements],(.045,.085,.118,.145,.172,.20)):e.position=o
            for e,v in zip(z.color_ramp.elements,(.050,.092,.128,.158,.186,.215)):e.color=(v*base[k]*1.02,v*base[k],v*base[k]*.91,1.)
            x=nt.nodes.new('ShaderNodeMixRGB');x.location=n.location+Vector((300,-120))
            for l in list(n.outputs[0].links):nt.links.new(x.outputs[0],l.to_socket)
            nt.links.new(n.outputs[0],x.inputs[1]);nt.links.new(z.outputs[0],x.inputs[2]);only26(x.inputs[0],1.,.35)
    out['skin']=K.tint(lambda n:'live tissue' in n and any(k in n for k in('Skin','Face','Vein','Fold','Lip')),(.88,.78,.74),.84,None,lambda h,x:(only26(h.inputs['Saturation'],.84,1.),only26(x.inputs[0],1.,.15)))
    for m in bpy.data.materials:
        if 'Torn umber' in m.name and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=='VALTORGB':n.color_ramp.elements[0].color=(.012,.007,.005,1.);n.color_ramp.elements[-1].color=(.050,.024,.015,1.)
def apply(s,ctx):
    if ctx['take']!='Inversion' or s.get('cc_tumble'):return {}
    out={'actors':[],'preserved':[]};col=bpy.data.collections.new('CC / Pinned to the wall');s.collection.children.link(col)
    s.frame_set(A);bpy.context.view_layer.update()
    args=move(s,out);s.frame_set(1431);bpy.context.view_layer.update();rubble(s,col,out,*args);paint(s,out)
    s.frame_set(1420);bpy.context.view_layer.update()
    card(s,col,26,'Soft sky on the giant',(-1.2,3.2,-5.2),(1.7,.1,-8.6),1.5,82.,(.88,.95,1.),95.,1.)
    # a soft key that travels with the lens, so the tumble never drops into shadow
    cam=s.camera
    for n,p,q,z,w in(('Travelling sky',(-.9,1.5,-.9),(-.5,.1,-2.1),1.3,8.),('Travelling flank',(-1.6,-.1,-1.1),(-.7,.1,-2.1),.8,3.)):
        o=card(s,col,26,n,p,q,z,w,(.84,.92,1.),100.,1.);bpy.context.view_layer.update();m=o.matrix_world.copy();o.parent=cam;o.matrix_parent_inverse=cam.matrix_world.inverted();o.matrix_world=m
        for f,k in((1392,1.),(1504,1.),(1510,4.),(1516,4.)):o.data.energy=w*k;o.data.keyframe_insert('energy',frame=f)
    from keyring import scale
    scale(cam.data,'dof.aperture_fstop',2.6);out['stop']=round(cam.data.dof.aperture_fstop,2)
    for o in bpy.data.objects:
        if o.name.startswith('GX | CONTROL') and 'charge' in o:
            ch=curves(o,'["charge"]')
            for fc in ch:
                for q in fc.keyframe_points:q.co.y*=.05;q.handle_left.y*=.05;q.handle_right.y*=.05
                fc.update()
            if not ch:o['charge']=float(o['charge'])*.05
            out['cuff']=[o.name,len(ch)]
    s['cc_tumble']=1;s.frame_set(A);print('CC',{k:v for k,v in out.items() if k in('jump','stop','cuff','anchor','eye','strands','retired','keys','skin')},flush=True);return out
