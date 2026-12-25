"""Assemble the two-shot Burst as portable native Blender data, without plates."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';TMP=BASE/'scratch'
sys.path.insert(0,str(ART))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
S=520;E=622
poses=np.load(ART/'motions.npy');timing=json.loads((ART/'timing.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='10–11   /   Burst'
sc.frame_start=S;sc.frame_end=E;sc.render.fps=24;sc.render.fps_base=1.001
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=3
sc.cycles.samples=48;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.044
sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2;sc.cycles.sample_clamp_indirect=4.
sc.render.resolution_x=3840;sc.render.resolution_y=1608;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.render.filepath='//frames/Burst_';sc.render.film_transparent=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.14
world=bpy.data.worlds.new('Night / fill');sc.world=world;world.use_nodes=True
b=world.node_tree.nodes.get('Background');b.inputs['Color'].default_value=(.115,.145,.21,1);b.inputs['Strength'].default_value=.27
def col(name,parent=sc.collection):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,where):
    o=bpy.data.objects.new(name,data);where.objects.link(o);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
shot=col('01   /   Pursuit')
stage=col('02   /   Breakaway volume')
cameras=col('03   /   Apertures')
def items():
    names=['01   /   Spider-Man','02   /   Hulk']
    with bpy.data.libraries.load(str(BASE.parent/'Standoff/Standoff.blend'),link=False) as (a,b):
        assert all(m in a.collections for m in names);b.collections=names
    for i,c in enumerate(b.collections):
        (shot if i<2 else stage).children.link(c)
    return b.collections
cast=items()
def keys(rig,actor,data):
    rig.animation_data_clear()
    rig.scale=(actor['scale'],)*3;rig.location=(0,0,0);rig.rotation_euler=(0,0,0)
    rig['Source performance']='Scenes 10–11   /   520–622  •  24000/1001'
    rig['Contact note']='Grip, spin and ejection are keyed in a single world in metres.'
    rig.animation_data_create();a=bpy.data.actions.new('10–11   /   '+actor['label']+'   /   Breakaway');rig.animation_data.action=a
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
    curves={'Jaw':[(520,.29),(524,.55),(530,.86),(536,.61),(541,.47),(547,.81),(552,.57),(560,.45),(566,.82),(573,.92),(580,.83),(585,.61),(590,.51),(594,.63),(597,.98),(600,.76),(607,.57),(613,.91),(619,.88),(622,.74)],
            'Brow':[(520,.52),(528,.72),(536,.95),(544,.78),(550,.56),(556,.79),(563,.92),(571,.96),(577,.76),(584,.69),(592,.82),(596,.98),(601,.92),(610,.86),(617,.98),(622,.91)],
            'Gaze':[(520,-.53),(526,-.3),(530,.06),(540,-.44),(547,.03),(554,.26),(561,-.17),(570,-.31),(577,-.6),(586,-.79),(594,-.68),(599,-.88),(605,-.48),(610,-.17),(616,.12),(622,-.19)],
            'Lids':[(520,.13),(524,.04),(527,.45),(530,.1),(535,.31),(541,.13),(546,.25),(554,.05),(563,.11),(570,.52),(573,.72),(577,.33),(583,.14),(590,.08),(597,.27),(601,.25),(613,.05),(622,.11)]}
    for o in c.all_objects:
        if o.type!='MESH' or not o.data.shape_keys:continue
        shape=o.data.shape_keys;shape.animation_data_clear()
        for v in shape.key_blocks:
            prefix=v.name.split(' ')[0]
            if prefix not in curves:continue
            for f,a in curves[prefix]:
                v.value=a;v.keyframe_insert('value',frame=f,group='Expression')
        if shape.animation_data:shape.animation_data.action.name='10–11   /   '+o.name+'   /   Retaliation'
rigs=[]
for j,actor in enumerate(timing['actors']):
    rig=cast[j].all_objects.get('RIG • '+actor['label']);rigs.append(rig)
    keys(rig,actor,poses[j])
expression(cast[1])
survey=json.loads((ART/'stage.json').read_text())
def cam(name,origin,target,lens):
    m=bpy.data.cameras.new(name);c=obj(name,m,cameras);c.location=origin;aim(c,target)
    m.sensor_width=36.;m.sensor_fit='HORIZONTAL';m.clip_start=.028;m.clip_end=242;m.display_size=.26;m.lens=lens
    m.passepartout_alpha=1.
    return c
def apertures():
    windows=[]
    for label,k in zip(['Shoulder ride','Breach'],survey['cameras']):
        name=str(k['shot'])+' • '+label
        z=k['track'][0]
        o=cam(name,z['eye'],(0,0,1),z['lens']);o.rotation_mode='QUATERNION'
        for rec in k['track']:
            f=rec['frame']
            o.location=rec['eye']
            q=Matrix(rec['matrix']).to_quaternion()
            if f>k['start'] and q.dot(o.rotation_quaternion)<0.:q.negate()
            o.rotation_quaternion=q
            o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
            o.data.lens=rec['lens'];o.data.keyframe_insert('lens',frame=f)
        for things in [o,o.data]:
            for fc in things.animation_data.action.fcurves:
                for pt in fc.keyframe_points:pt.interpolation='LINEAR'
        marker=sc.timeline_markers.new(name,frame=k['start']);marker.camera=o
        o['Framing']='3840 × 1608  •  horizontal 36 mm'
        windows.append(o)
    return windows
windows=apertures()
cam('A • Uncut side dolly',(7.14,6.41,2.13),(-.64,6.14,1.57),23.)
cam('B • Throw study',(-1.40,-3.64,1.78),(-.07,-1.,1.37),23.)
cam('C • Window reverse',(-2.89,10.25,1.74),(-.24,12.1,2.17),25.)
sys.path.insert(0,str(BASE.parent/'Pin/sources'))
import details
details.build(shot,cast,rigs,timing,poses)
for ob in list(shot.all_objects):
    if 'slipping silk' in ob.name.lower() or 'compression turns' in ob.name.lower():
        bpy.data.objects.remove(ob,do_unlink=True)
sc.camera=windows[0];sc.frame_set(561);bpy.context.view_layer.update()
for o in sc.objects:
    if o.type in ('LIGHT','CAMERA','ARMATURE','EMPTY'):o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type!='VIEW_3D':continue
    v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=10.
    v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
guide=bpy.data.texts.new('BURST   /   Read me')
guide.write("""10–11 / Burst • 520–622 • 3840 × 1608 • 24000/1001 fps
Two tracked apertures: office tracking move then retreat through the service hall.
The wall is Y = 0; metres and Z up. The 98-bone cast lives in 01 / Pursuit.
Hips, shoulders and the two hand chains are free in three dimensions.
Camera angles A–C are for inspection. To scrub through them, unbind the cut
markers in a copy, or orbit the unlocked viewport. The hidden roll and strike
through the dust are interpreted spatial choreography, not a plate.
""")
if '--actors' in args:
    destination=TMP/'Cast.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
    print('CAST',destination,destination.stat().st_size,flush=True)
else:
    import stagecraft
    stagecraft.publish()
