"""S22–25  /  Through glass • East abutment • Crush • Throw.
Native Blender FK, continuous shutter-ready keys and real contact surfaces.
The working coordinate system is the original tower (Y=-.10 at the face).
The 480-unit measurements below are optical blocking marks for joints and
lenses only. All strands, skin details, fractures and buildings are 3D.
"""
import math
from math import sin,cos,sqrt,radians,degrees,pi
from types import SimpleNamespace
from random import Random
from collections import Counter
import numpy as np
import bpy
from mathutils import Matrix,Quaternion,Vector as V,Euler
import movement as M
from movement import X,Y,Z,R,suf,align,limit,unit,planar,ease,beat
from ballistic import gate,leg,swing,basis,spline
import anatomy_hulk as H
from anatomy_spider import Nodes
from express import read,write
from lightbook import Build,material
from keyring import appearance,card,scale

STAMP='R3  /  The hinge of the window'
CUTS=((22,1168,1293),(23,1294,1338),(24,1339,1374),(25,1375,1391))
SAMPLES={1168,1178,1184,1190,1202,1208,1215,1218,1228,1243,1249,1256,1269,1282,1292,
         1294,1301,1310,1320,1329,1338,1339,1342,1346,1354,1359,1362,1370,1373,1374,
         1375,1381,1387,1391}

def label(o):return ' '.join(o.name.lower().split())

def line(c,p):
    q=c.uv(p)
    return None if q is None else V((q.x*.5,q.y*.5,q.z))

def offset(c,p,x,y):
    q=line(c,p)
    if q is None:return V((0.,0.,0.))
    return c.back(2.*(x-q.x),2.*(y-q.y),q.z)

def beacon(c,x,y,d):
    return c.p+c.q@V((0.,0.,-d))+c.back(2.*x-480.+960.*c.sx,2.*y-200.5-960.*c.sy,d)

def socket(p,key,r):
    return p.at(key)+p.rot(key)@(V(r)-p.r.rest[key].translation)*p.world.to_scale().x

def hang(c,point,mm,d,x,y,side,up,bank):
    """Sideways along the face, clearing the outer corner and the jamb."""
    c.aim(point,V((-1.,side,up)),d,mm,2.*x,2.*y,bank)
    if c.p.y>-.329:
        delta=Y*(-.329-c.p.y)
        q=align(point-c.p,point-c.p-delta)@c.q
        c.write(c.p+delta,q)

def focus(c,d,stop):
    if not c.ob.data.dof.use_dof:c.ob.data.dof.use_dof=True
    c.d.push('dof.focus_distance',c.f,(max(.125,d),),(c.ob.data.dof.focus_distance,))
    c.d.push('dof.aperture_fstop',c.f,(max(.77,stop),),(c.ob.data.dof.aperture_fstop,))

def reference(p):
    return {k:(p.at(k).copy(),p.rot(k).copy()) for k in
       ('Pelvis','Chest','Neck','Head','Hand.R','Hand.L','Foot.R','Foot.L',
        'Shin.R','Shin.L','Forearm.R','Forearm.L','UpperArm.R','UpperArm.L')}

def body(p,root,a,b,c,w):
    """Blend absolute orientations so spinal flexion is not counted twice."""
    old=reference(p)
    pose=[('Pelvis',a),('Spine',a.slerp(b,.58)),('Chest',b),('Neck',b.slerp(c,.47)),('Head',c)]
    current=[(key,p.rot(key).slerp(t,w)) for key,t in pose]
    for key,q in current:p.rotate(key,q)
    target=old['Pelvis'][0].lerp(root,w)
    p.move(target-p.at('Pelvis'))

def chain_length(p,sd,leg=False):
    a,b,c=M.chain(sd,leg)
    return (p.at(b)-p.at(a)).length+(p.at(c)-p.at(b)).length

def hand(p,sd,dst,pole,axis,dorsal,curl,splay,w=1.):
    p.ik(sd,False,dst,pole,w,rebuild=True,keep_tip=True)
    p.wrist(sd,axis,dorsal,w)
    if curl is not None:p.fingers(sd,curl,splay,w)

def maxerr(out,k,val):out[k]=max(out.get(k,0.),round(float(val),5))

def record(p,c,shot,out):
    """Measure and suppress axial IK discontinuities without a smooth
    modifier on the animation. The pole may move; the endpoints may not."""
    if p.f in (1168,1294,1339,1375):p.r.last={}
    prev=p.r.last
    air=(1214<=p.f<=1293 or p.f>=1380)
    if air:
        # Only free root turns; do not disturb the aperture or the pin.
        for key in ('Pelvis','Spine','Chest','Neck','Head'):
            q=p.rot(key).normalized()
            old=prev.get(('spin',key))
            cap=radians(35. if p.f<1378 else 45.)
            if old is not None:
                dist=2.*math.acos(min(1.,abs(old.dot(q))))
                if dist>cap:
                    q=old.slerp(q,cap/dist)
                    p.rotate(key,q);out['relief']+=1
            prev['spin',key]=q.copy()
    for sd in (-1,1):
        for is_leg in (False,True):
            a,b,k=M.chain(sd,is_leg)
            for bone,tip in ((a,b),(b,k)):
                q=p.rot(bone).normalized()
                axis=unit(p.at(tip)-p.at(bone))
                old=prev.get(('chain',bone))
                if old:
                    q0,old_axis=old
                    guess=align(old_axis,axis)@q0
                    error=q@guess.inverted()
                    angle=2.*math.atan2(error.x*axis.x+error.y*axis.y+error.z*axis.z,error.w)
                    angle=math.atan2(sin(angle),cos(angle))
                    cap=radians(31. if not air else 41.)
                    if abs(angle)>cap:
                        child=p.rot(tip);loc=p.at(tip)
                        candidate=Quaternion(axis,math.copysign(cap,angle))@guess
                        p.rotate(bone,candidate)
                        if (loc-p.at(tip)).length<.00014:
                            out['relief']+=1;q=candidate.normalized()
                        else:p.rotate(bone,q)
                        p.rotate(tip,child)
                prev['chain',bone]=(q,axis)

    # If the line of sight crosses the exact normal of a wrist the
    # constructed frame has no unique roll. Distribute that turn over
    # neighbouring exposure times. Do not move the wrist or an anchored
    # fingertip. Preserve the grip normal on the load-bearing hand.
    def smooth_bone(bone,cap):
        q=p.rot(bone).normalized()
        old=prev.get(('free',bone))
        if old is not None and cap>0.:
            d=2.*math.acos(min(1.,abs(q.dot(old))))
            bound=radians(cap)
            if d>bound:
                q=old.slerp(q,bound/d)
                p.rotate(bone,q)
                out['relief']+=1
        prev['free',bone]=q.copy()
    if air:
        for key in ('Thigh.R','Shin.R','Thigh.L','Shin.L','UpperArm.R','Forearm.R','UpperArm.L','Forearm.L'):
            smooth_bone(key,40. if p.f<1378 else 51.)
    if not air and not p.r.giant:
        for key in ('UpperArm.R','Forearm.R','Thigh.R','Shin.R','Thigh.L','Shin.L'):
            smooth_bone(key,42.)
    for sd in (-1,1):
        hold=p.r.giant and 1294<=c.f<=1379 and sd<0
        touch=(p.r.giant and 1301<=c.f<=1391 and sd>0) or (not p.r.giant and 1339<=c.f<=1374 and sd>0)
        smooth_bone('Hand'+suf(sd),0. if hold or touch else 34. if air else 27.)
        smooth_bone('Foot'+suf(sd),39. if air else 31.)
    peak=out['step_deg'].setdefault(shot,{})
    for key in ('Pelvis','Chest','Head','UpperArm.R','Forearm.R','Hand.R','Hand.L','Shin.R','Shin.L'):
        name=('H ' if p.r.giant else 'S ')+key
        prior=prev.get(name);q=p.rot(key).normalized()
        if prior:
            angle=degrees(2.*math.acos(min(1.,abs(q.dot(prior)))))
            if angle>peak.get(name,[.0])[0]:peak[name]=[round(angle,2),p.f]
        prev[name]=q.copy()



RUN=[
#     Neck of carrier, lens multiplier and roll, red skull and right wrist
 (1168,285,104,.895,.2,185,43,160,49),
 (1170,300,112,.907,.5,186,46,164,53),
 (1174,319,111,.945,1.1,179,50,167,67),
 (1178,305,134,.979,-1.,193,111,173,104),
 (1182,296,139,1.013,-1.7,214,137,162,131),
 (1184,299,123,1.041,-.2,217,105,148,109),
 (1186,285,99,1.096,.3,229,63,128,115),
 (1190,277,72,1.237,4.1,203,31,139,137),
 (1194,266,74,1.266,4.7,182,23,134,92),
 (1198,238,76,1.389,1.3,166,31,111,63),
 (1202,214,58,1.988,-5.8,169,36,146,40),
 (1205,219,116,1.671,-9.7,203,109,168,76),
 (1208,216,131,1.439,-9.1,252,123,204,88),
 (1212,207,91,1.312,-6.1,227,91,183,91),
 (1215,241,92,1.255,-6.8,244,95,225,87),
 (1218,246,153,1.086,-3.3,232,125,198,98),
 (1222,237,166,1.018,-.1,248,146,233,124)]

def track(c,p,x,y,zoom,tilt,w=1.):
    """Pan about the original entrance pupil. Deliberately no lateral
    camera correction while the operator passes through the opening."""
    d=c.l*zoom
    axis=c.q@Quaternion(Z,radians(tilt))
    ray=axis@V(((x-240.+480.*c.sx)*c.width/(480.*d),
                (100.25-y+480.*c.sy)*c.width/(480.*d),-1.))
    q=align(ray,p-c.p)@axis
    c.write(q=c.q.slerp(q,w),l=c.l+(d-c.l)*w)

def charge(c,s,h,out):
    f=c.f
    hx,hy,zoom,tilt,sx,sy,rx,ry=spline(f,RUN)
    # Drive the chin into the shadow of the trapezius first. Keep both
    # wrists beside the ears on the pivot and both feet at floor level.
    duck=1.-ease(f,1181,1192)
    hold=beat(f,1180,1188,1199,1205)
    if duck:
        heels={sd:(h.at('Foot'+suf(sd)),h.rot('Foot'+suf(sd))) for sd in (-1,1)}
        h.rotate('Neck',h.rot('Neck')@R(.8,18.,-4.),duck)
        h.rotate('Chest',h.rot('Chest')@R(.0,6.,-1.),duck)
        h.move(-Z*.071*duck)
        for sd,(p,q) in heels.items():
            h.ik(sd,True,p,h.at('Shin'+suf(sd)),keep_tip=True)
            h.rotate('Foot'+suf(sd),q)
    track(c,h.skull(),hx,hy,zoom,tilt,1.-ease(f,1218,1222))
    stay=1.-ease(f,1198,1205)
    if stay:
        foot={sd:(s.at('Foot'+suf(sd)),s.rot('Foot'+suf(sd))) for sd in (-1,1)}
        led=beat(f,1175,1179,1181,1187)
        # A squat, not a translation of both shoes through the landing.
        s.rotate('Chest',s.rot('Chest')@R(-11.,31.,-7.),led)
        s.rotate('Head',s.rot('Head')@R(-12.,-21.,-6.),led)
        s.rotate('Head',basis(c.q@V((.073,.98,.141)),c.q@V((.499,-.58,.887))),.59*hold)
        initial=s.skull()
        shift=offset(c,initial,sx,sy)+(c.q@Z)*(.133*hold)
        shift=limit(shift,.613 if f<1185 else .583)
        s.move(shift*stay)
        plant=1.-ease(f,1181,1189)
        for sd,(point,q) in foot.items():
            anchor=s.at('Thigh'+suf(sd))
            s.ik(sd,True,point,anchor+V((sd*.239,-.371,-.148)),plant,rebuild=True,keep_tip=True)
            s.rotate('Foot'+suf(sd),q,plant)
        root=s.at('UpperArm.R')
        d0=max(.37,line(c,root).z-.202-.116*hold)
        at=beacon(c,rx,ry,d0)
        hinge(s,c,-1,False,at,(rx-17.,ry+25.),.109,stay)
        axis=c.q@V((-.173,.891,.117))
        axis=axis.lerp(c.q@V((.672,-.628,.417)),beat(f,1171,1176,1184,1187))
        axis=axis.lerp(c.q@V((.914,-.177,.371)),beat(f,1185,1189,1194,1197))
        s.wrist(-1,axis,c.q@V((-.291,-.146,.885)),stay)
        s.fingers(-1,(.496,.71,.734,.622,.641),6.2,stay)
        if hold:
            side=h.at('UpperArm.R')
            pos=side+c.q@V((.072,.097,.061))
            hinge(s,c,1,False,pos,(sx+76.,sy-13.),.149,hold)
            s.wrist(1,c.q@V((.781,-.311,.095)),c.q@V((.21,.47,.728)),hold)
            s.fingers(1,(.217,.302,.38,.406,.478),6.9,hold)
            for sd in (-1,1):
                key='Hand'+suf(sd)
                a=s.at('Pelvis')+s.rot('Chest')@V((-.185*sd,-.059,.238))
                h.ik(sd,False,a,h.at('Forearm'+suf(sd)),.81*hold,keep_tip=True)
    focus(c,max(.397,line(c,s.skull()).z-.544*hold),1.93-.36*hold)
    if 1201<=f<=1216:out.setdefault('aperture',{})[f]=[round(float(p),3) for p in c.p]


# Motion-control marks for the dive. All three angles unwrapped. The
# carrier continues a single full rotation, then breaks it with the legs.
PLUNGE=[
# f   pelvis X  Y    distance  bank turn pitch   belt X   Y     distance bank turn pitch 
 (1214,221,111,4.39,115,-46,26, 233,65,5.66,48,29,31),
 (1218,221,133,4.23,149,-30,24, 226,105,5.97,73,16,28),
 (1222,234,112,3.98,173,-16,18, 241,122,5.95,126,8,19),
 (1225,223,107,3.87,185,1,19, 255,104,5.84,145,8,13),
 (1228,218,101,4.36,181,3,12, 261,93,6.04,144,-4,8),
 (1231,192,99,4.05,213,36,26, 277,90,6.55,114,-16,12),
 (1234,191,86,4.26,252,96,32, 281,87,7.21,37,-43,23),
 (1238,177,85,4.65,305,142,9, 276,86,7.79,81,-31,4),
 (1243,169,101,5.21,335,177,4, 266,96,8.49,113,-24,9),
 (1246,165,102,5.31,341,174,1, 265,94,8.71,112,-11,6),
 (1250,159,109,5.48,355,170,4, 256,93,8.97,105,-13,7),
 (1256,143,109,5.87,368,167,3, 252,81,9.77,69,-36,19),
 (1263,137,119,6.76,379,151,23, 249,76,10.06,35,-67,27),
 (1269,145,134,8.53,432,171,53, 248,90,10.72,6,-88,26),
 (1275,161,146,8.91,409,149,26, 250,105,10.34,-11,-96,19),
 (1282,188,138,9.47,389,153,29, 250,96,10.23,-20,-108,17),
 (1288,223,112,9.78,369,133,9, 254,85,9.62,-18,-140,14),
 (1293,235,121,9.93,354,161,13, 260,82,9.42,-4,-166,9)]
