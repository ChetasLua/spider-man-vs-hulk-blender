"""Append Regency intact at 925, or the breached set + instrument held at 975.
No visibility drivers need to be kept. Optional scene helper for S19/21.
"""
from pathlib import Path
import bpy
from mathutils import Matrix
def frozen(scene,parent=None,frame=975,gx=False,path=None):
 path=Path(path or Path(__file__).resolve().parents[1]/'Regency.blend')
 with bpy.data.libraries.load(str(path),link=False) as (src,dst):
  dst.collections=[next(a for a in src.collections if 'Lift chamber' in a and 'Geometry' in a)]
  if gx:dst.collections.append(next(a for a in src.collections if 'Floor instrument' in a))
 room=dst.collections[0];room.name='Regency    /    Held at %d'%frame
 (parent or scene.collection).children.link(room)
 if gx:room.children.link(dst.collections[1])
 prev=scene.frame_current;scene.frame_set(frame);bpy.context.view_layer.update()
 hide=[];nodes=set();targets=set();ldat=set()
 for o in list(room.all_objects):
  if o.hide_render:hide.append(o);continue
  if o.type=='LIGHT':ldat.add(o.data)
  if o.type in ['MESH','CURVE']:
   for m in o.data.materials:
    if m and m.use_nodes:nodes.add(m.node_tree)
  targets.add(o)
 for o in hide:bpy.data.objects.remove(o,do_unlink=True)
 for data in list(nodes)+list(ldat)+list(targets):
  if data.animation_data and data.animation_data.action:data.animation_data.action=None
 scene.frame_set(prev);bpy.context.view_layer.update()
 assert not any(o.hide_render for o in room.all_objects)
 return room
if __name__=='__main__':
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.frame_set(1021)
 room=frozen(s,frame=975,gx=True);s.frame_set(1150)
 print('VERIFIED',room.name,len(room.all_objects),[o.name for o in room.all_objects if o.type=='EMPTY'])
 bpy.data.orphans_purge(do_recursive=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parents[1]/'scratch/Regency975.blend'),compress=True,relative_remap=True)

