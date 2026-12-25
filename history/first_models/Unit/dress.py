"""Physical set assembly shared by the demolition, corridor and tower units. Native Blender 4.5."""
import sys,time,argparse,json,math,bpy,numpy as np
from math import sin,cos,radians,pi
from mathutils import Matrix,Vector,Quaternion
from pathlib import Path
STUDIO=Path(__file__).resolve().parents[1];ROOT=STUDIO.parent
sys.path[:0]=[str(STUDIO/'Standoff/sources'),str(STUDIO/'Gauntlet'),str(STUDIO/'Unit')]
from rig_spec import Skeleton
from atelier import obj
import attach
def link(o,p):
    for c in list(o.users_collection):c.objects.unlink(o)
    p.objects.link(o);return o
def folder(label,parent):
    c=bpy.data.collections.new(label);parent.children.link(c);return c
def single(label,col,source):
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        assert label in src.collections,src.collections
        dst.collections=[label]
    x=dst.collections[0];col.children.link(x);return x
def k(o,path,f):o.keyframe_insert(data_path=path,frame=f)
def track(ob,name,ff,v,step=False,ix=0,grp=None,cuts=()):
    if not ob.animation_data:ob.animation_data_create()
    d=ob.animation_data
    if not d.action:d.action=bpy.data.actions.new('Take    /    '+ob.name)
    fc=d.action.fcurves.new(name,index=ix,action_group=grp) if grp else d.action.fcurves.new(name,index=ix)
    if not d.action_slot:d.action_slot=d.action.slots[0]
    vv=list(zip(ff,v))
    stitched=[]
    for f,x in vv:
        if f in cuts and stitched:stitched.append((f-.5,x))
        stitched.append((f,x))
    fc.keyframe_points.add(len(stitched))
    fc.keyframe_points.foreach_set('co',np.asarray(stitched,'f').ravel())
    for (n,_),p in zip(stitched,fc.keyframe_points):
        p.interpolation='CONSTANT' if step or (n+1) in cuts or (n+.5) in cuts else 'LINEAR'
    fc.update()
    return fc
def channels(o,name,ff,arr,group=None,cuts=()):
    for j,v in enumerate(np.asarray(arr,dtype='f').T):track(o,name,ff,v,False,j,group,cuts)
def keys(o,prop,rows,cuts=()):
    channels(o,prop,[q[0] for q in rows],[q[1:] for q in rows],cuts=cuts)
def live(o,res):
    flags={res[0][0]-1:1}
    for s,e in res:
        flags[s]=0;flags[e+1]=1
    for prop in ('hide_render','hide_viewport'):
        if o.animation_data and o.animation_data.action:
            fc=o.animation_data.action.fcurves.find(prop)
            if fc:o.animation_data.action.fcurves.remove(fc)
        track(o,prop,list(flags),list(flags.values()),True)
def location(label,par,a=None):
    if not a:return folder(label,par)
    c=bpy.data.collections.new(label+'   /   Geometry')
    inst=obj(label,None,par)
    inst.instance_type='COLLECTION';inst.instance_collection=c;inst.empty_display_size=.45
    live(inst,a)
    return c
def optics(scene,col,locations,data):
    cameras={}
    for j,(a,b,title) in locations.items():
        d=bpy.data.cameras.new(f'{j:02d}   /   '+title)
        d.lens=35.;d.sensor_fit='HORIZONTAL';d.sensor_width=36.;d.clip_start=.018;d.clip_end=1300.
        d.passepartout_alpha=1.;d.display_size=.25
        ob=obj(d.name,d,col);ob.rotation_mode='QUATERNION';ob.hide_set(True)
        frames=list(range(a,b+1));qs=[];pts=[];lens=[];sx=[];sy=[]
        for f in frames:
            row=data[f];pts.append(row['eye']);q=Matrix(row['axes']).to_quaternion()@Quaternion((1,0,0),pi/2)
            if qs and q.dot(qs[-1])<0:q.negate()
            qs.append(q);lens.append(row['lens']);sx.append(row.get('shift_x',0.));sy.append(row.get('shift_y',0.))
        channels(ob,'location',frames,pts);channels(ob,'rotation_quaternion',frames,qs)
        track(d,'lens',frames,lens);track(d,'shift_x',frames,sx);track(d,'shift_y',frames,sy)
        m=scene.timeline_markers.new(d.name,frame=a);m.camera=ob;cameras[j]=ob
    scene.camera=list(cameras.values())[0];return cameras