AIRLIMBS=[
# f   load arm and pole     clear arm and pole      right ankle + knee   left ankle + knee
 (1218,319,109,314,136,170,132,191,119,183,187,207,157,237,71,213,99),
 (1223,282,177,253,195,176,184,150,158,221,46,190,85,259,32,255,55),
 (1228,279,187,255,153,130,151,166,158,254,28,244,58,183,37,181,63),
 (1234,239,162,227,141,111,37,135,86,251,21,237,57,182,17,171,46),
 (1238,219,37,204,82,79,54,99,86,237,33,212,48,175,81,184,74),
 (1243,191,-5,173,48,83,64,83,85,224,51,201,61,158,147,168,124),
 (1246,191,2,189,41,72,68,78,83,212,102,197,83,154,151,166,126),
 (1250,196,22,187,52,63,79,78,85,188,160,174,141,135,161,128,138),
 (1256,197,69,180,62,95,36,94,61,157,169,164,137,128,167,119,140),
 (1263,182,97,180,85,119,83,108,97,119,128,143,145,91,116,109,142),
 (1269,191,119,177,105,133,115,133,132,141,104,149,129,101,119,117,141),
 (1275,212,131,194,113,151,110,141,130,139,135,150,153,116,147,130,159),
 (1282,243,89,226,102,178,115,176,132,183,166,191,155,156,147,181,151),
 (1288,260,81,245,95,204,54,193,78,231,136,237,116,200,116,216,110),
 (1293,260,83,249,77,219,49,201,62,246,139,252,123,217,118,216,102)]
AIRRED=[
# f   right wrist + pole   left wrist + pole   two ankles
 (1218,202,98,209,104,256,129,247,121,218,109,203,133),
 (1225,248,62,235,84,269,136,278,113,229,73,229,103),
 (1228,263,62,256,76,274,105,275,95,236,72,238,96),
 (1234,268,69,273,78,263,97,278,95,293,121,279,125),
 (1238,285,68,286,74,285,108,294,102,242,87,248,101),
 (1243,287,83,289,91,269,113,280,111,234,89,234,92),
 (1250,267,78,268,83,258,117,270,108,226,87,228,94),
 (1256,267,65,261,71,244,94,249,93,229,69,236,79),
 (1263,261,64,264,75,240,85,235,79,224,83,235,97),
 (1269,263,80,259,87,231,100,236,96,265,107,268,91),
 (1275,246,89,245,93,235,111,243,109,275,113,276,99),
 (1282,251,74,257,83,240,98,243,93,267,110,274,102),
 (1288,261,72,266,77,241,88,248,90,270,104,268,94),
 (1293,267,69,270,81,245,92,242,83,271,106,256,104)]

def roll(c,r,y,p):
    return c.q@R(0.,-90.)@R(0.,0.,r)@R(y,p)

def dive(c,s,h,out):
    f=c.f
    if f<=1222:charge(c,s,h,out)
    if f<1218:return
    w=ease(f,1217,1226)
    x,y,d,bank,yaw,dip,ax,ay,sd,phi,psi,fold=spline(f,PLUNGE)
    # Follow the physical acceleration of the bigger actor, not his double.
    # Lost distance at the tail of the dive comes from the dolly itself.
    follow=(line(c,h.at('Pelvis')).z-d)*ease(f,1225,1282)
    c.write(p=c.p-Z*follow)
    old=(h,s)
    body(h,beacon(c,x,y,d),roll(c,bank-9.,yaw-11.,dip-7.),roll(c,bank,yaw,dip),
         roll(c,bank+5.,yaw+11.,dip+11.),w)
    body(s,beacon(c,ax,ay,sd),roll(c,phi-8.,psi-11.,fold-12.),roll(c,phi,psi,fold),
         roll(c,phi+2.,psi+16.,fold+3.),w)
    # The left ankle releases first, then the right leg passes the knee.
    rx,ry,ex,ey,lx,ly,ax,ay,bx,by,kx,ky,tx,ty,ux,uy=spline(f,AIRLIMBS)
    over=beat(f,1236,1241,1245,1250)
    turn=beat(f,1256,1268,1272,1284)
    clear=ease(f,1274,1293)
    for side,gx,gy,px,py,fx,fy,jx,jy in [
         (-1,rx,ry,ex,ey,bx,by,kx,ky),(1,lx,ly,ax,ay,tx,ty,ux,uy)]:
        rel=-.21-.189*over-.504*turn if side<0 else .19-.238*over-.23*turn
        dst=beacon(c,fx,fy,d+rel)
        hinge(h,c,side,True,dst,(jx,jy),.439-.125*turn,w)
        shoe='Foot'+suf(side);cur=h.rot(shoe)
        shin=h.rot('Shin'+suf(side))
        h.rotate(shoe,shin@R(side*15.,23.+17.*turn,-4.*side),w)
        a=h.at('UpperArm'+suf(side))
        tip=beacon(c,gx,gy,line(c,a).z+(.228 if side>0 else .127+.14*clear))
        if side<0:
            tip=tip.lerp(s.at('Chest')-c.q@V((.198,-.111,-.003)),clear)
        hinge(h,c,side,False,tip,(px,py),-.226,w)
        fore=unit(h.at('Hand'+suf(side))-h.at('Forearm'+suf(side)))
        h.wrist(side,fore,c.q@V((.235*side,.273,.904)),w)
        h.fingers(side,(.267,.384,.487,.537,.462) if side<0 else (.202,.298,.344,.407,.395),7.5,w)
    rx,ry,ex,ey,lx,ly,ax,ay,bx,by,tx,ty=spline(f,AIRRED)
    extend=beat(f,1236,1242,1250,1259)
    tuck=beat(f,1253,1263,1271,1284)
    for side,gx,gy,px,py,fx,fy in [(-1,rx,ry,ex,ey,bx,by),(1,lx,ly,ax,ay,tx,ty)]:
        key=suf(side)
        upper=s.at('UpperArm'+key);reach=line(c,upper).z
        dst=beacon(c,gx,gy,reach-(.182 if side<0 else .092))
        hinge(s,c,side,False,dst,(px,py),-.127,w)
        fore=unit(s.at('Hand'+key)-s.at('Forearm'+key))
        s.wrist(side,fore,c.q@V((-.574,.341,.81)),w)
        s.fingers(side,(.134,.833,.862,.136,.379) if side<0 else (.097,.167,.203,.284,.24),8.,w)
        foot=beacon(c,fx,fy,sd+(.149 if side>0 else -.231)-(.43*tuck if side<0 else 0.))
        thigh=line(c,s.at('Thigh'+key))
        knee=((fx+thigh.x)*.5-5.-9.*tuck,(fy+thigh.y)*.5-6.-7.*tuck)
        hinge(s,c,side,True,foot,knee,.211*side,w)
        s.rotate('Foot'+key,s.rot('Shin'+key)@R(8.*side,23.+16.*extend,4.*side),w)
    for p in old:
        peak=max(p.skull().y+.123,p.at('Pelvis').y+.219,
                 *(p.at(k+suf(side)).y+.179 for k in ('Hand','Foot') for side in (-1,1)))
        if peak>-.187:p.move(-Y*(peak+.187))
    focus(c,d+(sd-d)*.176,.889+.283*clear)

def web(f,s,h,lines,out):
    a=s.end('Hand.R');b=h.end('Hand.R')
    load=ease(f,1225,1238)*(1.-ease(f,1274,1293))
    for n,(curve,pts) in enumerate(lines):
        for k,pt in enumerate(pts):
            t=k/(len(pts)-1)
            slack=sin(t*pi)
            sag=V((.005*cos(n*2.71+k*.53+f*.223),
                  .004*sin(n*1.713+k*.629+f*.433),-.083+.062*load+.006*sin(k*1.39+f*.768+n*.641)))
            pos=a.lerp(b,t)+slack*sag
            curve.push(pt.path_from_id('co'),f,(*pos,1.),tuple(pt.co))
            if k in (0,len(pts)-1):maxerr(out,'web_error_mm',1000.*(pos-(a if k==0 else b)).length)
    out['web_frames']+=1

def wall_lens(c,point,x,y,d,lens,left_edge,slope,elevation):
    """Set the vertical vanishing direction of the actual coping.
    First align the plane normal. Then hinge the view about the *world*
    wall normal so elevation and the amount of sky can be keyed separately."""
    local=unit(V((1.,slope,(left_edge-240.+480.*(c.sx+slope*c.sy))*c.width/(480.*lens))))
    q=Quaternion(Y,radians(elevation))@(-X).to_track_quat('-Z','Y')@align(local,X)
    ray=V(((x-240.+480.*c.sx)*d*c.width/(480.*lens),
            (100.25-y+480.*c.sy)*d*c.width/(480.*lens),-d))
    eye=point-q@ray
    if eye.y>-.373:
        delta=Y*(-.373-eye.y)
        q=align(point-eye,point-eye-delta)@q
        eye+=delta
    c.write(eye,q,lens)

def sight(p,c,center,u,v,amount=1.,near=True):
    """Pivot a rigid torso by a sternum/pelvis mark. The hip bone must
    remain on a sphere of fixed radius about the skull, never stretched."""
    old=p.skull()-p.at('Pelvis')
    axis=unit(beacon(c,u,v,1.)-c.p)
    D=center-c.p
    t=D.dot(axis)
    lateral=D-axis*t
    r=old.length_squared-lateral.length_squared
    # Slightly round off the shallow case at tangency.
    depth=t+(-1. if near else 1.)*sqrt(.5*(r+sqrt(r*r+.000071)))
    aim=center-(c.p+axis*depth)
    q=align(old,aim)
    p.rotate('Pelvis',q@p.rot('Pelvis'),amount)
    p.move(center-p.skull())

def hinge(p,c,sd,legs,tip,elbow,push,w=1.,rebuild=True):
    """Use the physical hinge circle to resolve the elbow/knee side.
    Select a pole near the desired angle and behind the appropriate contact."""
    a,b,k=M.chain(sd,legs)
    root=p.at(a)
    d=unit(tip-root)
    l=(p.at(b)-root).length;m=(p.at(k)-p.at(b)).length
    length=min(l+m-.002,max(abs(l-m)+.014,(tip-root).length))
    centre=root+d*((l*l-m*m+length*length)*.5/length)
    mark=line(c,centre)
    if mark is None:return
    goal=beacon(c,*elbow,max(.123,mark.z+push))
    axis=planar(goal-centre,d)
    if not hasattr(p.r,'planes'):p.r.planes={}
    prev=p.r.planes.get((sd,legs))
    if prev and prev[0]+1==c.f and c.f not in (1294,1339,1375):
        before=planar(prev[1],d)
        phi=math.atan2(d.dot(before.cross(axis)),before.dot(axis))
        bound=radians(27. if c.f>=1294 and c.f<=1374 else 39.)
        axis=Quaternion(d,min(bound,max(-bound,phi)))@before
    p.r.planes[sd,legs]=(c.f,axis)
    p.ik(sd,legs,tip,centre+axis,w,rebuild=rebuild,keep_tip=True)

def narrow(p,sd,edge,digits,amt=1.):
    """Set each distal pad at a real wall. Preserve the finger's bend and
    bone lengths; rotate the whole chain about the metacarpal attachment."""
    for i,t in enumerate(digits):
        key=t+'.01'+suf(sd)
        start=p.at(key);d=p.end(t+'.03'+suf(sd))-start
        if d.length<.006:continue
        pad=edge-.001*abs(i-1.33)
        dist=max(-.985*d.length,min(.985*d.length,pad-start.y))
        q=planar(d,Y)*sqrt(max(.0,d.length**2-dist**2))+Y*dist
        p.rotate(key,align(d,q)@p.rot(key),amt)

def collar(s,h,c,axis,normal,delta,pole,curl,out,push=-.157):
    """Seat the actual palm at the collarbone. If the load is too far
    away, pull the light stunt by the residual; never scale a limb."""
    a=h.at('UpperArm.R')
    axis=unit(axis)
    seat=.185
    wrist=s.at('Head')+delta-axis*seat
    length=chain_length(h,-1)-.0021
    excess=limit(wrist-a,length)-(wrist-a)
    s.move(excess);wrist+=excess
    hinge(h,c,-1,False,wrist,pole,push)
    # Parallel transport the dorsal side over a reversing wrist.
    # The gesture and all three proximal sockets are preserved.
    target=planar(normal,axis)
    prev=getattr(h.r,'hand_plane',None)
    if prev and prev[0]+1==c.f and c.f not in (1339,1375):
        before=planar(prev[1],axis)
        phi=math.atan2(axis.dot(before.cross(target)),before.dot(target))
        target=Quaternion(axis,max(-.489,min(.489,phi)))@before
    h.r.hand_plane=(c.f,target.copy())
    h.wrist(-1,axis,target)
    h.fingers(-1,curl,5.7)
    check=h.at('Hand.R')+axis*seat-s.at('Head')-delta
    maxerr(out,'collar_mm',1000.*check.length)
    maxerr(out,'load_travel_m',excess.length)
    out['purchase']+=1

# Floor-height measurements. Hinge of the building, camera elevation,
# head and pelvis of carrier, head and waist of the flying stunt.
CATCHCAM=[
# f    hx  hy dist  lens  edge slope   elev hp  hz sx  sy   near  sp  sz
 (1294,220,56,7.97,24.4,218.,-1.276,62.,191,84,166,81,.309,179,64),
 (1297,211,69,7.68,24.8,211.,-1.089,57.,172,91,172,81,.271,159,61),
 (1301,215,85,7.11,25.3,212.,-.719,54.,171,108,194,58,.369,169,65),
 (1305,236,82,6.58,25.7,221.,-.543,46.,194,114,197,48,.403,174,63),
 (1310,256,81,6.08,26.8,210.,-.286,35.,222,137,203,37,.36,178,65),
 (1315,236,57,5.47,27.6,202.,-.219,22.,232,127,147,45,.299,123,83),
 (1320,202,46,4.81,28.1,193.,-.163,15.,231,132,111,61,.33,99,97),
 (1323,210,53,4.49,28.2,209.,-.136,13.,241,141,99,73,.336,86,114),
 (1326,236,55,4.08,28.6,232.,-.118,10.,248,153,78,66,.349,67,120),
 (1329,251,33,3.68,29.1,254.,-.09,4.,254,151,77,39,.39,81,103),
 (1331,224,27,3.29,29.6,229.,-.024,1.,234,149,100,31,.41,94,100),
 (1334,177,24,2.91,30.,195.,.053,2.,181,161,187,26,.493,184,122),
 (1336,155,22,2.49,30.,163.,.088,3.,151,181,247,34,.523,250,141),
 (1338,158,19,2.38,30.3,155.,.073,3.,147,190,263,33,.472,277,167)]
