"""Assemble the rear tracking shot as portable native Blender data, without plates."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';TMP=BASE/'scratch'
sys.path.insert(0,str(ART))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
S=840;E=874
poses=np.load(ART/'motions.npy');timing=json.loads((ART/'timing.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='15   /   Looking back'
sc.frame_start=S;sc.frame_end=E;sc.render.fps=24;sc.render.fps_base=1.001
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=3
sc.cycles.samples=48;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.044
sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2;sc.cycles.sample_clamp_indirect=4.
sc.render.resolution_x=3840;sc.render.resolution_y=1608;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.render.filepath='//frames/Glance_';sc.render.film_transparent=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.14
world=bpy.data.worlds.new('Night / fill');sc.world=world;world.use_nodes=True
b=world.node_tree.nodes.get('Background');b.inputs['Color'].default_value=(.115,.145,.21,1);b.inputs['Strength'].default_value=.27
def col(name,parent=sc.collection):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,where):
    o=bpy.data.objects.new(name,data);where.objects.link(o);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
shot=col('01   /   Spider-Man performance')
stage=col('02   /   Electrical gallery')
cameras=col('03   /   Apertures')
def items():
    names=['01   /   Spider-Man']
    with bpy.data.libraries.load(str(BASE.parent/'Standoff/Standoff.blend'),link=False) as (a,b):
        assert all(m in a.collections for m in names);b.collections=names
    for i,c in enumerate(b.collections):
        (shot if i<2 else stage).children.link(c)
    return b.collections
cast=items()
def keys(rig,actor,data):
    rig.animation_data_clear()
    rig.scale=(actor['scale'],)*3;rig.location=(0,0,0);rig.rotation_euler=(0,0,0)
    rig['Source performance']='Scenes 15   /   840–874  •  24000/1001'
    rig['Contact note']='The mask, shoulders, gloves and gaze rotate independently through a running stride.'
    rig.animation_data_create();a=bpy.data.actions.new('15   /   '+actor['label']+'   /   The glance');rig.animation_data.action=a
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
rigs=[]
for j,actor in enumerate(timing['actors']):
    rig=cast[j].all_objects.get('RIG • '+actor['label']);rigs.append(rig)
    keys(rig,actor,poses[j])

survey=json.loads((ART/'stage.json').read_text())
def cam(name,origin,target,lens):
    m=bpy.data.cameras.new(name);c=obj(name,m,cameras);c.location=origin;aim(c,target)
    m.sensor_width=36.;m.sensor_fit='HORIZONTAL';m.clip_start=.028;m.clip_end=242;m.display_size=.26;m.lens=lens
    m.passepartout_alpha=1.
    return c
def apertures():
    windows=[]
    for label,k in zip(['Looking back'],survey['cameras']):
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
cam('A • Axial distance',(.17,-.81,1.66),(-.1,-7.71,1.16),27.)
cam('B • Lateral study',(-1.987,-6.726,1.127),(-.1,-6.726,1.181),22.)
sys.path.insert(0,str(BASE.parent/'Pin/sources'))
import details
def finish_gloves():
    pkg=np.load(BASE.parent/'Pin/sources/tailor.npz')
    for side in ['.L','.R']:
        nm='Glove'+side
        o=cast[0].all_objects['S  /  '+nm]
        details.refresh(o,pkg[nm+'/vertices'])
        details.weights(o,pkg[nm+'/groups'],pkg[nm+'/weights'])
        sub=o.modifiers.new('Knuckle skin • finish','SUBSURF');sub.levels=0;sub.render_levels=1
        bpy.data.objects.remove(cast[0].all_objects['S  /  Glove web'+side],do_unlink=True)
    p=np.load(BASE.parent/'Pin/sources/ornaments.npz')
    for i,part in enumerate(json.loads(str(p['manifest']))):
        if part['actor']!=0:continue
        details.geometry(part['name'],p[f'{i}/v'],p[f'{i}/f'],cast[0],rigs[0],part['groups'],p[f'{i}/w'],bpy.data.materials['S  /  Carbon • raised web piping'])
finish_gloves()
sc.camera=windows[0];sc.frame_set(858)
for o in sc.objects:
    if o.type in ('LIGHT','CAMERA','ARMATURE','EMPTY'):o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type!='VIEW_3D':continue
    v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=10.
    v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
guide=bpy.data.texts.new('GLANCE   /   Read me')
guide.write("""15 / Looking back • 840–874 • 3840 × 1608 active • 24000/1001 fps
The moving camera tracks a full, independent 49-bone runner. The passage and
the electrical service gear are modeled downstage toward −Y; +Z is vertical.
A and B provide uncut inspection views. Scrub from a free viewport or unlink
the timeline camera assignment in a copy to inspect the skinned body.
The motion outside the recorded field of view is interpreted choreography.
This scene contains no video or linked images and no audio.
""")
import gallery
gallery.build(sc,stage,windows[0])
destination=BASE/'Glance.blend' if '--final' in args else TMP/'check.blend'
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
print('PUBLISHED',destination,len(sc.objects),destination.stat().st_size,flush=True)
