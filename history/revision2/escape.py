"""Exit / the long diving take, facade catch, compression and release.
Second blocking pass after movement.py. 4.5 LTS, native FK and keyed optics.
All XY readings are numeric performance marks from the 960 x 401 active gate;
the source is not read, projected or emitted. No handler or runtime dependency.
"""
from math import sin,cos,radians,sqrt
import bpy
from mathutils import Quaternion,Vector
from movement import V,X,Y,Z,O,unit,rail,R,ease,beat,sat,suf,align,limit,Tracks,Camera,find_cast

LR=(-1,1)
def tr(f,pts):return V(*rail(f,pts))
def grip(p,sd,t,spread=6.):
    p.fingers(sd,(t*.79,t*.91,t,t*1.04,.19+t*.56),spread)
def arm(p,sd,tip,pole,distal,dorsal,curl,spread=6.):
    p.ik(sd,False,tip,pole,rebuild=True)
    a=unit(p.at('Hand'+suf(sd))-p.at('Forearm'+suf(sd)))
    d=unit(distal,a)
    if a.dot(d)<.17:d=unit(a*.19+unit(d-a*d.dot(a))*.979)
    p.wrist(sd,d,dorsal)
    grip(p,sd,curl,spread)
def arm_len(h,sd=-1):
    j=h.at('Forearm'+suf(sd))
    return (h.at('UpperArm'+suf(sd))-j).length+(h.at('Hand'+suf(sd))-j).length
def mark(c,x,y,depth):
    return c.p+c.q@V((x-480.+960.*c.sx)*depth*c.width/(960.*c.l),
                     (200.5-y+960.*c.sy)*depth*c.width/(960.*c.l),-depth)
def lens(target,direction,depth,lens,x,y,r,c):
    q=unit(direction).to_track_quat('-Z','Y')@Quaternion(Z,radians(r))
    p=target-q@V((x-480.+960.*c.sx)*depth*c.width/(960.*lens),
                 (200.5-y+960.*c.sy)*depth*c.width/(960.*lens),-depth)
    return p,q,lens

def blend(dst,alt,w):
    if not w:return
    p=dst.at('Pelvis').lerp(alt.at('Pelvis'),w)
    for b in sorted((dst.dirty|alt.dirty)-{'root'}):
        dst.setq(b,alt.local(b),w)
    dst.move(p-dst.at('Pelvis'))

