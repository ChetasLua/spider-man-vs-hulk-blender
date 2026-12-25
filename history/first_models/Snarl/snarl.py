"""Native S66 performance. Open Snarl.blend directly for playback."""
import bpy,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *
import rafters
options=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test='--test' in options
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.name='SNARL   /   S66'
camera(sc)
actor,base=giant(sc)
bay=rafters.build(sc)
rafters.lights(sc)
look=rafters.register(sc,actor,bay)
sc.frame_set(3143)
if not test:
    if (H/'README.md').exists():bpy.data.texts.new('START HERE').write((H/'README.md').read_text())
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA'
            v.shading.type='SOLID';v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True;v.shading.cavity_type='BOTH';v.region_3d.view_camera_zoom=7.1
    bpy.ops.wm.save_as_mainfile(filepath=str(H/'Snarl.blend'),compress=True)
else:
    sc.render.resolution_percentage=25 if '--wide' in options else 17
    sc.cycles.samples=2
    if '--sharp' in options:sc.render.use_motion_blur=False
    for s in options:
        if s.startswith(('x','p')) and s[1:].isdigit():f=int(s[1:]);look['pigment']=.0
        elif s.isdigit():f=int(s);look['pigment']=1.
        else:continue
        look.update_tag();sc.frame_set(f);sc.render.filepath=str(H/'build'/('c'+s+'.png'))
        bpy.ops.render.render(write_still=True)
        print('PROOF',s,flush=True)

