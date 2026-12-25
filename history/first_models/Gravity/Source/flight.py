"""Aerial unit. Three-dimensional blocking, real lens centers, cut-specific stunt axes, no plate or image plane."""
from mathutils import Vector,Quaternion,Matrix,Euler
from math import pi,sin,cos,radians
from pathlib import Path
import bpy,numpy as np,sys,json
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path[:0]=[str(here),str(root/'studio/Standoff/sources'),str(root/'studio/Gauntlet')]
from rig_spec import Skeleton
import attach
from atelier import obj
ranges={45:(2188,2227),46:(2228,2291),47:(2292,2310),48:(2311,2341)}
lenses={45:23.,46:27.,47:23.,48:30.}
titles={45:'Tear away',46:'Power dive',47:'Counterpunch',48:'Recoil'}
first,last=2188,2341
factors={n:l*480/36. for n,l in lenses.items()}
def nshot(f):
    for n,(a,b) in ranges.items():
        if a<=f<=b:return n
    return 45 if f<2188 else 48
def key(o,prop,f):o.keyframe_insert(data_path=prop,frame=f)
def col(n,p):
    c=bpy.data.collections.new(n);p.children.link(c);return c
def link(o,p):
    for c in list(o.users_collection):c.objects.unlink(o)
    p.objects.link(o);return o
def track(o,name,frames,v,mode='LINEAR',ix=0):
    if not o.animation_data:o.animation_data_create()
    d=o.animation_data
    if not d.action:d.action=bpy.data.actions.new('Motion   /   '+o.name)
    fc=d.action.fcurves.new(name,index=ix)
    fc.keyframe_points.add(len(frames))
    fc.keyframe_points.foreach_set('co',np.column_stack((frames,v)).astype('f').ravel())
    if not d.action_slot:d.action_slot=d.action.slots[0]
    for p in fc.keyframe_points:p.interpolation=mode
    fc.update();return fc
def gate(ob,start,end):
    fs=[start-1,start,end+1];flags=[1.,0.,1.]
    for k in ['hide_render','hide_viewport']:track(ob,k,fs,flags,'CONSTANT')
def shoot(f):
    sn=nshot(f);a,b=ranges[sn];t=np.clip((f-a)/(b-a),0.,1.)
    # X, Y, Z in set coordinates. Rotate about lens center, not a texture plane.
    if sn==45:
        x=1.1-1.2*t;y=-15.8+11.64*t**2.33;z=-29.+23.86*t**2.62
        tilt=58.+4.2*t;roll=17.+8.*t;az=-1.7+t*2.
    if sn==46:
        x=237.+31.*t;y=-12.+24.*t;z=154.-67.*t
        tilt=-85.+3.2*sin(t*5.3);roll=7.+t*1.4;az=-5.+9.*t
    if sn==47:
        x=-243.52+2.82*t;y=-19.7+15.7*t;z=-29.8+23.4*t
        tilt=54.+8.*t;roll=-8.+8.5*t;az=-2.6+4.85*t
    if sn==48:
        x=506.+1.32*t;y=-9.48+2.6*t;z=1.31-1.53*t*t
        tilt=1.84+.87*t+1.44*sin(t*3.3)
        roll=-18.3+7.26*t
        az=-16.+(23.*t+11.*t**2)
    q=Quaternion((0,0,1),-radians(az))@Quaternion((1,0,0),radians(tilt))@Quaternion((0,1,0),radians(roll))
    p=Vector((x,y,z));world=Matrix.Translation(p)@q.to_matrix().to_4x4()
    return p,q,world
def wpoint(f,pt):
    return shoot(f)[2]@Vector(pt)
def unproject(f,u,v,d):
    fac=factors[nshot(f)]
    return wpoint(f,((u-240.)*d/fac,d,(100.5-v)*d/fac))
def camera(s,cams):
    refs=[]
    for n,(a,b) in ranges.items():
        cam=bpy.data.cameras.new(str(n)+'   /   '+titles[n])
        cam.lens=lenses[n];cam.sensor_fit='HORIZONTAL';cam.sensor_width=36.
        cam.clip_start=.035;cam.clip_end=780;cam.display_size=.24;cam.passepartout_alpha=1.
        ob=obj(cam.name,cam,cams);ob.rotation_mode='QUATERNION';ob.hide_set(True)
        poses=[shoot(f) for f in range(a,b+1)]
        fs=list(range(a,b+1));rr=[q@Quaternion((1,0,0),pi/2) for p,q,m in poses]
        for i in range(3):track(ob,'location',fs,[p[i] for p,q,m in poses],ix=i)
        for i in range(4):track(ob,'rotation_quaternion',fs,[q[i] for q in rr],ix=i)
        marker=s.timeline_markers.new(cam.name,frame=a);marker.camera=ob
        refs.append(ob)
    s.camera=refs[0]
def interp(f,rows):
    if f<=rows[0][0]:return np.array(rows[0][1:],float)
    for i in range(1,len(rows)):
        a=rows[i-1];b=rows[i]
        if f<=b[0]:
            t=(f-a[0])/(b[0]-a[0]);return np.array(a[1:],float)*(1.-t)+np.array(b[1:],float)*t
    return np.array(rows[-1][1:],float)