def charge(f,s,h,c,out):
    # Opening shoulder reverse. Hulk drives with his shoulders *below* the
    # camera. The small actor stays in the strip of daylight above the traps,
    # then steps into the silhouette before the camera circles the tackle.
    x,y,z,yaw,tilt,twist=rail(f,[
      (1168,.269,1.61,.825,187.,54.,-3.),(1174,.247,1.704,.865,191.,52.,-4.),
      (1181,.394,1.913,.849,202.,55.,-2.),(1184,.476,2.008,.893,216.,54.,2.),
      (1188,.582,2.112,1.038,251.,36.,7.),(1193,.402,2.214,1.147,289.,28.,11.),
      (1198,.326,1.567,1.083,345.,39.,-6.),(1203,.265,.597,1.171,360.,44.,-9.),
      (1207,.289,-.674,1.311,366.,59.,-13.),(1212,.379,-2.32,.641,375.,87.,-29.),
      (1218,.552,-3.65,-.71,383.,125.,-49.)])
    root=V(x,y,z)
    Q=R(yaw,tilt,twist)
    h.body(root,R(yaw-6.,tilt*.64,twist*.72),Q,R(yaw-8.,tilt-9.,twist*.49))
    # Orbit to the unbroken bays. The body of the camera passes in front of
    # the centre post, inside X +/- 2.33 and below the 3.36 m lintel.
    az,sl,dist,mm,u,v,r=rail(f,[
      (1168,1.,-.418,1.902,22.,576.,207.,0.),(1174,6.,-.411,1.887,22.6,582.,196.,1.),
      (1180,12.,-.412,1.845,23.,612.,189.,.5),(1184,21.,-.351,1.841,23.,658.,212.,-2.4),
      (1188,46.,-.227,1.981,24.,621.,151.,-4.),(1193,83.,-.017,2.103,24.3,566.,108.,-7.),
      (1197,123.,.073,2.609,23.,481.,93.,4.),(1201,155.,-.044,3.142,22.,444.,104.,12.)])
    candidate=lens(h.skull(),R(az)@V(0,1.,sl),dist,mm,u,v,r,c)
    p,q,m=candidate
    p.x=max(-2.294,min(2.293,p.x));p.y=max(.513,min(4.479,p.y));p.z=min(3.122,p.z)
    # Keep the exact audited header transit of movement.glass_exit, 1201–15.
    entry=ease(f,1196,1201)
    p=p.lerp(c.p,entry)
    q=q.slerp(c.q,entry);m+=(c.l-m)*entry
    c.write(p,q,m)
    # Right gauntlet sweeps out to frame left before his weight comes over the
    # giant. In the early foreground the open boots are on two individual marks.
    leap=ease(f,1175,1188)
    lock=ease(f,1183,1191)
    push=ease(f,1192,1206)
    coast=ease(f,1204,1217)
    sx,sy,depth=rail(f,[(1168,372.,78.,3.273),(1174,354.,94.,3.097),(1180,372.,116.,2.845),
                     (1184,422.,181.,2.475),(1188,408.,106.,2.219),(1193,375.,36.,2.302)])
    look=mark(c,sx,sy,depth)
    ay,ap,ar=rail(f,[(1168,-6.,4.,-3.),(1175,2.,11.,7.),(1182,25.,17.,8.),
       (1187,52.,31.,-13.),(1193,101.,43.,-22.),(1201,171.,34.,-33.),
       (1208,176.,14.,-76.),(1216,219.,59.,-71.)])
    T=R(ay,ap,ar)
    s.body(None,R(ay-9.,ap-6.,ar),T,R(ay-8.,ap-7.,ar*.7))
    near=h.skull()+Q@V(-.228,-.452,.341)
    near=near.lerp(h.skull()+Q@V(-.234,-.352,.055),push)
    goal=look.lerp(near,lock)
    ground=(V(-.474,4.136,.898)).lerp(V(-.518,3.741,.838),ease(f,1168,1179))
    hip=(ground).lerp(s.at('Pelvis')+goal-s.skull(),leap)
    s.move(hip-s.at('Pelvis'))
    for sd in LR:
        boot=V(-.481+sd*.199,4.131-sd*.114,.081)
        boot=boot.lerp(hip+T@V(sd*.372,.274,-.502+.231*(sd<0)),leap)
        boot=boot.lerp(hip+T@V(sd*.512,-.141,-.397),push)
        s.ik(sd,True,boot,hip+T@V(.316*sd,-.581,-.143),rebuild=True)
        s.rotate('Foot'+suf(sd),R(sd*9.).slerp(T@R(sd*14.,19.),leap))
        sh=s.at('UpperArm'+suf(sd))
        sweep=beat(f,1172,1181,1187,1193)
        ext=T@V(sd*(.167+.263*sweep),-.123-.273*leap,-.457+.629*sweep)
        if sd<0:
            cut=beat(f,1176,1183,1184,1190)
            ext=ext.lerp(c.q@V(-.258,.312,.236),cut)
        glove=sh+ext
        grasp=h.at('UpperArm'+suf(-sd))+Q@V(-sd*.042,-.143,.137)
        glove=glove.lerp(grasp,lock*(1.-.53*coast))
        axis=ext.lerp((grasp-sh)+T@V(.16*sd,.12,.129),lock)
        arm(s,sd,glove,sh+T@V(sd*.533,.23,-.132),axis,T@V(sd,-.143,.257),.41+.256*lock)
        # The giant plants, turns, then tucks one leg through the aperture.
        H=h.rot('Pelvis')
        peg=root+R(yaw)@V(.523*sd,-.194*sd,.0)
        peg.z=.132+.174*beat(f,1183 if sd<0 else 1190,1187 if sd<0 else 1194,
                           1188 if sd<0 else 1195,1193 if sd<0 else 1200)
        fly=root+H@V(sd*.518,.253,-.786+.344*(sd>0))
        h.ik(sd,True,peg.lerp(fly,ease(f,1199,1207)),root+H@V(.712*sd,-.686,-.18),rebuild=True)
        h.rotate('Foot'+suf(sd),R(yaw+sd*15.,ease(f,1199,1207)*26.))
        a=h.at('UpperArm'+suf(sd));rel=Q@V(.436*sd,-.283,-.76)
        clamp=s.at('Pelvis')+T@V(-sd*.201,.0,.243)
        dst=(a+rel).lerp(clamp,lock)
        arm(h,sd,dst,a+Q@V(sd*.839,-.31,-.487),rel.lerp(clamp-a,lock),Q@V(sd,-.412,.151),.54+.273*lock)
    if f>=1197:
        # Track between the shoulders during transit; preserve 3-D clearance.
        target=h.at('Pelvis').lerp(s.at('Pelvis'),.315)+V(.0,.0,.271)
        q=unit(target-c.p).to_track_quat('-Z','Y')@Quaternion(Z,radians(rail(f,[(1197,4.),(1204,14.),(1209,4.),(1215,-10.)])[0]))
        c.write(q=c.q.slerp(q,ease(f,1197,1202)))
        if 1201<=f<=1214:
            out['lintel'].append([f]+[round(float(x),4) for x in c.p])

def airframe(c,roll,yaw,pitch):
    # Camera convention: local Z is back and Y is up. Convert into an
    # articulated body's canonical -Y front / +Z up before applying twist.
    return c.q@R(0,-90.,0)@R(0,0,roll)@R(yaw,pitch,0)

