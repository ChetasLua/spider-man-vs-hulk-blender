"""Read-only floor check using the deformed common skin. Group extrema are in world metres."""
import bpy,numpy as np,sys
from pathlib import Path
s=bpy.context.scene;skin=next(o for o in s.objects if 'Seamless athletic form' in o.name)
for o in list(s.objects):
 if o.type=='ARMATURE':o.hide_set(False)
 if o.type=='MESH' and o!=skin:o.hide_set(True)
for md in list(skin.modifiers):
 if md.type not in ('ARMATURE','NODES'):md.show_viewport=False
names=[g.name for g in skin.vertex_groups]
groups=np.asarray([names[max(v.groups,key=lambda q:q.weight).group].split('.')[0]+'_'+names[max(v.groups,key=lambda q:q.weight).group].split('.')[-1] if v.groups else 'None' for v in skin.data.vertices])
parts=['Head','Pelvis','Spine','Chest','Foot_L','Foot_R','Shin_L','Shin_R','Thigh_L','Thigh_R','Hand_L','Forearm_L','UpperArm_L','Hand_R','Forearm_R','UpperArm_R','Middle_L']
idx={part:np.flatnonzero(np.char.startswith(groups,part)) for part in parts}
print('PARTS',list(zip(parts,map(len,idx.values()))))
for f in [942,946,948,950,953,955,960,976,979,982,985,989,991,997,1010,1034]:
 s.frame_set(f);deps=bpy.context.evaluated_depsgraph_get();o=skin.evaluated_get(deps);me=o.data
 assert len(me.vertices)==len(groups)
 p=np.empty(len(groups)*3,np.float32);me.vertices.foreach_get('co',p)
 a=p.reshape(-1,3)*1.075
 print(f,'z mm',*[(int(1000*np.min(a[j,2]))) if len(j)>0 else -999 for j in idx.values()], 'total below',np.count_nonzero(a[:,2]<-.001),flush=True)

