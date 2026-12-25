"""S20 floor retrieval / S21 forearm catch. Only direct editable actions.

The launch mesh, winding web and time of mechanical engagement are original
bindings. The body bears on the outside of the trailing heel, crosses the left
arm during the draw, and opens the right palm *inside* the latched sleeve.
"""
from math import radians, degrees, atan2
from mathutils import Vector, Quaternion, Matrix
import bpy
from movement import (V, X, Y, Z, R, unit, align, planar, suf, ease, beat,
                      Tracks, Camera, find_cast)
from ballistic import spline
from standoff import glove, fingers
from roll import incident, rocker, orbit, steer, point

FEET=('Foot.R','Foot.L')
TILES=[(1120,1150),(1151,1167)]


def raise_up(f,c,s):
    # S20 starts with the left arm passing across the face. During the
    # reversal the right palm supports the weight, then clears the rubble.
    w=1.-ease(f,1134,1138)
    pivot=s.r.mat.translation
    if w:
        x,y,z,turn,lean,bank,face=spline(f,[
         (1120,.074,.088,.151,30., 7.,-17.,-6.),
         (1122,.073,.073,.215,29.,19.,-18.,-5.),
         (1124,.053,.062,.36,15.,26.,-26.,-2.),
         (1126,.073,.04,.555, 3.,22.,-39.,.8),
         (1129,.046,.024,.703,-5.,19.,-31.,.4),
         (1132,.054,.001,.771,-4.,12.,-22.,-3.),
         (1135,.019,-.014,.84, 1.,11.,-13.,-1.),
         (1138,-.026,-.021,.873,-9.,6.,-11.,-5.)])
        s.move((pivot+V(x,y,z)-s.at('Pelvis'))*w)
        for n,q in [('Pelvis',R(.41*turn,.45*lean,.43*bank)),
                    ('Spine',R(turn*.86,.945*lean,.91*bank)),
                    ('Chest',R(turn,lean,bank)),('Neck',R(face,lean*.86,bank*.72)),
                    ('Head',R(face,11.+.31*lean,.55*bank))]:
            s.rotate(n,q,w)
        # The planted right glove remains in one place through the push.
        x,y,z=spline(f,[
            (1120,-.192,.006,.057),(1124,-.192,.006,.057),
            (1126,-.225,-.004,.061),(1128,-.291,-.083,.192),
            (1130,-.429,-.213,.667),(1132,-.47,-.367,.937),
            (1134,-.396,-.437,1.15),(1137,-.222,-.508,1.43)])
        drag=ease(f,1126,1133)
        p=s.at('UpperArm.R')
        incident(s,-1,False,pivot+V(x,y,z),p+V(-.455,.128,-.304),.055,w)
        glove(s,-1,V(-.287,-.69,-.072+.617*drag),
              V(-.681*drag,-.211*drag,.921-.72*drag),.102+.217*drag,w)
    # A heave at the shoulder must not pull the endpoint off any of the 13
    # sampled strands. Swing on the shoulder-wrist chord, not at the wrist.
    if f>=1137:
        wind=beat(f,1136,1138,1140,1144)
        drive=beat(f,1141,1144,1145,1148)
        back=ease(f,1145,1149)
        p=s.at('UpperArm.R')
        aim=p+V(-.061-.249*back,-.264,-.184+.221*drive+.216*back)
        rocker(s,-1,aim,.971,76.)
        s.fingers(-1,(.057,.82,.795,.052,.213),11.6,wind)
        fingers(s,-1,.63,drive,3.4)
        fingers(s,-1,.205,back,8.)
        s.rotate('Head',s.rot('Head')@R(3.4*wind-5.6*back,-4.4*drive,-1.91*back))
    xl,yl,zl,a,b,d,cl=spline(f,[
     (1120,-.421,-.179,.878, -.182,-.411,.911,.311),
     (1122,-.131,-.426,.878, .093,-.391,.951,.249),
     (1126, .616,-.018,.819, .327,-.265,1.034,.142),
     (1129, .536,-.166,1.117, .341,-.314,1.056,.21),
     (1132,-.044,-.471,1.42, .318,-.183,1.436,.41),
     (1134, .235,-.33,1.359, .426,-.16,1.223,.45),
     (1138, .408,-.114,1.128, .42,.044,1.241,.331),
     (1141, .318,-.205,1.131, .382,-.04,1.072,.218),
     (1144, .059,-.414,1.451, .458,-.114,1.241,.518),
     (1145, .037,-.371,1.528, .441,-.083,1.264,.643),
     (1147, .197,-.298,1.483, .394,-.195,1.211,.59),
     (1149, .367,-.213,1.096, .385,-.111,1.263,.344),
     (1150, .351,-.177,.949, .368,-.085,1.178,.272)])
    goal=pivot+V(xl,yl,zl)
    pull=beat(f,1141,1144,1145,1147)
    if pull:goal=goal.lerp(s.at('Hand.R')+V(.078,-.028,-.051),pull*.92)
    s.ik(1,False,goal,pivot+V(a,b,d),rebuild=True)
    travel=unit(s.at('Hand.L')-s.at('Forearm.L'))
    glove(s,1,travel,V(.53,-.307,.83),cl,1.,8.)
    # Focus through the recovering forearm onto the prop, not the lens.
    steer(s,'Head',-Y,V(.279,.947,.087)-s.skull(),.649,16.)