def drop(f,s,h,c,out):
    # Gravity along world -Z. The lens follows more slowly than the bodies.
    # The pitch is measured to the face of the tower, then rolled to keep the
    # wall slant *rising* screen-right instead of horizontal (not a 2D rotate).
    t=(f-1206)/24.
    world_z=1.32-1.04*t-4.905*t*t
    u,v,d,roll,pitch,mm=rail(f,[
        (1213,431.,201.,4.41,-12.,.395,22.1),(1218,464.,245.,4.017,-18.,.292,22.8),
        (1222,478.,232.,3.706,-25.,.223,23.4),(1226,425.,235.,3.664,-31.,.212,23.8),
        (1234,387.,174.,4.263,-36.,.176,24.5),(1244,319.,201.,5.432,-41.,.174,24.7),
        (1252,332.,216.,5.929,-43.,.143,24.9),(1262,295.,234.,8.671,-46.,.122,25.),
        (1275,327.,261.,11.732,-51.,.082,24.7),(1284,404.,196.,15.407,-57.,.055,24.3),
        (1293,468.,172.,20.673,-60.,.035,24.)])
    eye=V(.084+.328*t,-1.747-.17*ease(f,1213,1225),world_z+d)
    q=V(0.,-pitch,-1.).to_track_quat('-Z','Y')@Quaternion(Z,radians(roll))
    c.write(eye,q,mm)
    # Inverse project the pelvis, never the mesh. A slower-depth rotation
    # into the back view puts the extended limbs in opposing quadrants.
    base=mark(c,u,v,d)
    spin,yaw,dip=rail(f,[
       (1213,109.,-51.,24.),(1218,149.,-31.,14.),(1222,174.,-19.,11.),
       (1226,190.,-4.,13.),(1234,239.,66.,18.),(1240,308.,134.,11.),
       (1245,356.,177.,-7.),(1252,366.,199.,-17.),(1262,392.,307.,-14.),
       (1274,414.,374.,14.),(1287,389.,465.,23.),(1293,371.,513.,26.)])
    b=airframe(c,spin,yaw,dip);p=airframe(c,spin-11.,yaw-17.,dip-8.)
    h.body(base,p,b,airframe(c,spin+8.,yaw+18.,dip+13.))
    su,sv,sz,phi,psi,fold=rail(f,[
       (1213,462.,114.,5.671, 42., 43.,28.),(1218,465.,134.,5.494, 73., 17.,32.),
       (1225,494.,171.,5.801,122.,  3., 8.),(1234,557.,177.,7.382,114., 16.,-5.),
       (1244,539.,182.,8.975,105.,-19., 7.),(1252,535.,181.,9.926, 94.,-27.,17.),
       (1262,494.,157.,11.596, 49.,-51.,27.),(1275,476.,204.,14.334,14.,-81.,23.),
       (1286,487.,169.,16.818,-24.,-111.,17.),(1293,507.,148.,20.813,-32.,-149.,12.)])
    hip=mark(c,su,sv,sz)
    T=airframe(c,phi,psi,fold)
    L=airframe(c,phi-9.,psi-13.,fold-8.)
    s.body(hip,L,T,airframe(c,phi+7.,psi-28.,fold-6.))
    # Distinct acceleration phases. Heel scissor, spread, attempt to catch
    # the web, then a torso twist and kneefold before the stone grab.
    scissor=beat(f,1216,1223,1231,1243)
    catch=beat(f,1232,1240,1248,1259)
    rasp=beat(f,1247,1252,1257,1271)
    kick=beat(f,1254,1264,1270,1286)
    pull=ease(f,1270,1293)
    for sd in LR:
        trail=sd>0
        bend=.1+.436*catch*(1.-ease(f,1243,1249))+.338*kick*(not trail)+.211*scissor*trail
        foot=base+p@V(sd*(.39+.208*catch+.176*scissor),.016+.317*catch-.492*scissor*(not trail),
                        -.92+bend)
        h.ik(sd,True,foot,base+p@V(.615*sd,-.741,-.184),rebuild=True)
        h.rotate('Foot'+suf(sd),p@R(sd*16.,21.+23.*bend,sd*12.))
        sh=h.at('UpperArm'+suf(sd))
        high=(.184+.468*catch+.339*rasp) if sd<0 else (-.163+.624*kick+.389*scissor)
        reach=b@V(sd*(.727+.146*rasp),-.397-.432*pull,high-.407*scissor)
        tip=sh+reach
        if sd<0:
            tug=unit(hip-sh)*.997
            tip=tip.lerp(sh+tug,.17+.821*pull)
        pole=sh+b@V(sd*.798,.479,.069-.295*kick)
        arm(h,sd,tip,pole,reach.lerp(tip-sh,pull),b@V(sd,-.132,.284),.49-.217*catch+.27*pull,8.)
        step=ease(f,1232,1241)*(1.-ease(f,1256,1274))
        tight=kick*(.72 if trail else .16)+scissor*(.59 if not trail else .28)
        heel=hip+L@V(sd*(.302-.176*step),.082+.128*tight,-.731-.055*step+.476*tight)
        s.ik(sd,True,heel,hip+L@V(sd*.383,-.616,-.201),rebuild=True)
        s.rotate('Foot'+suf(sd),L@R(sd*14.,22.+17.*step,sd*8.))
        sh=s.at('UpperArm'+suf(sd))
        if sd<0:
            d=T@V(-.392,-.312,.037+.124*catch)
            d=d.lerp(unit(h.at('Hand.R')-sh)*.574,pull)
            arm(s,sd,sh+d,sh+T@V(-.454,.123,-.212),d,T@V(-.9,-.172,.151),.342,6.)
            s.fingers(-1,(.09,.873,.889,.103,.345),9.,ease(f,1221,1226))
        else:
            d=T@V(.401,-.286,.217-.312*kick)
            arm(s,sd,sh+d,sh+T@V(.498,.217,-.26),d,T@V(.832,-.153,.16),.243,9.)
    if f in (1221,1243,1249,1262,1292):
        edge=[c.uv(V(x,-.104,-142.)) for x in (-10.,10.)]
        out['dive'].append(dict(frame=f,wallXY=[[round(v.x,2),round(v.y,2)] for v in edge if v],
             roll=round(roll,3),parkDepth=round(eye.z+142.,3),giantDepth=round(c.uv(base).z,3)))
    # Walls are Y >= -.1. Bring in a fully spent line before the next cut,
    # but enforce a positive margin for both heads, hips and wrists.
    for who in (h,s):
        highest=max(who.skull().y+.114,who.at('Pelvis').y+.186,*(who.at('Hand'+suf(sd)).y+.171 for sd in LR))
        if highest>-.189:who.move(Y*(-.189-highest))