# f    carrier elbow     rider right wrist/elbow   left wrist/elbow
CATCHARMS=[
 (1294,202,89,157,94,164,86,178,89,187,75),
 (1298,194,91,166,55,167,70,196,77,187,72),
 (1301,190,96,193,40,187,53,201,80,192,76),
 (1306,201,89,195,29,184,41,213,71,201,67),
 (1310,207,86,181,25,186,38,224,64,209,65),
 (1315,168,86,116,41,126,48,186,62,164,64),
 (1320,139,109,68,75,82,84,151,72,137,81),
 (1323,128,109,59,91,72,94,143,81,127,94),
 (1327,112,114,39,81,54,87,132,67,114,78),
 (1329,124,85,33,48,45,70,151,55,130,60),
 (1332,139,86,76,44,95,67,183,51,152,74),
 (1335,141,119,259,82,241,116,289,48,259,90),
 (1338,148,112,321,79,299,113,308,48,319,99)]
CATCHLEGS=[
# f    R boot  R knee   L boot  L knee   load
 (1294,184,73,176,81,201,75,190,86,.013),
 (1298,156,67,162,58,176,93,168,79,.174),
 (1301,155,80,162,63,181,84,168,64,.274),
 (1306,145,84,155,65,151,98,157,80,.161),
 (1310,141,78,161,62,155,97,169,78,.21),
 (1315,84,100,98,79,116,124,114,102,.293),
 (1318,64,105,86,94,92,139,93,119,.457),
 (1320,59,111,72,95,92,148,91,124,.309),
 (1322,43,134,70,109,85,155,89,134,.47),
 (1325,38,154,60,132,78,173,80,155,.279),
 (1329,36,190,56,141,87,172,70,143,.163),
 (1333,88,215,109,170,161,212,148,161,.147),
 (1338,276,256,257,216,315,262,323,211,.282)]

def wall(c,s,h,out):
    f=c.f
    hx,hy,d,lens,u,slope,elev,ax,az,sx,sy,near,wx,wy=spline(f,CATCHCAM)
    ex,ey,rx,ry,erx,ery,lx,ly,elx,ely=spline(f,CATCHARMS)
    bx,by,kx,ky,tx,ty,ux,uy,kick=spline(f,CATCHLEGS)
    retreat=1.-ease(f,1296,1309)
    h.move(-Y*(1.655*retreat))
    u-=3.*retreat+3.*beat(f,1306,1315,1323,1333)
    elev+=2.09*ease(f,1311,1317)+2.88*beat(f,1321,1327,1330,1335)
    head=h.skull().copy()
    prev=reference(h)
    wall_lens(c,head,hx,hy,d,lens,u,slope,elev)
    slam=ease(f,1330,1337)
    lead=.914-.349*slam
    sight(h,c,head,ax,az,lead)
    # The eyeline leaves the glass and finds the loaded arm. Neck leads
    # the chin by a few degrees before the shoulder starts the backswing.
    gaze=c.q@V((-.617+1.48*slam,-.392+.283*slam,.912))
    q=basis(h.rot('Chest')@Z,gaze)
    h.rotate('Neck',prev['Neck'][1].slerp(q,.3))
    h.rotate('Head',prev['Head'][1].slerp(q,.579))
    h.move(head-h.skull())
    stamp=ease(f,1298,1307)
    shoulder=h.at('UpperArm.L')
    tip=prev['Hand.L'][0]+Z*.657*beat(f,1300,1308,1328,1337)
    reach=beacon(c,hx+39.+21.*stamp+27.*beat(f,1297,1300,1302,1306),hy-13.+49.*beat(f,1295,1300,1302,1307),d+.29)
    tip=reach.lerp(tip,stamp)
    if f>=1305:tip.y=min(tip.y,-.206)
    hinge(h,c,1,False,tip,(hx+79.,hy-21.),.086)
    h.wrist(1,V((-.156,.091,.973)),-Y)
    h.fingers(1,(.132,.218,.26,.343,.466),7.7)
    narrow(h,1,-.151,('Index','Middle','Ring','Little'),stamp)
    # At the impact one boot seats against a stone rib. The other crosses
    # the knee and swings clear before the turn into the pane.
    f_rx,f_ry,f_lx,f_ly=spline(f,[(1294,165,115,204,113),(1301,112,139,166,94),
        (1310,170,164,241,139),(1315,193,205,256,191),(1320,233,223,274,217),
        (1329,222,251,297,259),(1338,134,294,183,286)])
    for sd,x,y in [(-1,f_rx,f_ry),(1,f_lx,f_ly)]:
        name='Foot'+suf(sd)
        ankle=beacon(c,x,y,d-(.793 if sd<0 else .231))
        lock=stamp if sd>0 else .712*slam
        ankle=ankle.lerp(prev[name][0],lock)
        hinge(h,c,sd,True,ankle,((ax+x)*.5+17.*sd,(az+y)*.5-8.),-.39)
        h.rotate(name,prev[name][1])
    # Fit the light stunt, then solve the two figures as a single chain.
    head=beacon(c,sx-6.*retreat,sy-8.*retreat,max(1.31,d-near-.546*retreat))
    if slam:head.y=min(head.y,-.305)
    sight(s,c,head,wx,wy,.858 if f<=1311 else .837)
    facing=basis(c.q@V((.244-.131*slam,.976,-.017)),c.q@V((.392+.27*slam,.073,.86)))
    if retreat:
        pose=roll(c,38.-106.*retreat,24.-47.*retreat,12.-21.*retreat)
        s.rotate('Pelvis',pose,.51*retreat)
        s.rotate('Chest',pose,.51*retreat)
    fixed_axis=basis(c.q@V((-.084,.972,.136)),c.q@V((.49,.063,.853)))
    s.rotate('Pelvis',fixed_axis,.45*slam)
    s.rotate('Chest',fixed_axis,.47*slam)
    s.rotate('Head',facing,.41+.134*slam)
    s.move(head-s.skull())
    axis=(c.q@V((-.309,.938,-.03))).lerp(V((.114,.984,-.17)),slam)
    normal=(c.q@V((-.072,-.047,-.946))).lerp(c.q@Z,slam)
    arrest=beat(f,1308,1318,1323,1329)
    load=c.q@V((.017-.157*arrest,-.175-.031*arrest,-.106))
    load=load.lerp(c.q@V((.027,-.201,.217)),slam)
    leave=1.-ease(f,1295,1305)
    axis=unit(axis.lerp(c.q@V((-.817,-.477,.12)),leave))
    load=load.lerp(c.q@V((.15,-.111,-.267)),leave)
    collar(s,h,c,axis,normal,load,(ex,ey),(.201,.421,.514,.582,.389),out,-.131+.277*slam+.133*retreat)
    if slam:thumb(h,c,278.,51.,s.skull(),None,slam)
    for sd,x,y,u,v in [(-1,rx,ry,erx,ery),(1,lx,ly,elx,ely)]:
        pull=beat(f,1315,1321,1326,1332)
        a=s.at('UpperArm'+suf(sd))
        p=beacon(c,x,y+(31.*slam if sd<0 else 0.),line(c,a).z-.116-(.124*slam if sd<0 else 0.))
        if slam:p.y=min(p.y,-.236)
        hinge(s,c,sd,False,p,(u,v),-.066)
        fore=s.at('Hand'+suf(sd))-s.at('Forearm'+suf(sd))
        axis=unit(fore).lerp(c.q@V((-.107,.918,.37)),slam)
        s.wrist(sd,axis,c.q@V((.16*sd,.19,.914)))
        s.fingers(sd,(.391,.52,.601,.719,.424) if sd<0 else (.17,.214,.247,.339,.381),7.3)
    for sd,x,y,px,py in [(-1,bx,by,kx,ky),(1,tx,ty,ux,uy)]:
        thigh=s.at('Thigh'+suf(sd));shoe='Foot'+suf(sd)
        d0=line(c,thigh).z
        p=beacon(c,x,y+126.*slam,d0-(kick if sd<0 else -.094)+.47*slam)
        if slam:p.y=min(p.y,-.217)
        bend=(-.18+.239*arrest if sd<0 else -.066+.704*arrest)+.31*slam
        hinge(s,c,sd,True,p,(px-(16.*arrest if sd<0 else 0.),py+(2.*arrest if sd<0 else 0.)),bend)
        dr=c.q@V((-.344 if sd<0 else -.203,-.711,.326))
        if sd<0:dr=dr.lerp(c.q@V((.001,.938,.27)),beat(f,1314,1319,1321,1325))
        s.rotate(shoe,align(s.end(shoe)-s.at(shoe),dr)@s.rot(shoe),.886)
    focus(c,.614*line(c,h.skull()).z+.386*line(c,s.skull()).z,1.789-.577*slam)
    out['eye_clearance']=min(out['eye_clearance'],-c.p.y-.106)



# Macro pass. The cue marks lead the cuff through the frame. The camera
# follows the gauntlet rather than the face on the first recoil.
PIN=[
# f    mask x,y   mm d      side    rise  roll   centre to face off jamb   chin   eye  bank
 (1339,204,61,40.6,.897,.359,-.059,-6.1,-.351,148.,3.,-11.),
 (1342,158,57,42.,.738,.389,-.057,-9.2,-.278,151.,8.,-13.),
 (1344,81,47,42.2,.811,.455,-.074,-7.8,-.281,149.,9.,-14.),
 (1346,-31,31,42.6,.902,.667,-.096,-6.6,-.593,149.,11.,-13.),
 (1349,-82,36,42.1,.894,.403,-.084,-4.4,-.717,143.,7.,-8.),
 (1351,-109,48,41.8,.882,-.066,-.022,-2.9,-.861,139.,1.,-8.),
 (1354,-53,48,41.6,.843,-1.897,.087,-2.1,-1.314,122.,-12.,-11.),
 (1357,54,49,42.,.826,-2.55,.098,-1.8,-1.537,114.,-17.,-14.),
 (1359,145,81,42.2,.764,-1.916,.118,-2.8,-1.591,119.,-21.,-18.),
 (1362,367,78,42.9,.736,-.661,.069,-4.5,-1.258,128.,-29.,-21.),
 (1365,225,53,43.6,.69,.068,.013,-5.3,-.782,139.,-30.,-16.),
 (1368,144,73,44.5,.673,.277,-.013,-6.5,-.284,145.,-27.,-14.),
 (1370,159,77,44.7,.681,.31,-.028,-6.1,-.266,146.,-26.,-13.),
 (1372,184,65,44.9,.658,.318,-.036,-5.5,-.278,147.,-18.,-10.),
 (1373,209,62,45.,.704,.328,-.027,-4.9,-.279,148.,-10.,-10.),
 (1374,220,80,44.6,.691,.356,-.017,-4.3,-.288,149.,4.,-9.)]
PINHANDS=[
# f    right wrist, elbow    gauntlet distal angle   left wrist, elbow   desired thumb tip
 (1339,268,297,223,401,91.,253,211,199,312,174,168),
 (1342,247,323,214,447,87.,262,228,218,314,124,169),
 (1344,243,294,192,425,79.,315,205,214,301,61,166),
 (1346,198,259,113,336,53.,341,215,227,316,-39,151),
 (1349,17,155,-126,209,15.,208,88,69,127,-91,117),
 (1351,9,164,-115,215,18.,246,116,119,137,-127,117),
 (1354,42,375,-76,462,71.,329,142,173,158,-85,127),
 (1357,126,381,66,471,68.,451,157,287,156,27,127),
 (1359,197,427,125,519,73.,538,157,393,156,127,171),
 (1362,364,495,278,579,82.,581,205,536,261,339,169),
 (1365,241,467,214,592,78.,366,311,329,312,212,137),
 (1368,201,497,166,627,73.,351,317,275,339,129,169),
 (1370,211,518,163,598,77.,399,305,314,361,143,164),
 (1373,252,462,184,614,78.,412,312,343,413,181,172),
 (1374,236,461,159,611,78.,427,321,341,426,196,182)]

def thumbnail(sc,rig):
    """Find the nail bed relative to the thumb's distal bone directly
    from the rest sculpture. This is independent of material names."""
    key='Thumb.03.R'
    if key not in rig.rest:return None
    a=np.asarray(rig.rest[key].translation,'f')
    b=np.asarray(rig.ob.data.bones[key].tail_local,'f')
    span=b-a
    for o in sc.objects:
        if o.type!='MESH' or o.parent!=rig.ob:continue
        ident=H._inspect(o,False,False)
        if not ident or ident[1]!='nail':continue
        p=H._basis(o.data)
        t=np.clip(((p-a)@span)/(span@span),-.32,1.04)
        r=p-(a+t[:,None]*span)
        dist=np.linalg.norm(r,axis=1)
        good=p[dist<.058]
        if len(good)>12:
            return V(good.mean(axis=0).tolist())
    return None

def thumb(h,c,tx,ty,face,bed,amount):
    key='Thumb.01.R';tip='Thumb.03.R'
    if tip not in h.r.rest or amount<.0001:return
    a=h.at(key);b=h.end(tip)
    forward=unit(b-a)
    mark=line(c,face)
    depth=mark.z-.093
    point=beacon(c,tx,ty,depth)
    goal=unit(point-a,forward)
    # The thumb crosses a curved contact patch. The entire articulated
    # chain rotates; the nail rides the distal segment and keeps its relief.
    q=align(forward,goal)@h.rot(key)
    h.rotate(key,q,amount)
    if bed is not None:
        # Turn the bearing surface away from the eye, flattening the
        # profile of the nail while retaining the proximal bend.
        target=unit(c.q@V((.891,.413,-.162)))
        for joint,weight in [('Thumb.02.R',.307),(tip,.631)]:
            distal=unit(h.end(joint)-h.at(joint))
            h.rotate(joint,align(distal,target)@h.rot(joint),weight*amount)
        b=h.end(tip);d=unit(b-a)
        centroid=socket(h,tip,bed)
        axis=unit(b-h.at(tip))
        normal=planar(centroid-b,axis)
        view=planar(c.p-centroid+(.068*(c.q@Y)),axis)
        angle=math.atan2(axis.dot(normal.cross(view)),normal.dot(view))
        angle=max(-2.74,min(2.74,angle))
        h.rotate(key,Quaternion(d,angle*.445)@h.rot(key),amount)
        for k,w in [('Thumb.02.R',.263),(tip,.177)]:
            axis=unit(h.end(k)-h.at(k))
            h.rotate(k,Quaternion(axis,angle*w)@h.rot(k),amount)

