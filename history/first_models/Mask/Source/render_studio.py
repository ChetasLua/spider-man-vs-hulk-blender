"""Blender-native physical lookdev and kaolin study renders. Camera paint switched off for both."""
import bpy,os,sys
from pathlib import Path
root=Path(bpy.data.filepath).resolve().parent
quick='quick' in sys.argv
folder=root/('study' if quick else 'Review');folder.mkdir(exist_ok=True)
stage=bpy.data.objects['CTRL  /  stage']
stage['Sensor']=0.;stage.update_tag()
for letter,name in [('B','Studio'),('C','Clay')]:
 scene=next(s for s in bpy.data.scenes if s.name.startswith(letter))
 scene.frame_set(1969);scene.cycles.device='CPU';scene.render.threads_mode='FIXED';scene.render.threads=4
 scene.render.filepath=str(folder/(name+'.png'))
 if quick:
  scene.render.resolution_percentage=50;scene.cycles.samples=4
 bpy.ops.render.render(write_still=True,scene=scene.name)

