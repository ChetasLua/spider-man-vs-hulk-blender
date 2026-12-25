"""The west rooms / Counterweight. Native finite-shutter pass on Collision.
Metric FK and two-bone reaches, forefoot rocker, cloth and facial correctives,
bonded silk, stepped city, breach rubble and moving gypsum in physical space.
No photo data, plates, handlers or dependency on this module when played.
"""
import math, random
from math import sin, cos, tan, pi, radians
from types import SimpleNamespace
import bpy, numpy as np
from mathutils import Vector, Euler
from movement import V,X,Y,Z,R,unit,ease,beat,rail,suf,Tracks,Rig,Camera
from charge import hand,foot,find_fx,lines
from keyring import appearance,scale
import anatomy_hulk as H
from anatomy_hulk import gate,g,sat,mix,mul,xyz,_field
from express import read,write
import titan

CUTS=(2342,2390,2468,2518)
PURCHASE=[
#      slide   heel   air    yaw   body   flex
(2468,-.738, 20.0, .000,-15.1,1.089,.83),
(2473,-.736, 19.7, .000,-15.0,1.066,.89),
(2478,-.746, 22.5, .000,-15.5,1.081,.87),
(2480,-.755, 28.4, .016,-17.0,1.114,.61),
(2482,-.794, 33.6, .046,-18.1,1.165,.25),
(2484,-.906, 23.5, .017,-16.1,1.128,.65),
(2486,-.948, 12.7, .000,-14.8,1.028,1.),
(2489,-.941, 14.3, .000,-14.3,1.052,.94),
(2494,-.900, 17.5, .000,-13.8,1.054,.79),
(2497,-.887, 19.1, .000,-14.6,1.079,.91),
(2499,-.884, 20.6, .000,-15.1,1.089,.95),
(2501,-.855, 23.5, .000,-16.2,1.102,.84),
(2504,-.789, 33.1, .057,-17.7,1.169,.32),
(2506,-.689, 36.4, .071,-18.9,1.194,.17),
(2508,-.652, 30.2, .014,-17.1,1.124,.54),
(2510,-.676, 19.5, .000,-15.8,1.058,1.),
(2513,-.699, 21.8, .000,-15.5,1.076,.9),
(2517,-.73,  23.9, .000,-15.8,1.104,.86)]
EFFORT=[(2342,.13),(2354,.89),(2362,.26),(2389,.67),(2395,.81),
        (2401,.49),(2407,.90),(2418,.41),(2424,.27),(2436,.36),
        (2442,.53),(2448,.88),(2452,.96),(2455,.77),(2462,1.),(2467,.59)]

def pose49(f,h,c):
    # Carry the spin through the impact. The leading shoulder turns away;
    # the camera sees the back of the hip and the sole of the trapped foot.
    w=ease(f,2348,2366)
    if not w:return
    x,y,z,yaw,p,lean,head=rail(f,[
        (2348,-.05,2.34,1.33,-33., -9.,61.,-9.),
        (2353,-.49,1.39, .86,-11., 41.,79.,31.),
        (2358,-.92, .49, .68,  3., 65.,54.,45.),
        (2363,-1.37,.02, .74, 19., 81.,21.,71.),
        (2368,-1.54,-.29,.89, 22., 97., 9.,96.),
        (2372,-1.59,-.45,.966,24.,103., 2.,104.),
        (2378,-1.61,-.532,1.054,21.,106.,-5.,110.),
        (2385,-1.65,-.57,1.08,19.,104.,-6.,109.),
        (2389,-1.63,-.59,1.064,16.,99.,-3.,97.)])
    settle=ease(f,2359,2373)
    roll=beat(f,2350,2355,2358,2363)
    if roll:
        h.move(-Z*.317*roll)
    hip=V(x-.163*settle,y+.166*settle,z-.159*settle-.217*roll)
    old={b:(h.at(b),h.rot(b)) for b in ('Pelvis','Spine','Chest','Neck','Head','Foot.R','Foot.L','Hand.R','Hand.L','Shin.R','Shin.L','Forearm.L','Forearm.R')}
    low=R(yaw-8,p*.52,lean*.58);high=R(yaw,p,lean);look=R(yaw+8.,head,lean*.42)
    for name,q in [('Pelvis',low),('Spine',low.slerp(high,.68)),('Chest',high),('Neck',high.slerp(look,.5)),('Head',look)]:
        h.rotate(name,old[name][1].slerp(q,w))
    h.move((hip-old['Pelvis'][0])*w)
    shift=ease(f,2361,2378)
    step=beat(f,2375,2384,2386,2391)
    for side in (-1,1):
        a=suf(side); near=side<0; peg=old['Foot'+a][0]
        if near:
            heel=V(-2.23-.319*shift-.183*step,-.394-.222*shift-.167*step,.292+.127*step)
            pole=hip+V(-.34,-1.12,-.474)
            shoe=R(0.-31.*step,34.+10.*step,-16.-23.*step)
            pad=V(-1.99,-1.469,.191)
            elbow=V(-2.25,-1.69,.714)
            axis=V(-.084,-.88,-.328)
        else:
            heel=V(-1.389,.876-.114*shift,.209)
            pole=hip+V(.426,.055,-.97)
            shoe=R(14.,13.,-4.)
            pad=V(-1.147,-1.137,.177)
            elbow=V(-.543,-1.381,.596)
            axis=V(.216,-.81,-.305)
        h.ik(side,True,peg.lerp(heel,w),old['Shin'+a][0].lerp(pole,w),rebuild=True)
        h.rotate('Foot'+a,old['Foot'+a][1].slerp(shoe,w))
        target=old['Hand'+a][0].lerp(pad,w)
        hand(h,side,target,old['Forearm'+a][0].lerp(elbow,w),axis,Z,.192+.078*(1.-shift),7.)
        if w<1.:h.rotate('Hand'+a,old['Hand'+a][1].slerp(h.rot('Hand'+a),w))
    c.write(p=c.p+Z*(.158*ease(f,2358,2371)+.236*roll))

# Head mark in the 480-wide rehearsal gate, dolly, tilt, yaw / chest angle /
# bank, line of sight. Independent hand beats: wrist mark and depth from shoulder.
DRIVE=[
(2390,257.,58.,5.02,.042,14.,76.,-4.,13.,33.),
(2394,270.,35.,4.47,.032,28.,58.,-15.,10.,10.),
(2399,280.,29.,3.95,.061,31.,44.,-8.,9.,5.),
(2404,263.,15.,3.27,.164,20.,29.,-4.,13.,5.),
(2407,253.,15.,3.21,.193,18.,28.,-3.,10.,6.),
(2411,241.,17.,3.38,.187,13.,23.,-1.,7.,5.),
(2417,256.,41.,4.15,.139,22.,42.,-6.,22.,21.),
(2421,235.,80.,4.57,.064,14.,61.,-2.,11.,35.),
(2424,232.,103.,4.72,.031,11.,73.,1.,7.,47.),
(2428,240.,89.,4.48,.031,14.,63.,3.,6.,29.),
(2432,233.,72.,4.31,.028,13.,60.,4.,2.,34.),
(2437,227.,61.,4.22,.027, 8.,56.,-4.,-4.,44.),
(2444,230.,48.,4.04,.030,12.,54.,-2., 6.,18.),
(2448,238.,42.,3.98,.032,14.,52., 1., 8., 9.),
(2451,237.,46.,3.99,.031,14.,53., 0., 8., 7.),
(2456,237.,33.,3.91,.034,16.,49., 1.,10., 2.),
(2462,230.,32.,3.91,.043,16.,49.,-2.,10., 5.),
(2467,227.,42.,4.03,.037,12.,54.,-4.,11.,12.)]
STRIKE=[
(2390,209,167,-.26,296,133, .23,.31),
(2394,199,185,-.29,302, 73, .52,.39),
(2399,207,141,-.62,328, 54,-.12,.30),
(2404,154,131,-.57,406, 24,-.58,.22),
(2407,151,126,-.43,416, 13,-.55,.26),
(2411,143,130,-.08,382, 36,-.36,.32),
(2417,128,128, .32,297,129, .42,.40),
(2423,141,152, .43,300,151, .56,.57),
(2428,146,130, .52,301,128, .57,.66),
(2434,143,109, .58,307,121, .54,.51),
(2438,143, 98, .59,308,116, .51,.53),
(2444,139,111, .54,312,107, .58,.54),
(2448,132,116, .53,303,105, .59,.75),
(2451,130,114, .62,304,105, .62,.87),
(2456,120,111, .56,305, 97, .58,.94),
(2462,124,105, .58,305,108, .51,.9),
(2467,122,109, .54,306,117, .54,.88)]

def pose50(f,h,c):
    toes={i:h.at('Foot'+suf(i)).copy() for i in (-1,1)}
    u,v,d,pitch,yaw,bend,bank,look,tuck=rail(f,DRIVE)
    root=h.at('Pelvis')
    drag=beat(f,2445,2450,2453,2458)
    twist=beat(f,2391,2396,2401,2408)
    check=ease(f,2416,2427)
    rebound=beat(f,2423,2434,2441,2448)
    punch=beat(f,2397,2404,2411,2418)
    # The head tucks under the trapezius line. At full load the pelvis
    # comes forward under the ribcage and the lumbar spine rounds.
    bend+=7.5*check+6.7*punch+4.8*twist
    tuck+=20.6+4.3*punch+1.13*rebound+3.6*drag
    yaw+=6.7*punch-3.8*check
    bank+=8.3*twist
    look+=7.7*check-2.9*rebound
    d+=-.039*check-.429*twist-.239*punch
    v+=4.*check-1.17*rebound+1.5*twist+.68*punch
    u+=1.*check+4.7*twist
    pitch+=.004*punch-.014*check
    h.body(root,R(4.+twist*14.,bend*.53,bank*.3),R(yaw,bend,bank),R(look,tuck,bank*.53-1.4*drag))
    # Raise the acromion by rotating the clavicle, not stretching the
    # upper arm. The reaching shoulder leads the recoil by several frames.
    load=ease(f,2414,2423)
    for sd in (-1,1):
        key='Clavicle'+suf(sd)
        lift=3.4+load*(9.8+1.7*sd)+punch*(3.1+2.9*sd)+1.48*drag+3.18*twist
        h.rotate(key,R(0.,0.,-sd*lift)@h.rot(key))
    for sd,tip in toes.items():
        released=beat(f,2445,2450,2464,2470)
        peg=tip.copy()
        if sd>0:peg.x+=.074*ease(f,2417,2427)
        # Reorient the loading knee into the camera, retaining the two heel marks.
        pole=root+V((-.696-.073*released) if sd<0 else .573,-.855,-.114)
        h.ik(sd,True,peg,pole,rebuild=True,keep_tip=True)
    lateral=.011-.036*twist+.013*sin(.114*(f-2390))
    roll=-.96*beat(f,2394,2403,2409,2417)+.54*beat(f,2415,2419,2424,2431)-.22*drag
    c.aim(h.skull(),V(lateral,1.,pitch),d,c.l,u*2.,v*2.,roll)
    ur,vr,dr,ul,vl,dl,clench=rail(f,STRIKE)
    for sd,(a,b,back) in ((-1,(ur,vr,dr)),(1,(ul,vl,dl))):
        sh=h.at('UpperArm'+suf(sd))
        pe=c.uv(sh);reach=pe.z+back
        target=sh+c.back(a*2-pe.x,b*2-pe.y,pe.z)
        target=c.p+(target-c.p)*(reach/pe.z)
        launch=beat(f,2398,2404,2409,2416) if sd==1 else 0.
        elbow=sh+V(sd*.44,.637-.322*launch,-.318-.078*drag-.167*launch)
        if sd==1:
            elbow+=V(-.28*twist,-.51*twist,-.05*twist)
        else:elbow+=V(-.156*punch,.051*punch,.118*punch)
        # Correct the elbow pole before the wrist crosses the chest. Using
        # the actual upper and lower lengths removes the singularity when
        # the hand and the old pole were both pulled directly to the rear.
        if load:
            ups=.361 if sd<0 else .382
            down=.242+.026*rebound+.047*drag
            far=.286+.032*sd+.024*rebound
            swung=beat(f,2425,2433,2435,2442)
            upper=unit(V(sd*(ups-.031*swung),far+.052*swung,-down+.045*swung))
            fore=unit(V(sd*(.137-.049*drag+.053*swung),.348-.027*drag,-.291+.105*swung))
            arm_length=(h.at('Forearm'+suf(sd))-sh).length
            sleeve=(h.at('Hand'+suf(sd))-h.at('Forearm'+suf(sd))).length
            mid=sh+arm_length*upper
            aim=mid+sleeve*fore
            elbow=elbow.lerp(mid,load)
            target=target.lerp(aim,load)
        axis=V(.041*sd,.088,-.76).lerp(V(.674,-.74,.306),launch)
        if sd==-1:
            curl=beat(f,2397,2403,2409,2415)
            axis=axis.lerp(V(.199,-.549,-.517),curl)
        if sd<0:clench_sd=clench+.337*punch
        else:clench_sd=clench
        if load:
            clench_sd+=.135*load
            axis=axis.lerp(V(.17*sd,.184,-.712),load)
        hand(h,sd,target,elbow,axis,V(sd,-.37,.19),clench_sd,3.6+4.1*(1.-clench_sd))
    c.d.push('dof.focus_distance',f,(d-.072,),(c.ob.data.dof.focus_distance,))

