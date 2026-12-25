"""Reopen verification. Compare the actual evaluated rig at every used frame to the offline fit."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
data=np.load(SRC/'performance.npz');meta=json.loads((SRC/'performance.json').read_text())
s=bpy.context.scene;r=s.render
live='--publish' in sys.argv
log=[]
def report(*parts):
 line=' '.join(map(str,parts));log.append(line);print(line,flush=True)
report('CORNERED   /   Reopen audit',bpy.app.version_string)
report('File:',Path(bpy.data.filepath).name)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,1608,100)
assert abs(r.fps/r.fps_base-24000/1001)<.0001
assert not bpy.data.libraries and not bpy.data.movieclips
assert not s.use_nodes and not (s.sequence_editor and len(s.sequence_editor.strips_all))
assert all(i.packed_file and i.source=='FILE' for i in bpy.data.images)
assert all(n.type!='TEX_COORD' or not n.outputs['Window'].is_linked for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes)
root=bpy.data.collections['01   /   Cornered • performers']
assert len([o for o in root.all_objects if o.type=='ARMATURE'])==2
assert not [o for o in root.all_objects if o.type not in ('ARMATURE','MESH','EMPTY')]
rigs=[next(o for o in root.all_objects if o.type=='ARMATURE' and o.name.startswith(key)) for key in ['S   CTRL','H   CTRL']]
mesh=[o for o in root.all_objects if o.type=='MESH']
assert len(mesh)>=50
report('Link:',root.name)
report('Gate: 3840 × 1608 | 24000/1001 | tracked optical cameras:',sum(o.type=='CAMERA' for o in s.objects))
report('Actors:',len(mesh),'meshes,',sum(len(o.data.vertices) for o in mesh),'control vertices,',sum(len(o.data.polygons) for o in mesh),'faces')
report('Mobilized surfaces:',sum(o.data.shape_keys is not None and o.data.shape_keys.animation_data is not None for o in mesh),'shape-key actions')
for i,rig in enumerate(rigs):
 report(rig.name,len(rig.pose.bones),'bones,',len(rig.animation_data.action.fcurves),'FK channels')
 assert len(rig.pose.bones)==49
 rig.hide_set(False)
for im in bpy.data.images:
 report('Static packed surface data:',im.name,tuple(im.size))
paths=[(m.name,d.data_path) for m in bpy.data.materials if m.use_nodes and m.node_tree.animation_data for d in m.node_tree.animation_data.drivers if not d.driver.is_valid]
report('Invalid material drivers:',len(paths));assert not paths,paths
for o in mesh:o.hide_set(True)
bpy.context.view_layer.update()
inv=[[rig.data.bones[name].matrix_local.inverted_safe() for name in meta['bones'][i]] for i,rig in enumerate(rigs)]
peak=0.;pixel=0.;guard=[0.,0.]
for j,fr in enumerate(data['frames']):
 f=int(fr);s.frame_set(f)
 deps=bpy.context.evaluated_depsgraph_get()
 for i,rig in enumerate(rigs):
  cur=rig.evaluated_get(deps)
  mats=np.stack([np.asarray(cur.pose.bones[name].matrix@inv[i][k]) for k,name in enumerate(meta['bones'][i])]);target=data['actor%d'%i][j]
  peak=max(peak,float(np.max(abs(mats-target))))
 cam=s.camera.evaluated_get(deps)
 assert cam.name.startswith('S59' if f<=2828 else 'S61'),(f,cam.name)
 info=meta['cast'][0]['frames'][j]
 assert info['frame']==f
 for key in ['skull','neck','shoulder.L','wrist.L','wrist.R']:
  p=world_to_camera_view(s,cam,Vector(info['world'][key]))
  uv=np.array([960*p.x,402*(1-p.y)])
  pixel=max(pixel,float(np.linalg.norm(uv-info['active'][key])))
report('Source frames:',len(data['frames']),'| 2806–2828 and 2849–2918. 2829–2848 is a separate reverse.')
report('Evaluated bone matrices:',98*len(data['frames']),'| max coefficient residual %.9g'%peak)
report('Maximum active-gate discrepancy across 465 camera probes: %.6f px (960 × 402)'%pixel)
assert peak<.00015 and pixel<.04,(peak,pixel)
report('No movies, sequences, camera-window texture coordinates, compositor, VSE strips or linked libraries.')
report('PASS')
p=ROOT/('Review/Validation.txt' if live else 'scratch/check.txt');p.parent.mkdir(exist_ok=True,parents=True)
p.write_text('\n'.join(log)+'\n')

