"""Run inside the sibling Standoff scene to link the room in world coordinates.
Example: blender -b ../Standoff/Standoff.blend -P Source/link_into_standoff.py
This never saves the open scene; use Save As from the UI to keep a local assembly.
"""
from pathlib import Path
import bpy
ROOM='03   /   Penthouse'
SOUNDSTAGE=('03   /   Neutral soundstage','04   /   Window key • edge • fill')
FOCAL='F • Source aperture'
def link_room(path=None):
 scene=bpy.context.scene;scene.frame_set(85)
 if FOCAL not in scene.objects:raise RuntimeError('Open Standoff.blend before linking the Window room.')
 if path is None:
  path=Path(bpy.data.filepath).resolve().parent.parent/'Window'/'Window.blend'
  if not path.is_file():path=Path(__file__).resolve().parents[1]/'Window.blend'
 path=Path(path).resolve()
 if not path.exists():raise FileNotFoundError(path)
 if ROOM not in scene.collection.children:
  with bpy.data.libraries.load(str(path),link=True,relative=True) as (src,dst):
   if ROOM not in src.collections:raise KeyError(ROOM)
   dst.collections=[ROOM]
  scene.collection.children.link(dst.collections[0])
 for layer in scene.view_layers:
  for name in SOUNDSTAGE:
   stage=layer.layer_collection.children.get(name)
   if stage is not None:stage.exclude=True
 scene.camera=scene.objects[FOCAL]
 scene.render.engine='CYCLES';scene.render.film_transparent=False
 scene.render.resolution_x=3840;scene.render.resolution_y=1608;scene.render.resolution_percentage=100
 scene.render.fps=24;scene.render.fps_base=1.001
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=-.14
 scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2
 scene.cycles.transparent_max_bounces=7;scene.cycles.volume_bounces=0
 scene.cycles.sample_clamp_indirect=3.;scene.cycles.volume_step_rate=1.2
 scene.render.threads_mode='FIXED';scene.render.threads=3
 bpy.context.view_layer.update()
 print('Linked',len(scene.collection.children[ROOM].all_objects),'room objects with',scene.camera.name,'at frame',scene.frame_current)
 return scene.collection.children[ROOM]
if __name__=='__main__':link_room()