def footsteps(f,s,report):
    origin=s.r.mat.translation
    # Right: slide, land flat, rise onto the ball on the throw, settle,
    # rock back onto the heel. Left: advance a half-pace after the throw.
    x,y,z,rot,pitch=spline(f,[
        (1120,-.403,-.778,.095,-36.,-16.),
        (1122,-.378,-.495,.116,-39.,-7.),
        (1124,-.332,-.247,.089,-49.,0.),
        (1126,-.281,-.183,.077,-59.,0.),
        (1133,-.281,-.183,.077,-59.,0.),
        (1136,-.303,-.146,.133,-48.,24.),
        (1138,-.321,-.133,.198,-43.,37.),
        (1140,-.309,-.145,.132,-53.,15.),
        (1141,-.287,-.166,.077,-59.,0.),
        (1146,-.287,-.166,.077,-59.,0.),
        (1148,-.278,-.171,.082,-46.,-4.),
        (1150,-.284,-.247,.116,-44.,-27.)])
    ball=beat(f,1133,1136,1139,1141)
    foot=R(rot,pitch)
    contact=origin+V(-.443,-.281,.001)
    sole=V(0.,-.209,-.076)
    dst=(origin+V(x,y,z)).lerp(contact-foot@sole,ball)
    # During lift-off use a heel fulcrum rather than sinking the toe.
    if f>=1147:dst.z=max(dst.z,.002-(foot@V(0.,.068,-.076)).z)
    p=s.at('Thigh.R')
    pole=p+V(-.63,-.521,-.089)
    pole=pole.lerp(p+V(.126,-.635,.331),1.-ease(f,1120,1125))
    incident(s,-1,True,dst,pole,.067)
    s.rotate('Foot.R',foot)
    if ball>.999:
        report['ball_mm'][str(f)]=round((s.at('Foot.R')+foot@sole-contact).length*1000.,4)
    x,y,z,rot,pitch=spline(f,[
        (1120,.361,-.353,.077,17.,0.),
        (1126,.361,-.353,.077,17.,0.),
        (1128,.352,-.292,.11,16.,-5.),
        (1131,.267,-.251,.077,12.,0.),
        (1138,.267,-.251,.077,12.,0.),
        (1140,.268,-.25,.087,9.,-4.),
        (1141,.263,-.239,.11,5.,-25.),
        (1143,.206,-.169,.171,8.,-11.),
        (1145,.191,-.116,.092,13.,9.),
        (1146,.19,-.112,.077,13.,0.),
        (1150,.19,-.112,.077,13.,0.)])
    p=s.at('Thigh.L')
    q=R(rot,pitch)
    goal=origin+V(x,y,z)
    goal.z=max(goal.z,.001-(q@V(0.,.065 if pitch<0. else -.211,-.076)).z)
    # Start folded against the chest, the boot behind the raised knee.
    # Unfold in the sagittal plane before opening outwards into the squat.
    open_=ease(f,1121,1127)
    pole=V(.061,-.301,.687).lerp(V(.08+.126*ease(f,1125,1132),-.7,-.066),open_)
    incident(s,1,True,goal,p+pole,.068)
    s.rotate('Foot.L',q)
    if 1131<=f<=1138 or f>=1146:
        report['heel_mm'][str(f)]=round((s.at('Foot.L')-goal).length*1000.,4)