def press(c,s,h,out,bed):
    f=c.f
    mx,my,mm,d,side,up,swivel,sy,chin,tilt,bank=spline(f,PIN)
    rx,ry,ex,ey,phi,lx,ly,kx,ky,tx,ty=spline(f,PINHANDS)
    retract=beat(f,1345,1350,1352,1356)
    pull=beat(f,1349,1355,1359,1368)
    cast=beat(f,1345,1352,1359,1365)
    hit=ease(f,1364,1368)
    x=1.037+.108*pull-.044*hit
    z=1.843-.042*cast+.075*beat(f,1356,1362,1364,1369)-.023*hit
    point=V((x,sy,z))
    hang(c,point,mm,d,mx,my,side,up,swivel)
    cranial=R(chin,tilt,bank)
    cranial=cranial.slerp(basis(c.q@V((-.189,.932,.034)),c.q@V((.891,.251,.477))),.93*pull)
    upright=R(151.-5.*cast,9.-3.*pull,-9.-6.*pull)
    upright=upright.slerp(basis(c.q@V((-.095,.967,.003)),c.q@V((.223,.0,.965))),.857*pull)
    s.body(None,upright@R(-7.,-6.,-3.),upright,cranial)
    s.move(point-s.skull())
    # Chest, neck and jaw each have independent delays: this keeps the
    # eyes locked on the load without winding the head behind the clavicle.
    snarl=R(109.-26.*retract+9.*pull,9.+4.*hit,-7.+5.*pull)
    h.rotate('Neck',h.rot('Neck').slerp(snarl,.31))
    h.rotate('Head',snarl,.924)
    shift=spline(f,[(1339,.397,-.085),(1342,.171,-.066),(1346,.034,-.011),
                     (1350,.022,-.038),(1354,.0,-.085),(1360,.0,-.057),(1362,-.351,-.046),
                     (1368,.044,.083),(1373,.108,.101),(1374,.097,.083)])
    original=h.at('Hand.L')
    h.move(Y*shift[0]+Z*shift[1]-(c.q@Z)*(.552*pull))
    h.ik(1,False,original,h.at('Forearm.L'),keep_tip=True)
    arm=unit(V((-.112,.919,-.248)).lerp(c.q@V((.137,.291,.922)),pull))
    palm=unit(V((.895,-.311,.086)).lerp(c.q@V((.142,-.119,-.856)),pull))
    load=V((.048,-.116,-.209-.018*hit)).lerp(c.q@V((.038,-.229,-.127)),pull)
    collar(s,h,c,arm,palm,load,(mx-213.+342.*pull,my+245.+438.*pull),
           (.392+.057*hit,.557,.626,.669,.433+.094*hit),out,-.157+.921*pull)
    # In this angle the large elbow trails down behind his wrist.
    # Reconstruct the hinge from a gravity-biased pole, so the humerus
    # cannot swing over his eyes when the shutter crosses the jaw.
    socket0=h.at('Hand.R')
    anchor=h.at('UpperArm.R')
    bias=c.q@V((-.713+.793*pull,-.813,-.371-.48*pull))
    h.ik(-1,False,socket0,anchor+bias,rebuild=True,keep_tip=True)
    # Keep the architecture solid. Re-establish the stop and the exact
    # photographed camera bearing after the coupled arm solution.
    if s.skull().y>-.259:
        move=Y*(-.259-s.skull().y)
        s.move(move);h.move(move)
    face=s.skull()
    c.write(p=c.p+face-point)
    if c.p.y>-.305:
        shift=Y*(-.305-c.p.y)
        c.write(c.p+shift,align(face-c.p,face-c.p-shift)@c.q)
    thumb(h,c,tx,ty,face,bed,1.-cast)
    wrist=beacon(c,rx,ry,max(.411,d-.117-.041*retract))
    wrist.y=min(-.252,wrist.y)
    hinge(s,c,-1,False,wrist,(ex,ey),-.104)
    q=c.q@V((cos(radians(phi)),sin(radians(phi)),.042))
    s.wrist(-1,q,c.q@V((-.15,-.11,.979)))
    s.fingers(-1,(.398,.621,.723,.687,.563),5.9)
    # The left palm opens across the carrier, followed by a flare and
    # independent pad collisions against the return. Axis remains in-plane.
    goal=beacon(c,lx,ly,max(.371,d+.014+.052*pull))
    seat=1.-beat(f,1343,1347,1362,1368)
    goal.y=min(-.149,goal.y)
    goal.y+=(-.162-goal.y)*seat
    goal.x+=.095*seat*hit
    hinge(s,c,1,False,goal,(kx,ky),-.097)
    open_axis=c.q@V((.876,.428,.119))
    open_axis=open_axis.lerp(V((-.114,.082,.988)),seat)
    s.wrist(1,open_axis,(c.q@V((.117,.128,.901))).lerp(V((.28,-.938,.063)),seat))
    s.fingers(1,(.092,.099,.121,.147,.242),9.46+1.08*cast)
    narrow(s,1,-.134,('Index','Middle','Ring','Little'),seat)
    if seat>.99:
        gaps=[abs(s.end(digit+'.03.L').y+.133) for digit in ('Index','Middle','Ring','Little')]
        maxerr(out,'pad_gap_mm',max(gaps)*1000.)
    # Rack to the brass cuff, then back to the webbing just before impact.
    depth=line(c,face).z
    cuff=line(c,s.at('Hand.R'))
    if cuff is not None:depth+=(cuff.z-depth)*.904*retract
    focus(c,depth-.091+.039*retract,4.216-1.674*retract+.569*hit)
    out['eye_clearance']=min(out['eye_clearance'],-c.p.y-.106)


THROW=[
# f    head x,y, depth, vanishing x, slope, elevation, pelvis x,y  face yaw and pitch
 (1375,207,8,3.42,227,-.031,3.37,185,141,126,26),
 (1377,196,12,3.39,250,-.022,4.31,162,145,98,28),
 (1379,205,6,3.52,264,-.035,4.92,209,137,78,27),
 (1381,222,31,3.82,261,-.058,3.86,262,145,64,12),
 (1383,250,37,3.98,296,-.058,5.56,289,161,51,-5),
 (1385,271,61,4.05,301,-.078,6.6,300,184,29,-9),
 (1387,279,69,4.04,321,-.028,5.91,301,194,16,-6),
 (1389,285,71,4.24,334,-.047,3.81,302,192,9,1),
 (1391,288,73,4.31,353,-.015,.46,301,187,12,9)]
WHIP=[
#       head x y depth  bank  yaw  forward pitch  carrier wrist, elbow
 (1375,259,69,2.931,9,41,-4,221,127,191,112),
 (1377,231,105,2.91,54,41,9,186,140,121,103),
 (1379,179,166,3.49,123,26,24,120,141,111,110),
 (1380,147,172,4.09,168,16,18,123,146,145,99),
 (1381,122,139,5.017,206,16,25,146,103,179,88),
 (1382,119,93,5.94,267,8,28,155,104,186,86),
 (1383,114,84,6.98,318,4,19,175,113,199,98),
 (1385,115,98,8.28,347,7,-15,201,126,220,132),
 (1387,109,114,9.52,354,11,-61,211,128,240,133),
 (1389,111,122,10.72,361,14,-102,224,134,241,141),
 (1391,112,116,12.08,387,19,-141,224,146,243,137)]
SCISSORS=[
# f    boot and knee R   L      wrist and elbow R   L
 (1375,211,244,211,182,255,239,277,187,250,126,257,151,278,85,258,146),
 (1377,120,246,148,183,204,256,215,207,230,137,203,148,287,98,275,140),
 (1379,82,161,111,186,131,238,139,207,145,216,113,199,234,155,203,133),
 (1381,128,197,134,164,155,154,145,179,119,178,102,160,182,134,166,119),
 (1383,141,171,138,142,168,163,157,122,118,134,104,120,155,108,153,99),
 (1385,125,161,119,135,151,115,146,111,96,106,98,110,157,95,143,104),
 (1387,121,163,115,147,130,116,133,121,96,112,102,119,145,106,135,113),
 (1389,117,151,113,132,126,95,125,113,94,108,98,117,138,117,128,121),
 (1391,114,134,114,125,124,79,121,96,95,102,101,110,130,124,123,127)]

def release(c,s,h,out):
    f=c.f
    hx,hy,d,u,slope,up,hipx,hipy,look,tilt=spline(f,THROW)
    x,y,dep,phi,yaw,pitch,rx,ry,ex,ey=spline(f,WHIP)
    ax,ay,kx,ky,bx,by,ux,uy,fx,fy,cx,cy,gx,gy,px,py=spline(f,SCISSORS)
    w=ease(f,1376,1383)
    h.move(-Y*(.123+.224*w))
    slope*=.197
    airborne=ease(f,1377,1384)
    load=beat(f,1375,1378,1381,1384)
    kick=beat(f,1381,1385,1389,1394)
    crest=h.skull()
    # The upper arm leads the chest and then recedes, progressively
    # revealing the face. Never bring the camera across the stone surface.
    old=reference(h)
    wall_lens(c,crest,hx,hy,d,31.5,u,slope,up)
    up_axis=unit(beacon(c,hx,hy,d)-beacon(c,hipx,hipy,d-.209))
    Q=basis(up_axis,c.q@V((.939-1.653*w,-.19+.23*w,.421+.388*w)))
    h.rotate('Chest',Q,.808+.067*airborne)
    h.rotate('Neck',R(look+11.,tilt,-7.),.538)
    h.rotate('Head',R(look-7.*w,tilt,8.-14.*w),.984)
    h.move(crest-h.skull())
    sight(h,c,crest,hipx,hipy,.457)
    h.rotate('Head',R(look,tilt,-8.),.681*(1.-w))
    h.move(crest-h.skull())
    shoulder=h.at('UpperArm.L')
    dest=V((-.711,-.221,2.146))
    dest+=V((-.018,-.008,.945))*(1.-.293*beat(f,1377,1380,1381,1384))
    hinge(h,c,1,False,dest,(hx+111.,hy-24.),.387)
    h.wrist(1,Z-.131*X,-Y)
    h.fingers(1,(.244,.268,.301,.351,.374),7.5)
    narrow(h,1,-.139,('Index','Middle','Ring','Little'))
    for a in (-1,1):
        key='Foot'+suf(a)
        h.ik(a,True,old[key][0],h.at('Shin'+suf(a)),keep_tip=True)
        h.rotate(key,old[key][1])
    center=beacon(c,x,y,dep)
    center.y=min(center.y,-.284)
    # Somersault phase is unwrapped through 360, so neither the pelvis
    # nor the wrist changes its rotation branch on the follow-through.
    Q=roll(c,phi,yaw,pitch)
    s.body(None,roll(c,phi-11.,yaw-7.,pitch-19.),Q,roll(c,phi+5.,yaw+4.,pitch+7.))
    s.move(center-s.skull())
    if f<=1379:
        axis=unit(c.q@V((.918,.281,-.163)).lerp(c.q@V((.417,-.695,-.281)),load))
        hook=V((.094,-.123,-.235)).lerp(s.at('Chest')-s.at('Head')+c.q@V((-.095,.052,.042)),load)
        collar(s,h,c,axis,c.q@V((.03,.11,.912)),hook,(ex,ey),(.384,.529,.574,.601,.413),out,-.046+.091*load)
    else:
        a=h.at('UpperArm.R')
        point=beacon(c,rx,ry,line(c,a).z+.217+.721*airborne)
        hinge(h,c,-1,False,point,(ex,ey),-.051+.084*airborne)
        dr=c.q@V((-.906,.074+.166*airborne,-.117))
        dr=dr.lerp(c.q@V((-.932,-.277,.043)),ease(f,1387,1392))
        h.wrist(-1,dr,c.q@V((-.061,.82,-.129)))
        h.fingers(-1,(.094,.147,.183,.234,.338),5.7)
    for a,xx,yy,px0,py0,fx0,fy0,tx,ty in [
       (-1,fx,fy,cx,cy,ax,ay,kx,ky),(1,gx,gy,px,py,bx,by,ux,uy)]:
        key=suf(a)
        aim=beacon(c,xx,yy,line(c,s.at('UpperArm'+key)).z-.127)
        aim.y=min(-.216,aim.y)
        hinge(s,c,a,False,aim,(px0,py0),-.091)
        fore=unit(s.at('Hand'+key)-s.at('Forearm'+key))
        fore=fore.lerp(c.q@V((.046,.812,.117)),1.-ease(f,1375,1378))
        s.wrist(a,fore,c.q@V((-.16,.113,.916)))
        s.fingers(a,(.172,.285,.309,.358,.292),7.8)
        root=line(c,s.at('Thigh'+key)).z
        dst=beacon(c,fx0,fy0+155.*(1.-ease(f,1375,1379)),root-.093-(.393*kick if a>0 else 0.)+.336*(1.-ease(f,1375,1378)))
        dst.y=min(-.238,dst.y)
        hinge(s,c,a,True,dst,(tx,ty),-.181-.113*kick)
        b='Foot'+key
        s.rotate(b,s.rot('Shin'+key)@R(a*11.,22.+3.*kick,5.*a))
        if a>0:
            facing=align(s.end(b)-s.at(b),c.q@V((-.125,.924,.223)))@s.rot(b)
            s.rotate(b,facing,.913*kick)
    focus(c,d*.822+dep*.178,3.061+.893*airborne)
    out['eye_clearance']=min(out['eye_clearance'],-c.p.y-.106)

def pressure(out,sc,rig):
    """A cut-local fingertip silhouette, derived from the four articulated
    bone paths. The bearing surfaces and tips stay fixed; the knuckle and
    the dorsal side broaden under load. The nail bed rides the same delta."""
    g=H.g;gate=H.gate
    for o in sc.objects:
        if o.type!='MESH' or o.parent!=rig:continue
        tag=H._inspect(o,False,False)
        if not tag or tag[1] not in ('body','hand','nail'):continue
        v=H._basis(o.data)
        x,y,z=v.T
        delta=np.zeros_like(v)
        if tag[1]=='body':
            # Pronator, long radial tendons, and the two heads of biceps.
            # Work in the rotating A-pose, with a soft elbow and cuff guard.
            a=np.abs(x);side=np.where(x>=0,1.,-1.).astype("f")
            arm=(a-.456)*.7547096-(z-2.226)*.656059
            dep=(a-.456)*.656059+(z-2.226)*.7547096
            run=(a-.87109)*.642788-(z-1.86517)*.766044
            rise=(a-.87109)*.766044+(z-1.86517)*.642788
            q=-y-.02
            t=np.arctan2(rise,q)
            u=np.arctan2(dep,q)
            radius=np.maximum(.062,np.hypot(rise,q))
            n=H._field(x,y,z,.037,551)
            span=gate(run,-.021,.063)*gate(run,.44,.31)*gate(a,.691,.827)
            shoulder=gate(arm,-.185,.021)*gate(arm,.556,.451)*gate(a,.29,.423)
            press=.0221*g(run-.187,.227)+.0056*np.cos(8.*t-5.3*run)+.0016*n
            # A narrow vein and a softer skin trough beneath each fork.
            for k in range(6):
                curve=1.053*k+.257*np.sin(15.2*run+k)+.049*np.sin(48.2*run+1.4*k)+n*.093
                p=2.*radius*np.sin(.5*(t-curve-.48*run))
                press+=.0113*g(p,.0119)-.0039*g(p,.023)
                split=2.*radius*np.sin(.5*(t-curve+2.411*(run-.191)-.48*run))
                press+=.0056*g(split,.008)*gate(run,.2,.251)
            bundle=press*span/radius
            cap=g(arm-.081,.14);crest=g(arm-.323,.166)
            ridge=(.0133+.0051*np.sin(8.*u-2.16*arm))*crest+.0161*cap+.0025*n
            ridge-=.0073*g(arm-.212-.021*np.sin(u*1.79),.025)
            peak=ridge*shoulder/np.maximum(.071,np.hypot(dep,q))
            delta=H.xyz(side*(.766044*rise*bundle+.656059*dep*peak),-q*(bundle+peak),
                        .642788*rise*bundle+.7547096*dep*peak)
            # Fold the biceps into the inner elbow under compression.
            # This additional ring only runs over the articulated hinge,
            # never across the open wrist or independent hand.
            ease_ring=g(run+.009,.091)*gate(a,.638,.759)
            bridge=.0168*ease_ring/np.maximum(.093,np.hypot(rise,q))
            delta+=H.xyz(.766044*side*rise*bridge,-q*bridge,.642788*rise*bridge)
            if not o.library and not o.data.library:
                group=o.vertex_groups.new(name='Hinge / flexion line')
                for i in range(1,9):
                    ids=np.nonzero(np.rint(8.*ease_ring)==i)[0].tolist()
                    if ids:group.add(ids,i/8.,'REPLACE')
                mod=o.modifiers.new('Hinge / compressed elbow pad','SMOOTH')
                mod.vertex_group=group.name;mod.factor=.569;mod.iterations=11
                for f,t in ((1168,.21),(1202,.35),(1226,.318),(1293,.24),(1294,.397),(1310,.48),(1329,.61),(1338,.682),(1345,.51),(1367,.472),(1383,.582),(1391,.462)):
                    mod.factor=t;mod.keyframe_insert('factor',frame=f)
        else:
            for j,digit in enumerate(('Index','Middle','Ring','Little','Thumb')):
                start=np.asarray(rig.data.bones[digit+'.01.R'].head_local,'f')
                end=np.asarray(rig.data.bones[digit+'.03.R'].tail_local,'f')
                length=np.linalg.norm(end-start)
                if length<.08:continue
                axis=(end-start)/length
                back=-np.cross(np.array((0.,-1.,0.),'f'),axis)
                back/=max(.01,np.linalg.norm(back))
                transverse=np.cross(axis,back)
                loc=v-start
                d,u,w=loc@axis/length,loc@back,loc@transverse
                rad=np.hypot(w,u)
                strength=gate(d,-.27,.021)*gate(d,1.03,.87)*gate(rad,.046,.027)
                width=.189+.053*g(d-.395,.126)
                pulse=.0049+.0051*g(d-.431,.08)+.0031*g(d-.752,.059)
                raise_up=pulse*strength*gate(u,-.007,.011)
                sides=np.clip(w*width,-.0079,.0079)*strength*gate(u,-.024,-.008)
                delta+=raise_up[:,None]*back+sides[:,None]*transverse
        size=np.linalg.norm(delta,axis=1)
        if size.max()<1.e-6:continue
        delta*=np.minimum(1.,.031/np.maximum(.000001,size))[:,None]
        active=o.active_shape_key_index
        if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
        obj=o.shape_key_add(name='Hinge / finger pressure and flexor load',from_mix=False)
        obj.relative_key=o.data.shape_keys.reference_key
        obj.data.foreach_set('co',np.ascontiguousarray(v+delta,'f').ravel())
        for f,w in ((1168,.413),(1194,.816),(1209,.705),(1234,.598),(1291,.71),(1302,.863),(1316,.942),
                  (1329,.876),(1338,.991),(1346,.847),(1354,.925),(1360,.817),(1368,1.),(1374,.843),(1382,.916),(1391,.536)):
            obj.value=w;obj.keyframe_insert('value',frame=f,group='Hinge / hardpoint')
        o.active_shape_key_index=active
        out.setdefault('contact_sculpt',[]).append(o.name)