def tether(f,curves,s,h,out):
    # Counterpull is a separate, originally baked world-space effect. Its
    # previous key times were every other exposure. Rebind both terminals
    # at every integer exposure to keep the hand sockets closed on fast turns.
    a=s.end('Hand.R');b=h.end('Hand.R')
    load=ease(f,1225,1238)*(1.-ease(f,1274,1293))
    for n,(bank,pts) in enumerate(curves):
        for k,pt in enumerate(pts):
            t=k/(len(pts)-1)
            slack=sin(t*3.141592653589793)
            sag=V(.012*cos(n*2.71+k*.53+f*.223),
                  .006*sin(n*1.713+k*.629+f*.433),-.115+.086*load+.009*sin(k*1.39+f*.768+n*.641))
            pos=a.lerp(b,t)+slack*sag
            bank.push(pt.path_from_id('co'),f,(*pos,1.),tuple(pt.co))
            if k in (0,len(pts)-1):
                out['web_error_mm']=max(out['web_error_mm'],round(1000.*(pos-(a if k==0 else b)).length,5))
    out['web_frames']+=1

def collar(s,h,hook,axis,dorsal,press,out):
    # Palm onto upper ribs below the chin. With the shoulder fixed at the
    # jamb, move the dangling body by the residual rather than stretching
    # the forearm. The grip is held below the lenses at all three impacts.
    a=h.at('UpperArm.R');axis=unit(axis)
    tip=hook-axis*.185
    reach=arm_len(h)-.004
    delta=limit(tip-a,reach)-(tip-a)
    if delta.length>.000001:
        s.move(delta);tip+=delta;hook+=delta
    h.ik(-1,False,tip,a+V(.392,-.563,-.538),rebuild=True)
    h.wrist(-1,axis,dorsal)
    h.fingers(-1,(.27+.114*press,.411+.121*press,.534+.113*press,
                  .556+.132*press,.424+.074*press),5.8)
    out['collar_mm']=max(out['collar_mm'],round(((h.at('Hand.R')+axis*.185)-hook).length*1000,4))
    out['grips']+=1