def local(o,t,f):
    return Matrix.LocRotScale(Vector(t.read('location',f,o.location)),
            t.qread('rotation_quaternion',f,o.rotation_quaternion),
            Vector(t.read('scale',f,o.scale)))


def latch(s,c,axes,gx,bank,targets,out):
    """The guide copies Hand.R, but the sleeve is concentric with the radius,
    not with the fingers. Cancel palm articulation in the guide's local
    coordinates. Apply one rigid transform to the *whole* deployed chassis.
    Nothing touches the original tether or carriage controls through 1155."""
    f=c.f
    if f<=1155:return
    b=bank(axes);g=bank(gx)
    parent=axes.matrix_parent_inverse
    matrix=s.M('Hand.R')@parent@local(axes,b,f)
    control=matrix@gx.matrix_parent_inverse@local(gx,g,f)
    socket=s.at('Hand.R')
    old=unit(socket-s.at('Forearm.R'))
    w=ease(f,1155,1158)
    recoil=beat(f,1155,1158,1160,1163)
    open_=ease(f,1159,1166)
    # Near-knuckle cock before extending the fingers up through the jaw.
    dx,dy,elx,ely,inset=spline(f,[
        (1155,0.,0.,0.,0.,0.),
        (1157,-3.,1.,-3.,3.,.008),
        (1159,-7.,1.,-9.,-1.,.017),
        (1161,-7.,1.,-8.,-5.,.022),
        (1163,-5.,3.,-4.,-4.,.025),
        (1165,1.,4.,-1.,-1.,.027),
        (1167,1.,7.,-1.,0.,.028)])
    wrist=c.uv(socket)
    elbow=c.uv(s.at('Forearm.R'))
    if not wrist or not elbow:return
    dst=c.p+point(c,wrist.x*.5+dx,wrist.y*.5+dy,wrist.z)
    pole=c.p+point(c,elbow.x*.5+elx,elbow.y*.5+ely,elbow.z)
    s.ik(-1,False,dst,pole,w,keep_tip=True)
    now=s.at('Hand.R')
    shaft=unit(now-s.at('Forearm.R'))
    dr=c.q@V(.269-.365*open_,.962,.11+.123*open_)
    glove(s,-1,dr,c.q@V(-.865,.06,-.408),.284,w,6.4)
    s.fingers(-1,(.157+.463*recoil-.073*open_,.203+.486*recoil-.097*open_,
                  .217+.465*recoil-.092*open_,.227+.486*recoil-.074*open_,
                  .21+.179*recoil-.091*open_),5.35+4.4*open_,w)
    k=align(old,shaft)
    # Roll the actual side-mounted telltale, not a replacement badge.
    # Keep the nearer of the two machined faces in the viewing half-plane.
    q=k@control.to_quaternion()
    axis=c.q@Z
    sides=[q@V(0.,a*.938,.346) for a in (-1.,1.)]
    near=planar(max(sides,key=lambda d:d.dot(axis)),shaft)
    front=planar(c.q@V(-.435,-.353,.853),shaft)
    angle=atan2(shaft.dot(near.cross(front)),near.dot(front))
    phi=max(-.728,min(.728,angle))*w
    k=Quaternion(shaft,phi)@k
    T=(Matrix.Translation(now-shaft*inset)@k.to_matrix().to_4x4()@
       Matrix.Translation(-socket))
    frame=(s.M('Hand.R')@parent).inverted()@T@matrix
    b.push('location',f,frame.translation,axes.location)
    b.push('rotation_quaternion',f,frame.to_quaternion(),axes.rotation_quaternion)
    targets[f]=(T@control,shaft,round(degrees(phi),2))
    out['seated_frames']+=1


