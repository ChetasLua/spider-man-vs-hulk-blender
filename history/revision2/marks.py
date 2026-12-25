import bpy,sys
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path('studio/Remaster/Lattice.blend').resolve()),load_ui=False,use_scripts=False)
s=bpy.context.scene
for o in s.objects:
 if o.name.startswith('GX | CONTROL'):
  print('CONTROL',o.name,list(o.keys()),(o.parent.name if o.parent else 'none'),o.parent_bone)
  for f in (1605,1630,1670,1737,1784,1850,1880):
   s.frame_set(f)
   print('SET',f,[round(v,4) for v in o.location],[round(v,4) for v in o.scale],[round(v,4) for v in o.rotation_quaternion],[(k,round(o[k],2)) for k in ('charge','grip','panel','jaw','deploy') if k in o])
 if o.type=='MESH' and ('skyline' in o.name.lower() or 'park' in o.name.lower()):print('ROOF',o.name,tuple(round(j,2) for j in o.dimensions))
for m in bpy.data.materials:
 if m.name.startswith('GX'):print('METAL',m.name)
