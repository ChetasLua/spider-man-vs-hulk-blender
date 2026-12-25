import bpy,sys,os
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
p=Path("studio/Remaster/Gravity.blend").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
s=bpy.context.scene
def r(v):return tuple(round(e,3) for e in v)
for f in [2306,2309,2310,2325]:
    s.frame_set(f)
    bpy.context.view_layer.update()
    cam=s.camera;dg=bpy.context.evaluated_depsgraph_get()
    print("HERO",f,r(cam.matrix_world.translation))
    if f==2325:
        view=cam.data.view_frame(scene=s)
        for x,y in [(a,b) for a in (.46,.51,.56,.62,.65) for b in (.81,.88,.94)]:
            direction=cam.matrix_world.to_quaternion()@view[2].lerp(view[1],x).lerp(view[3].lerp(view[0],x),y).normalized()
            hit,co,n,i,o,m=s.ray_cast(dg,cam.matrix_world.translation,direction,distance=220.)
            if hit:print("HIT",x,y,o.name,r(co),r(o.matrix_world.translation))
    else:
        for ob in s.objects:
            if ob.type!='LIGHT' or ob.hide_render or ob.data.energy<.002:continue
            v=ob.evaluated_get(dg);p=v.matrix_world.translation
            if (cam.matrix_world.translation-p).length>36:continue
            print("POWER",v.name,round(v.data.energy,4),r(v.data.color),r(p),r(world_to_camera_view(s,cam,p)))