def approach(f,s,h,c,out):
    # Rising camera at the high facade. The left arm takes his weight; the
    # right hand lifts before it swings. Keep both readable against the sky.
    old_h=h.r.pose(f);old_s=s.r.pose(f)
    a=ease(f,1294,1307);reach=beat(f,1302,1314,1329,1336)
    turn=ease(f,1327,1338)
    hp=h.at('Pelvis')
    ht,lean,bank,look=rail(f,[(1294,91.,22.,54.,42.),(1299,84.,17.,41.,38.),
        (1305,78.,9.,51.,38.),(1312,75.,9.,31.,43.),(1320,83.,8.,2.,39.),
        (1326,89.,6.,-4.,36.),(1330,105.,13.,1.,74.),(1335,134.,14.,-4.,123.),
        (1338,139.,10.,-1.,137.)])
    left=h.at('Hand.L');palm=h.rot('Hand.L')
    h.body(hp,R(ht-11.,lean*.51,bank*.91),R(ht,lean,bank),R(look,7.-11.*a+13.*turn,-9.+bank*.4))
    h.ik(1,False,left,h.at('UpperArm.L')+V(-.398,.291,.583),rebuild=True)
    h.rotate('Hand.L',palm)
    for sd in LR:
        target=old_h.at('Foot'+suf(sd))
        extra=V(.067,(-.616 if sd<0 else -.273),.526)*(1.-ease(f,1304,1316))
        h.ik(sd,True,target+extra,hp+V(.711,.212*sd,-.348),rebuild=True)
        h.rotate('Foot'+suf(sd),old_h.rot('Foot'+suf(sd)))
    # Move into profile as the free arm reaches full extension. Dolly in on
    # the actual collar; no scaling either character into the foreground.
    dx,dz,d,mm,u,v,r,sx,sy,diff=rail(f,[
        (1294,.43,1.03,7.889,24.7,465.,169.,-22.,409.,88.,.242),
        (1300,.34,.92,7.526,25.1,501.,151.,-14.,401.,99.,.286),
        (1310,.16,.681,6.193,26.7,515.,144.,-8.,397.,77.,.316),
        (1319,.039,.268,5.082,27.8,433.,107.,-4.,231.,119.,.337),
        (1323,.024,.215,4.681,28.,459.,107.,-2.,209.,174.,.288),
        (1327,.019,.182,4.128,28.7,524.,94.,-.6,135.,189.,.273),
        (1331,.081,.148,3.372,29.,485.,92.,.7,216.,178.,.373),
        (1334,.211,.066,2.968,29.5,376.,87.,1.,412.,131.,.526),
        (1337,.305,.046,2.296,30.4,259.,106.,2.,552.,108.,.474),
        (1338,.327,.042,2.064,30.5,238.,106.,2.,573.,117.,.437)])
    c.aim(h.skull(),V(-1.,dx,dz),d,mm,u,v,r)
    # A physical hand can only pull to its actual extension. The target
    # marks are guides; solve the residual against the skeleton below.
    goal=mark(c,sx,sy,d-diff)
    yaw,pitch,roll,head=rail(f,[
        (1294,55.,6.,41.,49.),(1300,59.,11.,31.,65.),(1310,67.,18.,27.,101.),
        (1318,84.,-7.,13.,117.),(1322,89.,-16.,-8.,102.),(1327,72.,5.,-21.,71.),
        (1332,91.,9.,-29.,108.),(1337,147.,14.,-8.,142.),(1338,149.,9.,-4.,139.)])
    T=R(yaw,pitch,roll)
    s.body(None,R(yaw-7.,pitch-4.,roll-11.),T,R(head,-7.+16.*turn,roll*.57))
    s.move(goal-s.skull())
    if f>=1332:
        s.move((old_s.at('Head')-s.at('Head'))*ease(f,1332,1337))
    axis=V(.09,-.23,.91).lerp(V(-.016,.98,-.24),turn)
    hook=s.at('Head')+V(.042,-.028,-.184+.061*turn)
    collar(s,h,hook,axis,V(.917,-.311,.16),turn,out)
    waist=s.at('Pelvis')
    for sd in LR:
        hold=beat(f,1296,1308,1314,1323)
        kick=beat(f,1311,1319,1321,1326) if sd<0 else beat(f,1321,1328,1331,1337)
        anchor=s.at('UpperArm'+suf(sd))
        swing=beat(f,1310,1318,1322,1328)
        if sd<0:extend=T@V(-.419,-.193,.326*hold+.053-.414*kick*ease(f,1320,1324))
        else:extend=T@V(.473,-.182,.095+.038*swing-.26*hold+.227*kick)
        dst=(anchor+extend).lerp(old_s.at('Hand'+suf(sd)),turn)
        arm(s,sd,dst,anchor+T@V(sd*.403,.083,-.26),extend,T@V(sd,-.324,.295),.362,9.)
        knee=waist+T@V(sd*.344,-.475,.184*kick-.052)
        foot=waist+T@V(sd*(.296+.181*hold+.144*kick),-.144-.361*kick,-.77+.631*kick+.218*hold)
        if sd>0:foot=waist+T@V(.196+.121*hold+.212*kick,.134,-.762+.432*hold+.153*kick)
        foot=foot.lerp(old_s.at('Foot'+suf(sd)),turn)
        s.ik(sd,True,foot,knee,rebuild=True)
        s.rotate('Foot'+suf(sd),T@R(17.*sd,17.+29.*kick,-8.*sd))
    # Keep screen-side arm forward in the last few frames, not inside stone.
    if turn:
        for sd in LR:
            b='Hand'+suf(sd)
            old=old_s.rot(b)
            q=s.rot(b).slerp(old,turn)
            pos=s.at(b);pos.y=min(-.321 if sd<0 else -.197,pos.y)
            s.ik(sd,False,pos,s.at('Forearm'+suf(sd)))
            s.rotate(b,q)
    screen_guard(c,h.skull(),out)

