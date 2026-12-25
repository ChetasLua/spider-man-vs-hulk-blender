"""Offline verification for Window.blend. Re-open the saved file before invoking.
Checks the full camera performance and the clearance of all evaluated meshes.
No saves or mutations are made to project files."""
from pathlib import Path
from mathutils import Quaternion, Vector
import bpy,numpy as np,json,sys
SRC=Path(__file__).resolve().parent
root=bpy.data.collections['03   /   Penthouse']
scene=bpy.context.scene;cam=scene.camera
print('PROJECT',Path(bpy.data.filepath).name,'|',bpy.app.version_string)
print('SOURCE',len(bpy.data.libraries),'linked libraries;',len(bpy.data.movieclips),'movie clips;',len([im for im in bpy.data.images if im.source in ('MOVIE','SEQUENCE','FILE')]),'file images;')
assert not bpy.data.libraries and not bpy.data.movieclips
assert not [im for im in bpy.data.images if im.source in ('MOVIE','SEQUENCE','FILE')]
objects=list(root.all_objects)
body=[o for o in objects if o.type=='MESH']
lights=[o for o in objects if o.type=='LIGHT']
print('SCOPE',len(body),'meshes;',len(lights),'lights;',sum(len(m.data.polygons) for m in body),'authored polygons;',len(bpy.data.materials),'materials')
assert not [o for o in objects if o.type=='CAMERA']
print('CAMERA',cam.name,'|',scene.frame_start,scene.frame_end,'|',scene.render.fps,'/',round(scene.render.fps_base,3),'|',scene.render.resolution_x,scene.render.resolution_y)
print('LIGHTING',scene.render.engine,scene.view_settings.view_transform,scene.view_settings.look,round(scene.view_settings.exposure,2))
# Verify every sampled lens, shift and quaternion, not just the reference still.
tracking=json.loads((SRC/'track.json').read_text())
base=(Vector((0,1,0))).to_track_quat('-Z','Y')
highest=0.;bad=[];collisions=[];tested=0
low=np.array([-2.60,-1.50,.002],dtype=np.float32)
high=np.array([2.45,1.25,2.98],dtype=np.float32)
def overlap(tri):
 # Clip intersecting triangle candidates against the six sides of the stage lane.
 points=list(tri)
 for axis in range(3):
  for sign,bound in ((1,low[axis]),(-1,high[axis])):
   kept=[]
   for i,a in enumerate(points):
    b=points[(i+1)%len(points)]
    va=sign*(a[axis]-bound);vb=sign*(b[axis]-bound)
    if va>0:kept.append(a)
    if (va>0)!=(vb>0):kept.append(a+(b-a)*(va/(va-vb)))
   points=kept
   if not points:return False
 return True
deps=bpy.context.evaluated_depsgraph_get()
animated=[o for o in body if o.data.shape_keys]
for sample in tracking:
 f=sample['frame'];scene.frame_set(f)
 highest=max(highest,abs(cam.data.lens-sample['lens_mm']*sample['scale']),abs(cam.data.shift_x*960+sample['x']),abs(cam.data.shift_y*960-sample['y']),abs(1-abs(cam.rotation_quaternion.dot(base@Quaternion((0,0,1),sample['angle'])))))
 for o in body if f==1 else animated:
  if o.display_type=='WIRE':continue
  ob=o.evaluated_get(deps)
  verts=ob.data.vertices
  xyz=np.empty((len(verts),3),np.float32)
  verts.foreach_get('co',xyz.ravel())
  world=np.array(ob.matrix_world,dtype=np.float32)
  xyz=np.einsum('ij,kj->ki',world[:3,:3],xyz,optimize=False)+world[:3,3]
  if not np.all(np.isfinite(xyz)):raise ValueError('Degenerate coordinates in '+o.name)
  # Mesh vertices and evaluated surface triangles on the keyed frames.
  count=len(ob.data.loop_triangles);tested+=count
  if np.all(xyz.max(axis=0)>low) and np.all(xyz.min(axis=0)<high):
   indices=np.empty((count,3),dtype=np.int32)
   ob.data.loop_triangles.foreach_get('vertices',indices.ravel())
   tris=xyz[indices]
   candidates=(tris.max(axis=1)>low).all(axis=1)&(tris.min(axis=1)<high).all(axis=1)
   for tri in tris[candidates]:
    if overlap(tri):collisions.append((f,o.name,tri.round(4)));break
  inside=np.where((xyz[:,0]>-2.6)&(xyz[:,0]<2.45)&(xyz[:,1]>-1.50)&(xyz[:,1]<1.25)&(xyz[:,2]>.002)&(xyz[:,2]<2.98))[0]
  if len(inside):bad.append((f,o.name,len(inside),xyz[inside[0]].round(4)))
  if '--bounds' in sys.argv and f==1:print('BOUNDS',o.name,xyz.min(axis=0).round(3),xyz.max(axis=0).round(3))
print('TRACK',len(tracking),'frames; worst error in pixel shift, millimeters or quaternion dot = %.8g'%highest)
print('CORRIDOR','x in (-2.60,2.45), y in (-1.50,1.25), z in (.002,2.98) |',len(bad),'frame-object vertex intrusions')
for row in bad[:24]:print(row)
print('SURFACES',tested,'evaluated triangle states (static once, animated all 131);',len(collisions),'frame-object intersections with the same open corridor')
for row in collisions[:12]:print(row)
print('RIG',len(animated),'shape-key sheets;',len([o for o in objects if o.type=='EMPTY']),'assembly pivots')
assert len(tracking)==131 and highest<1e-4
assert not bad and not collisions, 'Clear visual geometry from the actor corridor'
print('PASS')
