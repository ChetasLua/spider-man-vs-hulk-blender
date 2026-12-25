import bpy,sys
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path('studio/Remaster/Catch.blend').resolve()),load_ui=False,use_scripts=False)
s=bpy.context.scene
def rd(x):return [round(float(v),3) for v in x]
for o in s.objects:
 if o.name.startswith(('GX | CONTROL','GX | WRIST AXES','GX | Socket')):
  print('CONTROL',o.name,[(k,o[k]) for k in o.keys() if k in ('grip','deploy','jaw','panel','charge')],[(c.name,c.type) for c in o.constraints])
  if o.animation_data:print('CURVES',sorted(set(c.data_path for c in (o.animation_data.action.fcurves if o.animation_data.action else []))),[c.data_path for c in o.animation_data.drivers])
for f in [1151,1152,1153,1154,1155,1156,1157,1159,1164]:
 s.frame_set(f)
 R=s.objects['RIG • Spider-Man'];a=R.matrix_world@R.pose.bones['Hand.R'].matrix
 w=s.objects['GX | CONTROL'];q=w.matrix_world
 print(f,'W',rd(a.translation),'C',rd(q.translation),'D',rd((a.inverted()@q).translation),'X',rd(q.to_3x3().col[0]),[round(w.get(k,-1),2) for k in ('grip','deploy','jaw','panel','charge')])
 if f<1156:
  ob=s.objects['Trailing pickup   /  0']
  t=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
  P=[ob.matrix_world@v.co for v in t.data.vertices]
  print('silk',f,'wrist',rd(P[0]-a.translation),rd(P[-1]-a.translation),'to prop',rd(P[-1]-q.translation),'key',[(k.name,round(k.value,3)) for k in ob.data.shape_keys.key_blocks if k.value>.0001])
 else:print('offset',rd(w.location),'axis',rd(q.to_3x3().col[1]),rd(q.to_3x3().col[2]))
for m in bpy.data.materials:
 if 'Stairwell' in m.name or 'Optical grille' in m.name:print(m.name,[(n.type,[(p.name,round(p.default_value,4)) for p in n.inputs if p.type=='VALUE' and (p.name=='Strength' or 'Emission' in p.name)]) for n in m.node_tree.nodes if n.type in ('EMISSION','BSDF_PRINCIPLED')])