def pose51(f,h,c):
    y,ang,air,yaw,z,contact=rail(f,PURCHASE)
    # Two distinct regrips. Load the lateral edge before the heel rolls
    # outward, then draw the toes back through the chalk left by the skid.
    y+=rail(f,[(2468,-.009),(2478,-.007),(2481,.081),(2483,.039),(2487,.022),
                (2497,.028),(2502,.017),(2508,-.069),(2513,-.068),(2517,-.071)])[0]
    ang+=rail(f,[(2468,.8),(2482,3.),(2487,.6),(2497,1.5),(2507,1.),(2514,2.7)])[0]
    hip=V(-.047,-1.348,z+.079)
    h.body(hip,R(-7.,17.,-2.),R(-16.,38.,-6.),R(9.,11.,-3.))
    # Toe flexion takes the weight onto a broad bearing at t=.247 m,
    # rather than tipping the actor onto the very tip of the great toe.
    a=radians(ang)
    platform=.119*cos(a)+.247*sin(a)+air
    foot(h,-1,V(-.41,y+.012,platform),hip+V(-.237,-.623,.072),yaw+1.29,ang)
    foot(h, 1,V(.295,-1.347,.134),hip+V(.501,-.836,-.141),-4.,0.)
    c.write(l=44.75)
    c.d.push('shift_x',f,(-.0062,),(c.ob.data.shift_x,))
    c.d.push('shift_y',f,(-.0382+air*.051,),(c.ob.data.shift_y,))
    c.d.push('dof.focus_distance',f,(1.382+.16*(y+.865),),(c.ob.data.dof.focus_distance,))

def playback(s,out):
    cache={}
    def bank(ob):
        if ob not in cache:cache[ob]=Tracks(ob,2342,2517,set(CUTS))
        return cache[ob]
    rig=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name)
    cast=Rig(rig,bank(rig))
    if cast.bad:raise ValueError(cast.bad)
    fx=find_fx(bank,out)
    # Pairs tied to the broken coping fan out at different heights. The
    # reeved heel line in S51 runs to the exposed lath just above the floor.
    for n,(_,_,role,end) in enumerate(fx[0].get(49,[])):
        end.z+=dict(chest=.493,boot=(.602 if n<8 else -.016),heel=.88,wrist=-.381).get(role,0.)
    for n,(_,_,role,end) in enumerate(fx[0].get(51,[])):
        if role=='heel':
            end.z=-.008+.0073*(n%4);end.y=2.719
    out['lines_baked']=0
    hold={}
    for j,pose in enumerate([pose49,pose50,pose51],49):
        a,b=CUTS[j-49:j-47]
        s.frame_set(a);bpy.context.view_layer.update();obj=s.camera
        obj.data.dof.use_dof=True
        obj.data.dof.aperture_fstop={49:6.31,50:6.33,51:9.73}[j]
        for f in range(a,b):
            h=cast.pose(f);c=Camera(obj,bank(obj),bank(obj.data),f)
            pose(f,h,c)
            if j==49:c.d.push('dof.focus_distance',f,(max(2.,-((c.q.inverted()@(h.at('Pelvis')-c.p)).z)),),(obj.data.dof.focus_distance,))
            lines(f,j,h,fx,out)
            h.write()
            hold[f]=[h.at('Pelvis'),h.skull(),h.at('Foot.R'),h.at('Hand.R')]
            if f in (2371,2385,2394,2406,2417,2428,2437,2451,2462,2482,2497,2513):
                out['marks'][f]={k:[round(float(x),3) for x in c.uv(h.at(k))] for k in
                                  (['Foot.R','Shin.R','Foot.L'] if j==51 else ['Pelvis','Head','Hand.R','Hand.L','Shin.L','Foot.R'])}
    out['keys']=sum(track.commit() for track in cache.values())
    return rig,hold

def correction(o,v,d,label,track=None):
    if not np.isfinite(d).all():raise ValueError('Non-finite tissue '+o.name)
    if np.max(abs(d))<.00001:return
    active=o.active_shape_key_index
    if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    k=o.shape_key_add(name='Check  /  '+label,from_mix=False)
    k.relative_key=o.data.shape_keys.reference_key
    k.data.foreach_set('co',np.ascontiguousarray(v+d,'f').ravel())
    if track:
        for f,w in track:
            k.value=float(w);k.keyframe_insert(data_path='value',frame=f,group='Load and release')
        k.value=0.
    else:k.value=1.
    o.active_shape_key_index=active

def rocker(p,rig):
    # The coronet, metatarsal heads and nails follow the same deforming
    # surface. Three independent channels: broad sole, rocker and flexors.
    x,y,z=p.v.T
    b=rig.data.bones['Foot.R'].head_local
    m=(x<-.12)&(abs(x-b.x)<.215)&(z<.73)&(y<.19)
    if not m.any():return 0
    # Sample after Titan but before this corrective; any changes to existing
    # shape keys still pass through to the final character.
    current=titan._sample(p,2497)
    u=b.x-current[m,0];t=b.y-current[m,1];k=current[m,2]-b.z
    form=np.zeros_like(p.v);roll=form.copy();tension=form.copy()
    arch=gate(k,.082,-.039)
    pads=gate(t,.058,.255)*arch
    end=gate(t,.171,.342)
    tarsal=g(k+.036,.127)*g(t-.047,.167)
    toeindex=np.clip(np.rint((u/.053)+1.91),0,4)
    heel=gate(t,.089,-.046)*gate(k,.147,-.01)
    # A broader calcaneus and outward fifth metatarsal; push the long toes
    # forward. The little toe is shorter with a larger drop to its pad.
    du=.095*u*pads+.107*u*tarsal+.0037*heel*np.sign(u)
    dt=.043*t*pads+.007*end+.0124*heel
    rise=gate(k,-.123,-.031)
    extensor=np.zeros_like(u);groove=extensor.copy();caps=groove.copy();joint=groove.copy()
    for i in range(5):
        axis=-.084+.045*i
        v=u-axis*(.33+.85*gate(t,-.044,.233))-.0038*np.sin(t*19.3+1.82*i)
        r=g(v,.0187-i*.00131)
        extensor+=r*g(t-.141,.113)
        groove+=g(v+.025,.0096)*g(t-.168,.115)
        caps+=r*g(t-.27+i*.012,.026)
        joint+=r*(g(t-.253+i*.012-.19*v,.0038)+.67*g(t-.245+i*.012+.21*v,.0028))
    base=gate(k,.113,-.025)*gate(t,-.036,.034)*rise
    tendon=gate(k,.198,.046)*g(t-.067,.064)*rise
    heel_pad=g(k+.038,.107)*g(t+.046,.081)
    # Fan into the ankle from the shaft; medial and lateral bony processes.
    calf=gate(k,-.014,.148)*gate(k,.53,.427)
    crest=g(u-.023+.038*k,.023)*gate(t,.006,.071)*calf
    groove2=g(u-.002+.041*k,.0123)*gate(t,.006,.073)*calf
    belly=g(t+.077,.101)*g(k-.381,.153)
    bend=g(u-.062,.049)*g(k-.049,.056)*g(t+.006,.071)
    wrinkle=k+.024-(t+.033)*.106+.0047*np.sin(32.*u+29.*t)
    cut=gate(t,.046,-.01)*g(k+.027,.07)
    cut*=g(wrinkle,.0033)+.72*g(wrinkle+.012,.0032)+.54*g(wrinkle+.024,.003)
    relief=.0034*extensor-.0029*groove+.0061*caps-.0036*joint
    du+=.079*calf*u+.056*belly*u+.013*bend-.0036*cut
    dt+=.112*calf*t-.006*belly+.0138*crest-.0056*groove2+.0057*heel_pad*cut
    # Trim the rocker on the middle three digits at the same height as
    # the big toe. This is a rounded hinge, not five floating flat boards.
    toe_lower=.0022*toeindex*end
    dk=base*relief*.82+.0089*tendon+.0054*bend-toe_lower
    raw=t+dt-.247
    lifted=.5*(raw+np.sqrt(raw**2+.022**2))*gate(t,.08,.231)
    form[m]=xyz(-du,-dt,dk)
    roll[m]=xyz(0.,-.075*lifted,lifted*.776)
    tension[m]=xyz(-.0049*u*gate(t,.081,.264),-.0037*crest-.0053*gate(t,.03,.092)*g(k-.114,.076),
                       base*(.004*extensor-.002*groove+.0031*caps)+.0055*bend)
    if p.label=='nail':
        # Shape one as a clipped translucent plate, not a bright bead.
        # The toe and its plate share the rocker.
        if p.n==1440:
            q=p.v.reshape(10,144,3)
            center=q.mean(1,keepdims=True)
            local=(q-center)*np.array([.137,.08,-.32],'f')
            local[:,:,2]-=.0031
            local[0,:,2]+=.0043;local[4,:,2]-=.0021
            form+=local.reshape(-1,3)
    correction(p.o,p.v,form,'Broader forefoot • heel compression',[(2467,0.),(2468,1.),(2517,1.)])
    flex=[(2467,0.)];grip=[(2467,0.)]
    for f in range(2468,2518):
        y0,ang,air,yaw,hip,contact=rail(f,PURCHASE)
        flex.append((f,tan(radians(ang+.33))*.993/.776*(.70+.30*contact)))
        grip.append((f,contact))
    correction(p.o,p.v,roll,'Toe extension over the ball',flex)
    correction(p.o,p.v,tension,'Extensor digitorum • under pull',grip)
    c=read(p,H.COLOUR);oil=read(p,H.SHEEN);bump=read(p,H.RELIEF)
    if c is not None:
        dry=_field(u,t,k,.041,941)+_field(u,t,k,.017,344)*.534
        dust=sat((.39+.67*dry)*gate(k,.076,-.142))
        dye=mix(c[m],(.088,.121,.101),dust*.354)
        dye=mul(dye,1.+.239*dry+base*(.115*extensor-.212*groove-.193*joint)+.139*crest-.317*cut-.109*groove2)
        if p.label=='nail':dye=mix(dye,(.066,.086,.079),.81)
        c[m]=dye;write(p,H.COLOUR,c)
    if oil is not None:
        oil[m]=.77*oil[m]+.173*base*extensor+.17*heel_pad+.15*crest-.132*cut
        write(p,H.SHEEN,oil)
    if bump is not None:
        bump[m]=bump[m]*.81+.21*base*groove+.23*heel_pad+.11*joint
        write(p,H.RELIEF,bump)
    return int(m.sum())

def muscle(p,cloth):
    # One common deformation for the thigh, trousers, frayed edges and
    # stitching. Broaden the patella instead of stretching a joint.
    x,y,z=p.v.T
    a=abs(x);s=np.sign(x)
    n=_field(x,y,z,.083,131)
    inner=a-(.191+.122*(1.325-z))
    region=gate(z,.18,.461)*gate(z,1.41,1.15)*gate(a,.019,.11)
    knee=g(z-.686,.093)
    quad=g(z-.888,.187)
    shaft=g(z-.522,.113)
    head=g(inner-.036,.078)*g(z-.74,.151)*gate(y,-.047,-.129)
    lateral=g(inner-.121,.047)*g(z-.88,.162)
    diagonal=g(z-.814+.31*inner+.006*np.sin(54.*y),.015)*gate(y,-.048,-.137)
    calf=g(z-.537,.134)*g(inner-.059,.071)
    xw=region*(.189+.149*knee+.067*shaft+.097*quad)
    dy=region*((.166+.136*knee+.095*quad+.126*shaft)*y-.011*head+.0074*diagonal+.0062*calf)
    dx=region*s*(.0157*lateral+.0074*calf)+xw*inner*s
    dz=.0118*head-.0034*diagonal
    if cloth:
        angle=np.arctan2(y,inner)
        pleat=z+.027*np.sin(angle*4.3+z*8.1)+.015*np.sin(angle*7.1)
        fabric=(.0067*np.sin(97.*pleat+.179*n)+.0021*np.cos(163.*pleat))*(quad+.54*knee)
        dx+=s*fabric*np.cos(angle)*region;dy+=fabric*np.sin(angle)*region
        wrinkle=(.0085*np.sin(67*z+16.*y+4.6*np.sin(8.*x))+.0027*np.cos(133.*z+18.*x))*gate(y,.063,.146)*g(z-1.292,.183)
        dy+=wrinkle
    else:
        # Pressure on the scapulae, rear deltoid and the separate arms;
        # preserve the insertion at the elbow and the old armature weights.
        u=.75471*(a-.456)-.65606*(z-2.226)
        r=.65606*(a-.456)+.75471*(z-2.226)
        axis=np.arctan2(r,-y-.02)
        upper=gate(a,.33,.518)*gate(u,.575,.409)*gate(u,-.19,-.016)
        tendon=upper*g(u-.105,.157)
        split=g(u-.183+.031*np.sin(2.*axis),.023)
        edge=(.0065*np.sin(11.*axis+.68*u+.15*n)+.0037*np.sin(7.*axis-1.83*u))
        dr=upper*(.0149*g(u-.28,.18)-.0063*split)+tendon*(.012+edge)
        thick=dr/np.maximum(.064,np.hypot(r,y+.02))
        scap=g(a-.207,.213)*g(z-2.178+.3*(a-.19),.133)*gate(y,.079,.171)
        chest=g(a-.228,.177)*g(z-2.056,.127)*gate(y,-.084,-.235)
        dx+=.65606*s*r*thick+.0125*s*scap
        dy+=((y+.02)*thick+.025*scap-.012*chest)
        dz+=.75471*r*thick+.0146*scap
    correction(p.o,p.v,xyz(dx,dy,dz),'Thigh compression and drum of shoulder')
    if cloth:return
    c=read(p,H.COLOUR);oil=read(p,H.SHEEN);relief=read(p,H.RELIEF)
    if c is not None:
        grit=_field(x,y,z,.028,878)
        chalk=sat(.69*n+.55*grit-.047)
        c=mix(c,(.22,.23,.177),.136*chalk)
        c=mul(c,1.+.109*n+.14*grit-.15*upper*split+.166*head-.211*diagonal+.079*chest)
        write(p,H.COLOUR,c*np.array((1.,.958,1.123),'f'))
    if oil is not None:write(p,H.SHEEN,oil*.885+.131*tendon+.038*n)
    if relief is not None:write(p,H.RELIEF,.816*relief+.085*upper+.105*head)

