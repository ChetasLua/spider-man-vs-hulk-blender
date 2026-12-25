"""Assemble the three-shot Corridor as portable native Blender data, without plates."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';TMP=BASE/'scratch'
sys.path.insert(0,str(ART))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
S=623;E=839
poses=np.load(ART/'motions.npy');timing=json.loads((ART/'timing.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='12–14   /   Corridor'
sc.frame_start=S;sc.frame_end=E;sc.render.fps=24;sc.render.fps_base=1.001
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=3
sc.cycles.samples=48;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.044
sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2;sc.cycles.sample_clamp_indirect=4.
sc.render.resolution_x=3840;sc.render.resolution_y=1608;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.render.filepath='//frames/Corridor_';sc.render.film_transparent=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.14
world=bpy.data.worlds.new('Night / fill');sc.world=world;world.use_nodes=True
b=world.node_tree.nodes.get('Background');b.inputs['Color'].default_value=(.115,.145,.21,1);b.inputs['Strength'].default_value=.27
def col(name,parent=sc.collection):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,where):
    o=bpy.data.objects.new(name,data);where.objects.link(o);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
shot=col('01   /   Chase and bind')
stage=col('02   /   Electrical gallery')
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
    rig['Source performance']='Scenes 12–14   /   623–839  •  24000/1001'
    rig['Contact note']='Grip, spin and ejection are keyed in a single world in metres.'
    rig.animation_data_create();a=bpy.data.actions.new('12–14   /   '+actor['label']+'   /   Restraint');rig.animation_data.action=a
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
    curves={'Jaw':[(623,.62),(634,.87),(651,.64),(668,.76),(690,.47),(706,.82),(742,.39),(765,.54),(769,.37),(774,.66),(778,.99),(782,1.),(789,.998),(795,.98),(803,.64),(808,.36),(817,.29),(826,.64),(836,.87),(839,.71)],
            'Brow':[(623,.73),(656,.85),(673,.69),(702,.96),(752,.87),(765,.81),(772,.88),(778,.96),(786,1.),(797,.99),(810,.86),(827,.93),(839,.96)],
            'Gaze':[(623,-.4),(642,.14),(660,.39),(683,-.1),(710,-.18),(765,-.43),(771,-.52),(775,-.24),(781,-.07),(787,.05),(799,-.14),(811,-.26),(820,-.18),(837,.16)],
            'Lids':[(623,.17),(679,.27),(707,.32),(765,.31),(773,.5),(778,.21),(782,.31),(789,.21),(795,.25),(807,.11),(821,.18),(833,.21)]}
    for o in c.all_objects:
        if o.type!='MESH' or not o.data.shape_keys:continue
        shape=o.data.shape_keys;shape.animation_data_clear()
        for v in shape.key_blocks:
            prefix=v.name.split(' ')[0]
            if prefix not in curves:continue
            for f,a in curves[prefix]:
                v.value=a;v.keyframe_insert('value',frame=f,group='Expression')
        if shape.animation_data:shape.animation_data.action.name='12–14   /   '+o.name+'   /   Retaliation'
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
    for label,k in zip(['Corridor roll','Web brakes','Breaking free'],survey['cameras']):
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
cam('A • Launch',(1.69,-16.11,1.632),(-.672,-12.853,1.439),28.)
cam('B • Reverse plant',(.712,-18.673,1.208),(.077,-22.353,.927),24.)
cam('C • Aisle',(-1.177,-28.949,1.848),(.002,-22.477,1.392),23.)
sys.path.insert(0,str(BASE.parent/'Pin/sources'))
import details
details.build(shot,cast,rigs,timing,poses)
for ob in list(shot.all_objects):
    if 'slipping silk' in ob.name.lower() or 'compression turns' in ob.name.lower():
        bpy.data.objects.remove(ob,do_unlink=True)
sc.camera=windows[2];sc.frame_set(789);bpy.context.view_layer.update()
for o in sc.objects:
    if o.type in ('LIGHT','CAMERA','ARMATURE','EMPTY'):o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type!='VIEW_3D':continue
    v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=10.
    v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
guide=bpy.data.texts.new('CORRIDOR   /   Read me')
guide.write("""Corridor • 623–839 • 3840 × 1608 • 24000/1001 fps
Three cuts in one real service spine. Two full-body editable rigs, physical
cabinets, strands, debris and an articulated expression. No linked pictures,
clips or soundtrack. The occluded and out-of-frustum motions, web tension and
stance are interpretive animation; the photographed action is the guide.
Use a free viewport or unlink the camera markers on a copy to inspect the set.
""")
import setting
setting.build(sc,stage,timing)
sc.frame_set(789);bpy.context.view_layer.update()
destination=BASE/'Corridor.blend' if '--final' in args else TMP/'check.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
print('PUBLISHED',destination,len(sc.objects),destination.stat().st_size,flush=True)
