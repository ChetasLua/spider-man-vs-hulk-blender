import sys,os,bpy,math,json
from pathlib import Path
sys.path.insert(0,str(Path("code").resolve()))
from lab import openfile
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as nt
s=openfile(Path("studio/Stages/Inversion.blend"))
dg=bpy.context.evaluated_depsgraph_get()
def v(p):return [round(n,3) for n in p]

o=next(o for o in s.objects if 'transmitter' in o.name.lower())
from collections import Counter
print('OBJECT',o.name,len(o.data.vertices),[v(u.co) for u in o.data.vertices[:9]],o.rotation_mode,[m.name for m in o.data.materials],v(o.scale),[v(c) for c in o.bound_box])
for m in o.data.materials:
    z=[p for p in o.data.polygons if p.material_index==o.data.materials.find(m.name)]
    c=sum((t.center for t in z),Vector())/max(1,len(z))
    print('PART',m.name,len(z),v(c))
for f in [1392,1402,1416,1427,1458,1466,1481,1492,1502,1510]:
    s.frame_set(f);bpy.context.view_layer.update();v0=o.matrix_world.translation;cm=s.camera.matrix_world
    print(f,o.hide_render,v(v0),v(o.scale),v(cm.inverted()@v0),v(o.matrix_world.inverted()@cm.translation),v(o.dimensions))
for o in s.objects:
    if 'H  /  Face' in o.name:
        keys=o.data.shape_keys
        if keys:print('HKEYS',[(k.name,round(k.value,3)) for k in keys.key_blocks if any(t in k.name.lower() for t in ['rage','chin','oral','yell','mouth','jaw','shout','lip','roar','snarl'])])