def grimace(p):
    x,y,z=p.v.T
    a=abs(x);s=np.sign(x)
    front=gate(y,-.127,-.227)
    # Two separate muscle groups. The cheek pad pushes the nasolabial
    # fold up and out; the medial brow turns in toward the bridge.
    lip=2.459-.0125*(x/.081)**2+.001*np.sin(x*95.)
    upper=gate(z-lip,.001,.014)*g(z-lip-.016,.021)*g(a-.029,.056)
    lower=gate(z-lip,-.0006,-.011)*g(z-lip+.019,.025)*g(a-.033,.047)
    side=g(a-.078,.019)*g(z-2.452,.028)
    chin=g(a-.051,.071)*g(z-2.406,.041)
    jaw=g(a-.123,.045)*g(z-2.456,.059)
    fold=H.curve(z,[2.425,2.449,2.478,2.505,2.527,2.55],[.111,.095,.086,.074,.052,.042])
    furrow=g(a-fold,.0057)*g(z-2.497,.061)
    lift=g(a-fold-.02,.024)*g(z-2.516,.048)
    cheek=g(a-.114,.041)*g(z-2.546,.037)
    nostril=g(a-.041,.017)*g(z-2.538,.012)
    pinch=g(a-.023,.022)*g(z-2.628-.23*a,.026)
    boss=g(a-.061,.054)*g(z-2.626-.208*(a-.065),.022)
    center=g(x+.001*np.cos(z*100),.006)*g(z-2.654,.037)
    outer=g(a-.118,.034)*g(z-2.64,.031)
    roll=g(z-2.575-.163*(a-.067),.012)*g(a-.079,.034)
    wrink=g(z-2.563+.48*(a-.04)+.0017*np.sin(76*x),.0049)*g(a-.033,.03)
    inner=g(a-.06,.051)*g(z-2.59,.013)
    asym=1.-.28*s
    # Diagonal stress folds between the corrugators and the separate
    # soft plane of the forehead. Keep these off the upper eyelid seam.
    knot=g(a-.023-.47*(z-2.655)+.0022*np.cos(62.*x),.0047)*g(z-2.654,.029)
    lineskin=z-2.677-.073*a-.0036*np.cos(72.*x)-.0024*np.sin(27.*x)
    lineskin=(g(lineskin,.0028)+.716*g(lineskin-.013,.0032))*g(x,.088)*gate(z,2.63,2.657)
    dimple=g(a-.091,.026)*g(z-2.468+.281*(a-.091),.032)
    jawline=gate(z,2.505,2.421)*gate(z,2.333,2.387)
    dx=s*(.0035*upper+.003*lower+.0062*side+.0091*jaw+.003*chin+.0048*lift+.0029*cheek+
          .0042*nostril-.0054*pinch-.0028*boss)
    dy=.0013*upper-.0013*lower-.0064*chin-.0041*jaw+.0047*furrow-.0069*lift-.0045*cheek
    dy+=-.0041*nostril-.0065*boss-.0032*pinch+.0027*center+.0028*wrink-.0021*roll
    dz=.0047*upper*asym-.0025*lower-.0055*side+.0022*chin+.0046*lift+.0041*cheek
    dz+=.0023*nostril-.0031*pinch-.0024*boss+.0018*outer+.0021*roll
    dy+=.0043*knot+.00271*lineskin-.0073*dimple-.0058*jawline
    dz+=-.0071*jawline-.0029*dimple
    dx+=.0024*s*jawline
    d=mul(xyz(dx,dy,dz),front*(1.-.96*inner))
    if p.label=='teeth':
        # Both rows stay inside the lips; the lower row comes forward
        # fractionally as he grits his teeth instead of roaring.
        if p.n%16==0:
            low=(np.arange(p.n)//(p.n//16))%2==0
            d=xyz(.025*x,np.where(low,-.0028,-.0014),np.where(low,.0026,-.0021))
        else:d*=.13
    elif p.label=='cavity':
        d[:,1]+=front*.003
    correction(p.o,p.v,d,'Masseter, levator and corrugator',EFFORT)
    c=read(p,H.COLOUR)
    if c is None:return
    if p.label=='teeth':
        write(p,H.COLOUR,c*np.array([1.41,1.456,1.534],'f'))
    if p.label=='head':
        c=mul(c,1.+front*(.173*cheek+.087*boss-.511*furrow-.44*wrink-.379*center+.186*chin+.162*nostril-.362*knot-.206*lineskin-.119*dimple))
        write(p,H.COLOUR,c*np.array([.98,.971,1.085],'f'))
        oil=read(p,H.SHEEN)
        if oil is not None:write(p,H.SHEEN,.781*oil+front*(.143*cheek+.111*nostril+.154*boss))

def weather(m,skin=False):
    # Two independent scales of wear in physical coordinates. Keep the
    # existing knots, wetness, material seams and microdisplacement, adding
    # mineral grit in pockets and directionality to the scraped epidermis.
    if not m or m.get('Check / weathered') or not m.use_nodes:return
    t=m.node_tree
    bs=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    origin=next((n for n in t.nodes if n.type=='ATTRIBUTE' and n.attribute_name==H.REST),None)
    if skin and not origin:return
    low=min([n.location.y for n in t.nodes]+[.0])-522.
    def op(kind,x,y,what):
        n=t.nodes.new('ShaderNode'+kind)
        n.location=(x,low+y);n.label='Checks  /  '+what;return n
    def feed(dst,val):
        if hasattr(val,'is_output'):t.links.new(val,dst)
        else:dst.default_value=val
    def old(name):
        pin=bs.inputs[name]
        return pin.links[0].from_socket if pin.is_linked else pin.default_value
    def muladd(a,b,c,x,y,name):
        n=op('Math',x,y,name);n.operation='MULTIPLY_ADD'
        for i,d in enumerate((a,b,c)):feed(n.inputs[i],d)
        return n.outputs[0]
    def noise(vec,f,r,y):
        n=op('TexNoise',-1421,y,'Meandering grain')
        feed(n.inputs['Vector'],vec)
        for name,value in [('Scale',f),('Detail',3.17),('Roughness',r),('Distortion',.341)]:
            feed(n.inputs[name],value)
        return n.outputs[0]
    def ramp(src,rows,x,y):
        n=op('ValToRGB',x,y,'Fracture and sediment');feed(n.inputs[0],src)
        n.color_ramp.interpolation='EASE'
        for i,(val,c) in enumerate(rows):
            e=n.color_ramp.elements[i] if i<2 else n.color_ramp.elements.new(val)
            e.position=val;e.color=(*c,1.)
        return n.outputs[0]
    vec=origin.outputs['Vector'] if skin else op('TexCoord',-2060,-26,'Metric surface').outputs['Object']
    axis=op('VectorMath',-1732,-199,'Scrape axis');axis.operation='MULTIPLY'
    feed(axis.inputs[0],vec)
    feed(axis.inputs[1],(1.84,.871,2.3) if skin else (1.129,.757,1.07))
    haze=noise(vec,12.34 if skin else 5.39,.629,0.)
    grit=noise(axis.outputs[0],45.3 if skin else 123.1,.681,-359.)
    fine=noise(axis.outputs[0],105.62 if skin else 347.13,.623,-723.)
    f=muladd(grit,1.19,haze,-1194,-221,'Aggregated deposits')
    p=muladd(f,.45662,0.,-974,-210,'Dust in the pits')
    if skin:
        colour=ramp(p,[(.29,(.442,.537,.76)),(.691,(1.479,1.518,1.673)),
                       (.48,(.802,.829,.953)),(.538,(.996,.938,1.12))],-731,-18)
    else:
        colour=ramp(p,[(.335,(.224,.281,.292)),(.659,(2.331,2.506,2.688)),
                       (.461,(.591,.657,.727)),(.495,(1.111,1.23,1.31)),
                       (.539,(1.844,1.952,2.18))],-731,-18)
    pigment=op('MixRGB',-369,-19,'Dust in worked surfaces')
    pigment.blend_type='MULTIPLY';feed(pigment.inputs[0],1.)
    feed(pigment.inputs[1],old('Base Color'));feed(pigment.inputs[2],colour)
    feed(bs.inputs['Base Color'],pigment.outputs[0])
    finegrain=muladd(fine,1.94,-.467,-971,-698,'High points')
    finegrain.node.use_clamp=True
    broad=muladd(grit,.537,finegrain,-689,-689,'Dry edges')
    b=op('Bump',-317,-492,'Eroded skin' if skin else 'Stone, chalk and dust')
    if bs.inputs['Normal'].is_linked:feed(b.inputs['Normal'],old('Normal'))
    feed(b.inputs['Height'],broad);feed(b.inputs['Strength'],.573 if skin else .714)
    feed(b.inputs['Distance'],.00187 if skin else .003187)
    feed(bs.inputs['Normal'],b.outputs['Normal'])
    if skin:feed(bs.inputs['Coat Normal'],b.outputs['Normal'])
    dry=muladd(p,.417 if skin else .957,-.236 if skin else -.576,-644,-347,'Roughness variation')
    final=muladd(old('Roughness'),.947 if skin else 1.,dry,-407,-849,'Wax in the high spots')
    final.node.use_clamp=True;feed(bs.inputs['Roughness'],final)
    m['Check / weathered']=True

def wardrobe(m):
    # Colour the same woven yarn and keep the material's original relief.
    if not m or not m.use_nodes or m.get('check dyed'):return
    nt=m.node_tree
    for bs in list(nt.nodes):
        if bs.type!='BSDF_PRINCIPLED':continue
        pin=bs.inputs['Base Color']
        q=nt.nodes.new('ShaderNodeMixRGB');q.blend_type='MULTIPLY'
        q.label='Ash in the corduroy channels';q.location=(-461,-1190)
        q.inputs[0].default_value=1.
        q.inputs[2].default_value=(.47,.89,.88,1.)
        if pin.is_linked:nt.links.new(pin.links[0].from_socket,q.inputs[1])
        else:q.inputs[1].default_value=pin.default_value
        nt.links.new(q.outputs[0],pin)
    m['check dyed']=True

def surfaces(s,rig,out):
    groups={k:bpy.data.collections.new('Checks  /  '+k) for k in ('All doubles','Arch','Expression','Teeth','Hair')}
    actor={}
    for o in list(H._objects(s)):
        fam,lab=titan._identity(o) or (None,None)
        cloth=o.name.startswith('H  /  ') and any(k in o.name for k in ('corduroy','welts','topstitching','Frayed tears','waist stud'))
        if not cloth and fam!='live':continue
        groups['All doubles'].objects.link(o)
        if lab in ('body','vasculature','nail'):groups['Arch'].objects.link(o)
        if lab in ('head','beard','brow','lip','teeth','cavity','fold','lower_lid','white','iris','pupil','limbus','lash','oral'):
            groups['Expression'].objects.link(o)
        if lab in ('curl','wisp','grey','scalp','fibres'):groups['Hair'].objects.link(o)
        if lab=='teeth':groups['Teeth'].objects.link(o)
        if lab not in ('body','vasculature','nail','head','beard','brow','lip','teeth','cavity','fold','oral') and not cloth:continue
        p=SimpleNamespace(o=o,label=lab,n=len(o.data.vertices),v=H._basis(o.data),now=2451,take='Collision')
        if lab in ('body','vasculature') or cloth:
            muscle(p,cloth)
            if cloth:
                for m in o.data.materials:wardrobe(m)
                if 'corduroy' in o.name:actor['cloth']=p
            elif lab=='body':
                actor['skin']=p
                for m in o.data.materials:weather(m,True)
        if lab in ('head','beard','brow','lip','teeth','cavity','oral'):grimace(p)
        if lab=='body' or (lab=='nail' and 'Toenail' in o.name):
            out['anatomy'][o.name]=rocker(p,rig)
        o.data.update()
    return actor,groups

def windblown(s,groups,out):
    # Rake open the native comb through the front and break the circular
    # outline with a few independently lifted locks. Positions here are in
    # the head's bind frame, before parenting, not in the animated view.
    for o in list(s.objects):
        if o.type!='CURVES' or not o.name.startswith('Titan  /  combed'):continue
        me=o.data;pos=me.attributes.get('position')
        if pos is None or len(pos.data)%9:continue
        v=np.empty((len(pos.data),3),'f');pos.data.foreach_get('vector',v.ravel())
        q=v.reshape(-1,9,3)
        x,y,z=q[:,0].T
        temple=gate(abs(x),.074,.134)*gate(z,2.824,2.675)*gate(y,.116,-.07)
        crown=gate(z,2.628,2.787)
        front=gate(y,-.068,-.195)*gate(z,2.666,2.771)
        normal=titan._normal(q-np.array([0.,-.084,2.687],'f'))
        sweep=-.023+.011*np.sin(79.*x-43.*y+27.*z)
        ridge=np.sin(84.*x+71.*y-51.*z)+.49*np.sin(142.*x-43.*y+31.*z)
        rng=np.random.default_rng(99075)
        u=rng.uniform(-1.,1.,len(x)).astype('f')
        strand=(u>.922).astype('f')
        t=np.linspace(0.,1.,9,dtype='f')[None,:,None]
        k=t**1.43
        def column(b):return b[:,None,None]
        rake=crown*(sweep-.007*ridge-.017*strand)
        fall=front*(.024+.012*ridge+.006*u)
        lift=crown*(.012+.0121*ridge+.0073*u+.019*strand)
        flare=.011*temple
        drift=(.023+.016*ridge+.019*strand)*crown-.047*front
        q+=k*xyz(rake,drift,lift-fall)[:,None]
        q+=normal*column(flare+(.0043+.002*ridge+.013*strand)*crown)*gate(t,.14,.85)
        q[:,:,0]+=(.0064*u+.011*strand)[:,None]*np.sin((7.25*t[:,:,0]+u[:,None]*5.1))*t[:,:,0]
        pos.data.foreach_set('vector',v.ravel())
        rad=me.attributes.get('radius')
        if rad and len(rad.data)==len(v):
            r=np.empty(len(v),'f');rad.data.foreach_get('value',r)
            r*=(1.33+.491*temple+.122*strand).repeat(9)
            rad.data.foreach_set('value',r)
        tint=me.attributes.get('Titan / cuticle')
        if tint and len(tint.data)==len(v):
            rgb=np.empty((len(v),4),'f');tint.data.foreach_get('color',rgb.ravel())
            salt=.081*temple+.014*strand+.017*crown*sat(ridge-.063)
            rgb[:,:3]*=(1.31+.47*temple+.211*strand).repeat(9)[:,None]
            rgb[:,:3]+=((salt[:,None]*(.42+.724*t[0,:,0])).ravel()[:,None]*
                         np.array((.81,.924,1.),'f'))
            tint.data.foreach_set('color',rgb.ravel())
        groups['Hair'].objects.link(o);groups['All doubles'].objects.link(o)
        me.update_tag()
        out['lifted_strands']=int(len(x))

def material(name,c,rough=.47,metal=0.,emit=0.,grain=0.):
    m=bpy.data.materials.new('Checks  /  '+name);m.use_nodes=True;m.diffuse_color=(*c,1.)
    nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for key,value in [('Base Color',(*c,1.)),('Roughness',rough),('Metallic',metal),
                      ('Emission Color',(*c,1.)),('Emission Strength',emit)]:
        bs.inputs[key].default_value=value
    if grain:
        uv=nt.nodes.new('ShaderNodeTexCoord');uv.location=(-1270,126)
        q=nt.nodes.new('ShaderNodeTexNoise');q.location=(-1025,122)
        nt.links.new(uv.outputs['Object'],q.inputs[0])
        for key,value in [('Scale',grain),('Detail',4.7),('Roughness',.674),('Distortion',.12)]:
            q.inputs[key].default_value=value
        r=nt.nodes.new('ShaderNodeValToRGB');r.location=(-746,143)
        nt.links.new(q.outputs[0],r.inputs['Fac'])
        for el,k,v in zip(r.color_ramp.elements,[.311,.693],[.32,1.75]):
            el.position=k;el.color=(*(d*v for d in c),1.)
        nt.links.new(r.outputs[0],bs.inputs['Base Color'])
        b=nt.nodes.new('ShaderNodeBump');b.location=(-552,-146)
        nt.links.new(q.outputs[0],b.inputs['Height'])
        b.inputs['Strength'].default_value=.542;b.inputs['Distance'].default_value=.106/grain
        nt.links.new(b.outputs[0],bs.inputs['Normal'])
    return m

def mesh(col,name,v,faces,mats,mi=None,smooth=False):
    d=bpy.data.meshes.new('Checks  /  '+name)
    d.from_pydata(v,[],faces)
    for m in mats:d.materials.append(m)
    if mi is not None:d.polygons.foreach_set('material_index',np.ascontiguousarray(mi,'i'))
    if smooth:d.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
    d.update()
    o=bpy.data.objects.new(d.name,d);col.objects.link(o)
    return o

def armature_silk(col,rig,actor,out):
    # Lay new webbing directly on the sculpt, tracing cross-sections of
    # the *rest mesh*. Each strand inherits the skin weights under its
    # control rings and the result is a native, editable armature mesh.
    from mathutils.bvhtree import BVHTree
    strand=material('Pull white • drawn silk',(.451,.508,.529),.25,.32,.123)
    fray=material('Fibroin • fine ply',(.331,.432,.481),.29,.24,.086)
    for o in list(bpy.data.objects):
        if o.type!='CURVE':continue
        tag=' '.join(o.name.split())
        if tag.startswith('Web / '):
            shot=next((n for n in (49,50,51) if any(g.name.startswith('S%d '%n) for g in o.users_collection)),None)
            if not shot:continue
            a=o.data
            glow=a.materials[0] if a.materials else None
            spec=bool(glow and glow.name.startswith('Silver tension'))
            if spec and shot==50:a.materials[0]=strand
            fac=1.77 if shot==49 else 1.16 if shot==50 else 2.17
            a.bevel_depth=min(.0031,a.bevel_depth*fac*(1. if spec else .71))
            for i,p in enumerate(a.splines[0].points):p.radius*=.87+.21*sin(i*4.91)**2
        if tag.startswith('Winding / ') and 'skin' in actor:
            # Retire the old circular proxies; new plies hug the actual calf.
            o.hide_render=True;o.hide_viewport=True
    if 'skin' not in actor:return
    sections=[
        ('UpperArm.R',.208,.19,.17,.057),('UpperArm.R',.237,.19,.16,.054),
        ('UpperArm.R',.311,.19,.16,.026),('UpperArm.R',.363,.177,.14,.018),
        ('Forearm.R',.121,.147,.139,-.026),('Forearm.R',.196,.14,.146,-.016),
        ('Forearm.R',.317,.111,.114,.043),('Forearm.R',.358,.104,.104,.037),
        ('UpperArm.L',.26,.193,.16,-.04),('UpperArm.L',.334,.169,.165,-.024),
        ('Forearm.L',.17,.161,.142,.033),('Forearm.L',.343,.11,.105,.042),
        ('Chest',.233,.413,.304,.252),('Chest',.253,.427,.294,.246),
        ('Spine',.18,.319,.23,-.048),('Spine',.204,.338,.237,-.051),
        ('Thigh.L',.421,.193,.196,-.036),('Thigh.L',.446,.181,.194,-.032),
        ('Shin.R',.362,.105,.137,.044),('Shin.R',.503,.078,.091,-.021),
        ('Shin.R',.51,.078,.089,-.0215),('Shin.L',.21,.131,.15,-.029),
        ('Shin.L',.306,.116,.137,.025),('Shin.L',.39,.102,.109,.035)]
    trees={}
    for key,p in actor.items():
        vv=titan._sample(p,2497)
        polys=[tuple(poly.vertices) for poly in p.o.data.polygons]
        names={q.index:q.name for q in p.o.vertex_groups if q.name in rig.data.bones}
        trees[key]=(BVHTree.FromPolygons(vv.tolist(),polys,all_triangles=False),p.o,polys,names)
    # Get the closest point on a selected patch, then copy its influences.
    def bind(key,j,default):
        tree,obj,polys,names=trees[key]
        if j is None:return [(default,1.)]
        weights={}
        for ix in polys[j]:
            for vg in obj.data.vertices[ix].groups:
                if vg.group not in names:continue
                name=names[vg.group]
                weights[name]=weights.get(name,0.)+vg.weight
        total=sum(weights.values())
        return [(b,w/total) for b,w in weights.items()] if total>.0001 else [(default,1.)]
    verts=[];faces=[];groups=[];mi=[]
    for i,(bn,t,rx,ry,tilt) in enumerate(sections):
        if bn=='Shin.R':continue  # now has its own contact-baked binding
        bone=rig.data.bones[bn];axis=unit(bone.tail_local-bone.head_local)
        u=unit(axis.cross(Y),X);v=unit(axis.cross(u),Y)
        if bn in ('Chest','Spine'):
            axis=Z;u=X;v=Y
        pivot=bone.head_local+t*axis
        key='cloth' if bn.startswith('Thigh') and 'cloth' in trees else 'skin'
        tree=trees[key][0]
        N=84 if bn in ('Chest','Spine') else 54
        radius=.00241 if bn in ('Chest','Spine') else .00117 if bn.startswith('Shin') else .0019
        if i in (1,6,13,15,17,20):radius*=.63
        dots=[];data=[];rads=[]
        for j in range(N):
            a=j*(2.*pi/N)
            at=pivot+axis*(tilt*cos(a)+.0074*sin(2.*a+.43*i)+.0021*cos(3.*a+.75*i))
            ray=unit(u*cos(a)*rx+v*sin(a)*ry)
            pos,n,ix,d=tree.ray_cast(at,ray,max(rx,ry)*1.48)
            if ix is None or d<.49*min(rx,ry):
                pos,n,ix,d=tree.find_nearest(at+ray*math.hypot(rx*cos(a),ry*sin(a)))
            dots.append(pos+ray*(radius*.97+.0013) if pos is not None else at+ray*rx)
            rads.append(ray);data.append(bind(key,ix,bn))
        start=len(verts);sides=5
        for j,p in enumerate(dots):
            along=unit(dots[(j+1)%N]-dots[(j-1)%N])
            normal=unit(along.cross(rads[j]))
            p=.186*dots[(j-1)%N]+.628*p+.186*dots[(j+1)%N]
            radial=unit(normal.cross(along))
            p+=radial*((.0039 if bn.startswith('Shin') else .0026)+.0007*cos(1.56*j))
            for k in range(sides):
                a=k*2*pi/sides;r=radius*(.856+.23*cos(j*.74)**2)
                verts.append(p+radial*(r*cos(a))+normal*(r*sin(a)))
                groups.append(data[j])
                a0=start+sides*j;a1=start+sides*((j+1)%N)
                faces.append((a0+k,a0+(k+1)%sides,a1+(k+1)%sides,a1+k))
                mi.append(int(i in (1,6,13,15,17,20)))
    o=mesh(col,'Silk under load • bonded to skin',verts,faces,[strand,fray],mi,True)
    slots={}
    for i,row in enumerate(groups):
        for name,w in row:
            if name not in slots:slots[name]=o.vertex_groups.new(name=name)
            slots[name].add([i],w,'REPLACE')
    mod=o.modifiers.new('Skin follow • elastic tension','ARMATURE');mod.object=rig
    mod.use_deform_preserve_volume=True
    out['bindings']=sum(1 for row in sections if row[0]!='Shin.R')+3
    return o

def plantar(s,col,rig,actor,links,out):
    # The tarsus changes cross-section radically as the foot rotates under
    # the calf. A round ring attached to the bone dives into the expanded
    # side. Cut measured loops on the deformed surface at each change in
    # contact, then store only the small residual bulge in the shin basis.
    if 'skin' not in actor:return
    from mathutils.bvhtree import BVHTree
    cloth=material('Strain • ankle core',(.57,.637,.676),.293,.327,.211)
    fibre=material('Strain • split ply',(.406,.506,.561),.413,.263,.173)
    shadow=material('Strain • distant ply',(.323,.373,.389),.42,.19,.051)
    pose=rig.pose.bones['Shin.R']
    base=rig.data.bones['Shin.R']
    A=base.tail_local.copy();axis=unit(base.head_local-A)
    U=unit(axis.cross(Y),X);W=unit(axis.cross(U))
    N=88;S=5
    # Angular offset, tilt and width are shared by a core pair. The third
    # loose thread winds onto a different side of the same shin.
    spec=[(.124,.011,.021,.00134),(.130,.011,.021,.00078),(.247,.037,-.009,.00095)]
    skin=actor['skin'].o
    frames=[2468,2475,2479,2482,2484,2486,2491,2497,2500,2503,2506,2508,2510,2513,2517]
    samples=[];miss=0
    for frame in frames:
        s.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        live=rig.evaluated_get(graph)
        host=skin.evaluated_get(graph)
        m=host.matrix_world.inverted_safe() @ live.matrix_world @ live.pose.bones[pose.name].matrix @ base.matrix_local.inverted_safe()
        back=m.inverted_safe()
        tree=BVHTree.FromObject(skin,graph,deform=True,cage=False)
        points=[]
        for i,(depth,pitch,roll,radius) in enumerate(spec):
            loop=[];dirs=[]
            for j in range(N):
                phase=2.*pi*j/N
                rad=cos(phase)*U+sin(phase)*W
                z=depth+pitch*cos(phase)+roll*sin(phase)
                z+=.0023*sin(3.*phase+1.18)+.0011*cos(5.*phase+.16*i)
                if i==1:z+=.00129*sin(7.*phase)+.00087*cos(11.*phase)
                p=A+axis*z
                hit,n,ix,d=tree.ray_cast(m@p,unit(m.to_3x3()@rad),.25)
                if hit is None or d<.042:
                    miss+=1
                    hit,n,ix,d=tree.find_nearest(m@(p+rad*.122))
                pt=back@hit if hit is not None else p+rad*.12
                loop.append(pt)
                dirs.append(rad)
            for j,p in enumerate(loop):
                tangent=unit(loop[(j+1)%N]-loop[(j-1)%N])
                nr=unit(tangent.cross(dirs[j]));outer=unit(nr.cross(tangent))
                rr=radius*(.94+.154*sin(j*1.29+.361*i)+.039*cos(j*2.462))
                p=.18*loop[(j-1)%N]+.64*p+.18*loop[(j+1)%N]
                # The side has some curvature. Allow exactly the radius
                # of the ply plus the clearance of the final skin surface.
                p+=dirs[j]*(rr+.00128+.00032*cos(j*.91))
                for k in range(S):
                    a=(k+.192*sin(j*.119))*2*pi/S
                    points.append(p+rr*(outer*cos(a)+nr*sin(a)))
        samples.append(np.array(points,dtype='f'))
    faces=[];mi=[]
    for i in range(len(spec)):
        for j in range(N):
            left=(i*N+j)*S;right=(i*N+(j+1)%N)*S
            for k in range(S):
                faces.append((left+k,left+(k+1)%S,right+(k+1)%S,right+k))
                mi.append(i)
    ob=mesh(col,'Ankle • conforming three-ply binding',samples[0],faces,[cloth,fibre,shadow],mi,True)
    ob.vertex_groups.new(name='Shin.R').add(list(range(len(samples[0]))),1.,'REPLACE')
    mod=ob.modifiers.new('Shin • rigid basis','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
    ob.shape_key_add(name='Basis',from_mix=False)
    for i in range(1,len(frames)):
        kb=ob.shape_key_add(name='Grip • '+str(frames[i]),from_mix=False)
        kb.data.foreach_set('co',samples[i].ravel())
        for j in range(i-1,min(len(frames),i+2)):
            kb.value=1. if i==j else 0.
            kb.keyframe_insert(data_path='value',frame=frames[j],group='Cross section of ankle')
    appearance(ob,2468,2517)
    links['Arch'].objects.link(ob);links['All doubles'].objects.link(ob)
    out['ankle']={'scan_frames':len(samples),'samples':N*len(spec)*len(frames),'nearest':int(miss)}

def skyline(s,out):
    # Retain the stepped city and every rooftop penthouse. Open a view down
    # through the roofs; early sun glances off the western faces, while the
    # opposite banks disappear in particulate haze.
    for o in s.objects:
        name=' '.join(o.name.split())
        if not name.startswith('Hudson / ') or o.type!='MESH':continue
        row=int(name.split()[-1]);me=o.data
        v=H._basis(me)
        x,y,z=v.T
        top=np.percentile(z,99.1)+o.matrix_world.translation.z
        range_y=np.median(y)
        ref=(.004,-.017,-.033,-.059,-.083,-.116)[row]*range_y
        change=float(ref-top)
        o.delta_location.z+=change
        b=me.color_attributes.get('Bank')
        if b and b.domain=='POINT':
            C=np.empty((len(v),4),'f')
            b.data.foreach_get('color',C.ravel())
            # Smooth geographic variation across the banks. World metres,
            # not a UV or projected matte; individual windows remain intact.
            west=gate(x,92.,-116.)
            sun=g(x+.267*y,.182*y+13.)*gate(y,46.,247.)
            plume=g(x-119.,104.)*g(y-285.,141.)
            rooftop=(.81+.19*gate(z,np.median(z),z.max()))
            far=(5-row)/5.
            fog=xyz(.068+.170*far+.088*west+.19*sun,.084+.192*far+.096*west+.17*sun,.091+.203*far+.086*west+.145*sun)
            bank=C[:,:3]
            ochre=g(x+66.,56.)*g(y-188.,141.)*gate(z,np.median(z),z.max())
            face=mul(bank,(.926+.686*west+.684*sun)*rooftop)
            vapour=mul(fog,(.827+.38*far-.221*plume))
            C[:,:3]=face+vapour+xyz(.23*ochre,.189*ochre,.104*ochre)
            b.data.foreach_set('color',C.ravel())
            for m in me.materials:
                if not m or not m.use_nodes:continue
                nt=m.node_tree
                # Reduce only small-scale facade contrast on far buildings;
                # the glass and stanchions still shade the tower geometry.
                for node in list(nt.nodes):
                    if node.type!='EMISSION':continue
                    old=node.inputs[0].links[0].from_socket if node.inputs[0].is_linked else None
                    base=next((n for n in nt.nodes if n.type=='VERTEX_COLOR'),None)
                    if old is not None and base:
                        a=nt.nodes.new('ShaderNodeMixRGB');a.location=(219,-211)
                        a.label='Window contrast through morning air'
                        a.inputs[0].default_value=.176+.304*far
                        nt.links.new(old,a.inputs[1]);nt.links.new(base.outputs[0],a.inputs[2])
                        nt.links.new(a.outputs[0],node.inputs[0])
        me.update()
        out['banks'][row]=[round(float(range_y),1),round(change,2)]
    # Overcast hemisphere: enlarge the forms and open a warmer break in the
    # cloud to the west. This is the sky itself, including the indirect rays.
    if not s.world or not s.world.use_nodes:return
    nt=s.world.node_tree
    bg=next((o for o in nt.nodes if o.type=='BACKGROUND'),None)
    if not bg or not bg.inputs[0].is_linked:return
    port=bg.inputs[0].links[0].from_socket
    for n in list(nt.nodes):
        if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
            n.inputs[1].default_value=(1.734,1.612,6.86)
        if n.type=='TEX_NOISE':
            n.inputs['Roughness'].default_value=.547
    geo=nt.nodes.new('ShaderNodeNewGeometry');geo.location=(-1333,-958)
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');sep.location=(-1136,-943)
    nt.links.new(geo.outputs['Incoming'],sep.inputs[0])
    fl=nt.nodes.new('ShaderNodeMapRange');fl.clamp=True;fl.location=(-914,-896)
    nt.links.new(sep.outputs[0],fl.inputs[0])
    fl.inputs[1].default_value=-.491;fl.inputs[2].default_value=.411
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-683,-834)
    nt.links.new(fl.outputs[0],ramp.inputs[0])
    ramp.color_ramp.elements[0].color=(.249,.376,.409,1.)
    ramp.color_ramp.elements[1].color=(1.878,1.96,1.81,1.)
    ramp.color_ramp.elements.new(.421).color=(.578,.749,.763,1.)
    ramp.color_ramp.elements.new(.773).color=(1.243,1.354,1.247,1.)
    dim=nt.nodes.new('ShaderNodeMixRGB');dim.location=(-237,-782)
    dim.label='Overcast • diffuse light through the break'
    dim.inputs[0].default_value=.614
    nt.links.new(port,dim.inputs[1]);nt.links.new(ramp.outputs[0],dim.inputs[2])
    nt.links.new(dim.outputs[0],bg.inputs[0])

def regroup(me,verts):
    # Recover the original all-triangle stone batches in linear time.
    edges=np.empty((len(me.edges),2),'i')
    me.edges.foreach_get('vertices',edges.ravel())
    x=edges.min(axis=1);y=edges.max(axis=1)
    reach=np.arange(len(verts),dtype='i')
    np.maximum.at(reach,x,y)
    cut=np.nonzero(np.maximum.accumulate(reach)==np.arange(len(verts)))[0]+1
    starts=np.r_[0,cut[:-1]]
    sizes=cut-starts
    return np.repeat(np.add.reduceat(verts,starts,axis=0)/sizes[:,None],sizes,axis=0)

def grit(s,out):
    mats=set()
    for o in s.objects:
        tag=' '.join(o.name.split()).split('.')[0]
        if tag.startswith('Masonry / pillow'):
            o.delta_location.z-=.233
            continue
        if tag.startswith('Air / '):
            o.delta_scale.z*=.79;o.delta_location.z-=.149
            continue
        if tag.startswith('Shear / loose reinforcement'):
            o.delta_location.z+=.43
            continue
        if tag not in ('Marble dust / floor','Chippings / macro','Breaking light / quartz','West room / footprint'):continue
        me=o.data
        mats.update(m for m in me.materials if m and m.name.startswith('Dust'))
        if tag.startswith('West'):continue
        v=H._basis(me);initial=regroup(me,v);cen=initial.copy()
        x,y,z=cen.T
        keep=gate(np.abs(x),.805,2.56)+.55*gate(np.abs(y+1.13),1.14,2.23)
        # Retreat of consolidated dust along the drag track. The debris
        # remains on the floor, with a longer gravel ridge at either edge.
        size=.064+.72*sat(keep)
        if tag.startswith('Breaking'):size*=.63
        if tag.startswith('Chippings'):size*=.57
        ix=gate(np.abs(y+1.13),1.82,.59)*gate(abs(x),1.747,.83)
        cen[:,0]+=np.sign(x+.344)*.34*ix
        cen[:,2]*=size
        vv=cen+mul(v-initial,size)
        vv[:,2]-=.0011*ix
        me.vertices.foreach_set('co',np.ascontiguousarray(vv,'f').ravel());me.update()
        out['sweep'][tag]=len(v)
    for m in mats:
        if not m.use_nodes:continue
        nt=m.node_tree
        for b in list(nt.nodes):
            if b.type!='BSDF_PRINCIPLED':continue
            shiny='shard' in m.name or 'Chrome' in m.name
            a=nt.nodes.new('ShaderNodeMixRGB');a.blend_type='MULTIPLY';a.location=(-370,-1884)
            a.label='Fines after the impact'
            port=b.inputs['Base Color'];a.inputs[0].default_value=1.
            if port.is_linked:nt.links.new(port.links[0].from_socket,a.inputs[1])
            else:a.inputs[1].default_value=port.default_value
            a.inputs[2].default_value=(.39,.41,.43,1.) if not shiny else (.25,.28,.29,1.)
            nt.links.new(a.outputs[0],port)
            for key,k,d in [('Metallic',.417,0.),('Specular IOR Level',.48,0.),('Roughness',.41,.38)]:
                pin=b.inputs[key]
                if pin.is_linked:
                    old=pin.links[0].from_socket
                    q=nt.nodes.new('ShaderNodeMath');q.operation='MULTIPLY_ADD'
                    q.location=(-373,-2142-int(271*d));q.inputs[1].default_value=k;q.inputs[2].default_value=d
                    nt.links.new(old,q.inputs[0]);nt.links.new(q.outputs[0],pin)
                else:pin.default_value=k*pin.default_value+d

        if any(k in m.name for k in ('old water','worn limestone')):weather(m)

class Mason:
    def __init__(self,col,label,materials,seed):
        self.col=col;self.name=label;self.mats=materials
        self.v=[];self.f=[];self.m=[];self.r=random.Random(seed)
    def face(self,ix,f,k):
        self.f.append(tuple(ix+t for t in f));self.m.append(k)
    def box(self,p,dim,k,ang=(0.,0.,0.)):
        ix=len(self.v);R0=Euler(ang).to_matrix()
        for z in [-.5,.5]:
            for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
                self.v.append(Vector(p)+R0@V(x*dim[0],y*dim[1],z*dim[2]))
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.face(ix,f,k)
    def shaft(self,a,b,r,q,k,n=10):
        a=Vector(a);b=Vector(b)
        ii=len(self.v);basis=unit(b-a).to_track_quat('Z','Y')
        for p,rad in ((a,r),(b,q)):
            for j in range(n):
                phi=j*2*pi/n
                self.v.append(p+basis@V(rad*cos(phi),rad*sin(phi),0))
        for j in range(n):self.face(ii,(j,(j+1)%n,(j+1)%n+n,j+n),k)
        self.face(ii,range(n-1,-1,-1),k);self.face(ii,range(n,2*n),k)
    def stone(self,p,rad,k,tilt=None,n=6):
        # Stagger the fractured top and foot; keep a second abrupt plane
        # between them instead of a regular prism.
        r=self.r.uniform
        q=Euler(tilt or (r(-.37,.31),r(-.31,.55),r(0.,pi))).to_matrix()
        ix=len(self.v);origin=Vector(p);corners=[]
        for j in range(n):
            a=(j+r(-.224,.224))*2*pi/n
            f=r(.68,1.21)
            corners.append((rad[0]*f*cos(a),rad[1]*f*sin(a)))
        for h,fac in [(-.69,.91),(.288,1.),(.84,.79)]:
            for x,y in corners:
                self.v.append(origin+q@V(x*fac+r(-.09,.09)*rad[0],y*fac+r(-.09,.09)*rad[1],rad[2]*(h+r(-.251,.211))))
        for t in range(2):
            for j in range(n):
                a=ix+t*n+j;b=ix+t*n+(j+1)%n
                self.face(0,(a,b,b+n),k);self.face(0,(a,b+n,a+n),k)
        for j in range(1,n-1):
            self.face(ix,(0,j+1,j),k)
            self.face(ix+2*n,(0,j,j+1),k)
    def finish(self,bevel=0.):
        ob=mesh(self.col,self.name,self.v,self.f,self.mats,self.m)
        if bevel:
            mod=ob.modifiers.new('Fracture edges','BEVEL');mod.width=bevel;mod.segments=2
        return ob

def ground(col,stone):
    # Crescent of small displaced slate at the outside of the boot print.
    a=Mason(col,'Slate • lip of the drag track',stone,4835)
    u=a.r.uniform
    for j in range(1205):
        t=u(0.,1.);y=-1.779+.919*t
        x=-.719-.216*t+u(-.113,.104)+.079*cos(6.1*t)
        r=.0014+.0111*(a.r.random()**3.2)
        a.stone((x,y,.404*r),(1.57*r,r,.81*r),a.r.choice((0,0,2,4)),n=4)
    for j in range(106):
        t=u(0.,1.);y=-1.827+.938*t
        x=-.652-.283*t+u(-.057,.043)+.039*cos(9.2*t)
        r=.005+.029*a.r.random()**2.12
        a.stone((x,y,.26*r),(1.34*r,.93*r,.84*r),a.r.choice((0,2,2,4)),n=5)
    for x,y,r in ((-.702,-1.514,.057),(-.591,-1.643,.074),(-.873,-1.088,.051)):
        a.stone((x,y,.32*r),(1.34*r,1.77*r,.766*r),2,n=8)
    # Break the straight edge behind the planted legs. Gypsum facings
    # have split off the broken floor slabs and expose a course of lath.
    for j in range(127):
        x=u(.713,1.946);y=u(-.352,.533)
        r=.0091+.147*(a.r.random()**2.84)
        a.stone((x,y,.283*r),(1.478*r,.997*r,.767*r),a.r.choice((0,0,1,2,4)),n=5)
    a.stone((1.232,.26,.071),(.253,.521,.091),2,(.123,.033,.112),n=8)
    a.stone((1.265,.288,.156),(.354,.49,.048),4,(-.156,.09,.099),n=7)
    for j in range(4):
        x=1.417+.044*j
        a.shaft((x,.299,.177),(x+.182,-.193,.278+.08*cos(3.1*j)),.013,.011,5,7)
    for j in range(3):
        p=V(1.84+.208*j,.671+.048*j,.016)
        a.box(p+Z*.274,(.054,.111,.575),5,(-.078,.179,.41))
    # Slim, sharply-lit islands of broken formwork in front of the sill;
    # these fill the side banks without closing off the opening.
    for sd in (-1,1):
        for j in range(263):
            x=u(1.127,3.224);y=u(-2.703,1.846)
            r=.007+.079*(a.r.random()**2.036)
            a.stone((sd*x,y,.321*r),(1.51*r,.871*r,.561*r),a.r.choice((0,0,1,2,4)),n=5)
        for j in range(7):
            x=u(1.824,3.22);y=u(-1.631,1.337)
            r=.157+u(0.,.137)
            a.stone((sd*x,y,.037),(.96*r,1.163*r,.292*r),2,(.171,.063,.827),n=8)
        p=V(sd*2.98,2.67,.312)
        for j in range(5):
            a.box(p+V(sd*.029*j,.114*j,.053*j),(.122,.098,.918),2,(-.13,.287*sd,.18))
    a.finish()

def breach(s,col,out):
    stone=[material('Blue schist',(.032,.042,.053),.52,.11,grain=26.),
           material('Chalk and pitch',(.087,.091,.089),.56,.074,grain=45.),
           material('Gunmetal shale',(.047,.057,.066),.42,.186,grain=23.),
           material('Mica',(.15,.166,.163),.54,.072,grain=83.),
           material('Concrete',(.065,.072,.073),.65,.04,grain=63.),
           material('Split stud',(.023,.032,.036),.39,.511,grain=36.)]
    a=Mason(col,'Breach • left jamb and return',stone,7119)
    u=a.r.uniform
    for side in (-1,1):
        for j in range(96):
            x=u(2.018,5.03)
            y=u(1.64,3.573)
            r=u(.057,.286)*(1.+.43*(x-2.))
            z=.014+.135*(x-2.14)+u(-.13,.093)
            a.stone((side*x,y,z),(r*1.36,r*.87,r*.917),a.r.choice((0,0,1,2,4)))
        for j in range(15):
            x=u(2.6,4.77)
            p=V(side*x,u(2.209,3.61),u(.11,.33))
            end=p+V(side*u(-.53,.44),u(-.81,.52),u(.128,.711))
            a.shaft(p,end,.011,.008,5,6)
        for j in range(2):
            q=side*(3.25+j*.195)
            a.box((q,2.294,.376),(.35,.23,.951),5,(.19,-.21*side,-.14))
            a.box((q+side*.102,2.182,.413),(.039,.042,.919),2,(.19,-.21*side,-.14))
        a.box((side*3.06,2.842,.213),(.87,.42,.398),0,(.17,-.36*side,.11))
    a.finish(.0043)
    a=Mason(col,'Strata • collapsed ledges',stone,12986)
    u=a.r.uniform
    for j in range(420):
        x=u(-3.792,-1.671);y=u(-3.252,-.104)
        t=gate(abs(x),1.621,2.61)
        r=.013+.174*(a.r.random()**3.3)*float(t)
        a.stone((x,y,.003+.191*r),(r*1.19,r*.758,r*.71),a.r.choice((0,0,1,2,4)),n=5)
    for j in range(175):
        x=u(1.57,3.524);y=u(-2.292,1.817);r=.012+.162*a.r.random()**2.4
        a.stone((x,y,.043+.36*r),(r*1.34,r*.917,r*.646),a.r.choice((0,1,2,2,4)),n=5)
    for j in range(3):
        a.stone((-2.64,.943-.29*j,.026+.063*j),(.448,.352,.098),2,(-.07,-.18,.37),9)
    a.finish()
    a=Mason(col,'Scree • west aisle',stone,11357)
    u=a.r.uniform
    for j in range(3084):
        x=u(-5.731,-2.956);y=u(-3.724,.55)
        mag=.0054+.036*a.r.random()**2.97
        if y< -1.42:mag*=1.21
        a.stone((x,y,.34*mag),(mag*1.16,mag*.92,mag*.77),a.r.choice((0,1,2,2,3,3,4)),n=4)
    for j in range(78):
        x=u(-5.616,-3.711);y=u(-3.043,-1.693)
        r=u(.024,.088)
        a.stone((x,y,.029),(r*1.17,r*.894,.771*r),a.r.choice((0,0,0,2,2,4)),n=6)
    for j in range(8):
        x=u(-5.023,-4.33);y=u(-2.108,-1.411)
        a.stone((x,y,.037),(u(.118,.297),u(.125,.317),u(.06,.134)),a.r.choice((0,2)),n=7)
    a.finish()
    a=Mason(col,'Granulate • shoe drag',stone,40881)
    u=a.r.uniform
    for j in range(4160):
        x=u(-1.286,.674);y=u(-2.,-.384)
        if x>-.649 and x<.43 and -.93>y> -1.43 and a.r.random()>.26:continue
        r=.0011+.0058*(a.r.random()**2.91)
        a.stone((x,y,.12*r),(r*1.4,r,.64*r),a.r.choice((0,0,2,4)),n=4)
    for j in range(123):
        x=u(-1.117,-.895);y=u(-1.592,-.868)
        r=.005+.039*a.r.random()**3.7
        a.stone((x,y,.283*r),(r*1.46,r,.72*r),a.r.choice((0,2,4)),n=6)
    a.finish()
    ground(col,stone)
    wallburst(col,stone,out)
    out['rubble']='West ledge, under-sill shear, separated scree, granulate'


def wallburst(col,stone,out):
    # West spandrel broken loose by the two doubles. The facing, backing
    # concrete and buried rebar tumble together. The oblique lens goes past
    # their western ends, never through the debris. The second, softer
    # cluster is sheared off and slides across the floor behind the sparks.
    rng=random.Random(31763);u=rng.uniform
    count=0
    def throw(name,center,radii,kind,vel,rpm,born,bias=(0.,0.,0.),bar=False):
        nonlocal count
        m=Mason(col,name,stone,8089+count);count+=1
        a,b,c=radii
        m.stone((0.,0.,0.),radii,kind,(0.,0.,0.),n=6)
        if max(radii)>.241:
            # Split edges and chips embedded along the leading plane.
            for j in range(9):
                rad=u(.048,.134)
                p=V(a*u(-.77,.81),b*u(-.84,-.57),c*u(-.646,.68))
                m.stone(p,(a*rad*2.3,b*rad,c*rad),rng.choice((0,2,4)),n=4)
        if bar:
            p=V(-.11*a,.13*b,.11*c);end=p+V(.18*a,-.33*b,1.28*c)
            m.shaft(p,end,.011,.011,5,7)
            m.shaft(end,end+V(.399*a,-.273*b,.443*c),.011,.009,5,7)
            m.shaft(p,p+V(.078*a,-.323*b,-1.31*c),.015,.013,5,7)
        ob=m.finish()
        appearance(ob,2342,2389)
        center=Vector(center);w=Vector(vel);spin=Vector(rpm)
        # One ballistic impact, a smaller bounce, then a frictional skid.
        floor=max(.006,.641*min(radii))
        impact=(w.z+math.sqrt(max(.0,w.z**2+19.62*(center.z-floor))))/9.81
        for f in [2341,2342,2343,2344,2346,2348,2350,2352,2354,2356,2358,2361,2364,2367,2372,2377,2383,2389]:
            t=max(.0,(f-born)/24.)
            run=min(t,impact)
            skid=max(.0,t-impact)
            travel=run+.238*(1.-math.exp(-3.8*skid))
            p=center+w*travel
            p.z=center.z+w.z*run-4.905*run*run
            if skid>0.:
                p.z=floor+min(.12,.21*max(radii))*abs(sin(skid*14.31))*math.exp(-3.27*skid)
            ob.location=p
            ob.rotation_euler=Vector(bias)+spin*(run+.411*(1.-math.exp(-3.31*skid)))
            ob.keyframe_insert('location',frame=f,group='Spandrel collapse')
            ob.keyframe_insert('rotation_euler',frame=f,group='Spandrel collapse')
    for i in range(29):
        # Staggered vertical bays, with gaps where the first bracing tore.
        if i<15:
            row,col0=divmod(i,5)
            x=-1.51+.571*col0+u(-.073,.077)
            y=3.723+u(-.086,.086)
            z=2.116+.622*row+u(-.081,.108)
            wide=u(.251,.414);high=u(.273,.463);thin=u(.122,.295)
        else:
            x=u(-1.942,1.621)
            y=u(4.17,5.03);z=u(1.698,3.641)
            wide=u(.112,.291);high=u(.161,.447);thin=u(.068,.256)
        vel=(u(-.937,1.13),u(-7.928,-3.307),u(-3.616,.674))
        throw('Breach • backing %02d'%i,(x,y,z),(wide,thin,high),rng.choice((0,0,2,4)),
              vel,(u(-6.,5.13),u(-4.,7.),u(-6.,7.)),u(2340.3,2343.78),(u(-.73,.2),u(-.34,.32),u(-.29,.55)),i%4==1)
    for i in range(92):
        r=u(.017,.102)
        throw('Breach • ejecta %02d'%i,(u(-2.123,1.913),u(3.339,5.648),u(1.43,4.173)),
              (r,r*u(.34,.92),r*u(.899,2.43)),rng.choice((0,1,2,3,4)),
              (u(-1.156,2.62),u(-9.622,-3.56),u(-4.745,1.79)),
              (u(-19.,17.),u(-14.,16.),u(-17.,19.)),u(2340.19,2344.09))
    # A fractured band of moulding and the slab tumbling past it.
    throw('Breach • stone at the skid',(-2.127,3.117,2.619),(.191,.287,.335),1,
          (-.778,-6.778,-2.12),(-5.512,.348,.513),2341.76,(.367,.219,-.121),True)
    throw('Breach • broken edge',(-2.226,3.268,1.462),(.102,.814,.112),4,
          (-.916,-8.273,-.137),(.71,.741,1.661),2342.08,(.091,.318,-.684))
    out['falling_spandrel']=count

def doorway(s,col):
    # The west wall recedes obliquely behind two fluted limestone piers.
    # Replace the row of flat amber square inserts with opal sconces and
    # continuous dark bronze skirting in the return.
    for o in s.objects:
        if o.type=='LIGHT' and o.name.startswith('West • amber slit'):
            scale(o.data,'energy',.08)
    for m in bpy.data.materials:
        if not m.name.startswith('West • amber opal') or not m.use_nodes:continue
        for b in m.node_tree.nodes:
            if b.type=='BSDF_PRINCIPLED':
                b.inputs['Emission Strength'].default_value=0.
                b.inputs['Base Color'].default_value=(.02,.022,.028,1.)
    mats=[material('Pilaster • chalk',(.083,.099,.103),.59,.09,grain=9.1),
          material('Bronze without polish',(.034,.027,.023),.39,.63,grain=67.),
          material('Teal in the joint',(.014,.024,.033),.51,.21,grain=7.6),
          material('Mint grey trim',(.048,.062,.067),.42,.23,grain=48.),
          material('West • turn of the glass',(.948,.388,.121),.32,.07,3.96),
          material('Ebonite rails',(.011,.016,.021),.38,.54)]
    m=Mason(col,'West • columns and window returns',mats,11509)
    for i,(x,y,ax,depth) in enumerate([(5.106,-.863,1.63,.782),(2.99,-3.83,.54,.47),
                                        (4.53,-7.769,1.29,.51),(6.39,-5.314,.831,.54)]):
        m.box((x,y,2.437),(depth,ax,4.941),0 if i<2 else 3)
        m.box((x,y,.362),(depth+.124,ax+.141,.727),3)
        m.box((x,y,.729),(depth+.201,ax+.16,.084),1)
        m.box((x,y,4.463),(depth+.17,ax+.184,.139),3)
        for sd in (-1,1):
            for j in range(5):
                u=y+sd*(ax*.49-.032*j)
                m.box((x-depth*.515,u,2.57),(.055,.019,3.638),2 if j%2==0 else 0)
            m.box((x-depth*.532,y+sd*ax*.489,2.583),(.088,.036,3.663),1)
        for j in range(-3,4):
            m.box((x-depth*.51,y+.062*j,2.463),(.018,.026,3.31),0 if i<2 else 3)
    m.box((5.181,-7.763,2.431),(.193,6.807,4.86),2)
    for z in (.17,.84,2.883,3.609,4.464):
        m.box((5.026,-7.764,z),(.098,6.808,.059),5)
    m.box((4.069,-5.362,1.303),(.077,.102,2.61),1,(0.,-.218,0.))
    for n,(x,y,z,r) in enumerate([(4.054,-7.769,2.047,1.),
                                    (4.792,-6.16,1.542,.84),(.794,-10.012,1.578,.92),
                                    (5.879,-5.407,1.936,.73)]):
        at=V(x,y,z)
        m.box(at+V(.166,0.,0.),(.36,.081,.107),1)
        m.shaft(at-Z*(.261*r),at+Z*(.266*r),.057*r,.165*r,4,16)
        for t,rad in [(-.272,.071),(.031,.127),(.275,.181)]:
            m.shaft(at+Z*((t-.014)*r),at+Z*((t+.014)*r),rad*r,rad*r,1,16)
        m.shaft(at-Z*(.367*r),at-Z*(.272*r),.026*r,.063*r,1,12)
        lp=bpy.data.lights.new('Check  /  Bronze • cove %02d'%n,'POINT')
        lp.energy=12.6*r*r;lp.color=(1.,.374,.123);lp.shadow_soft_size=.199
        ob=bpy.data.objects.new(lp.name,lp);col.objects.link(ob);ob.location=at+V(-.065,.084,.31)*r
    for i in range(5):
        x=5.13+.41*i;m.box((x,.338,1.274),(.034,.041,2.57),1,(.029,-.11,.03))
    for i in range(4):
        m.box((5.94,.314,1.922-.37*i),(2.172,.047,.046),3,(.019,.104,.005))
    m.finish(.0031)

def flakes(col):
    # Plaster and insulation lifted off the lip by the updraft. Use only
    # real, rotating pieces at various depths in the broken opening.
    mat=[material('White ash',(.388,.35,.273),.89),material('Cut felt',(.062,.078,.091),.68),
         material('Cork',(.096,.084,.053),.88)]
    rng=random.Random(24188);u=rng.uniform
    for i in range(9):
        a=Mason(col,'In the updraft • %02d'%i,mat,332+i)
        for j in range(16):
            r=u(.004,.017)
            a.stone((u(-5.44,5.31),u(-2.167,2.29),u(-.47,2.61)),(2.23*r,.81*r,r*.29),rng.choice((0,1,1,2)),n=4)
        ob=a.finish()
        appearance(ob,2390,2467)
        for f in (2390,2412,2431,2452,2467):
            t=(f-2390)/24.
            ob.location=(.33*t+cos(i+t*.72)*.273,2.29-.757*t,.627+.872*t-.226*t*t+.224*sin(.78*t+i))
            ob.rotation_euler=(.331*sin(t*.693+i),.39*cos(t*.482+i),t*(.15+.03*i))
            for property in ('location','rotation_euler'):ob.keyframe_insert(data_path=property,frame=f)

def dust(col,name,shot,keys,rgb,scale,seed,rot=0.):
    # Bounded, deforming ellipsoid of particulate matter with an advected
    # 3-D density field. The outer falloff goes exactly to zero before the
    # enclosing geometry; no alpha meshes or camera-facing smoke.
    m=bpy.data.materials.new('Check  /  '+name);m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear()
    def node(t,x,y):
        q=nt.nodes.new('ShaderNode'+t);q.location=(x,y);return q
    def connect(port,val):
        if hasattr(val,'is_output'):nt.links.new(val,port)
        else:port.default_value=val
    def op(typ,x,y,a,b):
        q=node('Math',x,y);q.operation=typ
        connect(q.inputs[0],a);connect(q.inputs[1],b)
        return q.outputs[0]
    xyz=node('TexCoord',-1863,170).outputs['Generated']
    vp=node('VectorMath',-1655,255);vp.operation='DISTANCE'
    connect(vp.inputs[0],xyz);vp.inputs[1].default_value=(.5,.5,.5)
    fall=node('MapRange',-1390,314);fall.clamp=True;fall.interpolation_type='SMOOTHSTEP'
    connect(fall.inputs[0],vp.outputs['Value'])
    fall.inputs[1].default_value=.493;fall.inputs[2].default_value=.084
    ad=node('VectorMath',-1624,-81);ad.operation='ADD';connect(ad.inputs[0],xyz)
    n=node('TexNoise',-1381,-21);connect(n.inputs[0],ad.outputs[0])
    n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=3.3
    n.inputs['Roughness'].default_value=.594;n.inputs['Distortion'].default_value=.31
    amount=op('SUBTRACT',-1168,45,n.outputs[0],.315)
    amount=op('MAXIMUM',-964,51,amount,0.)
    amount=op('MULTIPLY',-766,127,amount,fall.outputs[0])
    amount=op('MULTIPLY',-569,89,amount,4.94)
    d=op('MULTIPLY',-364,212,amount,0.)
    q=op('MULTIPLY',-362,-32,amount,0.)
    body=node('VolumePrincipled',-87,172)
    body.inputs['Color'].default_value=(*rgb,1.)
    body.inputs['Emission Color'].default_value=(*rgb,1.)
    body.inputs['Anisotropy'].default_value=.165
    connect(body.inputs['Density'],d);connect(body.inputs['Emission Strength'],q)
    final=node('OutputMaterial',292,238);connect(final.inputs['Volume'],body.outputs[0])
    a=Mason(col,name,[m],seed);a.box((0.,0.,0.),(2.,2.,2.),0)
    o=a.finish();o.display_type='WIRE'
    o.rotation_euler=(0.,0.,rot)
    lo,hi=CUTS[shot-49:shot-47]
    appearance(o,lo,hi-1)
    for f,pos,r,density,gain in keys:
        time=(f-lo)/24.
        ad.inputs[1].default_value=(.637*seed+.024*time,.121*time,-.097*time)
        ad.inputs[1].keyframe_insert(data_path='default_value',frame=f)
        for port,power in [(d,density),(q,gain)]:
            sock=port.node.inputs[1];sock.default_value=power
            sock.keyframe_insert(data_path='default_value',frame=f)
        o.location=pos;o.scale=r
        for path in ('location','scale'):o.keyframe_insert(data_path=path,frame=f)
    return o

def air(col):
    pale=(.537,.631,.653);cold=(.331,.391,.437)
    dust(col,'Breach • burden of dust',49,[
        (2342,(.0,2.24,2.21),(3.24,2.21,3.18),.622,.0019),
        (2348,(-.59,1.66,1.744),(3.93,3.616,2.94),.226,.009),
        (2355,(-1.729,-.76,1.16),(3.417,4.816,2.264),.142,.012),
        (2366,(-1.917,-.634,.67),(3.921,4.831,1.676),.163,.0113),
        (2385,(-2.162,-.262,.441),(3.882,4.731,1.474),.103,.0079),
        (2389,(-2.191,-.204,.42),(3.862,4.73,1.412),.091,.0081)],pale,4.68,84,.12)
    dust(col,'Low • arcing glove',49,[
        (2342,(.414,-2.4,.416),(1.1,.8,.63),0.,0.),
        (2353,(.12,-2.513,.489),(1.796,1.423,.969),.167,.013),
        (2365,(.072,-3.966,.397),(2.717,1.714,.82),.292,.019),
        (2384,(-.67,-4.86,.43),(2.193,1.873,.967),.258,.019),
        (2389,(-.83,-4.91,.43),(2.333,1.945,1.051),.239,.019)],(.112,.379,.428),5.19,114)
    dust(col,'Breach • left return',50,[
        (2390,(-1.841,-1.118,.71),(2.781,2.36,1.182),.191,.014),
        (2403,(-1.824,-1.446,.84),(2.552,2.46,1.647),.187,.012),
        (2415,(-1.843,-1.67,.81),(2.863,2.781,1.622),.136,.0097),
        (2425,(-1.544,-1.99,.59),(2.714,2.859,1.723),.361,.024),
        (2449,(-1.997,-2.327,.469),(2.71,2.731,1.624),.368,.0237),
        (2467,(-1.987,-2.669,.47),(2.938,3.042,1.594),.282,.019)],pale,3.89,167,.26)
    dust(col,'Breach • dark return',50,[
        (2390,(2.176,.874,.487),(2.48,2.971,1.78),.824,.022),
        (2417,(2.634,.696,.644),(2.46,3.15,1.34),.375,.014),
        (2449,(2.36,-.294,.531),(2.298,3.317,1.31),.374,.018),
        (2467,(2.196,-.604,.476),(2.47,3.623,1.16),.327,.017)],cold,4.21,41,-.54)
    dust(col,'Chalk • left heel',51,[
        (2468,(-.749,-.736,.229),(.762,.608,.547),.928,.133),
        (2480,(-.714,-.826,.23),(.654,.543,.505),.679,.128),
        (2487,(-.658,-.935,.13),(.81,.692,.382),1.172,.131),
        (2497,(-.834,-.873,.174),(.739,.646,.477),.749,.111),
        (2506,(-.782,-.826,.185),(.746,.652,.481),.654,.091),
        (2513,(-.831,-.894,.171),(.834,.784,.471),1.173,.121),
        (2517,(-.901,-.922,.178),(.963,.842,.488),1.091,.094)],pale,4.627,92,-.32)
    dust(col,'Grey underwash • disturbed plaster',51,[
        (2468,(.447,-.403,.495),(1.991,1.341,.971),.881,.095),
        (2492,(.411,-.41,.39),(1.778,1.347,.926),.782,.081),
        (2517,(.388,-.48,.381),(1.933,1.357,.89),.672,.076)],cold,3.32,15)
    for f,y in [(2485,-1.23),(2510,-1.035)]:
        dust(col,'Toe strike • %04d'%f,51,[
            (f-2,(-.54,y,.012),(.22,.17,.09),0.,0.),
            (f+1,(-.579,y,.032),(.351,.273,.098),1.797,.085),
            (f+4,(-.603,y-.024,.053),(.458,.29,.142),1.365,.077),
            (f+11,(-.686,y-.088,.085),(.603,.378,.183),.489,.036),
            (f+20,(-.77,y-.184,.117),(.681,.512,.244),0.,0.)],(.332,.477,.541),5.66,f)


def ember_spray(s,col,out):
    # Low magnesium skip following the actual gauntlet socket. The bright
    # tails trail the skid rather than leaving a static luminous arc.
    source=next((ob for ob in bpy.data.objects if ' '.join(ob.name.split())=='GX / corona'),None)
    if source is None:return
    b=Tracks(source,2342,2389,{2342})
    def origin(f):
        v=Vector(b.read('location',f,source.location))
        v.z=max(.097,v.z-.057)
        v.x-=.126
        return v
    m=bpy.data.materials.new('Check  /  Iron at yellow heat')
    m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    em=t.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(1.,.538,.189,1.);em.inputs[1].default_value=81.
    e=t.nodes.new('ShaderNodeOutputMaterial');e.location=(321,24);t.links.new(em.outputs[0],e.inputs[0])
    m.cycles.emission_sampling='NONE'
    # Group chips by launch tick. Each batch has its own common parent
    # translation and an animated mesh key for its individual trajectories.
    rng=random.Random(48813);u=rng.uniform
    count=0
    for frame in [2350,2351,2352,2353,2354,2355,2356,2357,2358,2359,2360,2362,2365,2374,2379,2381,2383,2385,2387]:
        late=frame>=2370
        num=16 if late else (129 if frame<=2357 else 47)
        src=origin(frame)
        grains=[]
        for i in range(num):
            a=src+V(u(-.071,.086),u(-.09,.153),u(-.021,.019))
            if late:
                velocity=V(u(-.85,.18),u(-.622,.431),u(.541,1.582))
                length=u(.007,.029);rad=u(.0018,.0049)
            else:
                upward=u(.631,1.463) if i%6 else u(2.337,4.287)
                velocity=V(u(-4.32,-.041),u(.43,5.061),upward)
                length=u(.036,.117);rad=u(.0023,.0062)
            grains.append((a,velocity,length,rad,rng.randint(4,9)))
        tri=[(0,2,1),(0,3,2),(0,4,3),(0,1,4),(5,1,2),(5,2,3),(5,3,4),(5,4,1)]
        faces=[tuple(i*6+b for b in f) for i in range(num) for f in tri]
        def shape(j):
            t=j/24.;v=[]
            for a,velocity,length,rad,life in grains:
                p=a+t*velocity-Z*(4.905*t*t);p.z=max(.004,p.z)
                fade=beat(j,-1,0,life-3,life)
                d=unit(velocity-Z*(9.81*t))
                if p.z<=.0041:d=unit(V(d.x,d.y,.03))
                b=unit(d.cross(Z));n=unit(b.cross(d))
                r=fade*rad;end=d*(fade*length)
                v.extend((p-end*.82,p+r*b,p+r*n,p-r*b,p-r*n,p+end*.18))
            return v
        ob=mesh(col,'Iron • %04d'%frame,shape(0),faces,[m])
        ob.visible_shadow=False;ob.data.update()
        ob.shape_key_add(name='Basis',from_mix=False)
        for k in range(1,10):
            kb=ob.shape_key_add(name='After %d frames'%k,from_mix=False)
            kb.data.foreach_set('co',np.asarray(shape(k),dtype='f').ravel())
            for dt,value in [(-1,0.),(0,1.),(1,0.)]:
                kb.value=value;kb.keyframe_insert(data_path='value',frame=frame+k+dt,group='Advance and cool')
        appearance(ob,frame,min(frame+8,2389))
        count+=num
    out['iron']=count

def light(s,col,links,hold,out):
    from cues import alter
    powers={'Book / giant':(.43,.623,.76),'Rim / West sun':(.66,.902,.96),
            'Light box / west':(.76,.982,1.026),'Floor light / left':(.72,.73,.87),
            'Breach / reflection':(.624,.628,.816),'Ledge / edge':(.744,.874,.919),
            'Wrap / silver':(.677,.615,.746),'Bounce / right':(.61,.76,.882),
            'West • rake at the ankle':(1.,1.,.784)}
    for ob in list(bpy.data.objects):
        name=' '.join(ob.name.split())
        if ob.type=='LIGHT' and name=='Flare / concrete':
            scale(ob.data,'energy',.156)
        if ob.type!='LIGHT' or name not in powers:continue
        gains=powers[name]
        alter(ob.data,'energy',{f:gains[0 if f<2390 else (1 if f<2468 else 2)] for f in range(2342,2518)})
    def area(shot,name,pos,aim,size,power,tint,link=None,track=None,h=1.,angle=81.,gloss=1.):
        data=bpy.data.lights.new('Checks  /  '+name,'AREA')
        data.energy=power;data.shape='RECTANGLE';data.size=size;data.size_y=h*size
        data.color=tint;data.spread=radians(angle);data.specular_factor=gloss
        ob=bpy.data.objects.new(data.name,data);col.objects.link(ob)
        if link and len(links[link].objects):ob.light_linking.receiver_collection=links[link]
        lo,hi=CUTS[shot-49:shot-47]
        appearance(ob,lo,hi-1)
        ob.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        ob.location=pos
        if track is not None:
            for f in range(lo,hi):
                ob.location=hold[f][track]+Vector(pos)
                ob.keyframe_insert(data_path='location',frame=f,group='Dolly • '+name)
        out['lights'].append([name,power])
        return ob
    warm=(1.,.927,.824);silver=(.844,.937,1.);pale=(.642,.841,.963)
    actor='All doubles'
    area(50,'Light through scuffed curls',(-.613,.231,.519),(-.022,-.054,.067),.512,4.74,silver,'Hair',1,h=.34,angle=81.)
    # Tall glass to the left and a sharp strip in the torn ceiling.
    area(49,'Cold break across pilasters',(-2.51,1.35,3.172),(2.177,-1.881,1.17),2.22,143.,pale,h=.76,angle=72.)
    area(49,'Shoulder blade at impact',(-1.11,1.34,1.66),(-.1,-.46,.085),1.364,19.36,warm,actor,0,h=.38,angle=72.)
    area(49,'Shoulder • trace of daylight',(.82,.472,1.327),(-.274,-.7,-.09),1.027,9.41,silver,actor,0,h=.28,angle=73.)
    area(49,'Catch the sole',(-1.626,-.511,.137),(-.59,-.11,-.541),.793,2.64,warm,actor,0,h=.74,angle=66.)
    area(49,'Arm • west return',(-.598,-1.931,.164),(-.174,-.937,-.166),.697,2.51,pale,actor,0,h=.58,angle=76.)
    area(49,'Low horizon bounce',(-4.023,-.226,.641),(-3.316,-2.166,.03),1.946,17.9,pale,h=.43,angle=63.)
    # The reflected strike at the wrist is cyan; it falls away after the
    # first contact so the surviving incandescence reads as isolated sparks.
    power=bpy.data.lights.new('Checks  /  Capacitor spike','POINT')
    power.color=(.023,.676,.977);power.shadow_soft_size=.078
    arc=bpy.data.objects.new(power.name,power);col.objects.link(arc);appearance(arc,2342,2389)
    old=next((o for o in s.objects if o.name.startswith('GX • corona 1')),None)
    # The source of the corona is in a time-gated collection instance.
    # Bake the actual socket positions; a constraint to the instance origin
    # would otherwise park the flash on the far side of the hall.
    socket=next((o for o in bpy.data.objects if ' '.join(o.name.split())=='GX / corona'),None)
    if socket:
        b=Tracks(socket,2342,2389,{2342})
        for f in range(2342,2390):
            arc.location=Vector(b.read('location',f,socket.location))+V(-.094,-.019,.069)
            arc.keyframe_insert('location',frame=f,group='Discharge socket')
    elif old:
        follow=arc.constraints.new('COPY_LOCATION');follow.target=old
    else:arc.location=(.16,-4.72,.136)
    for f,w in [(2342,1.8),(2351,6.74),(2356,17.21),(2366,3.89),(2371,.37),(2377,1.12),(2383,4.71),(2385,9.38),(2389,2.67)]:
        power.energy=w;power.keyframe_insert('energy',frame=f)
    # The charge runs across the left jamb. The return is kept low so that
    # the jaw, not the full chest, turns into the light.
    area(50,'Key • broken limestone',(-1.684,.88,1.125),(-.076,.327,-.187),1.248,13.31,warm,actor,1,h=.56,angle=78.)
    area(50,'Trapezius and crown',(-.686,.732,1.084),(-.08,.215,-.077),.891,7.41,silver,actor,1,h=.344,angle=82.)
    area(50,'Bronze on cheek',(-.747,-.372,.341),(-.011,-.091,-.017),.536,1.12,(1.,.947,.859),'Expression',1,h=.778,angle=82.)
    area(50,'Brow • single facing',(.462,-.453,.293),(.063,-.119,.012),.299,.219,silver,'Expression',1,h=.56,angle=65.)
    area(50,'Enamel through lip',(-.334,-.71,-.167),(-.019,-.174,-.13),.413,.413,(.891,.925,.916),'Teeth',1,h=.46,angle=61.)
    area(50,'Right arm • blue return',(.649,.553,.723),(.178,.438,-.176),.893,3.265,pale,actor,1,h=.437,angle=83.)
    area(50,'Loaded thigh return',(.582,-1.261,.164),(.253,-.64,-.221),1.06,2.32,warm,actor,0,h=1.11,angle=81.)
    area(50,'Skylight over the foothold',(.723,1.319,1.112),(-.136,-1.037,.082),2.78,42.16,silver,h=.296,angle=57.)
    area(50,'Shutter on the floor',(-2.851,1.914,2.54),(-1.63,-1.68,.01),1.817,49.93,warm,h=.46,angle=63.)
    area(51,'Low wash • powdered slate',(-.709,-.661,.294),(-.43,-1.374,-.023),.673,1.393,pale,h=.274,angle=71.)
    area(51,'Far arch bounce',(-.063,-.669,.572),(.211,-1.512,.196),.531,2.872,pale,h=.817,angle=61.)
    # Glancing light, not an emissive shoe. The broader source catches the
    # compressed pads; the narrow one delineates the ankle and Achilles.
    area(51,'Rear slit • rim at the ankle',(-.459,-.209,.728),(-.426,-.917,.197),.518,3.86,silver,'Arch',h=.46,angle=76.)
    area(51,'Forefoot • plaster bounce',(-1.043,-1.335,.372),(-.468,-1.129,.097),.513,.349,(.646,.831,.923),'Arch',h=.72,angle=76.)
    area(51,'Wet edge • outer heel',(-.84,-.631,.636),(-.426,-.849,.17),.358,1.364,(1.,.971,.924),'Arch',h=.468,angle=63.)
    area(51,'Toe plane • nail catch',(-.633,-1.617,.297),(-.508,-1.15,.059),.293,.193,pale,'Arch',h=.51,angle=63.)
    area(51,'Silver ridge over the lath',(.156,.644,.963),(1.16,.168,.147),.774,9.79,pale,h=.716,angle=71.)
    area(51,'Shaved flint',(-.711,-.272,.584),(-.443,-.974,.139),.421,1.568,warm,'Arch',h=.174,angle=71.)
    area(51,'Light in the fines',(-.401,-.184,.594),(-1.114,-.993,.088),.704,2.06,silver,h=.661,angle=77.)

def apply(s,ctx):
    if ctx['take']!='Collision' or s.get('Counterweight'):return {}
    before=s.frame_current
    out={'marks':{},'anatomy':{},'sweep':{},'banks':{},'lights':[]}
    new=bpy.data.collections.new('22  /  Counterweight • the west rooms');s.collection.children.link(new)
    def child(name):
        c=bpy.data.collections.new(name);new.children.link(c);return c
    rig,hold=playback(s,out)
    print('CHECK / POSE',out['marks'],flush=True)
    actor,links=surfaces(s,rig,out)
    silk=child('22a  /  Under tension')
    windblown(s,links,out)
    bond=armature_silk(silk,rig,actor,out)
    plantar(s,silk,rig,actor,links,out)
    if bond:links['All doubles'].objects.link(bond)
    print('CHECK / SURFACES',out['anatomy'],flush=True)
    s.frame_set(2451);bpy.context.view_layer.update()
    skyline(s,out);grit(s,out)
    stage=child('22b  /  Breached foyer')
    doorway(s,stage);breach(s,stage,out)
    print('CHECK / SET',out['banks'],flush=True)
    airspace=child('22c  /  Churn and fallout')
    air(airspace);flakes(airspace);ember_spray(s,airspace,out)
    light(s,child('22d  /  Morning through dust'),links,hold,out)
    s.frame_set(before);bpy.context.view_layer.update()
    s['Counterweight']='1.2 • native FK, contact plies, toe rocker, breach and gypsum'
    return out
