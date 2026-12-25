import bpy,sys,json,math,os
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as uv
def compact(v):return [round(w,2) for w in v]
for take,fs in {'Catch':[1163],'Tether':[2546],'Aftershock':[2814,2862],'Arrival':[1912],'Gravity':[2195,2278,2306,2317],'Collapse':[2058,2100,2161]}.items():
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('studio/Remaster/'+take+'.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    for f in fs:
        s.frame_set(f);c=s.camera
        print('S',f,c.name[:2],compact(c.location),compact(c.matrix_world.to_quaternion()@Vector((0,0,-1))),compact(c.matrix_world.to_quaternion()@Vector((0,1,0))),round(c.data.lens,2),flush=True)
        for r in s.objects:
            if r.type=='ARMATURE' and len(r.pose.bones)==49:
                def at(n):return r.matrix_world @ r.pose.bones[n].head
                print('C',r.name[:14],*(compact(at(n)) for n in ['Pelvis','Head','Hand.R','Hand.L']),compact((r.matrix_world@r.pose.bones['Head'].matrix).to_quaternion()@Vector((0,0,1))),flush=True)
    print('E',[(o.name,o.type) for o in s.objects if 'web' in o.name.lower()][:8],flush=True)
