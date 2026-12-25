"""Build native rigs and scene. Run in Blender 4.5 LTS: blender -b -t 3 -P sources/assemble.py."""
import sys,os,json,time
from pathlib import Path
import math
import numpy as np
from mathutils import Matrix,Vector,Quaternion,Euler
import bpy
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'sources'))
import shaders,expression
DATA=json.loads((BASE/'sources/performance.json').read_text())
POSES=np.load(BASE/'sources/performance.npy')
args=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='S01 • Window standoff'
scene.frame_start=1;scene.frame_end=131;scene.render.fps=24;scene.render.fps_base=1.001
scene.render.resolution_x=3840;scene.render.resolution_y=2160;scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=52;scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.039
scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2;scene.cycles.transparent_max_bounces=3
scene.cycles.sample_clamp_indirect=3.;scene.render.threads_mode='FIXED';scene.render.threads=3
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=-.14
scene.render.image_settings.file_format='PNG';scene.render.filepath='//frames/S01_'
scene.render.film_transparent=False
world=bpy.data.worlds.new('Midnight • low fill');world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.115,.145,.210,1.)
world.node_tree.nodes.get('Background').inputs[1].default_value=.27
scene.world=world
def col(name,parent=scene.collection):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,collection):
    o=bpy.data.objects.new(name,data);collection.objects.link(o);return o
def aim(o,look):
    o.rotation_euler=(Vector(look)-o.location).to_track_quat('-Z','Y').to_euler()
def make_film_rig(cast,matrices,collection):
    name=cast['name'];arm=bpy.data.armatures.new(name+' • skeleton');actor=obj('RIG • '+name,arm,collection)
    actor.show_in_front=True;arm.display_type='OCTAHEDRAL';actor.hide_render=True
    actor['Source performance']='S01 • frames 1–131 at 24000/1001'
    actor['Contact note']='Feet below frame are inferred. Poses are FK and individually editable.'
    bpy.context.view_layer.objects.active=actor;actor.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    bones=cast['bones'];ids={bone['name']:j for j,bone in enumerate(bones)}
    for b in bones:
        bone=arm.edit_bones.new(b['name']);bone.head=b['start'];bone.tail=b['end']
        if b['parent']:bone.parent=arm.edit_bones[b['parent']]
        bone.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT')
    for nm,items in [('Core • look',('Pelvis','Spine','Chest','Neck','Head')),('Arms',('UpperArm','Forearm','Hand','Clavicle')),
                     ('Legs',('Thigh','Shin','Foot')),('Fingers',('Thumb','Index','Middle','Ring','Little'))]:
        bc=arm.collections.new(nm)
        for b in arm.bones:
            if b.name.split('.')[0] in items:bc.assign(b)
    action=bpy.data.actions.new(name+' • 01  /  The turn');actor.animation_data_create();actor.animation_data.action=action
    
    def curve(bone,key,values):
        path=bone.path_from_id(key)
        for axis,arr in enumerate(np.array(values).T):
            fc=action.fcurves.new(path,index=axis,action_group=bone.name)
            fc.keyframe_points.add(len(arr))
            fc.keyframe_points.foreach_set('co',np.column_stack((np.arange(1,len(arr)+1),arr)).ravel().astype('f'))
            for pt in fc.keyframe_points:pt.interpolation='LINEAR'
            fc.update()
    for k,b in enumerate(bones):
        pb=actor.pose.bones[b['name']];pb.rotation_mode='QUATERNION'
        rest=arm.bones[b['name']].matrix_local.copy();ri=rest.inverted_safe()
        quats=[];locs=[]
        for i,m in enumerate(matrices):
            # D is the fitted world-from-rest deformation. Convert D to the edit
            # bone's local basis, removing the fitted motion of its parent.
            rel=Matrix(m[k].tolist())
            if b['parent']:rel=Matrix(m[ids[b['parent']]].tolist()).inverted_safe()@rel
            pose=ri@rel@rest;q=pose.to_quaternion();v=pose.to_translation()
            if quats and q.dot(quats[-1])<0:q.negate()
            quats.append(q);locs.append(v)
        if np.abs(np.array(locs)).max()>1e-5:curve(pb,'location',locs)
        if np.abs(np.array(quats)-[1,0,0,0]).max()>1e-6:curve(pb,'rotation_quaternion',quats)
    actor.animation_data.action_slot=action.slots[0]
    actor.select_set(False);return actor
