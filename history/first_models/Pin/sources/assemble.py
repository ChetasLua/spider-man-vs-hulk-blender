"""Assemble the posed pressure sequence as portable native Blender data, without plates."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
BASE=Path(__file__).resolve().parents[1];ART=BASE/'sources';TMP=BASE/'scratch'
sys.path.insert(0,str(ART))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
S=2919;E=3131
poses=np.load(ART/'motions.npy');timing=json.loads((ART/'timing.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='62–65   /   Pin'
sc.frame_start=S;sc.frame_end=E;sc.render.fps=24;sc.render.fps_base=1.001
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=3
sc.cycles.samples=48;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.044
sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2;sc.cycles.sample_clamp_indirect=4.
sc.render.resolution_x=3840;sc.render.resolution_y=1608;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.render.filepath='//frames/Pin_';sc.render.film_transparent=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.14
world=bpy.data.worlds.new('Slab / fill');sc.world=world;world.use_nodes=True
b=world.node_tree.nodes.get('Background');b.inputs['Color'].default_value=(.115,.145,.21,1);b.inputs['Strength'].default_value=.27
def col(name,parent=sc.collection):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,where):
    o=bpy.data.objects.new(name,data);where.objects.link(o);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
shot=col('01   /   Pressure')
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
    rig['Source performance']='Scenes 62–65   /   2919–3131  •  24000/1001'
    rig['Contact note']='Contact between the giant left hand, masked head and red gloves is keyed in the same world space.'
    rig.animation_data_create();a=bpy.data.actions.new('62–65   /   '+actor['label']+'   /   Brace');rig.animation_data.action=a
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
    curves={'Jaw':[(2919,.33),(2923,.73),(2926,.99),(2928,.85),(2934,.50),(2943,.35),(2948,.81),(2953,.63),(2971,.39),(3002,.23),(3013,.48),(3026,.61),(3029,.43),(3040,.57),(3051,.49),(3059,.44),(3084,.42),(3118,.18),(3131,.16)],
            'Brow':[(2919,.55),(2926,.97),(2933,.63),(2946,.92),(2951,.64),(2980,.76),(3013,.94),(3029,.95),(3041,.80),(3056,.56),(3088,.49),(3131,.37)],
            'Gaze':[(2919,-.70),(2921,-.42),(2924,-.21),(2926,-.63),(2929,-.66),(2933,-.70),(2942,-.62),(2946,-.39),(2954,-.52),(3013,-.47),(3029,-.42),(3035,-.39),(3044,-.68),(3059,-.67),(3099,-.62),(3131,-.22)],
            'Lids':[(2919,.11),(2924,.28),(2926,.48),(2928,.29),(2931,.12),(2942,.08),(2945,.14),(2947,.30),(2951,.13),(3013,.21),(3026,.11),(3030,.23),(3035,.15),(3040,.09),(3045,.17),(3055,.13),(3059,.08),(3110,.08),(3131,.13)]}
    for o in c.all_objects:
        if o.type!='MESH' or not o.data.shape_keys:continue
        shape=o.data.shape_keys;shape.animation_data_clear()
        for v in shape.key_blocks:
            prefix=v.name.split(' ')[0]
            if prefix not in curves:continue
            for f,a in curves[prefix]:
                v.value=a;v.keyframe_insert('value',frame=f,group='Expression')
        if shape.animation_data:shape.animation_data.action.name='62–65   /   '+o.name+'   /   Hesitation'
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
    names=['Windup','Pressure','Arrest','Release']
    out=[]
    for j,info in enumerate(survey['cameras']):
        number=info['shot'];label=str(number)+'   /   '+names[j]
        actual=cam(str(number)+' • '+names[j],info['eye'],[0.,0.,.9],info['lens']);out.append(actual)
        actual.rotation_mode='QUATERNION';rest=Matrix(info['matrix']).to_quaternion()
        for r in info['track']:
            f=r['frame'];actual.rotation_quaternion=rest@Quaternion((0,0,1),r['angle'])
            actual.keyframe_insert('rotation_quaternion',frame=f)
            actual.data.lens=info['lens']*r['scale'];actual.data.shift_x=-r['x']/960;actual.data.shift_y=r['y']/960
            for name in ['lens','shift_x','shift_y']:actual.data.keyframe_insert(name,frame=f)
        for block in [actual,actual.data]:
            for fc in block.animation_data.action.fcurves:
                for pt in fc.keyframe_points:pt.interpolation='LINEAR'
        actual['Framing']='3840 × 1608  •  source aperture; horizontal 36 mm sensor'
        actual['Frame range']=f"{info['start']}–{info['end']}"
        marker=sc.timeline_markers.new(label,frame=info['start']);marker.camera=actual
    return out
windows=apertures()
cam('A • Action stage',(.63,-7.29,2.24),(-.738,-.18,1.00),44.)
cam('B • Reverse',(.87,7.85,2.54),(-.777,-.302,.993),47.)
cam('C • Three quarters',(-3.22,-5.93,2.27),(-.692,-.23,1.002),38.)
cam('D • Hand study',(1.72,-1.91,1.95),(.016,-.029,.694),68.)
cam('E • Plan',(-.722,-.435,7.12),(-.722,-.212,.516),35.)
def support():
    # Standalone inspection slab. Its top face follows the shared contact plane.
    surf=survey['plane'];x0=surf['xmin'];x1=surf['xmax'];y0=surf['ymin'];y1=surf['ymax']
    def z(x):return (x-surf['origin'][0])*.412+surf['origin'][2]
    verts=[(x,y,z(x) if up else .001) for up in (False,True) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    m=bpy.data.meshes.new('Slab   /   silhouette');m.from_pydata(verts,[],faces);m.update()
    o=obj('Slab   /   inspection support',m,stage)
    b=o.modifiers.new('Soft edge','BEVEL');b.width=.017;b.segments=3
    v=bpy.data.materials.new('Neutral stone   /   matte');v.use_nodes=True;v.diffuse_color=(.30,.269,.229,1.)
    p=v.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=v.diffuse_color;p.inputs['Roughness'].default_value=.83
    tex=v.node_tree.nodes.new('ShaderNodeTexNoise');tex.location=(-540,-170);tex.inputs['Scale'].default_value=106.;tex.inputs['Detail'].default_value=3.
    bump=v.node_tree.nodes.new('ShaderNodeBump');bump.location=(-270,-180);bump.inputs['Distance'].default_value=.006;bump.inputs['Strength'].default_value=.24
    v.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);v.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    m.materials.append(v)
support()
if (ART/'details.py').exists() and '--plain' not in args:
    import details
    details.build(shot,cast,rigs,timing,poses)
sc.camera=windows[2];sc.frame_set(3025)
bpy.context.view_layer.update()
for o in sc.objects:
    if o.type in ('LIGHT','CAMERA','ARMATURE','EMPTY'):o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type!='VIEW_3D':continue
    v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=10.
    v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
guide=bpy.data.texts.new('PIN   /   Read me')
guide.write("""Shots 62–65   /   Pin
2919–3131   •   3840 × 1608 active aperture   •   24000/1001 fps
Four timeline cameras run across one world and two full-body performances.
A through E are uncut inspection angles. To scrub an alternate view, unlink
the four camera assignments on a copy, or use an unlocked viewport.
To add a larger set, link '01   /   Pressure' at identity. The supporting
slope is z=.55+.412(x−.372). The green left hand, mask, right glove and
underside brace use individual baked FK and digital keys: moving either
actor changes the contact. No external picture or movie plates. Positions
outside the recorded frusta, physical depth and occlusions are interpreted.
""")
destination=BASE/'Pin.blend' if '--final' in args else TMP/('approved.blend' if '--approved' in args else 'review.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
print('PUBLISHED',destination,destination.stat().st_size,flush=True)
