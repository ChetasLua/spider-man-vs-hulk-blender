"""Assemble the pressure sequence using the project's own native companion libraries."""
import bpy,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))
from cue import *
import forge as g
import tendon,device,air
options=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test='--test' in options;draft='--draft' in options
if draft and not test:raise ValueError('--draft is for tests only')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.name='PRESSURE   /   S57–58'
g.setup(scene,(3840,2160),18,test,-.705,True)
scene.render.filepath='//frames/Pressure_'
scene.render.use_motion_blur=not test or '--blur' in options
scene.render.motion_blur_shutter=.397
for fr,stop in [(2747,.341),(2765,.369),(2775,.229),(2777,.13),(2778,.001),(2779,.001),(2780,.277),(2784,.491),(2788,.622),(2791,.315),(2794,.24),(2799,.585),(2805,.418)]:
    scene.render.motion_blur_shutter=stop
    scene.render.keyframe_insert(data_path='motion_blur_shutter',frame=fr)
scene.frame_start=2747;scene.frame_end=2805
cameras(scene)
mount,ctrl,module=device.grip(scene)
tendon.build(col(scene,'02   /   Pressure hand   •   anatomical lofts'))
if not draft:
    import actors
    large=actors.giant(scene)
    small=actors.wearer(scene)
    if '--physical' not in options:
        import pigment
        pigment.apply(scene,large,small)
air.rig(scene)
if '--test-no-fx' not in options:
    import breach
    breach.effects(scene)
air.post(scene)
scene.frame_set(2778)
if not test:
    if (ROOT/'README.md').exists():bpy.data.texts.new('START HERE').write((ROOT/'README.md').read_text())
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='BOTH';v.region_3d.view_camera_zoom=7.1
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Crush.blend'),compress=True)
if test:
    if '--save-draft' in options:bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'build'/'review.blend'),compress=True)
    for item in options:
        if item.isdigit():
            f=int(item)
            out=ROOT/'build'/('c%d.png'%f)
            scene.frame_set(f);scene.render.filepath=str(out)
            scene.render.resolution_percentage=25 if '--wide' in options else 17
            bpy.ops.render.render(write_still=True,scene=scene.name)
            print('RENDERED',f,flush=True)

