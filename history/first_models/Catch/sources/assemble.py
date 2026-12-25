"""Assemble the posed contact shot as portable native Blender data, without plates."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';TMP=BASE/'scratch'
sys.path.insert(0,str(ART));sys.path.insert(0,str(BASE.parent/'Gauntlet'))
import attach
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
S=2667;E=2701
poses=np.load(ART/'motions.npy');timing=json.loads((ART/'timing.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='S55   /   Catch'
sc.frame_start=S;sc.frame_end=E;sc.render.fps=24;sc.render.fps_base=1.001
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=3
sc.cycles.samples=48;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.044
sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2;sc.cycles.sample_clamp_indirect=4.
sc.render.resolution_x=3840;sc.render.resolution_y=1608;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.render.filepath='//frames/Catch_';sc.render.film_transparent=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.14
world=bpy.data.worlds.new('Breach / fill');sc.world=world;world.use_nodes=True
b=world.node_tree.nodes.get('Background');b.inputs['Color'].default_value=(.115,.145,.21,1);b.inputs['Strength'].default_value=.27
def col(name,parent=sc.collection):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,where):
    o=bpy.data.objects.new(name,data);where.objects.link(o);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
shot=col('01   /   Interception')
stage=col('02   /   Neutral set')
cameras=col('03   /   Apertures')
def items():
    names=['01   /   Spider-Man','02   /   Hulk','03   /   Neutral soundstage','04   /   Window key • edge • fill']
    with bpy.data.libraries.load(str(BASE.parent/'Standoff/Standoff.blend'),link=False) as (a,b):
        assert all(m in a.collections for m in names);b.collections=names
    for i,c in enumerate(b.collections):
        (shot if i<2 else stage).children.link(c)
    return b.collections
cast=items()
def keys(rig,actor,data):
    rig.animation_data_clear()
    rig.scale=(actor['scale'],)*3;rig.location=(0,0,0);rig.rotation_euler=(0,0,0)
    rig['Source performance']='Shot 55   /   2667–2701  •  24000/1001'
    rig['Contact note']='Gantry wrist socket follows the right hand. The paired catch is baked in local quaternion keys.'
    rig.animation_data_create();a=bpy.data.actions.new('55   /   '+actor['label']+'   /   Intercept');rig.animation_data.action=a
    bnames=actor['bones'];lookup={name:j for j,name in enumerate(bnames)}
    def setcurve(pb,key,values):
        for axis,v in enumerate(np.array(values).T):
            fc=a.fcurves.new(pb.path_from_id(key),index=axis,action_group=pb.name)
            fc.keyframe_points.add(len(v));fc.keyframe_points.foreach_set('co',np.column_stack([np.arange(S,E+1),v]).astype('f').ravel())
            for p in fc.keyframe_points:p.interpolation='LINEAR'
            fc.update()
    for j,nm in enumerate(bnames):
        pb=rig.pose.bones[nm];pb.rotation_mode='QUATERNION';pb.matrix_basis=Matrix.Identity(4)
        rest=rig.data.bones[nm].matrix_local.copy();inverse=rest.inverted_safe();qset=[];vset=[]
        for frame in data:
            A=Matrix(frame[j].tolist())
            if pb.parent:A=Matrix(frame[lookup[pb.parent.name]].tolist()).inverted_safe()@A
            rel=inverse@A@rest
            q=rel.to_quaternion()
            if qset and q.dot(qset[-1])<0:q.negate()
            qset.append(q);vset.append(rel.to_translation())
        if np.abs(np.array(qset)-[1,0,0,0]).max()>1.e-6:setcurve(pb,'rotation_quaternion',qset)
        if np.abs(vset).max()>1.e-5:setcurve(pb,'location',vset)
    rig.animation_data.action_slot=a.slots[0]
    print('ACTION',rig.name,len(a.fcurves),flush=True)
def expression(c):
    curves={'Jaw':[(2667,.17),(2672,.31),(2675,.69),(2677,.90),(2681,.74),(2685,.46),(2692,.523),(2701,.59)],
            'Brow':[(2667,.40),(2674,.52),(2677,.95),(2680,.75),(2688,.95),(2696,.68),(2701,.80)],
            'Gaze':[(2667,-.5),(2673,-.89),(2676,-.71),(2682,-.65),(2688,-.51),(2694,-.49),(2701,-.50)],
            'Lids':[(2667,.080),(2674,.14),(2676,.54),(2677,.36),(2680,.09),(2687,.11),(2701,.1)]}
    for o in c.all_objects:
        if o.type!='MESH' or not o.data.shape_keys:continue
        shape=o.data.shape_keys;shape.animation_data_clear()
        for v in shape.key_blocks:
            prefix=v.name.split(' ')[0]
            if prefix not in curves:continue
            for f,a in curves[prefix]:
                v.value=a;v.keyframe_insert('value',frame=f,group='Expression')
        if shape.animation_data:shape.animation_data.action.name='55   /   '+o.name+'   /   Reaction'
rigs=[]
for j,actor in enumerate(timing['actors']):
    rig=cast[j].all_objects.get('RIG • '+actor['label']);rigs.append(rig)
    keys(rig,actor,poses[j])
expression(cast[1])
if '--center-only' not in args:
    import shutter
    shutter.apply(rigs,timing['gx'])
socket,ctrl,gx=attach.standoff(rigs[0],side='R',scene=sc,link=False)
owner=socket.users_collection[0];shot.children.link(owner);sc.collection.children.unlink(owner)
socket.scale=(1/timing['actors'][0]['scale'],)*3
ctrl['Mount']='Spider-Man   /   Hand.R   /   calibrated on the deployed end of the crown'
def cam(name,origin,target,lens):
    m=bpy.data.cameras.new(name);c=obj(name,m,cameras);c.location=origin;aim(c,target)
    m.sensor_width=36.;m.sensor_fit='HORIZONTAL';m.clip_start=.028;m.clip_end=180;m.display_size=.26;m.lens=lens
    m.passepartout_alpha=1.
    return c
actual=cam('A • Contact aperture',timing['eye'],[0,0,timing['eye'][2]],timing['lens'])
actual.rotation_mode='QUATERNION';rest=actual.rotation_quaternion.copy()
for r in timing['camera']:
    f=r['frame'];actual.rotation_quaternion=rest@Quaternion((0,0,1),r['angle'])
    actual.keyframe_insert('rotation_quaternion',frame=f)
    actual.data.lens=timing['lens']*r['scale'];actual.data.shift_x=-r['x']/960;actual.data.shift_y=r['y']/960
    for name in ['lens','shift_x','shift_y']:actual.data.keyframe_insert(name,frame=f)
actual['Framing']='3840 × 1608  •  source aperture; horizontal sensor'
cam('B • Action stage',(-.53,-11.26,1.92),(.03,-.52,1.394),46.)
cam('D • Reverse',(2.80,10.23,2.64),(.06,-.52,1.476),47.)
cam('E • Three quarters',(-4.02,-9.48,2.58),(.13,-.78,1.46),38.)
cam('F • Grip',(.94,-3.43,2.51),(.43,-1.047,1.934),67.)
close=cam('C • Intercept',(-.13,-5.57,2.32),(.45,-1.07,2.03),57.);close.rotation_mode='QUATERNION'
for j,row in enumerate(timing['gx']):
    f=row['frame'];p=Vector(row['contact'])
    if f<2676:
        a=(2676-f)/9;p=Vector(timing['gx'][9]['contact'])*(1-a)+Vector((.62,-1.,2.20))*a
    target=p+Vector((-.11,-.03,-.20))
    close.location=target+Vector((-.09,-4.37,.39))
    close.rotation_quaternion=(target-close.location).to_track_quat('-Z','Y')
    for name in ['location','rotation_quaternion']:close.keyframe_insert(name,frame=f)
if '--nofx' not in args:
    import effects
    effects.build(shot,timing,poses)
for f,caption in [(2667,'01   /   In flight'),(2672,'02   /   Release'),(2676,'03   /   First contact'),
                  (2677,'04   /   Flash'),(2682,'05   /   Arc'),(2687,'06   /   Leverage'),(2695,'07   /   Left boot plants'),(2701,'08   /   Cut')]:
    sc.timeline_markers.new(caption,frame=f)
sc.camera=actual;sc.frame_set(2687)
bpy.context.view_layer.update()
for o in sc.objects:
    if o.type in ('LIGHT','CAMERA','ARMATURE','EMPTY'):o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type!='VIEW_3D':continue
    v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=10.
    v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
guide=bpy.data.texts.new('CATCH   /   Read me')
guide.write("""Shot 55   /   Caught punch
Frames 2667–2701   •   source aperture A at 3840 × 1608   •   24000/1001 fps
To add a set, link the single collection '01   /   Interception' at identity.
The wrist module follows Spider-Man's Hand.R bone. The grip performance is
baked to editable armature keys; moving either actor changes the contact.
Use camera B for a clean full-body inspection, D for the reverse, C / F for
hand detail. No external picture or movie plates. This is a spatial re-staging
of a monocular shot: depth, foreshortening and hidden limbs are interpreted.
""")
destination=BASE/'Catch.blend' if '--final' in args else TMP/('approved.blend' if '--approved' in args else 'review.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
print('PUBLISHED',destination,destination.stat().st_size,flush=True)
