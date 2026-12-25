"""Headless Blender assertions on native content, control response, and relative image pages."""
import bpy,os,math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
root=Path(bpy.data.filepath).resolve().parent
s=bpy.context.scene
s.frame_set(1969);bpy.context.view_layer.update()
print('Scenes:',[q.name for q in bpy.data.scenes])
assert s.name.startswith('A') and len(bpy.data.scenes)==3
assert s.frame_start==1959 and s.frame_end==1984
assert s.render.resolution_x==3840 and s.render.resolution_y==2160
assert s.camera.name.startswith('A')
assert not bpy.data.movieclips and not any(im.source=='MOVIE' for im in bpy.data.images)
seq=next(im for im in bpy.data.images if im.source=='SEQUENCE')
assert seq.filepath=='//Paint/Colour.0001.png'
assert all((root/'Paint'/('Colour.%04d.png'%n)).exists() for n in range(1,27))
obs=[x for x in s.objects if x.type=='MESH']
assert len(obs)==10
print('Geometry:',len(obs),'objects,',sum(len(o.data.vertices) for o in obs),'control vertices,',sum(len(o.data.polygons) for o in obs),'base faces')
for x in obs:
 assert all(len(F.vertices)==4 for F in x.data.polygons)
 assert x.modifiers.get('Finish  /  Catmull–Clark') and x.modifiers.get('Appearance  /  tracked sensor UV')
 assert x.data.shape_keys and len(x.data.shape_keys.key_blocks)>=26
print('Topology: 100% quads in base control meshes, full performance on every mesh.')
def xyz(ob):
 bpy.context.view_layer.update()
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
 verts=e.data.vertices
 a=np.empty(len(verts)*3,dtype=np.float32);verts.foreach_get('co',a)
 mat=np.array(e.matrix_world)
 return np.einsum('ij,nj->ni',mat[:3,:3],a.reshape(-1,3))+mat[:3,3]
def by(n):return bpy.data.objects[n]
def test(target,control_name,prop,value):
 obj=by(target);ctrl=by(control_name)
 initial=xyz(obj)
 if prop=='rot':ctrl.rotation_euler.x=value
 else:ctrl[prop]=value
 ctrl.update_tag()
 updated=xyz(obj)
 amp=np.linalg.norm(updated-initial,axis=1)*1000.
 print(control_name,prop,'maximum vertex travel %.3f mm'%np.max(amp))
 assert np.max(amp)>.3
 if prop=='rot':ctrl.rotation_euler.x=0.
 else:ctrl[prop]=0.
 ctrl.update_tag()
 reset=xyz(obj)
 assert np.max(np.abs(reset-initial))<2.e-6
test('Cowl  /  fitted shell','CTRL  /  jaw','rot',math.radians(5))
test('Aperture R  /  nested vanes','CTRL  /  neck','rot',math.radians(7))
test('Lens R  /  convex mesh','CTRL  /  lens R','Shutter',.85)
test('Lens L  /  convex mesh','CTRL  /  lens L','Shutter',.85)
stage=by('CTRL  /  stage')
group=bpy.data.node_groups['FINISH  |  Calibration & orbit']
for p in [0.,1.]:
 stage['Sensor']=p;stage.update_tag();bpy.context.view_layer.update()
 evaluated=group.evaluated_get(bpy.context.evaluated_depsgraph_get())
 val=evaluated.nodes['Reference finish'].outputs[0].default_value
 print('Sensor target',p,'evaluated',val);assert abs(val-p)<1e-5
for frame in [1959,1964,1969,1979,1984]:
 s.frame_set(frame);bpy.context.view_layer.update()
 delta=[]
 for obj in obs:
  e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.data
  for i in range(0,len(mesh.loops),max(1,len(mesh.loops)//25)):
   co=mesh.vertices[mesh.loops[i].vertex_index].co
   p=e.matrix_world@co
   uv=mesh.uv_layers['Sensor'].data[i].uv
   q=world_to_camera_view(s,s.camera,p)
   diff=((q.x-uv.x)*3840.,(.5+1.35*(q.y-.5)-uv.y)*1600.)
   delta.append(math.hypot(*diff))
 print(frame,'sensor projection, sampled vertex max %.4f px'%max(delta))
 assert max(delta)<.1
print('All checks passed.')

