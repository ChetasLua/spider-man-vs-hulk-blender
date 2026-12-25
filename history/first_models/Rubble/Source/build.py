"""S59 + 61, 62–65. One physical set; the insert coverage uses a closer broken edge."""
import sys,bpy,argparse,json,time
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'Source'))
import yard as y
p=argparse.ArgumentParser()
p.add_argument('--cornered',action='store_true')
p.add_argument('--cast',type=Path)
p.add_argument('--group')
p.add_argument('--frames',type=int,nargs='+')
p.add_argument('--preview',type=int,default=0)
p.add_argument('--samples',type=int,default=4)
p.add_argument('--name',default='assembly')
p.add_argument('--no-fx',action='store_true')
p.add_argument('--no-blur',action='store_true')
p.add_argument('--debug',action='store_true')
p.add_argument('--skip-save',action='store_true')
p.add_argument('--skip-stunts',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
early=a.cornered
shots=[59,61] if early else [62,63,64,65]
title='Aftershock' if early else 'Pressure'
frames=a.frames or [y.D[n]['hero'] for n in shots]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='59 + 61   /   Impact' if early else '62 – 65   /   Pin'
s.frame_start=y.D[shots[0]]['start'];s.frame_end=y.D[shots[-1]]['end']
s.frame_set(frames[0])
r=s.render;r.engine='CYCLES';r.resolution_x=3840;r.resolution_y=1608;r.resolution_percentage=100
r.fps=24;r.fps_base=1.001;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8';r.image_settings.compression=16
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.176
cy=s.cycles;cy.samples=36;cy.preview_samples=10;cy.use_denoising=True;cy.max_bounces=5
cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.volume_bounces=0;cy.transparent_max_bounces=6
cy.use_adaptive_sampling=True;cy.adaptive_threshold=.024;cy.sample_clamp_indirect=4.
r.use_motion_blur=True;r.motion_blur_shutter=.327
r.filepath='//Review/'+title+'-'
s.world=bpy.data.worlds.new('A break in the weather');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.133,.203,.271,1);bg.inputs[1].default_value=.334
y.materials();root=y.visibility_gate(s,shots,early,not a.no_fx)
if not a.skip_stunts:
    import rush
    rush.action(root,early)
if a.cast:
    path=a.cast.resolve()
    with bpy.data.libraries.load(str(path),link=True,relative=False) as (src,dst):
        name=a.group or ('01   /   Cornered • performers' if early else '01   /   Pressure');assert name in src.collections,src.collections
        dst.collections=[name]
    for collection in dst.collections:
        s.collection.children.link(collection)
        collection.library.filepath=bpy.path.relpath(str(path),start=str(base))
else:title+='-Set'
s.use_nodes=True
g=s.node_tree;g.nodes.clear()
raw=g.nodes.new('CompositorNodeRLayers');raw.location=(-340,40)
glare=g.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='HIGH';glare.location=(-70,40)
for k,v in [('Threshold',2.417),('Strength',.741),('Size',.446),('Smoothness',.367)]:
    if k in glare.inputs:glare.inputs[k].default_value=v
fin=g.nodes.new('CompositorNodeComposite');fin.location=(300,40)
g.links.new(raw.outputs['Image'],glare.inputs['Image']);g.links.new(glare.outputs['Image'],fin.inputs['Image'])
s.frame_set(frames[0]);bpy.context.view_layer.update()
s['Set']='Penthouse / west breach. The supine contact plane is z=.55+.412(x−.372), world Z up.'
s['Shot list']='2806–2828, 2849–2918 / S60 is a separate setup and is not part of this assembly.' if early else '2919–2954, 2955–3012, 3013–3059, 3060–3131'
if early:
    s.timeline_markers.new('S60   /   lift · separate setup',frame=2829)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type!='VIEW_3D':continue
        v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
        v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.light='STUDIO';v.shading.show_cavity=True
        v.shading.cavity_type='WORLD';v.clip_end=400.
bpy.context.preferences.filepaths.save_version=0
stats={'meshes':len(bpy.data.meshes),'vertices':sum(len(me.vertices) for me in bpy.data.meshes),'curves':len(bpy.data.curves),'materials':len(bpy.data.materials),'lights':len(bpy.data.lights),'images':[i.name for i in bpy.data.images if i.source in ('FILE','MOVIE','SEQUENCE')],'libraries':[q.filepath for q in bpy.data.libraries]}
print('BATCH',stats,flush=True)
(base/'Review').mkdir(parents=True,exist_ok=True)
if not a.skip_save:
    (base/'Review'/(title+'-audit.json')).write_text(json.dumps(stats,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(base/(title+'.blend')),compress=True,relative_remap=False)
if a.debug:
    from mathutils import Vector
    for frame in frames:
        s.frame_set(frame);bpy.context.view_layer.update();cg=bpy.context.evaluated_depsgraph_get()
        cam=s.camera.evaluated_get(cg)
        m=cam.matrix_world;v=cam.data
        print('CAMERA',frame,tuple(m.translation),tuple(m.to_quaternion()@Vector((0,0,-1))),v.dof.focus_distance,v.dof.aperture_fstop,v.lens,v.shift_x,v.shift_y)
        for x in [-.4,0.,.4]:
            hit,pt,normal,face,obj,mat=s.ray_cast(cg,m.translation,m.to_quaternion()@Vector((x,0,-1)),distance=236.)
            print('RAY',hit,obj.name if obj else None,tuple(pt),(m.translation-pt).length)
if a.preview:
    r.resolution_percentage=a.preview;cy.samples=a.samples;r.use_persistent_data=True
    r.use_motion_blur=not a.no_blur
    out=base/'Review'/a.name;out.mkdir(exist_ok=True,parents=True)
    for frame in frames:
        s.frame_set(frame);bpy.context.view_layer.update()
        print('RECORD',frame,s.camera.name,flush=True)
        r.filepath=str(out/f'{frame:04d}.png')
        bpy.ops.render.render(write_still=True)