def geo_object(label,v,f,collection,material,smooth=True):
    mesh=bpy.data.meshes.new(label);o=obj(label,mesh,collection)
    mesh.vertices.add(len(v));mesh.vertices.foreach_set('co',v.astype('f').ravel())
    tri=(f[:,2]==f[:,3]);sizes=np.where(tri,3,4).astype('i')
    ids=f[(np.arange(4)[None,:]<sizes[:,None])].astype('i')
    mesh.loops.add(len(ids));mesh.loops.foreach_set('vertex_index',ids)
    mesh.polygons.add(len(f));mesh.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(sizes)[:-1]].astype('i'))
    mesh.polygons.foreach_set('use_smooth',np.full(len(f),smooth,bool))
    mesh.update(calc_edges=True)
    coords=mesh.attributes.new('sculpt_coords','FLOAT_VECTOR','POINT')
    coords.data.foreach_set('vector',v.astype('f').ravel())
    mesh.materials.append(material)
    return o
materials=shaders.build()
for j,actor in enumerate(DATA['cast']):
    label=actor['name'];c=col('0'+str(j+1)+'   /   '+label)
    rig=make_film_rig(actor,POSES[j],c)
    geo=col('Sculpted surfaces • '+label,c);detail=col('Detail • '+label,c)
    fname=BASE/'scratch'/(label+'.npz')
    with np.load(fname) as pack:
        parts=json.loads(str(pack['manifest']))
        for u,part in enumerate(parts):
            stem=f'{u}_';v,f,w=[pack[stem+key] for key in ['vertices','faces','weights']]
            o=geo_object(label[0]+'  /  '+part['name'],v,f,geo if len(v)>17000 else detail,materials[part['material']],part['smooth'])
            if stem+'tone' in pack:
                attr=o.data.attributes.new('tone','FLOAT','POINT');attr.data.foreach_set('value',pack[stem+'tone'].astype('f'))
            if part['material']=='suit':
                # Solid view and Cycles share the color boundaries, including navy flanks.
                navy=materials['suit'].copy();navy.diffuse_color=materials['blue'].diffuse_color
                navy.name='S  /  Tailored suit • inset panels';o.data.materials.append(navy)
                is_blue=pack[stem+'tone'][f].mean(1)<.5
                o.data.polygons.foreach_set('material_index',is_blue.astype('i'))
            for k,group in enumerate(part['groups']):
                vg=o.vertex_groups.new(name=group);arr=w[:,k]
                for tick in np.unique(arr):
                    if tick>0:vg.add(np.flatnonzero(arr==tick).tolist(),int(tick)/128,'REPLACE')
            if label=='Hulk':expression.setup(o,part['name'],v)
            o.parent=rig
            mod=o.modifiers.new('Joint skin • volume preserving','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
            if part['sub']:
                sub=o.modifiers.new('Final silhouette','SUBSURF');sub.levels=0;sub.render_levels=part['sub']
            if part['solid']:
                solid=o.modifiers.new('Woven edge thickness','SOLIDIFY');solid.thickness=part['solid'];solid.offset=0.
        print('Rigged',label,'parts',len(parts),'bones',len(rig.data.bones),'channels',len(rig.animation_data.action.fcurves),flush=True)
stage=col('03   /   Neutral soundstage')
# A continuous recessed stage and round cyclorama, no painted imagery or room plates.
section=[(.0001,-.002),(5.5,-.002),(9.5,-.002)]
for i in range(1,19):
    a=i*math.pi/36;section.append((9.5+2.2*math.sin(a),2.198-2.2*math.cos(a)))
section.extend([(11.7,5.5),(11.7,10.8)])
n=128;v=[];f=[]
for j,(r,z) in enumerate(section):
    for i in range(n):
        a=2*math.pi*i/n;v.append((r*math.cos(a),r*math.sin(a),z))
        if j:
            k=(j-1)*n+i;k1=(j-1)*n+(i+1)%n
            f.append((k,k+n,k1+n,k1))
ground=geo_object('Seamless basalt • 360°',np.array(v),np.array(f),stage,materials['floor'])
lights=col('04   /   Window key • edge • fill')
def light(name,location,target,watts,sz,color,sy=None):
    data=bpy.data.lights.new(name,'AREA');o=obj(name,data,lights);o.location=location;aim(o,target)
    data.energy=watts;data.color=color;data.shape='DISK' if sy is None else 'RECTANGLE';data.size=sz
    if sy is not None:data.size_y=sy
    return o
light('Window • broad daylight',(4.5,-2.3,4.5),(.55,0,1.56),575,3.7,(.79,.89,1.),4.9)
light('Key • high softbox',(-2.1,-3.3,5.6),(-.3,0,1.46),600,3.6,(1.,.815,.672))
light('Cool rim • top',(.5,2.4,4.1),(.65,0,1.32),850,2.4,(.49,.83,1.))
light('Warm edge • left',(-4.45,.97,2.68),(-1.48,0,1.37),316,1.5,(1.,.49,.28),3.2)
light('Bounce • silver',(-.3,-4.3,1.4),(-.2,.1,1.38),88,3.1,(.76,.89,1.))
light('Top • background',(-.1,7.9,5.2),(-.3,10.4,1.5),495,4.2,(.32,.56,.76))
light('Top • reverse wall',(.1,-7.9,5.25),(.3,-10.4,1.75),375,4.7,(.37,.54,.71))
cams=col('05   /   Cameras • full volume')
def camera(n,where,target,lens):
    c=bpy.data.cameras.new(n);o=obj(n,c,cams);o.location=where;aim(o,target);c.lens=lens;c.sensor_width=36;c.sensor_fit='HORIZONTAL'
    c.clip_start=.025;c.clip_end=100;c.display_size=.22;c.passepartout_alpha=1.
    return o
hero=camera('A • Standoff',(-.29,-8.60,1.64),(-.27,0,1.425),49)
camera('B • Reverse',(1.46,8.48,2.03),(-.18,0,1.36),47)
camera('C • Spider-Man',(.41,-1.25,1.867),(-1.936,.04,1.351),61)
portrait=camera('D • Hulk',(-1.62,-4.2,2.60),(1.08,0,2.16),65)
for row in DATA['cast'][1]['frames']:
    xyz=np.array(row['world'])
    focus=xyz[0]*.30+xyz[2:4].mean(axis=0)*.70-[0,0,.214]
    portrait.location=focus+np.array([-2.75,-4.34,.406]);aim(portrait,focus)
    for prop in ['location','rotation_euler']:portrait.keyframe_insert(prop,frame=row['frame'])
portrait.animation_data.action.name='D • Tracked portrait'
camera('H • Spider-Man / reverse',(-4.09,1.16,1.78),(-1.945,.03,1.362),54)
camera('E • Three-quarter',(-5.26,-6.79,2.3),(-.57,0,1.36),44)
cam=camera('F • Source aperture',DATA['eye'],(0,0,DATA['eye'][2]),DATA['fl']*36/960)
cam['Format']='Set resolution 3840 × 1608 for exact 960 × 402 framing before the 4-pixel matte trim.'
cam.rotation_mode='QUATERNION';base=cam.rotation_quaternion.copy()
for r in DATA['camera']:
    i=r['frame'];cam.rotation_quaternion=base@Quaternion((0,0,1),r['angle'])
    cam.keyframe_insert('rotation_quaternion',frame=i)
    cam.data.lens=r['lens_mm']*r['scale'];cam.data.shift_x=-r['x']/960;cam.data.shift_y=r['y']/960
    for prop in ('lens','shift_x','shift_y'):cam.data.keyframe_insert(prop,frame=i)
cam=camera('G • Inspection orbit',(-1,-8,2),(-.27,0,1.4),44);cam.rotation_mode='QUATERNION';prev=None
for fno in range(1,132):
    phase=(fno-1)/130*2*math.pi-.35
    cam.location=(-.28+math.sin(phase)*8.78,-math.cos(phase)*8.78,2.02+.64*math.sin(phase*2+.2))
    quat=(Vector((-.29,0,1.375))-cam.location).to_track_quat('-Z','Y')
    if prev is not None and prev.dot(quat)<0:quat.negate()
    cam.rotation_quaternion=quat;prev=quat
    for prop in ('location','rotation_quaternion'):cam.keyframe_insert(prop,frame=fno)
for fno,m in [(1,'01 / Recover'),(15,'02 / Hands open'),(40,'03 / Brace'),(54,'04 / Look left'),(85,'05 / Standoff'),(97,'06 / Advance'),(119,'07 / Pivot'),(131,'08 / Cut')]:scene.timeline_markers.new(m,frame=fno)
scene.camera=hero;scene.frame_set(85)
for c in (lights,cams):
    for ob in c.objects:ob.hide_set(True)
for o in list(scene.objects):
    if o.type=='ARMATURE':o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.overlay.show_overlays=False;space.shading.type='SOLID'
        space.shading.color_type='MATERIAL';space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
        space.region_3d.view_perspective='CAMERA';space.region_3d.view_camera_zoom=12
guide=bpy.data.texts.new('STANDOFF   /   Read me')
guide.write("""S01   •   Window standoff   /   Native full-volume character scene
Frames 1–131, 24 / 1.001 fps. A is the full-body view; F reproduces the
camera move at 3840 × 1608. Try C / D for portraits, G for an animated
orbit, H for the rear suit. Ctrl + numpad 0 assigns the selected camera.
The two named actor collections carry all geometry and animation.
Rigs and lights are initially hidden in the viewport to keep a clear stage.
Use Alt-H, select the desired RIG, and enter Pose Mode for FK controls.
Hulk's animated facial keys live on the Face, Brow, Mouth and Eyes meshes.
This sculpted interpretation is not a pixel match. Feet and depth occluded by
the source framing were inferred. The studio stage is not the room set.
No external images, movie, audio, add-ons, scripts or web access are required.
""")
bpy.context.preferences.filepaths.save_version=0
dest=BASE/('Standoff.blend' if '--final' in args else 'scratch/review.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
print('WRITTEN',dest,dest.stat().st_size,flush=True)
