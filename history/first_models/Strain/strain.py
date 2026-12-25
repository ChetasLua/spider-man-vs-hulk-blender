"""Assemble STRAIN from physical companion assets; playback requires only Blender."""
import bpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
from stage import *
import cowl,perform
opt=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test='--test' in opt
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='STRAIN   /   S56'
camera(sc)
mask,head,hinge=cowl.setup(sc)
rig,body=perform.acting(sc)
look=finish.slider(col(sc,'08   /   Finish   •   pigment'))
if '--physical' not in opt:
    cowl.register(sc,mask,look)
    perform.register(sc,body,look)
if '--quick' in opt:
    c=col(sc,'09 | Provisional illumination')
    g.world(sc,(.039,.061,.091),.3)
    g.area('Top',c,(-.47,.641,.633),(.012,1.17,.018),16.,.46,(.919,.931,.997),.32)
    g.area('Glow',c,(-.38,.481,-.161),(.012,1.17,.018),8.,.46,(.119,.753,.911))
else:
    import debris,clamp
    rubble=debris.build(sc)
    if '--physical' not in opt:debris.register(sc,rubble,look)
    clamp.setup(sc)
sc.frame_set(2737)
if not test:
    if (D/'README.md').exists():bpy.data.texts.new('START HERE').write((D/'README.md').read_text())
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='BOTH';v.region_3d.view_camera_zoom=7.1
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'Strain.blend'),compress=True)
else:
    sc.render.resolution_percentage=25 if '--wide' in opt else 17
    sc.cycles.samples=2
    if '--sharp' in opt:sc.render.use_motion_blur=False
    for s in opt:
        if s.isdigit():
            sc.frame_set(int(s));sc.render.filepath=str(D/'build'/('c'+s+'.png'))
            bpy.ops.render.render(write_still=True)
            print('PROOF',s,flush=True)