def catch(f,c,s,mount,bank,targets,out):
    # Accelerate the look from screen-right to the upper jaw over three
    # exposures. Let the neck absorb part of it while both shoulders stay
    # fixed and the raised arm bears the mass of the carriage.
    head=s.rot('Head')
    x,y,z,weight=spline(f,[
      (1151,.49,-.351,.794,.9),(1154,.65,-.257,.73,.86),
      (1156,.713,-.167,.714,.87),(1158,.58,-.171,.804,.9),
      (1159,.421,-.118,.895,.91),(1160,-.046,-.051,.97,.72),
      (1161,-.48,.03,.845,.67),(1163,-.816,.044,.564,.72),
      (1167,-.887,.141,.439,.78)])
    q=align(head@(-Y),c.q@V(x,y,z))
    if q.angle>.00001:
        k=weight*min(1.,radians(42.)/q.angle)
        s.rotate('Neck',q@s.rot('Neck'),.31*k)
        s.rotate('Head',head.slerp(q@head,k))
    if f<1155:
        s.fingers(-1,(.794,.867,.91,.93,.674),2.75,1.-ease(f,1151,1155))
    if mount:latch(s,c,*mount,bank,targets,out)
    else:fingers(s,-1,.101,ease(f,1158,1167),8.)
    if f>=1156:
        w=beat(f,1155,1162,1165,1168)
        # Let the upper arm slip behind the near deltoid rather than
        # leaving an isolated limb below the shoulder.
        rocker(s,1,s.at('UpperArm.L')+c.q@V(.341,-.08,-.25),w,42.)
        s.fingers(1,(.176,.22,.29,.326,.314),5.4,w)
        orbit(c,s.skull(),2.7*w+5.*ease(f,1164,1167),1.9*w,
              -.62*w,1.2*w,-.43*w,1.+.019*w)


