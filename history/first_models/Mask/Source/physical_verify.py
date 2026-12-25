"""Reopened S40 geometry and asset verification, measured against the solved cowl and lenses."""
from pathlib import Path
import bpy,numpy as np,sys,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
s=bpy.context.scene;notes=[]
def report(*msg):
 text=' '.join(map(str,msg));notes.append(text);print(text,flush=True)
d=np.load(SRC/'construction.npz');index=json.loads(str(d['index']))
report('S40 PHYSICAL    /    reopen and projection audit')
report(bpy.app.version_string,Path(bpy.data.filepath).name)
assert len(bpy.data.scenes)==1 and not s.use_nodes
assert not bpy.data.libraries and not bpy.data.movieclips and not (s.sequence_editor and len(s.sequence_editor.strips_all))
assert len(bpy.data.images)==2 and all(i.source=='FILE' and i.packed_file for i in bpy.data.images)
assert all(n.type not in ('TEX_COORD','TEX_ENVIRONMENT') for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes)
assert not [md for o in s.objects for md in o.modifiers if md.type=='UV_PROJECT']
r=s.render
assert (s.frame_start,s.frame_end,r.resolution_x,r.resolution_y,r.resolution_percentage)==(1959,1984,3840,1608,100)
assert abs(r.fps/r.fps_base-24000/1001)<.0001
report('1959…1984    /    3840 × 1608    /    24000/1001 fps')
report('No linked libraries, VSE strips, movies, screen textures, projection modifiers, sequence or compositor.')
for im in bpy.data.images:report('Packed procedural tile:',im.name,tuple(im.size))
c=bpy.data.collections['09   |   Manhattan • reservoir and basin']
report('City:',c['Tower count'],'towers,',len(c.objects),'meshes including park, water and sky.')
report('Area lights:',sum(o.type=='LIGHT' for o in s.objects))
objs=[bpy.data.objects[q[0]] for q in index]
report('Actor:',len(objs),'meshes,',sum(len(o.data.vertices) for o in objs),'base vertices.')
camera=s.camera
maxerr=0.;probes=0;focus=[];num=0
for i,f in enumerate(range(1959,1985)):
 s.frame_set(f);bpy.context.view_layer.update()
 x,y,scale=d['poses'][i,:3];rot=d['matrices'][i];f0=float(d['focal'])
 focus.append(camera.data.dof.focus_distance)
 for k,o in enumerate(objs):
  src=d['v%d'%k];expected=src[i if len(src)>1 else 0]
  q=expected if index[k][1]=='Torso' else np.einsum('ij,kj->ki',rot.astype(float),expected.astype(float))
  assert np.isfinite(q).all()
  px=q+np.array([(x-210.)/scale,(y-200.)/scale,f0/scale])
  uv=px[:,:2]*f0/px[:,2,None]+[480.,201.]
  assert np.isfinite(uv).all()
  shape=o.data.shape_keys
  if shape:
   block=shape.key_blocks[0 if f==1969 else 'Fit  /  %d'%f]
   assert f==1969 or abs(block.value-1.)<.0001
   co=block.data
  else:co=o.data.vertices
  for n in np.linspace(0,len(expected)-1,17,dtype=int):
   p=world_to_camera_view(s,camera,o.matrix_world@co[int(n)].co)
   a=np.array([p.x*960.,(1.-p.y)*402.])
   assert np.isfinite(a).all()
   maxerr=max(maxerr,float(np.linalg.norm(a-uv[n])));probes+=1
  num+=1
report('Focus range %.5f to %.5f m'%(min(focus),max(focus)))
report('Probe count',probes,'across',num,'mesh poses.')
report('Peak camera transfer drift %.6f px at a 960 × 402 aperture vs. the fitted geometry.'%maxerr)
assert maxerr<.01,maxerr
report('PASS')
if '--publish' in sys.argv:(ROOT/'Review/Physical-validation.txt').write_text('\n'.join(notes)+'\n')