def axis(frame,local):
    return Vector(frame['eye'])+Matrix(frame['axes'])@Vector(local)
def locate(row,x,y,d):
    focal=row['lens']*480./36.
    return axis(row,((x-240.+row.get('shift_x',0.)*480.)*d/focal,d,(100.5-y+row.get('shift_y',0.)*480.)*d/focal))
def face(col,seq):
    for ob in col.all_objects:
        if ob.type!='MESH' or not ob.data.shape_keys:continue
        m=ob.data.shape_keys;m.animation_data_clear()
        for sk in m.key_blocks:
            name=sk.name.split(' ')[0]
            for f,q in seq.get(name,[]):
                sk.value=q;sk.keyframe_insert('value',frame=f,group=name)
        if m.animation_data:m.animation_data.action.name='Expression   /   '+ob.name
def pose(rig,hero,ff,mats,cuts):
    rig.animation_data_clear();rig.location=(0,0,0);rig.rotation_euler=(0,0,0);rig.scale=(1,1,1)
    sk=Skeleton(hero);id0={key:i for i,key in enumerate(sk.bones)}
    pose=np.asarray(mats,'d')
    for name,j in id0.items():
        pb=rig.pose.bones[name];pb.matrix_basis=Matrix.Identity(4)
        pb.rotation_mode='QUATERNION';B=np.asarray(rig.data.bones[name].matrix_local)
        x=pose[:,j]
        if pb.parent:x=np.linalg.inv(pose[:,id0[pb.parent.name]])@x
        affine=np.linalg.inv(B)@x@B
        rot=[]
        for f,q in zip(ff,affine):
            r=Matrix(q.tolist()).to_quaternion()
            if rot and r.dot(rot[-1])<0:r.negate()
            rot.append(r)
        if not pb.parent or abs(affine[:,:3,3]).max()>.00003:
            channels(rig,pb.path_from_id('location'),ff,affine[:,:3,3],pb.name,cuts)
        if np.abs(np.asarray(rot)-np.array([1,0,0,0])).max()>.00001:
            channels(rig,pb.path_from_id('rotation_quaternion'),ff,rot,pb.name,cuts)
    rig.animation_data.action.name='Performance    /    '+hero
    rig['Takes']='3D keyed joint transforms, metres. Locations are in pelvis controls; individual poses are FK.'
    return rig
def actors(s,par,files,visible,cuts,expressions=None,device=None,show_gx=None):
    actors={};seq=np.load(files);time=seq['frames'].tolist()
    labels=['01   /   Spider-Man','02   /   Hulk']
    for i,label in enumerate(labels):
        hero=['Spider-Man','Hulk'][i]
        if not visible.get(i):continue
        collection=single(label,par,STUDIO/'Standoff/Standoff.blend')
        rig=next(o for o in collection.all_objects if o.type=='ARMATURE')
        pose(rig,hero,time,seq['poses'][:,i],cuts)
        if i==1 and expressions:face(collection,expressions)
        actors[i]=rig
        for o in collection.all_objects:
            if o!=rig:live(o,visible[i])
    if device and 0 in actors:
        socket,ctrl,module=attach.standoff(actors[0],side='R',scene=s,link=False)
        dst=socket.users_collection[0];par.children.link(dst);s.collection.children.unlink(dst)
        attach.release_action(ctrl)
        for i,prop in enumerate(['deploy','jaw','grip','panel','charge']):
            for tick in device:
                ctrl[prop]=tick[i+1];ctrl.keyframe_insert(data_path='["'+prop+'"]',frame=tick[0],group='Drive')
        for o in module.all_objects:
            if o.type in ('MESH','CURVE','LIGHT') and not (o.animation_data and any(d.data_path=='hide_render' for d in o.animation_data.drivers)):
                live(o,show_gx or visible[0])
    return actors