def screen_guard(c,point,out):
    if c.p.y>-.361:
        delta=V(0.,-.361-c.p.y,0.)
        # Maintain the same bearing on the subject as the dolly pulls safely
        # outside the stone. Never grow clip_start or hide geometry.
        rot=align(point-c.p,point-c.p-delta)@c.q
        c.write(c.p+delta,rot)
    out['wall_eye_gap_m']=min(out.get('wall_eye_gap_m',1000.),round(-c.p.y-.1,4))

def press(f,s,h,c,out):
    # In the first blow we see the wrist module, then the hand yanks the
    # collar ~60 cm clear of the window. On the second hit the cowl tilts
    # backwards sharply, the cheek and one eye sitting above the huge thumb.
    x,y,z,cyaw,cpitch,h_yaw,h_pitch,h_roll=rail(f,[
        (1339,1.061,-.407,1.843,151.,10.,146.,-4.,-11.),
        (1342,1.017,-.278,1.862,155.,13.,154.,9.,-13.),
        (1346,1.021,-.296,1.827,151.,9.,151.,14.,-14.),
        (1351,1.074,-.31,1.788,146.,9.,141.,7.,-8.),
        (1355,1.129,-.658,1.796,107.,5.,132.,-13.,-18.),
        (1359,1.159,-1.242,1.837,101.,3.,132.,-27.,-27.),
        (1363,1.141,-1.141,1.898,116.,4.,139.,-21.,-21.),
        (1367,1.019,-.539,1.845,142.,11.,143.,-18.,-14.),
        (1370,1.004,-.287,1.824,151.,11.,141.,-29.,-12.),
        (1374,.997,-.279,1.813,149.,13.,146.,-24.,-11.)])
    w=beat(f,1351,1359,1363,1370)
    snap=beat(f,1366,1369,1372,1375)
    T=R(cyaw,cpitch,-7.-13.*w)
    s.body(None,R(cyaw-7.,cpitch-9.,-11.-11.*w),T,R(h_yaw,h_pitch,h_roll))
    s.move(V(x,y,z)-s.skull())
    # Pivot the loaded wrist downwards, where the pads meet the clavicle.
    # Do not let the thumb clip the visible near eye.
    axis=unit(V(-.113,.918,-.204).lerp(V(.26,-.628,.566),w))
    hook=s.at('Head')+V(.044,-.059,-.139)
    collar(s,h,hook,axis,V(.817,-.326,.084),.83+.164*snap,out)
    face=s.skull()
    # If a shoulder at full extension has pulled a few millimetres into the
    # jamb, shift the pair together. Covers the exterior head skin radius.
    if face.y>-.255:
        d=Y*(-.255-face.y);s.move(d);h.move(d);face=s.skull()
    out['wall_face_gap_mm']=min(out.get('wall_face_gap_mm',1e6),round((-face.y-.199)*1000,3))
    h.rotate('Head',R(83.+15.*w,8.+4.*snap,-9.),.89)
    plate=beat(f,1339,1343,1348,1354)
    for sd in LR:
        a=s.at('UpperArm'+suf(sd))
        if sd<0:
            target=face+V(.166,.053,-.427+.132*plate)
            target.y=min(target.y,-.292)
            target=target.lerp(a+T@V(-.217,-.479,-.036),w)
            fore=V(.072,.17,.942).lerp(T@V(-.537,-.272,.124),w)
            pole=a+V(.283,-.382,-.251)
            arm(s,sd,target,pole,fore,V(1.,-.102,.266),.538,5.)
        else:
            # Visible hand turns at the wrist and braces against the window.
            target=face+V(.161,.164,-.193-.107*plate)
            target.y=min(target.y,-.167)
            target=target.lerp(a+T@V(.456,-.306,.101),w)
            fore=V(-.146,.046,.988).lerp(T@V(.587,-.342,.086),w)
            pole=a+V(-.191,-.341,-.373)
            arm(s,sd,target,pole,fore,V(.243,-.93,.14),.158+.301*w,8.5)
        foot=V(1.276 if sd<0 else .427,-.398 if sd<0 else -.313,.682+.203*(sd>0))
        foot=foot.lerp(s.at('Pelvis')+T@V(.42*sd,-.161,-.656),w)
        s.ik(sd,True,foot,s.at('Pelvis')+V(-sd*.472,-.526,.021),rebuild=True)
        s.rotate('Foot'+suf(sd),T@R(18.*sd,21.))
    lens_mm,depth,u,v,side,tilt,roll=rail(f,[
       (1339,39.,.981,351.,155.,.357,-.056,-6.),
       (1342,42.,.739,227.,119.,.357,-.048,-9.),
       (1345,42.,.843, 71.,148.,.524,-.132,-7.),
       (1349,42.,.853,-49.,137.,.471,-.148,-4.),
       (1354,42.,.854,321.,145.,.105,.029,-3.),
       (1359,42.,.721,286.,186.,-.783,.119,-2.),
       (1363,43.,.784,356.,162.,-.639,.073,-3.),
       (1367,44.,.723,339.,168.,.071,.017,-6.),
       (1370,45.,.642,335.,179.,.297,-.027,-7.),
       (1374,45.,.632,387.,163.,.324,-.026,-4.)])
    c.aim(face,V(-1.,side,tilt),depth,lens_mm,u,v,roll)
    screen_guard(c,face,out)

