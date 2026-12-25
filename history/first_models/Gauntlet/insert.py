"""S19 / S20 registration and action. Metric world, Y toward stairs, Z vertical."""
from forge import *
import json,random,sys
from pathlib import Path

# Guide coordinates on the 960 x 540 proxy, including 69.5 px letterboxes.
TRACK=[
    (-102,111),(-43,126),(29,143),(125,170),(202,189),(275,211),(338,239),(386,257),
    (418,270),(436,285),(443,298),(444,306),(437,311),(423,307),(404,313),(386,308),
    (374,302),(364,297),(358,293),(354,298),(352,295),(351,294),(349,298),(349,304),
    (349,308),(352,322),(354,319),(356,316),(357,320),(357,324),(355,323),(352,321),
    (351,319),(348,317),(346,329),(343,305),(338,311),(335,317),(336,317),(337,315),
    (340,313),(343,313),(345,305),(348,314),(346,315)]
FX_A=2770.
FX_B=672.
YAW=47.5
P=V((.279,.947,.06877))
FLOOR=R(z=YAW,y=-1.01)
S20_ORIGIN=V((0,0,.211))
A_ANCHOR=V((.07,0,.005))
A_OUT=FLOOR@unit((cos(rad(8.5))*cos(rad(42.5)),cos(rad(8.5))*sin(rad(42.5)),sin(rad(8.5))))
A_CAM=P+FLOOR@A_ANCHOR+A_OUT*(FX_A/.738/1000)
A_RIGHT=unit(Z.cross(A_OUT))
A_UP=unit(A_OUT.cross(A_RIGHT))
# The second shot centres a low reverse angle.
B_UP=unit((0,-.01488,1.))
B_DIR=unit((0,1.,.01488))
def project(x,y,z=.0,view='A'):
    if view=='A':
        v=-A_OUT+A_RIGHT*((x-355)/FX_A)+A_UP*((323-y)/FX_A)
        origin=A_CAM
    else:
        v=B_DIR+X*((x-480)/FX_B)+B_UP*((270-y)/FX_B)
        origin=S20_ORIGIN
    return origin+v*((z-origin.z)/v.z)
def atdepth(x,y,d):
    return S20_ORIGIN+d*(B_DIR+X*((x-480)/FX_B)+B_UP*((270-y)/FX_B))
def cameras(sc,c):
    a=camera('19 | HUD • identification',c,A_CAM,P+FLOOR@A_ANCHOR,lens=FX_A*36/960)
    b=camera('20 | Flight • 25 mm',c,S20_ORIGIN,S20_ORIGIN+B_DIR,lens=FX_B*36/960)
    sc.camera=a
    # Pan an actual camera. A purely animated lens shift would not acquire Cycles shutter blur.
    basis=a.rotation_euler.to_quaternion()
    a.rotation_mode='QUATERNION'
    for i,(x,y) in enumerate(TRACK):
        guide=V(((x-480.)/FX_A,(270.-y)/FX_A,-1.)).normalized()
        a.rotation_quaternion=basis@guide.rotation_difference(-Z)
        a.keyframe_insert(data_path='rotation_quaternion',frame=1075+i)
    a.animation_data.action.name='S19 | Target search • optical registration'
    b.data.dof.use_dof=True;b.data.dof.focus_distance=6.41;b.data.dof.aperture_fstop=3.71
    for frame,cam,name in [(1075,a,'S19   /   Seek'),(1120,b,'S20   /   Flight')]:
        m=sc.timeline_markers.new(name,frame=frame);m.camera=cam
    for f,name in [(1087,'Target'),(1105,'A   |   Match'),(1138,'B   |   Reverse'),(1140,'Cast'),(1144,'Tension'),(1147,'Air'),(1150,'Out')]:
        sc.timeline_markers.new(name,frame=f)
    return a,b

def animate_prop(ob):
    # x / y / z are solved from rear-mouth centre while the sleeve drags.
    poses=[(1075,P,0,-1.01,YAW),(1120,P,0,-1.01,YAW),(1138,P,0,-1.01,YAW),
           (1140,P+V((.003,.0,0)),0,-1.01,49.5),
           (1141,P+V((.007,-.007,.00326)),3.,-1.,54.5),
           (1142,P+V((.011,-.012,.00157)),6.5,-3.,63.5),
           (1143,P+V((.014,-.024,.00291)),10.,-4.1,74.5),
           (1144,P+V((.011,-.046,.00451)),16.,-5.,81.0),
           (1145,P+V((.002,-.045,.0115)),24.,-5.,69.3)]
    for f,x,y,d,ax,ay,az in [
        (1146,670,339,.973,30.,9.7,42.1),
        (1147,606,277,1.095,31.,22.,12.5),
        (1148,551,225,1.319,23.,17.5,-5.),
        (1149,514,193,1.789,14.,17.,6.2),
        (1150,492,171,2.28,7.,14.,21.),
        (1151,487,161,3.04,6.,11.,31.)]:
        p=atdepth(x,y,d)-R(ax,ay,az)@V((.077,0.,.008))
        poses.append((f,p,ax,ay,az))
    for f,p,ax,ay,az in poses:
        ob.location=p;ob.rotation_euler=tuple(map(rad,(ax,ay,az)))
        ob.keyframe_insert(data_path='location',frame=f)
        ob.keyframe_insert(data_path='rotation_euler',frame=f)
    ob.animation_data.action.name='S20 | Lift   •   drag / sweep / flight'
    for c in ob.animation_data.action.fcurves:
        for k in c.keyframe_points:
            k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
    return poses

def assemble(asset,testing):
    sc=bpy.data.scenes.new('01 | INSERT   •   S19–20')
    setup(sc,(3840,2160),10,testing,-.864,True)
    world(sc,(.067,.099,.121),.346)
    for fr,val in [(1075,-.79),(1119,-.79),(1120,-1.349),(1150,-1.349)]:
        sc.view_settings.exposure=val
        sc.view_settings.keyframe_insert(data_path='exposure',frame=fr)
    sc.render.use_motion_blur=not testing or '--blur' in sys.argv
    sc.render.motion_blur_shutter=.467
    sc.frame_start=1075;sc.frame_end=1150
    cc=col('00  /  Camera solve',sc.collection)
    a,b=cameras(sc,cc)
    p=instance('GX | Launch trajectory',asset,col('01  /  Floor pickup',sc.collection))
    poses=animate_prop(p)
    from landing import stage
    stage(sc,project,P,FLOOR)
    if '--bare' not in sys.argv:
        from visor import drawings
        drawings(sc,a,TRACK,FX_A)
        from double import performer
        performer(sc,poses)
    glow(sc,.274,1.965)
    sc.frame_set(1105)
    return sc

