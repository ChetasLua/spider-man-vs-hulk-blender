"""Inspect the saved S01 assembly. This script never saves anything."""
from pathlib import Path
import bpy,sys,json,math
from mathutils import Quaternion,Vector
s=bpy.context.scene
ROOT=Path(bpy.data.filepath).resolve().parent
print('PROJECT',Path(bpy.data.filepath).name,'|',bpy.app.version_string)
paths=sorted(lib.filepath for lib in bpy.data.libraries)
print('RELATIVE LIBRARIES',paths)
assert paths==['//../Standoff/Standoff.blend','//Window.blend']
for lib in bpy.data.libraries:
 assert not lib.is_missing and Path(bpy.path.abspath(lib.filepath)).is_file()
for ob in s.objects:
 assert not ob.is_missing and (not ob.data or not ob.data.is_missing),ob.name
timeline=s.sequence_editor
strips=list(timeline.strips_all) if timeline else []
print('MEDIA',len(bpy.data.movieclips),'movie,',len(bpy.data.sounds),'audio,',len(strips),'strips')
assert not bpy.data.movieclips and not bpy.data.sounds and not strips
assert not [im for im in bpy.data.images if im.source in ('MOVIE','SEQUENCE','FILE')]
print('LINKS',len(s.objects),'objects; 0 missing; 0 movie clips, sounds, external images, VSE strips')
print('COLLECTIONS',[(c.name,len(c.all_objects)) for c in s.collection.children])
assert {c.name for c in s.collection.children}=={'01   /   Spider-Man','02   /   Hulk','03   /   Penthouse','08   /   Witness cameras'}
rigs=sorted([o for o in s.objects if o.type=='ARMATURE'],key=lambda x:x.name)
assert len(rigs)==2 and all(len(o.pose.bones)==49 and o.animation_data.action for o in rigs)
assert s.camera.name=='W • Matched aperture'
assert s.render.resolution_x==3840 and s.render.resolution_y==1608 and s.render.resolution_percentage==100
assert s.frame_start==1 and s.frame_end==131 and s.render.fps==24 and abs(s.render.fps_base-1.001)<1e-5
assert s.render.engine=='CYCLES'
print('SHOT',s.camera.name,s.frame_start,s.frame_end,'|',s.render.resolution_x,s.render.resolution_y,'|',s.render.engine,s.view_settings.view_transform,s.view_settings.look,round(s.view_settings.exposure,3))
print('CAST',[(o.name,len(o.pose.bones),o.animation_data.action.name) for o in rigs])
track=json.loads((Path(__file__).resolve().parent/'track.json').read_text())
def channels(block):
 ad=block.animation_data
 edits=[]
 for layer in ad.action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(ad.action_slot)
   if bag:edits.extend(bag.fcurves)
 return edits if edits else list(ad.action.fcurves)
curves={fc.data_path:fc for fc in channels(s.camera.data)}
rotation=sorted([fc for fc in channels(s.camera) if fc.data_path=='rotation_quaternion'],key=lambda fc:fc.array_index)
print('CHANNELS',list(curves),len(rotation))
base=Vector((0,1,0)).to_track_quat('-Z','Y')
errors=[]
for row in track:
 f=row['frame']
 q=Quaternion([fc.evaluate(f) for fc in rotation]).normalized()
 errors.append(max(abs(curves['lens'].evaluate(f)-row['scale']*row['lens_mm']),abs(curves['shift_x'].evaluate(f)*960+row['x']),abs(curves['shift_y'].evaluate(f)*960-row['y']),abs(1.-abs(q.dot(base@Quaternion((0,0,1),row['angle']))))))
print('APERTURE',len(track),'samples; worst pixel shift, millimeter or quaternion-dot deviation %.8g'%max(errors))
assert max(errors)<1e-4 and len(track)==131
cloth=next(o for o in s.objects if o.name.startswith('B11 ')).data.shape_keys
assert len(cloth.key_blocks)==4
records=[]
for frame in (1,35,68,85,119,131):
 s.frame_set(frame);bpy.context.view_layer.update()
 poses=[[float(v) for bone in rig.pose.bones for r in bone.matrix for v in r] for rig in rigs]
 assert all(math.isfinite(v) for row in poses for v in row)
 values=[round(k.value,3) for k in cloth.key_blocks[1:]]
 print('FRAME',frame,'| lens %.5f'%s.camera.data.lens,'| cloth',values,'| FK matrix checksums',[round(sum(abs(x) for x in pose),5) for pose in poses])
 records.append(poses)
for actor in range(2):
 assert all(max(abs(v-w) for v,w in zip(a[actor],b[actor]))>.001 for a,b in zip(records,records[1:]))
print('PASS')