def voice(sc,rig,bank,out,beats=None,span=(1168,1391)):
    """The mandible drops after the head turns. Use the same physical throat
    and paired arches as the corridor rig, with a separate action for this cut.
    Keep the new cut's facial paint and wet finish intact."""
    cast={}
    for o in sc.objects:
        if o.type!='MESH' or o.parent!=rig:continue
        tag=H._inspect(o,False,False)
        if tag and tag[0]=='live':cast[tag[1]]=o
    out['cast']=list(cast)
    if 'head' not in cast:return
    # Opening, lid pinch and corrugator do not reach their maxima together.
    beats=beats or [(1168,.144,.251,.904),(1177,.237,.31,.953),(1186,.29,.492,.967),
     (1194,.626,.257,.938),(1201,.489,.264,.923),(1207,.201,.618,.921),(1222,.22,.323,.827),
     (1229,.303,.264,.829),(1243,.385,.14,.821),(1260,.237,.385,.841),(1290,.307,.253,.861),
     (1294,.286,.315,.891),(1301,.465,.209,.901),(1307,.628,.357,.964),(1314,.396,.273,.978),
     (1320,.236,.239,.813),(1326,.399,.162,.938),(1331,.467,.204,.934),(1336,.582,.478,.991),
     (1338,.448,.324,.932),(1339,.108,.171,.893),(1342,.216,.329,.929),(1346,.287,.213,.921),
     (1351,.363,.178,.899),(1354,.727,.221,.919),(1357,.833,.316,.973),(1361,.527,.233,.919),
     (1365,.324,.203,.983),(1368,.324,.344,.978),(1370,.337,.157,.966),(1373,.514,.195,.987),
     (1374,.586,.226,.954),(1375,.497,.262,.936),(1379,.837,.278,.968),(1381,.945,.198,.963),
     (1385,.912,.241,.946),(1388,.52,.186,.918),(1391,.294,.245,.811)]
    samples=[(f,*spline(f,beats)) for f in range(span[0],span[1]+1)]
    jaw=[(f,j) for f,j,*_ in samples]
    for tag,o in cast.items():
        keys=o.data.shape_keys
        if not keys:continue
        for k in keys.key_blocks:
            i={'Jaw':1,'Lids':2,'Brow':3}.get(k.name.split(' ')[0])
            if i is not None:
                path=k.path_from_id('value')
                for r in samples:bank(keys).push(path,r[0],(min(k.slider_max,max(k.slider_min,r[i])),),(k.value,))
    try:import roar as throat
    except ImportError:
        out['preserved'].append('existing oral space');return
    for label,n in [('lip',2020),('teeth',3200),('cavity',1770)]:
        if label not in cast or len(cast[label].data.vertices)!=n:
            out['preserved'].append(label+' topology');return
    # Open the forward cap only, retaining the side rings and rear closure.
    import bmesh
    me=cast['cavity'].data
    shell=bmesh.new()
    try:
        shell.from_mesh(me);shell.verts.index_update()
        cap=[p for p in shell.faces if all(v.index<118 for v in p.verts)]
        if len(cap)==116:
            bmesh.ops.delete(shell,geom=cap,context='FACES_ONLY')
            shell.to_mesh(me);me.update()
        out['uncapped']=len(cap)
    finally:shell.free()
    notes=dict(shape_counts=Counter(),largest_delta_mm=0.,oral_meshes=[])
    for label in ('head','beard','fold','lip','teeth','cavity'):
        if label not in cast:continue
        o=cast[label];v=H._basis(o.data)
        if label in ('head','beard','fold'):
            d=throat._jaw_sculpt(v)-throat._deltas(o,v)
        else:
            model={'lip':throat._lip_mesh,'teeth':throat._dental_mesh,'cavity':throat._mouth_wall}[label]
            d=model(v)-v-throat._deltas(o,v,('Jaw','H2 / 11','H2 / 21'))
        throat._path_key(o,throat.JAW,d,bank,jaw,notes,.194)
        if label=='teeth':throat._tooth_paint(o,v)
        if label=='cavity':
            ramp=np.repeat(np.linspace(1.,.0,15),118)
            throat._point_tint(o,H.COLOUR,H.mix(H.col(len(v),(.0011,.00051,.00044)),(.022,.0056,.0041),H.gate(ramp,.71,1.)))
    throat._oral_unit(cast['head'],rig,bank,jaw,notes)
    out['voice']=notes



def keratin(sc,rig,out):
    """Refit only the plate of the loaded thumb. The arcs are functions
    of *rest* finger stations so the relief and cuticle can articulate."""
    bone=rig.data.bones.get('Thumb.03.R')
    if not bone:return
    a,b=[np.asarray(z,'f') for z in (bone.head_local,bone.tail_local)]
    span=b-a
    axis=span/max(np.linalg.norm(span),.001)
    for o in sc.objects:
        if o.type!='MESH' or o.parent!=rig or o.library:continue
        tag=H._inspect(o,False,False)
        if not tag or tag[1]!='nail':continue
        v=H._basis(o.data)
        t=np.clip(((v-a)@span)/(span@span),-.32,1.04)
        r=v-(a+t[:,None]*span)
        use=np.linalg.norm(r,axis=1)<.058
        if use.sum()<24:continue
        centre=v[use].mean(axis=0)
        n=centre-a
        n=n-(n@axis)*axis
        n/=max(np.linalg.norm(n),.001)
        lateral=np.cross(axis,n)
        section=v[use]-centre
        longitudinal=section@axis
        transverse=section@lateral
        depth=section@n
        length=max(.005,np.percentile(abs(longitudinal),99.))
        width=max(.005,np.percentile(abs(transverse),99.))
        u=longitudinal/length
        w=transverse/width
        arch=H.sat(1.-w*w*.884)*H.sat(1.-.59*u*u)
        edge=H.sat(.67*w*w+.52*u*u)
        d=(longitudinal*.136)[:,None]*axis
        d+=(-transverse*(.211+.131*H.sat(u+.31)))[:,None]*lateral
        d+=(.00363*arch-.00114*edge)[:,None]*n
        d*=np.minimum(1.,.0103/np.maximum(.00001,np.linalg.norm(d,axis=1)))[:,None]
        old=o.active_shape_key_index
        if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
        k=o.shape_key_add(name='Hinge / loaded thumbnail • lunula and cuticle',from_mix=False)
        k.relative_key=o.data.shape_keys.reference_key
        sculpt=v.copy();sculpt[use]+=d
        k.data.foreach_set('co',np.ascontiguousarray(sculpt,'f').ravel())
        k.value=1.
        o.active_shape_key_index=old
        field=SimpleNamespace(o=o,n=len(v))
        c=read(field,H.COLOUR)
        if c is not None:
            ridge=np.sin(w*47.27+u*1.53)+.59*np.sin(w*23.26-u*.784)
            moon=H.g(u+.681-.26*w*w,.162)*H.g(w,.691)
            line=H.sat(.634+.271*arch+.068*ridge+.172*moon-.239*edge)
            plate=H.mul(H.col(len(w),(.187,.208,.178)),line)
            c[use]=H.mix(plate,(.211,.197,.161),H.g(u-.792,.193)*.511)
            write(field,H.COLOUR,c)
        out['thumbnail']=[int(use.sum()),round(float(length*2000),3),round(float(width*2000),3)]

def stone_dust(sc,out):
    """Broken powder on the ridges of the extensor sheaths, not over the
    lower eyelids. Tissue-space graining stays registered through the pull."""
    for o in sc.objects:
        if o.type!='MESH':continue
        tag=H._inspect(o,False,False)
        if not tag or tag[0]!='live' or tag[1] not in ('body','hand','head','nail'):continue
        p=SimpleNamespace(o=o,n=len(o.data.vertices))
        c=read(p,H.COLOUR)
        if c is None:continue
        v=H._basis(o.data);x,y,z=v.T
        label=tag[1]
        g=H.g;gate=H.gate
        coarse=H._field(x,y,z,.093,431);grain=H._field(x,y,z,.026,597)
        dust=H.sat((coarse+.43*grain-.06)*1.37)
        if label=='head':
            mask=.43*gate(abs(x),.074,.124)
        elif label=='body':
            mask=gate(abs(x),.284,.533)*gate(z,1.244,1.629)
        else:mask=np.ones_like(x)
        dry=mask*dust
        c=H.mul(c,1.+mask*(.153*coarse+.098*grain))
        c=H.mix(c,(.196,.238,.184),.139*dry)
        if label=='nail':
            # A translucent, cool edge on the plate, a warmer nail bed and
            # a narrow dark recess just inside the skin seam.
            c=H.mix(c,(.182,.207,.167),.57+.134*grain)
        write(p,H.COLOUR,c*np.array((.911,.921,.86),'f'))
        oil=read(p,H.SHEEN);bump=read(p,H.RELIEF)
        if oil is not None:write(p,H.SHEEN,oil*(1.012+.137*mask-.247*dry)+(.157 if label=='nail' else .0))
        if bump is not None:write(p,H.RELIEF,bump+.22*dry+.053*mask*grain)
        out.setdefault('grain',[]).append(o.name)



