"""Audit a saved Reflection file. Use blender -b Reflection.blend -P Source/check.py."""
from pathlib import Path
import bpy,sys,numpy as np,math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Source'))
from domains import *
draft='--draft' in sys.argv
records=[]
def say(*args):
 t=' '.join(map(str,args));print(t,flush=True);records.append(t)
def scene(n):return next(s for s in bpy.data.scenes if s.name.startswith(str(n)+' '))
def activate(n,f):
 s=scene(n);bpy.context.window.scene=s;s.frame_set(f);bpy.context.view_layer.update();return s
def scene_summary():
 say('REFLECTION   /   Reopen audit');say('Blender',bpy.app.version_string)
 assert not bpy.data.libraries,'No external blends should be needed'
 assert not bpy.data.movieclips and not [im for im in bpy.data.images if im.source=='MOVIE']
 assert len(bpy.data.scenes)==5
 for n in [67,69,80,81,82]:
  s=scene(n);a,b,f=segments[67 if n in [67,80,81] else 69]
  assert not s.use_nodes and (not s.sequence_editor or not s.sequence_editor.strips_all)
  assert (s.frame_start,s.frame_end)==(a,b)
  r=s.render;assert (r.resolution_x,r.resolution_y)==(3840,2160) and r.resolution_percentage==100
  assert abs(r.fps/r.fps_base-24000/1001)<.0001
  meshes=list(o for o in s.objects if o.type=='MESH')
  say(s.name,'|',a,'–',b,'|',len(meshes),'meshes,',sum(len(o.data.vertices) for o in meshes),'control vertices,',sum(len(o.data.polygons) for o in meshes),'base faces')
  if n in [67,69]:
   s=activate(n,a)
   cam_start=s.camera.matrix_world.copy();sensor=[o for o in s.objects if 'Sensor   |' in o.name][0]
   for frame in (a,f,b):
    s.frame_set(frame);bpy.context.view_layer.update()
    gfx=bpy.context.evaluated_depsgraph_get();ap=sensor.evaluated_get(gfx);cam=s.camera.evaluated_get(gfx)
    assert abs(ap.scale.x*960.-cam.data.ortho_scale)<1.e-6
    assert (np.array(s.camera.location)[[0,2]]-np.array(sensor.location)[[0,2]]).dot(np.array(s.camera.location)[[0,2]]-np.array(sensor.location)[[0,2]])<1.e-10
   assert np.max(abs(np.array(s.camera.matrix_world)-np.array(cam_start)))>1e-6
  if n==82:
   assert all('Actor-specific color' not in slot.material.node_tree.nodes for o in meshes for slot in o.material_slots)
   s=activate(n,a);start=s.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.dof.focus_distance;s.frame_set(b)
   stop=s.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.dof.focus_distance
   say('   Physical camera • keyed focus distance %.4f m → %.4f m'%(start,stop))
   assert stop>start*2.3
 say('No movie clips, movie textures, external blends, compositing or VSE strips.')
def pages():
 found=set();count=0
 for im in bpy.data.images:
  if im.source=='SEQUENCE':
   name=im.name.split('   |')[0];found.add(name)
   assert im.filepath.startswith('//'),im.filepath
   path=Path(bpy.path.abspath(im.filepath)).resolve()
   assert path==texpath(name).resolve(),str(path)
   x,y,u,v,start,stop=GATES[name]
   for f in range(start,stop+1):
    q=texpath(name,f);assert q.is_file() and q.stat().st_size>160,q
    count+=1
   say('  ',name,'•',start,'–',stop,'|',4*(u-x),'×',4*(v-y),'|',stop-start+1,'pages')
  elif im.source=='FILE' and im.filepath:assert im.packed_file,im.filepath
 assert found==set(GATES),str(found)
 say('All',count,'paint pages are present. Sequence roots are relative.')
def probe(s,q):
 depsgraph=bpy.context.evaluated_depsgraph_get()
 origin=s.camera.matrix_world@Vector(((q[0]-480)/960.*s.camera.data.ortho_scale,(201.-q[1])/960.*s.camera.data.ortho_scale,0.))
 direction=s.camera.matrix_world.to_quaternion()@Vector((0.,0.,-1.))
 def travel(p,d):
  hit,xyz,nrm,i,ob,mat=s.ray_cast(depsgraph,p,d,distance=10.)
  return (None,None,None,None) if not hit else (ob,xyz,nrm,i)
 a,p,n,k=travel(origin,direction)
 if not a:return '', ''
 if 'Mirror •' in a.name or 'Hanging splinter' in a.name:direction=direction.reflect(n)
 b,p2,n2,k2=travel(p+direction*1.e-5,direction)
 return a.name,b.name if b else ''
def sight():
 g=activate(67,3217)
 ctrl=next(o for o in g.objects if 'Near ring' in o.name)
 assert len(ctrl.data.shape_keys.key_blocks)==8
 for x in [518,523,492]:say('Eye ray (%d, 178):'%x,' → '.join(probe(g,(x,178))))
 assert 'Pupil' in probe(g,(518,178))[1]
 parts=next(c for c in bpy.data.collections if '48 relightable parts' in c.name)
 assert len([o for o in parts.all_objects if o.type=='MESH'])==48
 h=activate(69,3429)
 m=next(m for m in bpy.data.materials if m.name.startswith('69') and 'true ray mirror' in m.name)
 assert not [n for n in m.node_tree.nodes if n.type in ['TEX_IMAGE','GROUP']]
 assert len(m.node_tree.nodes)==2
 hit=0
 for x,y in [(594,136),(585,182),(574,157),(617,171),(445,189),(279,93)]:
  a,b=probe(h,(x,y));say('Mirror ray (%d, %d):'%(x,y),a,'→',b)
  if 'Mirror •' in a and b in [o.name for o in parts.all_objects]:hit+=1
 assert hit>=2,'Expected multiple hits on the real reflected bust.'
 say('The primary mirror contains only a Glossy BSDF and a material output.')
def animation():
 total=0;bad=[]
 for g in list(bpy.data.node_groups)+list(bpy.data.shape_keys)+list(bpy.data.objects):
  if not g.animation_data:continue
  for d in g.animation_data.drivers:
   total+=1
   if not d.driver.is_valid:bad.append((g.name,d.data_path))
  if g.animation_data.action:
   for c in g.animation_data.action.fcurves:
    if not c.is_valid:bad.append((g.name,c.data_path))
 say('Drivers:',total,'| Invalid animation paths:',len(bad));assert not bad,bad
scene_summary();pages();sight();animation();say('PASS')
path=ROOT/('scratch/check.txt' if draft else 'Review/Validation.txt')
path.parent.mkdir(exist_ok=True,parents=True);path.write_text('\n'.join(records)+'\n')