def release(f,s,h,c,out):
    # Release along an outgoing 3-D diagonal. The action is directed AWAY
    # from the camera as well as off the building. A pure lateral impulse
    # brings the trailing boot across the lens and loses the whole figure.
    u=ease(f,1375,1391)
    x,y,d,side,up=rail(f,[
        (1375,516.,111.,4.167,.19,.109),(1378,497.,72.,4.162,.166,.114),
        (1380,471.,35.,4.122,.147,.117),(1383,515.,81.,4.362,.101,.107),
        (1385,553.,97.,4.473,.098,.103),(1387,571.,131.,4.596,.097,.101),
        (1391,661.,126.,4.934,.102,.108)])
    c.aim(h.skull(),V(-1.,side,up),d,31.46,x,y,1.5-2.*u)
    screen_guard(c,h.skull(),out)
    if f<=1377:
        hook=s.at('Head')+V(.044,-.048,-.139)
        axis=unit(V(-.113,.918,-.204).lerp(V(.11,-.483,.76),ease(f,1375,1378)))
        collar(s,h,hook,axis,V(.874,-.173,.126),.47,out)
        return
    # Hip fold and independent kick before the head leads the tumble. The
    # optical depth grows to 13.8 m, not a change of actor size or scale.
    x,y,depth,bank,yaw,tilt=rail(f,[
       (1378,337.,183.,3.712,-41.,27.,12.),(1379,299.,257.,3.919,-65.,11.,22.),
       (1380,263.,349.,4.341,-91.,1.,33.),(1381,254.,322.,4.987,-79.,-4.,16.),
       (1383,224.,201.,6.914,-16.,-4.,13.),(1385,236.,196.,8.729,-4.,3.,24.),
       (1387,229.,223.,10.558,3.,19.,53.),(1389,218.,241.,12.382,27.,27.,77.),
       (1391,199.,273.,13.814,62.,31.,123.)])
    B=airframe(c,bank,yaw,tilt)
    start=s.skull()
    s.body(None,airframe(c,bank-11.,yaw+4.,tilt-24.),B,airframe(c,bank+7.,yaw+8.,tilt+11.))
    target=start.lerp(mark(c,x,y,depth),ease(f,1377,1380))
    s.move(target-s.skull())
    sh=h.at('UpperArm.R')
    handmark=s.at('Chest')+c.q@V(.152,.057,-.211)
    axis=c.q@V(-.89,.163,.103)
    throw=ease(f,1380,1384)
    tip=handmark.lerp(sh+c.q@V(-.941,-.068-.113*u,.072),throw)
    arm(h,-1,tip,sh+V(.393,-.491,-.472),axis,V(.777,-.216,.172),.479-.271*throw,9.)
    hip=s.at('Pelvis');N=c.q;wind=beat(f,1380,1385,1388,1391)
    for sd in LR:
        a=s.at('UpperArm'+suf(sd))
        offset=B@V(.353*sd,-.202,-.211)
        outstretched=N@V(.439*sd,.093+.146*(sd<0),-.135)
        d=offset.lerp(outstretched,wind)
        arm(s,sd,a+d,a+B@V(sd*.477,.064,-.106),d,B@V(sd,-.151,.267),.278,9.)
        kick=wind if sd>0 else .0
        boot=hip+B@V(.351*sd,-.193,-.648)
        if sd>0:boot=boot.lerp(hip+N@V(.347,.161,-.236),kick)
        else:boot=boot.lerp(hip+N@V(.046,-.787,.18),wind)
        pole=hip+B@V(sd*.42,-.613,.11+.247*kick)
        s.ik(sd,True,boot,pole,rebuild=True)
        s.rotate('Foot'+suf(sd),B@R(14.*sd,21.+18.*kick,sd*12.))

