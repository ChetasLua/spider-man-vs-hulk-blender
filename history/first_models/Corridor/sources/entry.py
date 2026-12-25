"""Corridor / alternate opening camera clearance. Does not overwrite Corridor.blend."""
import bpy
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).name=='Corridor.blend'
s=bpy.context.scene;previous=s.frame_current
s.frame_set(623);bpy.context.view_layer.update()
cam=s.camera
assert cam.name.startswith("12 •")
delta=cam.matrix_world.to_quaternion()@Vector((.058,0.,.082))
cam.location+=delta
cam.keyframe_insert(data_path="location",frame=623)
s.frame_set(623);bpy.context.view_layer.update()
print('ENTRY ADJUSTMENT',cam.location[:],delta[:],flush=True)
cam["Opening clearance"]="Retime near-body wipe at f623 only. Camera adjusted to clear the suit."
s.frame_set(previous)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Corridor_Entry.blend'),compress=True)
