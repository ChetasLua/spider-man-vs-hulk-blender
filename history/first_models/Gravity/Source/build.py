"""Reassemble Gravity in Blender 4.5 from the registered stunt poses, locations and lighting."""
from pathlib import Path
import bpy,sys,json,argparse,time
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'Source'))
import flight as ft, heights as ht, shock
p=argparse.ArgumentParser()
p.add_argument('--preview',type=int,default=0)
p.add_argument('--samples',type=int,default=4)
p.add_argument('--frames',type=int,nargs='+',default=[2309,2312,2196,2246,2287,2330])
p.add_argument('--skip-save',action='store_true')
p.add_argument('--name',default='Assembly')
p.add_argument('--no-fx',action='store_true')
p.add_argument('--blur',type=float,default=0.)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
t=time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='45 – 48   /   Gravity'
s.frame_start=ft.first;s.frame_end=ft.last
r=s.render;r.engine='CYCLES';r.resolution_x=3840;r.resolution_y=1608;r.resolution_percentage=100
r.fps=24;r.fps_base=1.001;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8';r.image_settings.compression=18
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.14
cy=s.cycles;cy.samples=32;cy.preview_samples=12;cy.use_denoising=True;cy.max_bounces=4
cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.volume_bounces=0;cy.transparent_max_bounces=6
cy.use_adaptive_sampling=True;cy.adaptive_threshold=.024;cy.sample_clamp_indirect=4.
r.use_motion_blur=True;r.motion_blur_shutter=.295
r.filepath='//Review/Gravity-'
s.frame_set(2309)
cams=ft.col('00   /   Apertures',s.collection);ft.camera(s,cams)
stage=ft.col('01   /   Company',s.collection)
rigs,socket,ctrl=ft.actors(s,stage)
ht.materials();ht.world(s)
master=ft.col('02   /   Set changes',s.collection)
for n in ft.ranges:
    loc=ht.location(n,master)
    if n in (45,47):ht.overcast(n,loc)
    if n==46:ht.asphalt(loc);ht.canopy(loc)
    if n==48:ht.horizon(loc);ht.islands(loc)
    print('SET',n,len(loc.objects),round(time.monotonic()-t,1),flush=True)
ht.atmosphere()
daylight=ft.col('03   /   Daylight',s.collection)
ht.light(daylight,'Key   /   breaking clouds','SUN',(-12.,-8.,17.3),2.42,(1.,.894,.767),11.3,(0.,0.,0.))
ht.light(daylight,'Fill   /   eastern sky','SUN',(11.,-19.,-3.4),.372,(.426,.693,1.),46.,(0.,0.,0.))
if not a.no_fx:
    shock.webbing(ft.col('04   /   Arrest wires',s.collection))
    shock.broken(ft.col('05   /   Impact fragments',s.collection))
    shock.discharge(ft.col('06   /   Discharge',s.collection))
s.use_nodes=True
g=s.node_tree;g.nodes.clear()
raw=g.nodes.new('CompositorNodeRLayers');raw.location=(-340,40)
glare=g.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='HIGH';glare.location=(-70,40)
for k,v in [('Threshold',2.26),('Strength',.86),('Size',.451),('Smoothness',.46)]:
    if k in glare.inputs:glare.inputs[k].default_value=v
fin=g.nodes.new('CompositorNodeComposite');fin.location=(300,40)
g.links.new(raw.outputs['Image'],glare.inputs['Image']);g.links.new(glare.outputs['Image'],fin.inputs['Image'])
s.frame_set(2309);bpy.context.view_layer.update()
# One exposure per view; cut between values rather than interpolating at the edit.
for f,ev in [(2188,-.34),(2228,-.32),(2292,-.14),(2311,-.19)]:
    s.view_settings.exposure=ev;s.view_settings.keyframe_insert('exposure',frame=f)
for fc in s.animation_data.action.fcurves:
    for q in fc.keyframe_points:q.interpolation='CONSTANT'
s.frame_set(2309);bpy.context.view_layer.update()
s['About']='4 action cuts • registered in 3D, physical architecture, mesh actors and hand rig. No photographs or movie planes.'
s['Ranges']='2188–2227   /   2228–2291   /   2292–2310   /   2311–2341'
s['Registration']='24/1.001 • 3840 × 1608 • use camera markers for cuts. Stage instances are displayed only in the relevant shot.'
s['Control']='Select one of the two 49-bone armatures, enter Pose Mode. Every limb is keyed in 3D. The mounted wrist device follows Spider-Man’s right hand.'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type!='VIEW_3D':continue
        v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
        v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.light='STUDIO';v.shading.show_cavity=True
        v.shading.cavity_type='WORLD';v.clip_end=900.
bpy.context.preferences.filepaths.save_version=0
stats={'meshes':len(bpy.data.meshes),'vertices':sum(len(me.vertices) for me in bpy.data.meshes),'curves':len(bpy.data.curves),'materials':len(bpy.data.materials),'lights':len(bpy.data.lights),'images':[i.name for i in bpy.data.images if i.source in ('FILE','MOVIE','SEQUENCE')],'linked_datablocks':[o.name for o in bpy.data.objects if o.library],'armatures':{o.name:len(o.pose.bones) for o in rigs},'points':sum(len(f.keyframe_points) for act in bpy.data.actions for f in act.fcurves)}
print('BATCH',stats,flush=True)
(base/'Review').mkdir(parents=True,exist_ok=True)
if not a.skip_save:
    (base/'Review'/'Gravity-audit.json').write_text(json.dumps(stats,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'Gravity.blend'),compress=True)
if a.preview:
    r.resolution_percentage=a.preview;cy.samples=a.samples;r.use_persistent_data=True
    r.use_motion_blur=a.blur>0
    if a.blur>0:r.motion_blur_shutter=a.blur
    out=base/'Review'/a.name;out.mkdir(exist_ok=True,parents=True)
    for n in a.frames:
        s.frame_set(n);bpy.context.view_layer.update()
        print('RECORD',n,s.camera.name,list(s.camera.location),round(time.monotonic()-t,2),flush=True)
        r.filepath=str(out/f'{n:04d}.png')
        bpy.ops.render.render(write_still=True)

