"""Small isolated review exposures only. Does not resave the scene."""
from pathlib import Path
import bpy,sys
root=Path(__file__).resolve().parent/'proof';root.mkdir(exist_ok=True)
opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
frames=[int(a) for a in opts if a.isdigit()] or [3134,3143,3169,3186]
scene=bpy.context.scene
scene.render.resolution_percentage=25;scene.cycles.samples=4
scene.render.threads_mode='FIXED';scene.render.threads=3;scene.cycles.device='CPU'
physical='--physical' in opts
if physical:bpy.data.objects['LOOK | Optical pigment']['pigment']=0.;bpy.data.objects['LOOK | Optical pigment'].update_tag()
for f in frames:
    assert scene.frame_start<=f<=scene.frame_end
    scene.frame_set(f)
    scene.render.filepath=str(root/('%d%s.png'%(f,'_physical' if physical else '')))
    bpy.ops.render.render(write_still=True)
    print("PROOF",f,flush=True)
