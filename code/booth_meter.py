import sys,bpy,math
from pathlib import Path
sys.path.insert(0,str(Path('code').resolve()));from lab import openfile
from mathutils import Vector
s=openfile(Path('studio/Stages/FirstStrike.blend'))
for f in (239,289,325,363,386,395,403,410,450):
 s.frame_set(f);bpy.context.view_layer.update();M=s.camera.matrix_world.inverted()
 for o in s.objects:
  if f==289 and o.type=='MESH' and any(t in o.name for t in ('drum','silk practical','North • distorted linen')):
   print('ITEM',o.name,o.hide_render,[m.name for m in o.data.materials])
   for i,m in enumerate(o.data.materials):
    inds=set(j for p in o.data.polygons if p.material_index==i for j in p.vertices);q=[o.matrix_world@o.data.vertices[j].co for j in inds];c=[M@p for p in q]
    print(m.name,len(inds),[[tuple(round(fn(row),3) for row in zip(*points)) for fn in (min,max)] for points in (q,c)] if q else '-')
  if 'RIG • Hulk' in o.name and o.type=='ARMATURE':
   ps=[o.matrix_world@o.pose.bones[b].head for b in ('Chest','UpperArm.R','UpperArm.L','Head')]
   print('POSE',f,[tuple(round(k,3) for k in v) for v in ps],[tuple(round(k,3) for k in M@v) for v in ps])