def shade(sc):
    """The cool wall reflection disappears under the cowl when he looks
    down. Block the white diffuser and the reflected hard point together."""
    from anatomy_spider import Nodes
    pants={mat for ob in sc.objects if ob.type=='MESH' and
           any(tag in ob.name.lower() for tag in ('torn corduroy','waistband','belt loops','fly and'))
           for mat in ob.data.materials if mat}
    for m in bpy.data.materials:
        if not m.use_nodes or m.library:continue
        visor='Optical grille' in m.name
        body='Structural knit' in m.name
        stone='Ashlar' in m.name
        hair='Lock   •   live' in m.name
        skin='Skin   •   live' in m.name
        mask='Cowl' in m.name
        web='Pewter web' in m.name
        bezel='Nested vanes' in m.name
        nail='nail' in m.name.lower() and 'live' in m.name.lower()
        if not (visor or body or stone or hair or skin or m in pants or mask or web or bezel or nail):continue
        nt=m.node_tree
        bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not bs:continue
        u=Nodes(nt)
        def back(name):
            pin=bs.inputs[name]
            return pin.links[0].from_socket if pin.is_linked else pin.default_value
        def tint(name,c):
            old=back(name)
            u.put(bs,name,u.mix(1.,old,(*c,1.),'Tone on the wet surface','MULTIPLY'))
        if m in pants:
            wear=u.noise(u.node('TexCoord','Seam space').outputs['Generated'],14.3,4.7,'Damp patches')
            val=u.smooth(wear,.318,.648,.371,.737,'Soaked canvas')
            u.put(bs,'Base Color',u.mix(1.,back('Base Color'),val,'Rain and grime','MULTIPLY'))
            u.put(bs,'Roughness',.674)
            u.put(bs,'Specular IOR Level',.19)
        if skin:
            # Pin scale, short scratches and broken dust to the undeformed
            # dermis. Low frequencies read across the moving silhouette.
            rest=u.attr(H.REST)
            height=u.noise(rest,53.7,4.6,'Wet striations')
            salt=u.noise(rest,127.,2.8,'Crushed lime')
            cells=u.noise(rest,13.4,4.34,'Partly washed away')
            ridge=u.attr('TW / raised','Fac')
            dry=u.smooth(u.add(cells,u.mul(.377,salt)),.721,.93,.0,.179,'Dry fingertips')
            smudge=u.smooth(u.add(height,u.mul(.312,cells)),.456,.79,.662,1.143,'Mud between tendons')
            tone=u.mix(1.,back('Base Color'),smudge,'Interrupted sheen','MULTIPLY')
            u.put(bs,'Base Color',u.mix(dry,tone,(.162,.157,.131,1.),'Ground-in mortar'))
            height=u.add(height,u.add(u.mul(ridge,.316),u.mul(salt,.511)))
            bumps=u.node('Bump','Stone fragments and pores')
            u.put(bumps,'Strength',.367);u.put(bumps,'Distance',.00228)
            u.put(bumps,'Height',height)
            if bs.inputs['Normal'].is_linked:u.put(bumps,'Normal',back('Normal'))
            for slot in ('Normal','Coat Normal'):u.put(bs,slot,bumps.outputs['Normal'])
            u.put(bs,'Roughness',u.add(u.mul(.831,back('Roughness')),u.mul(.366,dry)))
            u.put(bs,'Coat Roughness',.241)
            u.put(bs,'Coat Weight',u.mul(1.283,back('Coat Weight')))
        if mask or body:
            # A cooler woven red; the white rim is carried by textile
            # sheen, not an additive paint. The knit normal remains linked.
            tint('Base Color',(1.021 if mask else .876,1.152,1.321))
            u.put(bs,'Specular IOR Level',.219)
            u.put(bs,'Sheen Weight',.117 if mask else .081)
            u.put(bs,'Sheen Roughness',.426)
        if mask:
            u.put(bs,'Roughness',u.mul(.933,back('Roughness')))
            u.put(bs,'Coat Weight',.024)
        if web or bezel:
            u.put(bs,'Base Color',(.023,.027,.039,1.) if web else (.0066,.0091,.013,1.))
            u.put(bs,'Metallic',.123)
            u.put(bs,'Roughness',.391)
            u.put(bs,'Specular IOR Level',.151)
        if nail:
            u.put(bs,'Roughness',.296)
            u.put(bs,'Coat Weight',.238)
            u.put(bs,'Coat Roughness',.219)
        if visor:
            tint('Base Color',(.742,.817,.914));tint('Emission Color',(.586,.695,.747))
            u.put(bs,'Coat Weight',.046);u.put(bs,'Specular IOR Level',.097)
        if body:
            tint('Base Color',(1.052,1.031,1.071))
            u.put(bs,'Roughness',u.mul(.852,back('Roughness')))
        if stone:tint('Base Color',(1.089,1.027,.971))
        if hair:tint('Base Color',(.647,.706,.727))
        for i,n in enumerate(u.created):n.location=(bs.location.x-278.-192.*(i//2),bs.location.y-1063.-279.*(i%2))



def active(o,a,b):
    """Replace the starter shot guards before adding motion channels."""
    if o.animation_data and o.animation_data.action:
        action=o.animation_data.action
        for fc in list(action.fcurves):
            if fc.data_path in ('hide_render','hide_viewport'):action.fcurves.remove(fc)
    appearance(o,a,b)
    return o

def ray_plane(c,x,y,axis,mark):
    ray=beacon(c,x,y,1.)-c.p
    return c.p+ray*((mark-c.p[axis])/ray[axis])

def stone_set():
    return SimpleNamespace(
        coal=material('Cast iron • east',(.012,.016,.021),.369,.29,0.,77.),
        iron=material('Iron milling',(.059,.081,.091),.353,.557,.187,143.),
        inset=material('Blued return',(.027,.047,.061),.398,.267,.094,132.),
        satin=material('Anodised casement',(.112,.154,.174),.337,.749,0.,178.),
        plate=material('Folded zinc',(.368,.394,.392),.271,.791,0.,88.),
        soot=material('Coal stucco',(.012,.017,.022),.726,.019,0.,16.6),
        tile=material('Landing basalt',(.017,.027,.036),.627,.132,0.,13.7),
        plaster=material('Prussian cement',(.051,.064,.077),.716,.016,0.,18.1),
        ash=material('Exterior sill • unlit stone',(.143,.141,.127),.686,.043,0.,7.1),
        putty=material('Exterior sill • washed cut',(.239,.23,.207),.749,.025,0.,13.81),
        gypsum=material('Exterior sill • fines',(.418,.408,.339),.76,.02,.021,34.1),
        obsidian=material('Crushed spar',(.04,.044,.047),.632,.04,0.,18.46),
        chip=material('Fault glint',(.459,.588,.618),.158,.566,.163),
        ice=material('Window fleck',(.792,.825,.827),.137,.441,.844),
        mica=material('Laminate fleck',(.121,.219,.273),.196,.527,.071),
        hot=material('Caged brass',(.468,.248,.068),.321,.71,.023),
        bulb=material('Cold filament • warm shade',(.924,.381,.098),.319,.133,1.29),
        guide=material('Stairwell • exit return',(.214,.701,.527),.284,.083,1.93))

def landing(sc,col,c,m,out):
    """The true stair run and its rail share the floor slab with the boots.
    Heavy infill on either side of the glazed light, not sky-colour fill."""
    rng=Random(602891);u=rng.uniform
    left=Build(sc,col,22,'The landing • newel, tread and wired light')
    back=ray_plane(c,185.,48.,1,4.62)
    x0=back.x
    for sd in (-1,1):
        x=x0+sd*.294
        left.box((x+1.584*sd,4.692,1.837),(3.168,.173,3.738),m.soot if sd<0 else m.tile)
        left.box((x+.053*sd,4.568,1.84),(.109,.137,3.72),m.coal)
        left.box((x+.014*sd,4.493,1.84),(.018,.036,3.72),m.iron)
        left.box((x+.242*sd,4.592,.26),(.464,.087,.532),m.tile)
        if sd>0:
            for i in range(3):
                left.box((x+.593+i*.843,4.451,1.814),(.186,.396,3.747),m.plaster)
                left.box((x+.58+i*.843,4.225,1.83),(.069,.061,3.748),m.iron)
    for x in (-.207,.082,.238):
        left.box((x0+x,4.574,2.02),(.012,.026,3.414),m.iron)
    for i in range(8):left.box((x0,4.57,.57+i*.352),(.613,.032,.019),m.iron)
    # The sill and the dark belly of the radiator fall behind the right shin.
    left.box((x0,4.547,.486),(.794,.211,.066),m.iron)
    left.box((x0,4.61,.244),(.713,.124,.493),m.soot)
    for i in range(18):
        left.box((x0-.314+.036*i,4.498,.237),(.016,.073,.388),m.coal)
    for i in range(7):
        for j in range(7):
            left.box((-2.67+.821*i,1.262+.482*j,.003),(.816,.478,.018),rng.choice((m.tile,m.soot,m.tile)))
    for j in range(13):
        y=1.117+j*.246;z=.137+j*.181
        left.box((-1.917,y,z),(.998,.251,.132),m.tile)
        left.box((-1.917,y-.117,z+.021),(1.017,.034,.059),m.iron)
        if j%2==0:
            left.rod((-1.453,y,z),(-1.453,y,z+.863),.028,m.coal)
            left.rod((-1.453,y,z+.27),(-1.28,y,z+.27),.024,m.iron)
    left.rod((-1.419,.937,.846),(-1.419,4.141,3.247),.061,m.iron)
    left.rod((-1.435,.937,-.16),(-1.435,4.141,2.215),.154,m.soot)
    # The daylight hits the fluted side of each reinforced pier.
    for i in range(4):
        y=.508+1.182*i
        left.box((2.517,y,1.776),(.231,.346,3.667),m.plaster)
        left.box((2.386,y+.096,1.794),(.064,.032,3.709),m.satin)
        for j in range(4):
            left.box((2.483,y+.58,.98+.37*j),(.042,.877,.027),m.iron)
    # Mechanical lamp fittings and the shielded light filament.
    for x,y,z in ((x0+.571,4.18,1.876),(-1.247,4.392,2.059),(1.724,4.282,1.818)):
        left.box((x,y+.05,z),(.115,.091,.312),m.coal)
        left.box((x,y-.029,z),(.061,.036,.234),m.bulb)
        for i in (-1,1):
            left.box((x+i*.038,y-.049,z),(.013,.018,.261),m.hot)
            left.box((x,y-.016,z+i*.136),(.128,.143,.036),m.iron)
        for i in (-1,0,1):
            left.box((x,y-.062,z+i*.062),(.086,.009,.008),m.hot)
    left.box((x0+.638,4.164,2.284),(.263,.103,.139),m.coal)
    left.box((x0+.638,4.106,2.284),(.214,.028,.078),m.guide)
    for j in range(195):
        s=u(.008,.044)
        left.shard((u(-1.57,1.92),u(1.34,4.392),.019+.456*s),s*2.21,s,s*.387,
                   rng.choice((m.iron,m.obsidian,m.soot)),Euler((u(-.45,.35),u(-.63,.49),u(-3.,3.))).to_matrix())
    ob=left.done(.0019)
    active(ob,1168,1202)
    out['corridor_mullion_x']=round(x0,4)
    # Thin west side lights behind the pilasters and balustrade.
    gl=material('Stair hall • daylight through glass',(.42,.615,.756),.31,.023,1.239)
    g=Build(sc,col,22,'Stair lights • wired north glass')
    for x,y,z in [(1.694,4.164,1.973),(1.541,4.198,1.973),(-1.617,4.353,1.973)]:
        g.box((x,y,z),(.357,.032,2.81),gl)
        for p in range(5):g.box((x,y-.023,.834+p*.498),(.393,.031,.031),m.coal)
        g.box((x-.144,y-.021,1.967),(.018,.031,2.97),m.coal)
    active(g.done(),1168,1185)
    g=Build(sc,col,22,'Western return • reinforced wired glass')
    for y0 in (1.05,2.672):
        g.box((-2.331,y0,1.669),(.078,.768,3.313),gl)
        for j in range(8):
            g.box((-2.276,y0,.26+.396*j),(.062,1.078,.036),m.iron)
        for sd in (-1,1):
            g.box((-2.28,y0+sd*.498,1.628),(.063,.058,3.314),m.iron)
            g.box((-2.28,y0+sd*.273,1.626),(.056,.026,3.34),m.coal)
    active(g.done(),1185,1197)
    # The exit opening has a deep double reveal; two snapped strips
    # of putty remain at either end after the central rails come away.
    left=Build(sc,col,22,'Exit jambs • through mortise')
    for side in (-1,1):
        x=.233+side*1.281
        left.box((x+.721*side,.157,1.807),(1.418,.325,3.747),m.soot)
        left.box((x,.067,1.808),(.097,.181,3.619),m.coal)
        left.box((x-.056*side,.033,1.813),(.022,.074,3.603),m.satin)
        for j in range(7):
            z=.381+.459*j
            left.box((x-.08*side,.043,z),(.166,.067,.031),m.coal)
            left.box((x-.123*side,.038,z+.021),(.067,.023,.013),m.plate)
    left.box((1.498,.167,1.831),(.851,.404,3.793),m.soot)
    left.box((1.071,.186,1.83),(.091,.486,3.817),m.inset)
    left.box((1.012,.201,1.83),(.037,.333,3.74),m.coal)
    left.box((.229,.017,3.594),(2.714,.252,.424),m.soot)
    left.done(.003)

def casement(sc,col,m,out):
    """Build the actual ribbed steel return in front of the old stone
    joint. Both lips, glazing bead and lacquer recess have real depth."""
    rng=Random(10352);u=rng.uniform
    for shot in (23,24,25):
        b=Build(sc,col,shot,'Struck return • face, two beads and extrusion')
        # Outer face is -.119. The pad membrane rests at -.133.
        b.box((.976,-.107,1.468),(1.149,.021,4.186),m.inset)
        b.box((.765,-.111,1.46),(.583,.018,4.184),m.iron)
        b.box((1.359,-.116,1.47),(.351,.011,4.167),m.plaster)
        for x,w,d,k in [(.442,.077,.027,m.coal),(.598,.019,.012,m.satin),(.669,.111,.021,m.inset),
                        (.778,.023,.013,m.coal),(.823,.014,.022,m.satin),(.864,.041,.024,m.iron),
                        (.894,.006,.031,m.satin),(.923,.047,.019,m.inset),(.963,.008,.018,m.coal),
                        (1.109,.039,.018,m.coal),(1.141,.012,.022,m.satin),(1.162,.026,.021,m.iron),
                        (1.428,.024,.019,m.coal),(1.484,.044,.027,m.satin),(1.547,.071,.019,m.iron)]:
            b.box((x,-.117,1.419),(w,d,4.194),k)
        # Long shallow wear streaks are in the metal itself.
        for i in range(46):
            x=u(.415,1.543)
            z=u(.514,2.965)
            b.box((x,-.1225,z),(u(.00043,.0017),.0011,u(.039,.486)),rng.choice((m.inset,m.iron,m.satin)))
        for z in (.329,2.776):
            b.box((.98,-.119,z),(1.115,.032,.048),m.iron)
            b.box((.98,-.126,z+.027),(1.123,.035,.008),m.satin)
        b.done(.00115)
    # Long street-side fins and blackened brass on the adjacent courses.
    # Leave the original windows open to their reflections, not opaque cards.
    b=Build(sc,col,23,'North elevation • shadow lines')
    for x in (-42.07,-35.933,-29.796,-23.659,-17.522,-11.385,-5.248,-2.398):
        b.box((x,-.128,66.8),(.153,.112,146.41),m.iron)
        b.box((x+.13,-.166,66.8),(.093,.063,146.41),m.ash)
        b.box((x-.083,-.141,66.8),(.025,.061,146.41),m.satin)
        for j in range(40):
            z=-3.317+j*3.643
            b.box((x+.063,-.134,z),(.424,.193,.074),m.ash)
    b.done(.005)
    b=Build(sc,col,25,'Return coping • bevelled outer pier')
    for x in (-4.162,-2.411,-1.143,1.604,2.811):
        b.box((x,-.127,1.09),(.087,.091,6.492),m.coal)
        b.box((x+.068,-.142,1.09),(.067,.106,6.491),m.iron)
        b.box((x+.104,-.133,1.09),(.009,.087,6.493),m.satin)
        for z in (-.291,.907,2.614):
            b.box((x,-.17,z),(.182,.103,.052),m.ash)
    b.done(.0027)


def skyline(sc,col,c,m,out):
    """A waterfront and streets that continue over the horizon. All massing
    is made of solid, stepped volumes under the horizon haze, including
    the lit areas. At grazing incidence the roofs carry most of the colour."""
    import borough as B
    rng=Random(109267);u=rng.uniform;g=-181.8
    mats=[bpy.data.materials.get(B.L+t) or B.shader(t,t) for t in ('tower','street','tree','river','sign')]
    for j,n in enumerate(mats):
        if not n.use_nodes:continue
        for node in n.node_tree.nodes:
            if node.type=='MAP_RANGE' and not node.inputs[2].is_linked:
                if abs(node.inputs[2].default_value-1680.)<.1:
                    node.inputs[2].default_value=2930. if j in (0,1,4) else 1730.
                    node.inputs[4].default_value=.348
                if abs(node.inputs[2].default_value-2440.)<.1:
                    node.inputs[2].default_value=3820.
            if node.type=='MIX_RGB' and node.blend_type=='MIX' and not node.inputs[2].is_linked:
                end=node.inputs[2].default_value
                if abs(end[2]-.443)<.001:
                    node.inputs[1].default_value=(.101,.153,.186,1.) if j in (2,3) else (.137,.19,.228,1.)
                    node.inputs[2].default_value=(.294,.429,.501,1.)
            if node.type=='BSDF_PRINCIPLED':
                if j==0:node.inputs['Emission Strength'].default_value=.529
                if j==2:node.inputs['Emission Strength'].default_value=.232
    # October crowns; expose the bridle path and the outdoor rink. Keep
    # the 12 vertices of each single crown together when relocating it.
    ice=ray_plane(c,82.,43.,2,g+1.18)
    ice.z=g+1.102
    rx,ry=13.89,10.12
    lane=ray_plane(c,51.,112.,2,g+.807).x
    moved=0
    for ob in sc.objects:
        if ob.type!='MESH' or 'Reservoir grove' not in ob.name or ob.library:continue
        me=ob.data
        if len(me.vertices)%12:continue
        pts=np.empty(len(me.vertices)*3,'f')
        me.vertices.foreach_get('co',pts)
        pts=pts.reshape(-1,12,3)
        world=pts.mean(axis=1)
        x,y,z=world.T
        d=np.hypot((x-ice.x)/rx,(y-ice.y)/ry)
        cut=(d<1.344)|(abs(x-lane-5.98*np.sin((y-ice.y)*.085))<2.831)
        pts[cut,:,2]-=16.5
        moved+=int(cut.sum())
        me.vertices.foreach_set('co',pts.ravel());me.update()
        attr=me.color_attributes.get('Facade tint')
        if attr:
            vals=np.empty((len(attr.data),4),'f')
            attr.data.foreach_get('color',vals.ravel())
            avg=vals[:,:3]@np.array([.321,.565,.114],'f')
            vals[:,:3]=.672*vals[:,:3]+.328*avg[:,None]
            vals[:,:3]*=np.array([.774,.829,.941],'f')
            attr.data.foreach_set('color',vals.ravel())
    out['rink']=[round(float(v),3) for v in ice]+[moved]
    rink=Build(sc,col,22,'Reservoir • rink and walking paths')
    milk=material('Rink • afternoon ice',( .129,.167,.193),.538,.034,.016,2.71)
    snow=material('Rink • kerb',(.129,.138,.143),.638,.067,.027)
    path=material('Gravel path',(.046,.053,.048),.747,0.,.027,.412)
    for i in range(96):
        a=(i+.5)/96.*2.*pi
        x=rx*cos(a);y=ry*sin(a)
        w=2.*pi*sqrt((rx*sin(a))**2+(ry*cos(a))**2)/96.
        # A curved bank of low seating around the western edge.
        q=Euler((.0,.0,math.atan2(ry*cos(a),-rx*sin(a)))).to_matrix()
        rink.box(ice+V((x,y,.25)),(w*1.06,.567,.63),snow,q)
        rink.box(ice+V((x*1.108,y*1.151,-.091)),(w*1.21,2.44,.31),path,q)
        if i in range(9,46):
            for k in range(4):
                p=ice+V((x*(1.096+k*.042),y*(1.132+k*.056),.281+k*.341))
                rink.box(p,(w*1.31,.54,.42),m.iron if k<3 else m.plaster,q)
        if i%11==0:
            p=ice+V((x*1.11,y*1.13,0.))
            rink.rod(p,p+4.41*Z,.093,m.iron);rink.box(p+4.397*Z,(.337,.247,.357),m.ice)
    for j in range(-42,43):
        y=ry*j/43.
        span=rx*sqrt(1.-(y/ry)**2)
        rink.box(ice+V((0.,y,-.113)),(2.*span,ry/43.+.024,.231),milk)
    for j in range(132):
        y=-237.+1.62*j
        x=lane+5.98*sin((y-ice.y)*.085)
        if abs(y-(-69.-22.*cos(x*.0315)-8.*sin(x*.065)))<22.:continue
        if ((x-ice.x)/rx)**2+((y-ice.y)/ry)**2<1.197:continue
        rink.box((x,y,g+.831),(2.87,1.998,.184),path,Euler((0.,0.,-.498*cos((y-ice.y)*.085))).to_matrix())
    rink.done()
    # Pull the low-rise roofline below the landing horizon.
    for o in sc.objects:
        if o.type!='MESH' or not any(tag in o.name for tag in ('West Side • canyons','Across the water')):continue
        me=o.data
        v=np.empty(len(me.vertices)*3,'f')
        me.vertices.foreach_get('co',v)
        v=v.reshape(-1,3)
        q=v[:,0]<-201.
        v[q,2]=g+(v[q,2]-g)*.472
        v[q,0]*=1.114
        me.vertices.foreach_set('co',v.ravel());me.update()
    # The response lane: vehicle roofs, lights, white markings and
    # a pair of old copper roofs at the T-junction.
    b=B.Blocks(col,mats)
    station=ray_plane(c,259.,146.,2,g+.335)
    reds=[(.813,.018,.009),(.028,.157,.853),(.61,.666,.689)]
    for i in range(-14,16):
        x=station.x+i*5.94
        for y in (-25.58,-18.33):
            if y>-23. and rng.random()<.632:continue
            y+=u(-.238,.238)
            k=rng.choice([(.089,.119,.168),(.193,.082,.059),(.348,.354,.375),(.082,.087,.098)])
            b.box(x,y,g+.893,4.514,1.772,1.353,k,1)
            b.box(x+.084,y,g+1.694,2.347,1.54,.484,(.266,.299,.303),1)
            for sd in (-1,1):
                b.box(x+.09,y+.467*sd,g+2.014,.415,.653,.207,reds[(i+(sd<0))%2],4)
                b.box(x+2.194,y+.672*sd,g+.933,.28,.28,.196,reds[2],4)
    for x in range(-84,84,5):
        for y in (-27.31,-22.735,-15.647):b.box(x,y,g+.233,3.452,.118,.092,(.46,.47,.455),1)
    b.finish('Emergency lane • east division')
    depot=Build(sc,col,22,'Copper roof • plant and elevator tower')
    patina=material('City • weathered copper',(.094,.236,.196),.566,.17,.16,1.367)
    green=ray_plane(c,299.,114.,2,g+41.038)
    depot.box((green.x,green.y,g+20.26),(15.,9.45,41.34),m.ash)
    depot.box((green.x,green.y,g+41.29),(15.52,9.699,.776),m.putty)
    depot.box((green.x,green.y,g+42.57),(13.83,8.09,1.817),patina)
    for k in range(7):depot.box((green.x-6.64+2.204*k,green.y,g+43.627),(.076,8.2,.412),m.plaster)
    depot.box((green.x+5.75,green.y+.47,g+44.37),(2.367,4.223,2.293),m.putty)
    depot.done(.064)
    # Different periods of construction. Voronoi-like street orientation
    # is unnecessary here: the real estate follows a rectilinear grid.
    roofs=[(.557,.521,.421),(.281,.326,.352),(.293,.166,.121),(.527,.494,.412),
           (.164,.244,.289),(.473,.474,.465),(.314,.228,.176),(.223,.266,.298)]
    walls=[(.364,.33,.273),(.268,.224,.201),(.201,.24,.294),(.219,.276,.329),(.471,.423,.335)]
    done=0
    for a,z,gap,width in [(362.,1150.,27.7,1.24),(1150.,2890.,46.9,1.18),(2890.,6090.,92.6,1.03)]:
        for i in range(int((z-a)/gap)+1):
            x=-a-gap*i
            for j in range(int(.84*x/gap),int(-.24*x/gap)+1):
                y=j*gap+sin(i*.297)*1.19
                if -1926<x<-1740 or rng.random()<.228:continue
                w=u(.37,.806)*gap;d=u(.46,.77)*gap
                h=u(15.,32.)+14.1*cos(x*.0171+y*.018)+min(68.,rng.expovariate(.039))
                if rng.random()<.93:h*=.64
                if x< -2580.:h*=.53
                if x> -1120. and rng.random()<.025:h=u(68.,116.)
                h=max(.793*h,8.)
                colour=rng.choice(walls);cap=rng.choice(roofs)
                light=1.35+.39*sin(x*.012+y*.026)+.14*cos(x*.0426-y*.02)
                cap=tuple(k*light for k in cap)
                b.box(x,y,g+h*.5,w,d,h,colour)
                b.box(x,y,g+h+.59,w+.31,d+.35,1.21,cap,1)
                if x>-2100. and rng.random()<.63:
                    b.box(x+.061*w,y-.103*d,g+h+2.241,w*.451,d*.327,2.38,colour,1)
                    b.box(x+.062*w,y-.104*d,g+h+3.46,w*.46,d*.337,.383,cap,1)
                if x> -1510. and rng.random()<.526:
                    for k in range(3):
                        b.box(x+w*.506,y+(.126*k-.29)*d,g+h*.79,.12,.829,.78,(.811,.643,.437),4)
                done+=1
        b.finish('Massing • district '+str(int(-a)))
    # Low-rise cross streets, irregular pale roof groups. The corners
    # closest to the river stay empty to leave room for the original bridge.
    for j in range(38):
        x=-622.-j*28.77
        for i in range(78):
            y=-1186.+i*19.66
            if rng.random()<.26 or y<.761*x or y>-.113*x:continue
            y+=u(-1.516,1.517)
            w=u(7.,15.871);d=u(9.052,16.663);h=u(11.71,51.863)
            hot=cos(y*.0291+x*.015)>-.038
            k=rng.choice(roofs);k=tuple(min(.951,v*u(1.091,1.38)) for v in k)
            b.box(x,y,g+h*.5,w,d,h,rng.choice(walls))
            b.box(x,y,g+h+.591,w+.25,d+.314,1.083,k,4 if hot else 1)
            b.box(x+.073*w,y-.112*d,g+h+1.717,w*.273,d*.531,1.776,rng.choice(walls),1)
            if hot:b.box(x+.499*w,y+.159*d,g+h-.962,.214,2.784,1.012,(.771,.641,.482),4)
            done+=1
    b.finish('Pale brick • riverward streets')
    out['extra_roofs']=done


def castoff(sc,col,m,out):
    """Hinged inner and outer frame, glints, and two generations of stone
    spall. Positions and angular rates are ballistic, not point streaks."""
    rng=Random(7218);u=rng.uniform
    def pitch(b,f,end,at,v,spin,g=9.81,tumble=(.0,.0,.0),bevel=0.):
        ob=active(b.done(bevel),f,end)
        for k in sorted(set(range(f,end+1,2))|{end}):
            t=(k-f)/24.
            ob.location=V(at)+V(v)*t-Z*(.5*g*t*t)
            ob.rotation_euler=V(tumble)+V(spin)*t
            for prop in ('location','rotation_euler'):ob.keyframe_insert(prop,frame=k)
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path not in ('location','rotation_euler'):continue
            for k in fc.keyframe_points:k.interpolation='LINEAR'
        return ob
    # Twist both the broad face and the narrow metal glazing lip together.
    for j in range(14):
        s=1 if j%2 else -1
        b=Build(sc,col,22,'Bronze cleat • split %02d'%j)
        length=u(.413,1.631) if j>3 else u(1.56,2.42)
        thick=u(.03,.067)
        b.box((0.,0.,0.),(thick,.061,length),m.coal)
        b.box((-.47*thick,.0,.011),(.023,.076,length*.997),m.iron)
        b.box((.48*thick,.031,.013),(.012,.013,length*.944),m.satin)
        for i in range(4):
            b.shard((.021,.002,u(-.44,.44)*length),u(.052,.245),u(.023,.13),.003,
                    rng.choice([m.mica,m.chip]),Euler((1.571,u(-.18,.21),u(-.16,.214))).to_matrix())
        pos=(.247+s*u(.217,1.019),-.061,u(.612,2.683))
        vel=(s*u(-.733,1.687),u(-7.8,-3.15),u(-.471,2.042))
        spin=(u(-3.57,3.46),u(-4.2,5.86),u(-4.,4.))
        pitch(b,1201+j%6,1228+j%3,pos,vel,spin,9.72,(.0,(j%3==0)*1.571,.0),.001)
    for j in range(42):
        b=Build(sc,col,22,'Double glazing • spray %02d'%j)
        for i in range(31):
            k=.009+.107*rng.random()**3
            site=V((u(-.694,.676),u(-.912,.748),u(-.931,.863)))
            surf=rng.choice([m.ice,m.gypsum,m.chip,m.mica,m.chip,m.iron])
            b.shard(site,k*u(.47,1.629),k*u(.267,.594),.00174,surf,
                    Euler((u(-3.,3.),u(-3.,3.),u(-3.,3.))).to_matrix())
        pos=(u(-1.017,1.64),-.067,u(.747,2.791))
        vel=(u(-2.05,2.371),u(-9.23,-2.624),u(-1.638,2.48))
        pitch(b,1199+j%8,1223+j%6,pos,vel,(u(-3.,3.),u(-3.,3.),u(-4.,4.)),u(7.14,11.56))
    # Four independently timed showers. Small fragments cross the focal
    # plane at different depths, while the larger fragments arc away.
    for n,f,end,anchor,jobs,radius,speed in [
      (23,1294,1316,(-.428,-.956,11.763),8,.103,3.72),
      (23,1302,1338,(-.715,-.211,2.578),17,.031,3.39),
      (23,1315,1338,(-.673,-.203,2.446),13,.023,2.54),
      (23,1333,1338,(1.165,-.236,1.826),7,.014,1.97),
      (24,1339,1354,(1.119,-.182,1.943),9,.0032,.89),
      (24,1366,1374,(1.032,-.186,1.856),13,.0024,1.341),
      (25,1375,1391,(.395,-.419,2.048),8,.0142,1.643)]:
        for j in range(jobs):
            b=Build(sc,col,n,'Spall • %d.%02d'%(f,j))
            for i in range(16):
                k=radius*u(.167,.826)
                if not i:k*=2.65
                site=V((u(-13.,13.),u(-7.,3.),u(-11.,12.)))*radius
                b.shard(site,k*u(.58,1.783),k*u(.38,.813),k*u(.13,.37),
                        rng.choice((m.ash,m.putty,m.gypsum,m.obsidian,m.gypsum,m.iron)),
                        Euler((u(-3.,3.),u(-3.,3.),u(-3.,3.))).to_matrix())
            velocity=V((u(-1.,1.),u(-1.,-.066),u(-.863,1.165)))*speed
            pitch(b,f+j%4,end,anchor,velocity,(u(-7.,7.),u(-8.,8.),u(-6.,6.)),u(5.37,9.8))
    out['fragments']=len([o for o in col.objects if any(k in o.name for k in ('Spall','Double glazing','Bronze cleat'))])

def vapour(sc,col,out):
    """Rock powder inside a closed, turbulent shell. The density falls
    to zero at the boundary of the shell; no billboard geometry."""
    import bmesh
    def cloud(name,weight,tint):
        mat=bpy.data.materials.new('The hinge • '+name)
        mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();u=Nodes(nt)
        dest=u.node('OutputMaterial','Only volume')
        co=u.node('TexCoord','Within the cloud').outputs['Generated']
        noise=u.noise(co,5.57,4.39,'Vortices')
        scale=u.noise(co,2.19,2.31,'Core')
        q=u.node('VectorMath','Boundary');q.operation='DISTANCE'
        u.put(q,0,co);u.put(q,1,(.5,.5,.5))
        envelope=u.smooth(q.outputs['Value'],.149,.493,1.,0.)
        knots=u.smooth(u.add(noise,u.mul(.392,scale)),.532,.883,0.,weight)
        fog=u.node('VolumePrincipled','Particulate scatter')
        u.put(fog,'Color',(*tint,1.));u.put(fog,'Anisotropy',.206)
        u.put(fog,'Density',u.mul(envelope,knots))
        u.put(dest,'Volume',fog.outputs[0]);u.finish(dest)
        me=bpy.data.meshes.new('The hinge • '+name)
        shell=bmesh.new()
        try:
            bmesh.ops.create_uvsphere(shell,u_segments=16,v_segments=11,radius=1.)
            shell.to_mesh(me)
        finally:shell.free()
        me.update();me.materials.append(mat)
        return me
    grit=cloud('Through the light',.682,(.402,.472,.499))
    grey=cloud('Sill powder',1.226,(.311,.313,.294))
    heavy=cloud('Joint dust',1.04,(.154,.175,.177))
    def puff(mesh,title,a,b,rad,positions):
        ob=bpy.data.objects.new('The hinge | '+title,mesh);col.objects.link(ob)
        ob.display_type='WIRE';appearance(ob,a,b)
        for f,x,y,z,r in positions:
            ob.location=(x,y,z);ob.scale=V(rad)*max(.0001,r)
            t=(f-a)/24.;ob.rotation_euler=(.36*t,-.56*t,.38*t)
            for prop in ('location','scale','rotation_euler'):ob.keyframe_insert(prop,frame=f)
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path in ('location','scale','rotation_euler'):
                for k in fc.keyframe_points:k.interpolation='LINEAR'
    puff(grit,'Ribbon of powdered glass',1200,1228,(1.874,.961,1.402),[
        (1200,.315,-.071,1.709,.118),(1205,.422,-.691,1.871,.888),
        (1211,.748,-1.75,1.292,1.374),(1220,2.053,-3.89,-.32,1.327),(1228,2.64,-5.095,-1.54,.42)])
    puff(grit,'Closing pocket',1201,1228,(1.342,.736,1.628),[
        (1201,-.581,-.018,2.276,.057),(1206,-.524,-.653,1.991,.984),
        (1214,-.644,-2.29,.422,1.251),(1226,-1.29,-3.74,-2.51,1.439)])
    puff(grey,'Standing fracture',1301,1338,(.924,.547,1.34),[
        (1301,-.716,-.133,2.265,.005),(1308,-.749,-.275,2.121,.733),
        (1318,-.631,-.396,1.913,.976),(1327,-.583,-.459,1.327,1.179),
        (1338,-.748,-.487,.381,1.314)])
    puff(heavy,'Bruise',1366,1374,(.373,.196,.367),[
        (1366,1.052,-.168,1.881,.031),(1369,1.144,-.197,1.794,.916),
        (1374,1.221,-.338,1.625,1.413)])
    puff(heavy,'Returned masonry',1375,1391,(.761,.364,1.294),[
        (1375,1.121,-.229,1.673,.775),(1381,1.052,-.327,1.498,.992),
        (1387,1.031,-.336,1.376,1.164),(1391,1.12,-.371,1.083,1.211)])
    puff(heavy,'Raised elbow',1375,1391,(.751,.338,1.114),[
        (1375,.133,-.277,2.233,.864),(1383,.325,-.272,2.193,1.015),
        (1391,.541,-.314,2.294,1.225)])
    out['powder']=6


def atmosphere(sc,col,out):
    from lightbook import opower
    # The exposures change where the camera leaves the interior. Keep
    # the coloured metal parts but withhold power from the contact arcs.
    for o in list(sc.objects):
        if o.type in ('MESH','CURVE') and not o.library and hasattr(o.data,'materials'):
            marks=[m.name for m in o.data.materials if m]
            if marks and all(k.startswith(('GX 14','GX 15')) for k in marks):
                # Existing arc meshes are electrically passive in the pin.
                o.visible_camera=False;o.visible_glossy=False;o.visible_diffuse=False
        if o.type!='LIGHT' or o.library:continue
        name=label(o)
        if 'gx ' in name or 'corona' in name or 'plasma' in name:
            scale(o.data,'energy',.019)
            if o.data.animation_data:
                for driver in o.data.animation_data.drivers:
                    if driver.data_path=='energy':driver.mute=True
            o.data.energy=.00112
        elif 'rebound / jaw' in name:scale(o.data,'energy',.733)
        elif 'mirror / east' in name:scale(o.data,'energy',.861)
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.library:continue
        if 'limestone in suspension' in m.name:
            opower(m,.594,('Density',))
        if m.name.startswith(('GX 12','GX 13','GX 14','GX 15')):
            opower(m,.086 if m.name.startswith(('GX 12','GX 13')) else .009)
        if m.name.startswith(('GX 01','GX 02','GX 03')):
            for n in m.node_tree.nodes:
                if n.type!='BSDF_PRINCIPLED':continue
                n.inputs['Roughness'].default_value=.421
                ink=Nodes(m.node_tree);p=n.inputs['Base Color']
                val=p.links[0].from_socket if p.is_linked else tuple(p.default_value)
                ink.put(n,'Base Color',ink.mix(.237,val,(.436,.33,.196,1.),'Washed gold'))
                ink.created[-1].location=n.location+V((-244.,-441.))
    # Cool north daylight with broad wisps above the tower and narrow
    # striations toward the horizon. Modify existing angular fields only.
    if sc.world and sc.world.use_nodes:
        for n in list(sc.world.node_tree.nodes):
            if n.type=='VALTORGB':
                ramp=n.color_ramp.elements
                if len(ramp)==7:
                    colours=[(.161,.224,.274),(.259,.374,.439),(.512,.629,.684),
                            (1.093,1.168,1.162),(1.749,1.748,1.566),(2.042,2.032,1.91),(2.443,2.382,2.279)]
                    for e,a in zip(ramp,colours):e.color=(*a,1.)
                elif len(ramp)==9:
                    for e in ramp:
                        r,g,b,_=e.color
                        e.color=(.969*r+.018,1.065*g+.017,1.012*b+.009,1.)
            if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
                p=n.inputs[1]
                if p.default_value[2]<5.:continue
                original=tuple(p.default_value)
                for f,d in [(1168,original),(1293,original),(1294,(1.781,1.318,2.157)),
                            (1326,(1.781,1.318,2.157)),(1338,(2.619,2.116,6.418)),
                            (1339,(.936,.741,1.942)),(1374,(.936,.741,1.942)),
                            (1375,(3.75,2.977,10.469)),(1391,(3.75,2.977,10.469))]:
                    p.default_value=d;p.keyframe_insert('default_value',frame=f)
    # Independent actor-only bounces are ordinary light-linked rectangles,
    # not meshes or a compositing pass. Each remains at its real mark.
    receivers={}
    for prefix,group in [('H','carrier'),('S','rider')]:
        receiver=bpy.data.collections.new('The hinge | '+group+' return')
        for ob in sc.objects:
            if ob.type=='MESH' and ob.name.startswith(prefix+' '):receiver.objects.link(ob)
        receivers[prefix]=receiver
    warm=(.997,.912,.811);blue=(.744,.866,.994)
    def bounce(j,name,p,t,w,watts,tone=warm,r=1.,spread=89.,who=None,span=None):
        ob=card(sc,col,j,name,p,t,w,watts,tone,spread,r)
        if who and len(receivers[who].objects):ob.light_linking.receiver_collection=receivers[who]
        if span:active(ob,*span)
    for j,f in [(22,1168),(22,1243),(23,1320),(24,1354),(24,1373),(25,1387)]:
        sc.frame_set(f);bpy.context.view_layer.update()
        if f==1168:
            bounce(j,'Raked landing',(-1.74,.524,-3.914),(-.678,.513,-3.344),.355,3.87,blue,2.34,66.,'S',(1168,1194))
            bounce(j,'Shaded lamp',(.691,.716,-3.872),(-.542,.462,-3.456),.452,2.713,
                   (1.,.613,.327),1.39,69.,None,(1168,1194))
        if f==1243:
            bounce(j,'Falling away',(-3.466,4.621,-3.331),(-1.314,.73,-4.994),2.534,28.1,
                   warm,2.378,72.,'H',(1222,1258))
            bounce(j,'Cowl reverse',(.761,3.562,-6.35),(.849,.384,-8.814),2.56,54.39,
                   blue,1.416,71.,'S',(1223,1269))
        if j==23:
            bounce(j,'Light on the loaded shoulder',(-2.311,1.941,-3.702),(-.431,.241,-4.815),
                   .683,21.68,warm,3.63,74.,'H')
            bounce(j,'Receiver across the hand',(-2.77,.26,-2.792),(-1.452,.442,-4.452),
                   .691,5.73,blue,2.14,82.,'S')
            bounce(j,'Sill at the joint',(.494,1.974,-4.651),(-.448,.383,-4.731),
                   .453,6.36,warm,1.963,83.,'H')
        if f==1354:
            bounce(j,'Light on the fingertips',(-.117,.409,-.48),(.13,-.064,-.916),
                   .657,1.731,(.923,.961,.996),1.559,83.,'S',(1347,1365))
            bounce(j,'Day on the outside of the shoulder',(-.523,.633,-.862),(.358,-.039,-1.372),
                   .558,4.943,(.903,.966,1.),2.414,87.,'H',(1347,1365))
            bounce(j,'Opposite sleeve',(.534,.264,-.633),(.053,-.118,-.879),
                   .154,.927,warm,1.763,78.,'S',(1348,1364))
        if f==1373:
            bounce(j,'Edge of the cowl',(.041,.161,-.326),(.146,-.037,-.718),
                   .084,.089,(.713,.853,1.),4.416,63.)
            bounce(j,'Thumbnail • strip',(-.16,.222,-.561),(-.084,-.061,-.593),
                   .036,.044,(1.,.973,.831),6.27,62.,'H')
            bounce(j,'Cheek beside the ear',(-.335,.319,-.617),(-.379,.062,-1.417),
                   .364,1.471,warm,1.319,77.,'H')
            bounce(j,'Falloff across the mouth',(.168,.479,-.514),(-.234,.055,-1.229),
                   .186,.553,(.849,.939,.999),2.855,66.,'H')
            bounce(j,'Under the nail',(-.347,.236,-.161),(-.093,-.07,-.593),
                   .146,.573,(.927,.935,.812),3.039,69.,'H')
            bounce(j,'Mask ridge',(-.555,.459,-.537),(-.084,.046,-.654),
                   .294,1.582,blue,1.384,78.,'S')
            bounce(j,'Bouncing rail',(-.169,.367,-.204),(.027,-.032,-.771),
                   .419,.523,warm,1.566,87.)
        if j==25:
            bounce(j,'Light on the return',(-1.718,1.137,-1.568),(.731,-.259,-3.079),
                   1.497,9.13,(.68,.788,.871),1.716,92.)
            bounce(j,'Rake on the biceps',(-1.752,1.793,-3.09),(.239,.083,-4.071),.583,
                   10.7,warm,2.381,78.,'H')
            bounce(j,'Through the dust',(-1.076,1.879,-4.495),(.29,.134,-4.119),.467,
                   4.36,blue,2.178,67.,'H')
            bounce(j,'Flying heel',(-2.934,3.574,-6.72),(-2.943,-.713,-9.994),2.17,
                   67.1,(.993,.937,.869),2.76,75.,'S')
    out['lights']=len([o for o in col.objects if o.type=='LIGHT'])


def marks(c,s,h):
    def vec(v):return [round(float(x),3) for x in v] if v is not None else None
    def frame(p):
        row={k:vec(line(c,p.at(b))) for k,b in (
            ('hip','Pelvis'),('R','Hand.R'),('L','Hand.L'),('E','Forearm.R'),('A','UpperArm.R'),
            ('B','UpperArm.L'),('K','Shin.R'),('leg','Foot.R'),('boot','Foot.L'))}
        row['skull']=vec(line(c,p.skull()))
        row['world']=vec(p.skull())
        row['thumb']=vec(line(c,p.end('Thumb.03.R')))
        row['tip']=vec(line(c,p.end('Middle.03.L')))
        return row
    return dict(S=frame(s),H=frame(h),eye=vec(c.p),forward=vec(c.q@(-Z)),mm=round(c.l,3))

def apply(s,ctx):
    sc=s
    out=dict(take=ctx.get('take','Breakout'),actors=[],preserved=[],step_deg={},relief=0,
             eye_clearance=999.,purchase=0,marks={},web_frames=0,frames=0)
    if out['take']!='Breakout':return out
    if sc.get(STAMP):out['preserved'].append('baked');return out
    original=int(sc.frame_current);sub=float(sc.frame_subframe)
    cuts={a for j,a,b in CUTS};banks={}
    def bank(o):
        if o not in banks:banks[o]=M.Tracks(o,1168,1391,cuts)
        return banks[o]
    cast=M.find_cast(sc,bank,out)
    if 0 not in cast or 1 not in cast:raise RuntimeError('The hinge needs two direct FK rigs')
    rig=cast[1].ob
    lines=[]
    for cu in bpy.data.curves:
        if not cu.name.startswith('Counterpull') or len(cu.splines)!=1:continue
        line0=cu.splines[0]
        if line0.type=='POLY' and len(line0.points)==14 and bank(cu).ok:
            lines.append((bank(cu),list(line0.points)))
            cu.bevel_depth=max(.00015,min(.00037,cu.bevel_depth*.154))
    out['lines']=len(lines)
    cuff=next((o for o in sc.objects if o.name.startswith('GX | CONTROL')),None)
    if cuff and 'charge' in cuff and not cuff.library:
        key='["charge"]'
        for f in range(1168,1392):
            val=bank(cuff).read(key,f,(cuff['charge'],))[0]
            bank(cuff).push(key,f,(min(.022,max(.0,val*.061)),),(cuff['charge'],))
    try:
        bed=thumbnail(sc,cast[1])
        out['bed']=list(bed) if bed is not None else None
        fixed={}
        for j,lo,hi in CUTS:
            sc.frame_set(lo);bpy.context.view_layer.update()
            camera=sc.camera
            camera.data.clip_end=max(7590.,camera.data.clip_end)
            camera.data.dof.focus_object=None
            for f in range(lo,hi+1):
                c=M.Camera(camera,bank(camera),bank(camera.data),f)
                if not c.usable:raise RuntimeError('Unresolved lens '+camera.name)
                red=cast[0].pose(f);heavy=cast[1].pose(f)
                if j==22:
                    if f<=1213:charge(c,red,heavy,out)
                    else:dive(c,red,heavy,out)
                elif j==23:wall(c,red,heavy,out)
                elif j==24:press(c,red,heavy,out,bed)
                else:release(c,red,heavy,out)
                record(red,c,j,out);record(heavy,c,j,out)
                if 1225<=f<=1293:web(f,red,heavy,lines,out)
                if f in SAMPLES:out['marks'][f]=marks(c,red,heavy)
                if f in (1168,1243):fixed[f]=c
                red.write();heavy.write();out['frames']+=1
        voice(sc,rig,bank,out)
        out['keys']=sum(b.commit() for b in banks.values())
        sc.frame_set(1373);bpy.context.view_layer.update()
        pressure(out,sc,rig)
        stone_dust(sc,out)
        keratin(sc,rig,out)
        shade(sc)
        col=bpy.data.collections.new('19   /   The hinge • landing and abutment')
        sc.collection.children.link(col)
        m=stone_set()
        landing(sc,col,fixed[1168],m,out)
        casement(sc,col,m,out)
        skyline(sc,col,fixed[1243],m,out)
        castoff(sc,col,m,out)
        vapour(sc,col,out)
        atmosphere(sc,col,out)
        out['new_objects']=len(col.objects)
        sc[STAMP]=True
        print('HINGE',out['frames'],'frames',out['keys'],'keys',out['purchase'],'palm contacts',flush=True)
        return out
    finally:
        sc.frame_set(original,subframe=sub)
        bpy.context.view_layer.update()
