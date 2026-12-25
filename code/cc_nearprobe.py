import bpy,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='studio/Stages/Burst.blend')
s=[x for x in bpy.data.scenes if x.get('Take ID')=='Burst'][0];bpy.context.window.scene=s
print('SCENES',[x.name for x in bpy.data.scenes],s.frame_start,s.frame_end,[(m.frame,m.camera.name if m.camera else None) for m in s.timeline_markers][:12])
for f in (616,618,619,620,621,622):
    s.frame_set(f);c=s.camera;dg=bpy.context.evaluated_depsgraph_get();M=c.matrix_world;o=M.translation;R=[]
    for x,y in ((0,0),(-.3,0),(.3,0),(.3,.12),(.15,-.1),(-.15,0)):
        d=(M.to_3x3()@Vector((x,y,-c.data.lens/36))).normalized();h=s.ray_cast(dg,o,d);R.append((round((h[1]-o).length,3),h[4].name[:34],round(h[2].dot(d),2)) if h[0] else None)
    print('F',f,c.name,round(c.data.clip_start,3),R)