def gaze(c):
    seq={
        'Jaw':[(2188,.17),(2205,.4),(2212,.91),(2221,.35),(2227,.74),(2292,.26),(2306,.85),(2309,.72),(2310,.18),(2313,.47),(2321,.12),(2324,.66),(2341,.3)],
        'Brow':[(2188,.92),(2227,.74),(2292,.96),(2309,.64),(2314,.91),(2341,.45)],
        'Gaze':[(2188,-.48),(2214,-.36),(2225,.23),(2292,-.76),(2309,-.45),(2311,.16),(2341,.66)],
        'Lids':[(2188,.2),(2227,.12),(2292,.24),(2308,.03),(2310,.89),(2313,.59),(2324,.21),(2341,.8)]}
    for ob in c.all_objects:
        if ob.type!='MESH' or not ob.data.shape_keys:continue
        m=ob.data.shape_keys;m.animation_data_clear()
        for k in m.key_blocks:
            name=k.name.split(' ')[0]
            for f,q in seq.get(name,[]):
                k.value=q;k.keyframe_insert('value',frame=f,group=name)
        if m.animation_data:m.animation_data.action.name='Face   /   '+ob.name
def animate_rig(rig,hero,poses):
    rig.animation_data_clear();rig.animation_data_create()
    take=bpy.data.actions.new('Air unit   /   '+hero)
    rig.animation_data.action=take;rig.scale=(1,1,1);rig.location=(0,0,0);rig.rotation_euler=(0,0,0)
    sk=Skeleton(hero);ids={nm:j for j,nm in enumerate(sk.bones)}
    time=np.arange(first,last+1);world=np.array([np.array(shoot(int(f))[2]) for f in time])
    # Rest–to–world, then change the basis into parent's affine bone space. Only the root travels.
    def insert(pb,k,values):
        for i,arr in enumerate(np.asarray(values,'f').T):
            path=pb.path_from_id(k);fc=take.fcurves.new(path,index=i,action_group=pb.name)
            fc.keyframe_points.add(len(time));fc.keyframe_points.foreach_set('co',np.column_stack((time,arr)).astype('f').ravel())
            for f,p in zip(time,fc.keyframe_points):
                p.interpolation='CONSTANT' if int(f) in [2227,2291,2310] else 'LINEAR'
            # Hold the new transform across the incoming half-shutter at the splice.
            # This avoids an impossible streak across hundreds of metres between two sets.
            for start in [2228,2292,2311]:
                fc.keyframe_points.insert(float(start)-.5,float(arr[start-first]),options={'FAST'}).interpolation='CONSTANT'
            fc.update()
    for nm,j in ids.items():
        pb=rig.pose.bones[nm];pb.matrix_basis=Matrix.Identity(4);pb.rotation_mode='QUATERNION'
        B=np.array(rig.data.bones[nm].matrix_local)
        if pb.parent:rel=np.linalg.inv(poses[:,ids[pb.parent.name]])@poses[:,j]
        else:rel=world@poses[:,j]
        m=np.linalg.inv(B)@rel@B
        qs=[]
        for mat in m:
            q=Matrix(mat.tolist()).to_quaternion()
            if qs and q.dot(qs[-1])<0.:q.negate()
            qs.append(q)
        if np.abs(m[:,:3,3]).max()>.00002:insert(pb,'location',m[:,:3,3])
        if np.abs(np.array(qs)-[1,0,0,0]).max()>1.e-5:insert(pb,'rotation_quaternion',qs)
    rig.animation_data.action_slot=take.slots[0]
    rig['Take']='45–48   /   keyed by bone, not a mesh cache'
    rig['Space']='Pelvis is in set space. Rotation channels are rest-bone local quaternions.'
    print('ACTION',hero,len(take.fcurves),flush=True)
def actors(s,stage):
    labels=['01   /   Spider-Man','02   /   Hulk']
    data=np.load(here/'body.npy').astype('d')
    with bpy.data.libraries.load(str(root/'studio/Standoff/Standoff.blend'),link=False) as (src,dst):
        assert all(n in src.collections for n in labels)
        dst.collections=labels
    rigs=[]
    for i,(c,name) in enumerate(zip(dst.collections,['Spider-Man','Hulk'])):
        stage.children.link(c)
        rig=next(o for o in c.all_objects if o.type=='ARMATURE')
        animate_rig(rig,name,data[:,i]);rigs.append(rig)
        if i==1:gaze(c)
        for ob in c.all_objects:
            if ob==rig:continue
            for channel in ['hide_render','hide_viewport']:
                if i==1:track(ob,channel,[2188,2228,2292,2326],[0,1,0,1],'CONSTANT')
                else:track(ob,channel,[2188,2204,2228],[0,1,0],'CONSTANT')
    socket,ctrl,gx=attach.standoff(rigs[0],side='R',scene=s,link=False)
    mount=socket.users_collection[0];stage.children.link(mount);s.collection.children.unlink(mount)
    attach.release_action(ctrl)
    cues=[(2188,.34,.08,.03,.68,.013),(2272,.27,.01,.02,.64,.05),(2282,.64,.13,.37,.77,.38),(2286,.93,.16,.65,.91,.82),(2291,1.,.15,.82,1.,1.),(2303,.88,.12,.73,1.,.97),(2306,.93,.14,.86,1.,1.),(2309,1.,.22,.71,1.,1.),(2312,.87,.11,.85,1.,1.),(2316,.72,.07,.25,1.,.65),(2323,.31,.04,.04,.64,.24),(2341,.21,.02,0.,.66,.11)]
    for j,key in enumerate(['deploy','jaw','grip','panel','charge']):
        for entry in cues:
            ctrl[key]=entry[j+1];ctrl.keyframe_insert(data_path='["'+key+'"]',frame=entry[0],group='Hydraulics')
    return rigs,socket,ctrl