def fill(scene,start,end):
    if start>1374 or end<1339:return 0
    # An actual small blue-silver bounce beside the glass; no luminous image
    # planes. Key power off on the two neighbouring cuts for isolation.
    lamp=bpy.data.lights.new('Exit  /  near cheek bounce','AREA')
    lamp.color=(.737,.846,1.)
    lamp.shape='DISK';lamp.size=1.223
    ob=bpy.data.objects.new('Exit  /  near cheek bounce',lamp)
    owner=next((c for c in scene.collection.children if 'Bounce and sun' in c.name),scene.collection)
    owner.objects.link(ob)
    ob.location=V(1.901,-1.218,2.268)
    ob.rotation_euler=unit(V(.988,-.286,1.779)-ob.location).to_track_quat('-Z','Y').to_euler()
    for k,power in [(1338,0.),(1339,5.8),(1349,6.4),(1357,2.4),(1362,2.6),(1369,7.7),(1374,7.8),(1375,0.)]:
        lamp.energy=power;lamp.keyframe_insert(data_path='energy',frame=k)
    for fc in lamp.animation_data.action.fcurves:
        for p in fc.keyframe_points:
            p.interpolation='CONSTANT' if p.co.x in (1338,1374) else 'LINEAR'
    return 1

def audit(f,c,s,h,stats):
    def vec(p):return [round(float(x),4) for x in p] if p is not None else None
    stats['marks'].append(dict(frame=f,eye=vec(c.p),forward=vec(c.q@(-Z)),lens=round(c.l,3),
        spider=vec(c.uv(s.skull())),s_hip=vec(c.uv(s.at('Pelvis'))),
        hulk=vec(c.uv(h.skull())),h_hip=vec(c.uv(h.at('Pelvis'))),grip=vec(c.uv(h.end('Hand.R')))))

def apply(scene,ctx):
    out=dict(take=ctx['take'],actors=[],keys=0,frames=0,preserved=[],lintel=[],marks=[],
             web_frames=0,web_error_mm=0.,collar_mm=0.,grips=0,dive=[])
    if ctx['take']!='Breakout':return out
    if scene.get('V2 / escape'):
        out['preserved'].append('already baked');return out
    first=max(int(ctx['start']),1168,int(scene.frame_start))
    last=min(int(ctx['end']),1391,int(scene.frame_end))
    if first>last:return out
    saved=int(scene.frame_current);fraction=float(scene.frame_subframe)
    markers=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],key=lambda i:i[0])
    cuts={f for f,o in markers}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,first,last,cuts)
        return banks[o]
    cast=find_cast(scene,bank,out)
    if 0 not in cast or 1 not in cast:
        out['preserved'].append('requires both FK actors');return out
    webs=[]
    for cu in bpy.data.curves:
        if not cu.name.startswith('Counterpull') or len(cu.splines)!=1:continue
        sp=cu.splines[0]
        if sp.type!='POLY' or len(sp.points)!=14:continue
        item=bank(cu)
        if item.ok and item.action:webs.append((item,list(sp.points)))
    out['tethers']=len(webs)
    if first<=1293 and len(webs)!=4:
        out['preserved'].append('S22 preserved: incomplete independent tether rig')
    for f in range(first,last+1):
        ob=scene.camera
        for t,cam in markers:
            if t>f:break
            ob=cam
        if not ob or ob.type!='CAMERA':continue
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable or ob.rotation_mode!='QUATERNION':
            if ob.name not in out['preserved']:out['preserved'].append(ob.name)
            continue
        s=cast[0].pose(f);h=cast[1].pose(f)
        if f<=1293:
            if len(webs)!=4:continue
            if f<=1213:charge(f,s,h,c,out)
            elif f<1221:
                charge(f,s,h,c,out)
                p,q,l=c.p.copy(),c.q.copy(),c.l
                s2=cast[0].pose(f);h2=cast[1].pose(f)
                drop(f,s2,h2,c,out)
                amount=ease(f,1213,1221)
                blend(s,s2,amount);blend(h,h2,amount)
                c.write(p.lerp(c.p,amount),q.slerp(c.q,amount),l+(c.l-l)*amount)
            else:drop(f,s,h,c,out)
            if f>=1225:tether(f,webs,s,h,out)
        elif f<=1338:approach(f,s,h,c,out)
        elif f<=1374:press(f,s,h,c,out)
        else:release(f,s,h,c,out)
        if 1203<=f<=1215 and c.p.y>-.15 and c.p.z>3.237:
            raise AssertionError(('lintel',f,tuple(c.p)))
        if f>=1216 and c.p.y>-.223:
            raise AssertionError(('outside camera behind facade',f,tuple(c.p)))
        if f in (1168,1174,1184,1193,1200,1206,1212,1218,1221,1225,1234,1243,1249,1262,
                 1275,1292,1300,1310,1320,1327,1337,1345,1359,1373,1383,1387,1391):audit(f,c,s,h,out)
        s.write();h.write()
        out['frames']+=1
    if out['web_frames']:
        for b,pts in webs:b.ob.bevel_depth=max(.00086,min(.00254,b.ob.bevel_depth*.153))
    for b in banks.values():out['keys']+=b.commit()
    if out['keys']:
        if int(ctx.get('exit_fill',1)):out['bounce']=fill(scene,first,last)
        scene['V2 / escape']=True
        scene.frame_set(saved,subframe=fraction)
    return out
