import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from bpy_extras.object_utils import world_to_camera_view
s=openfile(Path('studio/Remaster/Pressure.blend'));s.frame_set(2933);bpy.context.view_layer.update()
cam=s.camera
def r(p):return [round(v,3) for v in p]
print('LENS',cam.name,r(cam.matrix_world.translation),r(cam.matrix_world.to_quaternion() @ bpy.mathutils.Vector((0,0,-1))) if False else r(cam.matrix_world.col[2][:3]),cam.data.lens,cam.data.clip_end)
for o in s.objects:
    if o.type=='ARMATURE':print('CAST',o.name,r(o.matrix_world.translation))
    if o.type=='LIGHT':print('RIG',o.name,r(o.matrix_world.translation),o.data.type,round(o.data.energy,4),r(o.data.color))
print('SET',[(o.name,len(o.data.vertices),r(o.matrix_world.translation),r(o.dimensions)) for o in s.objects if o.type=='MESH' and o.dimensions.length>35][:14])
print('WORLD',[(n.name,round(n.inputs['Strength'].default_value,2)) for n in s.world.node_tree.nodes if n.type=='BACKGROUND'])
print('CUES',[(m.frame,m.name,m.camera.name) for m in s.timeline_markers if m.camera][:5])
for x in (.22,.45,.65,.8):
    for y in (.16,.52,.82):
        c=cam.data.view_frame(scene=s);d=cam.matrix_world.to_quaternion()@c[2].lerp(c[1],x).lerp(c[3].lerp(c[0],x),y).normalized()
        j,v,n,t,o,m=s.ray_cast(bpy.context.evaluated_depsgraph_get(),cam.matrix_world.translation,d,distance=400.)
        if j:print('INTERSECT',x,y,o.name,r(v))
