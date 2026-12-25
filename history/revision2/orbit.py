"""Render evidentiary different viewpoints in Cycles. Never modifies or saves a stage.
Turn the production lens around the animated cast, then make a clay study from a
third angle. Only the study pass uses a clay override and isolation lighting."""
from pathlib import Path
import os,sys,math,time,json,bpy,hashlib,argparse
from mathutils import Vector,Matrix,Quaternion
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'code'));os.chdir(root)
from lab import openfile,lampconfig
from isolation import audit
from bpy_extras.object_utils import world_to_camera_view
D=Path('/tmp/R2-Orbit');D.mkdir(parents=True,exist_ok=True)
V=Vector
ap=argparse.ArgumentParser()
ap.add_argument('--size',type=int,default=30);ap.add_argument('--spp',type=int,default=12)
ap.add_argument('--preview',action='store_true');ap.add_argument('--n',type=int,default=48);ap.add_argument('--stop',type=float,default=0.)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
def save(s,p):
    s.render.filepath=str((D/p).resolve());s.render.use_file_extension=True
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    assert (D/p).stat().st_size>850
def copyview(s,cam):
    c=cam.copy();c.data=cam.data.copy()
    c.animation_data_clear();c.data.animation_data_clear()
    c.constraints.clear();c.parent=None;c.matrix_world=cam.matrix_world
    s.collection.objects.link(c);c.name='Independent orbit';c.data.dof.use_dof=False
    return c
def attached(o,rigs):
    v=o
    while v:
        if v in rigs or any(m.type=='ARMATURE' and m.object in rigs for m in v.modifiers):return True
        if any(getattr(c,'target',None) in rigs for c in v.constraints):return True
        v=v.parent
    return False
def focus(s,cam,rigs):
    from statistics import median
    depths=[]
    for ob in rigs:
        for b in ob.pose.bones:
            if b.name.split('.')[0] not in ['Head','Hand','Chest','Forearm','Pelvis','UpperArm']:continue
            q=world_to_camera_view(s,cam,ob.matrix_world@b.head)
            if q.z>.08 and -.05<=q.x<=1.05 and -.18<=q.y<=1.18:
                depths.append((q.z,abs(q.x-.5)*1.6+abs(q.y-.5)))
    if depths:
        return median([v[0] for v in sorted(depths,key=lambda t:t[1])[:4]])
    return max(.3,cam.data.dof.focus_distance)
def cloth(s,cam,rigs,P,d):
    tracks=0
    for o in list(s.objects):
        if o.type in ('MESH','CURVE','POINTCLOUD','VOLUME','SURFACE','CURVES','META','FONT','LIGHT') or o.instance_type=='COLLECTION':
            if o.type=='LIGHT' or not attached(o,rigs):
                # Use a view-layer exclusion where practical; hide unbound pieces for this temporary clay pass only.
                ad=o.animation_data
                if ad and ad.action:
                    for fc in ad.action.fcurves:
                        if fc.data_path=='hide_render':fc.mute=True
                o.hide_render=True
            elif not o.hide_render:tracks+=1
    assert tracks>1,tracks
    w=bpy.data.worlds.new('Clay | slate backdrop');w.use_nodes=True
    w.node_tree.nodes.get('Background').inputs['Color'].default_value=(.039,.048,.062,1)
    s.world=w
    m=bpy.data.materials.new('Clay');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.466,.454,.426,1);bs.inputs['Roughness'].default_value=.62
    for layer in s.view_layers:layer.material_override=m
    s.render.use_compositing=False;s.render.film_transparent=False;s.render.use_motion_blur=False
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=0;s.view_settings.gamma=1
    q=cam.matrix_world.to_quaternion()
    radius=min(8.,max(1.65,d*.8))
    for label,ray,e,diam,col in [('Skylight',(-.88,1.,.86),124,1.25,(1.,.94,.84)),('Edge',(.65,.34,-.79),150,.85,(.76,.88,1.)),('Bounce',(.72,-.5,1.15),25,1.35,(.82,.879,1.))]:
        light=bpy.data.lights.new(label,type='AREA');light.shape='DISK';light.energy=e*radius**2;light.size=diam*radius;light.color=col
        o=bpy.data.objects.new(label,light);s.collection.objects.link(o);o.location=P+(q@V(ray))*radius
        o.rotation_euler=(P-o.location).to_track_quat('-Z','Y').to_euler()
    return tracks
def turn(take,f,limits,scale,offset):
    path=Path('studio/Remaster')/(take+'.blend')
    s=openfile(path);audit(s);gpu=lampconfig(s,a.spp,5,a.size)
    s.frame_set(f);bpy.context.view_layer.update()
    rigs={o for o in s.objects if o.type=='ARMATURE' and o.pose.bones.get('Head')};assert rigs
    cam=s.camera;M=cam.matrix_world.copy();Q=M.to_quaternion()
    distance=focus(s,cam,rigs);P=M.translation+Q@V((0.,0.,-distance))
    c=copyview(s,cam)
    for m in s.timeline_markers:m.camera=None
    s.camera=c
    count=cloth(s,c,rigs,P,distance)
    s.render.resolution_x=3840;s.render.resolution_y=1600;s.render.resolution_percentage=a.size
    s.render.image_settings.compression=0;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.use_persistent_data=True;s.render.use_motion_blur=False
    s.cycles.max_bounces=1;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=0
    s.cycles.use_adaptive_sampling=False
    # The same camera-space key, negative fill and slate white point for each clay study.
    for lamp in s.objects:
        if lamp.type=='LIGHT' and not lamp.hide_render:lamp.data.energy*=.62
    seq=range(a.n) if not a.preview else [0,a.n//2,a.n-1]
    tests=[];tic=time.time()
    for i in seq:
        if a.stop and time.time()>a.stop:raise RuntimeError('Study end guard')
        r=i/(a.n-1);p=r*r*(3.-2.*r);t=limits[0]+(limits[1]-limits[0])*p
        R=Quaternion(Q@V((0,1,0)),math.radians(t)).to_matrix().to_4x4()
        tilt=Quaternion(Q@V((1,0,0)),math.radians(3.6*math.sin(math.pi*p))).to_matrix().to_4x4()
        c.matrix_world=Matrix.Translation(P)@tilt@R@Matrix.Translation(-P)@M
        c.data.lens=cam.data.lens*scale*(1.+.036*math.sin(math.pi*p))
        bpy.context.view_layer.update()
        num=offset+i+1;fn=('probe_' if a.preview else '')+('%04d.png'%num)
        save(s,fn)
        assert s.camera==c and s.frame_current==f
        tests.append({'output':num,'yaw':round(t,5),'matrix':[list(row) for row in c.matrix_world]})
        print('SCULPT',take,num,'of',offset+a.n,'focus',round(distance,3),'s',round(time.time()-tic,2),flush=True)
    return {'stage':take,'freeze':f,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'gpu':gpu,'rig_parts':count,'frames':tests}
movies=[]
for i,(name,f,angles,w) in enumerate([('Catch',1163,(-20.,23.),.884),('Collapse',2058,(-16.,17.),.773),('Hammer',2933,(-22.,21.),.77)]):
    movies.append(turn(name,f,angles,w,a.n*i))
if a.preview:
    import subprocess
    print('PROBE_COMPLETE',flush=True)
else:
    Path('critique/OffAxis/Orbit.json').write_text(json.dumps(movies,indent=1))
    print('SCULPT_COMPLETE',len(movies)*a.n,flush=True)