def apply(scene,ctx):
    take=ctx.get('take')
    if take not in ('Gauntlet','Catch'):return {}
    tag='R3 / flick / '+take
    if scene.get(tag):return dict(take=take,preserved=['already baked'])
    lo,hi=TILES[int(take=='Catch')]
    first=max(lo,scene.frame_start,int(ctx.get('start',lo)))
    last=min(hi,scene.frame_end,int(ctx.get('end',hi)))
    if first>last:return {}
    saved,frac=scene.frame_current,scene.frame_subframe
    marks=sorted([(int(m.frame),m.camera) for m in scene.timeline_markers if m.camera],
                 key=lambda t:t[0])
    cuts={1120,1151}|{f for f,_ in marks}
    banks={}
    def bank(ob):
        if ob not in banks:banks[ob]=Tracks(ob,scene.frame_start,scene.frame_end,cuts)
        return banks[ob]
    out=dict(take=take,actors=[],preserved=[],range=[first,last],keys=0,marks={},
             locked_points=0,max_bind_mm=0.,max_hardware_mm=0.,seated_frames=0,
             ball_mm={},heel_mm={},cuff={})
    cast=find_cast(scene,bank,out)
    if 0 not in cast:
        out['preserved'].append('no direct armature')
        return out
    rig=cast[0]
    targets={};rows={};mount=None
    if take=='Catch':
        gx=next((o for o in scene.objects if o.name.startswith('GX | CONTROL') and
                 o.parent and o.parent.name.startswith('GX | WRIST AXES')),None)
        if gx:
            axis=gx.parent
            guided=axis.parent and any(k.type=='COPY_TRANSFORMS' and k.target==rig.ob
                         and k.subtarget=='Hand.R' for k in axis.parent.constraints)
            if (guided and axis.rotation_mode=='QUATERNION' and gx.rotation_mode=='QUATERNION'
                and bank(axis).ok and bank(gx).ok):mount=axis,gx
        if not mount:out['preserved'].append('retained palm: no direct guided GX mount')
    for f in range(first,last+1):
        ob=next((o for start,o in reversed(marks) if start<=f),scene.camera)
        if not ob:continue
        c=Camera(ob,bank(ob),bank(ob.data),f)
        if not c.usable:
            note='camera unavailable '+ob.name
            if note not in out['preserved']:out['preserved'].append(note)
            continue
        s=rig.pose(f)
        locks={}
        if 1138<=f<=1155 or f>=1156 and not mount:
            locks['Hand.R']=(s.at('Hand.R'),s.end('Hand.R'))
        if f>=1151:
            for key in FEET:locks[key]=(s.at(key),s.end(key))
        if f<=1150:
            raise_up(f,c,s)
            footsteps(f,s,out)
            if c.ob.rotation_mode=='QUATERNION':
                orbit(c,c.p+point(c,272.,67.,6.21),1.9,3.9,0.,0.,0.,1.019)
        else:catch(f,c,s,mount,bank,targets,out)
        rows[f]=(s,locks,ob)
    def check(f,s,locks):
        for key,(a,b) in locks.items():
            mm=1000.*max((s.at(key)-a).length,(s.end(key)-b).length)
            out['max_bind_mm']=max(mm,out['max_bind_mm'])
            if mm>.55:raise ValueError(('Flick / protected socket moved mm',f,key,mm))
    for f,(s,locks,_) in rows.items():
        check(f,s,locks)
        out['locked_points']+=2*len(locks)
        if s.dirty:s.write()
    out['keys']=sum(b.commit() for b in banks.values())
    for f,(_,locks,ob) in rows.items():
        s=rig.pose(f)
        check(f,s,locks)
        c=Camera(ob,bank(ob),bank(ob.data),f)
        def pixel(v):
            p=c.uv(v)
            return [round(p.x*.5,2),round(p.y*.5,2),round(p.z,4)] if p else None
        out['marks'][str(f)]=dict(mask=pixel(s.skull()),heel=pixel(s.at('Foot.R')),
            toe=pixel(s.end('Foot.R')),elbow=pixel(s.at('Forearm.R')),
            palm=pixel(s.at('Hand.R')),index=pixel(s.end('Index.03.R')),
            left=pixel(s.at('Hand.L')),hip=pixel(s.at('Pelvis')),
            knee=pixel(s.at('Shin.L')),boot=pixel(s.at('Foot.L')))
        if f in targets:
            # Verify the *evaluated* copy-transforms guide, not just channels.
            scene.frame_set(f);bpy.context.view_layer.update()
            target,shaft,spin=targets[f]
            actual=mount[1].matrix_world.copy()
            radius=V(.17,0.,0.)
            mm=1000.*max((target.translation-actual.translation).length,
                         (target@radius-actual@radius).length)
            out['max_hardware_mm']=max(out['max_hardware_mm'],mm)
            out['cuff'][str(f)]=dict(origin=pixel(actual.translation),roll=spin,
                     offset_mm=round(mm,5),
                     alignment=round(unit(actual.to_quaternion()@X).dot(shaft),6))
            if mm>.55:raise ValueError(('Flick / sleeve readback mm',f,mm))
    for key in ('max_bind_mm','max_hardware_mm'):out[key]=round(out[key],6)
    if out['keys']:scene[tag]=True
    scene.frame_set(saved,subframe=frac)
    return out