def scene(name,a,b,ev=-.11,blur=.33):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene;s.name=name;s.frame_start=a;s.frame_end=b;s.frame_set(a)
    r=s.render;r.engine='CYCLES';r.resolution_x=3840;r.resolution_y=1608;r.resolution_percentage=100
    r.fps=24;r.fps_base=1.001;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8';r.image_settings.compression=16
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=ev
    cy=s.cycles;cy.samples=32;cy.preview_samples=10;cy.use_denoising=True;cy.max_bounces=4
    cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.volume_bounces=0;cy.transparent_max_bounces=7
    cy.use_adaptive_sampling=True;cy.adaptive_threshold=.028;cy.sample_clamp_indirect=4.
    r.use_motion_blur=blur>0;r.motion_blur_shutter=blur
    r.filepath='//Frames/'
    s.world=bpy.data.worlds.new('Ambient   /   stage');s.world.use_nodes=True
    return s
def glowstage(s,power=.758,size=.471,threshold=2.36):
    s.use_nodes=True;g=s.node_tree;g.nodes.clear()
    raw=g.nodes.new('CompositorNodeRLayers');raw.location=(-363,40)
    glow=g.nodes.new('CompositorNodeGlare');glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.location=(-70,40)
    for path,v in [('Threshold',threshold),('Strength',power),('Size',size),('Smoothness',.377)]:
        if path in glow.inputs:glow.inputs[path].default_value=v
    done=g.nodes.new('CompositorNodeComposite');done.location=(293,40)
    g.links.new(raw.outputs['Image'],glow.inputs['Image']);g.links.new(glow.outputs['Image'],done.inputs['Image'])
def options():
    p=argparse.ArgumentParser()
    p.add_argument('--preview',type=int,default=0)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--frames',type=int,nargs='+')
    p.add_argument('--skip-save',action='store_true')
    p.add_argument('--name',default='Assembly')
    p.add_argument('--no-fx',action='store_true')
    p.add_argument('--no-cast',action='store_true')
    p.add_argument('--no-air',action='store_true')
    p.add_argument('--blur',type=float,default=None)
    p.add_argument('--cut',type=str,default='')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
def publish(s,opt,path,hero,proofs):
    s.frame_set(hero);bpy.context.view_layer.update()
    for sn in bpy.data.screens:
        for area in sn.areas:
            if area.type!='VIEW_3D':continue
            v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.light='STUDIO';v.shading.show_cavity=True
            v.shading.cavity_type='WORLD';v.clip_end=1350.
    r=s.render;cy=s.cycles
    stats={'meshes':len(bpy.data.meshes),'vertices':sum(len(me.vertices) for me in bpy.data.meshes),
        'armatures':{o.name:len(o.bones) for o in bpy.data.armatures},'curves':len(bpy.data.curves),
        'materials':len(bpy.data.materials),'lights':len(bpy.data.lights),'file_images':[i.name for i in bpy.data.images if i.source in ('FILE','MOVIE','SEQUENCE') and i.filepath],
        'linked_objects':[v.name for v in bpy.data.objects if v.library],'keys':sum(len(f.keyframe_points) for act in bpy.data.actions for f in act.fcurves)}
    print('SHOT',s.name,stats,flush=True)
    (path.parent/'Review').mkdir(exist_ok=True,parents=True)
    if not opt.skip_save:
        (path.parent/'Review'/(path.stem+'-audit.json')).write_text(json.dumps(stats,indent=2))
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    if opt.preview:
        r.resolution_percentage=opt.preview;cy.samples=opt.samples;r.use_persistent_data=True
        if opt.blur is not None:
            r.use_motion_blur=opt.blur>0
            if r.use_motion_blur:r.motion_blur_shutter=opt.blur
        out=path.parent/'Review'/opt.name;out.mkdir(exist_ok=True,parents=True)
        for f in opt.frames or proofs:
            s.frame_set(f);bpy.context.view_layer.update();print('RECORD',f,s.camera.name,flush=True)
            r.filepath=str(out/f'{f:04d}.png');bpy.ops.render.render(write_still=True)

