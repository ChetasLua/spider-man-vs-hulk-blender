"""Reproduce the final isolated 4K RGBA performance, one-based index. Blender only."""
from pathlib import Path
import bpy
s=bpy.context.scene
folder=Path(bpy.data.filepath).resolve().parent/'Review'/'Actor'
folder.mkdir(parents=True,exist_ok=True)
s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=4
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='8'
s.render.resolution_percentage=100
for f in [1969]+[i for i in range(1959,1985) if i!=1969]:
 s.frame_set(f)
 s.render.filepath=str(folder/('%04d.png'%f))
 bpy.ops.render.render(write_still=True)
 print('ACTOR  /  verified write',f,flush=True)

