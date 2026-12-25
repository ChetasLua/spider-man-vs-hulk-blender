import bpy,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path('code').resolve()));from lab import openfile
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as prj
s=openfile(Path('../Fight_Native_R2_1232/studio/Remaster/Detect.blend'))
meta={}
for f in [1035,1040,1045,1050,1054,1058,1061,1064,1067,1074]:
 s.frame_set(f);bpy.context.view_layer.update();c=s.camera
 d={'camera':c.name, 'cam_world':[list(v) for v in c.matrix_world], 'shift':[c.data.shift_x,c.data.shift_y],'sensor':[c.data.sensor_width,c.data.sensor_height,c.data.sensor_fit,c.data.lens], 'rendersize':[s.render.resolution_x,s.render.resolution_y], 'samples':[]}
 for p in [(x,y,z) for x in (0.,-.5) for y in (-6.,-9.,-10.,-11.,-13.,-15.) for z in (0.,1.,2.)]:
  co=prj(s,c,Vector(p))
  d['samples'].append([p, [round(480*co.x,2),round(100+(0.5-co.y)*(480*s.render.resolution_y/s.render.resolution_x),2),round(co.z,2)]])
 if f==1050:
  d['cast']=[]
  for o in s.objects:
   a=o.matrix_world
   d['cast'].append([o.name,o.type,o.hide_render,o.parent.name if o.parent else None,list(a.translation),list(o.dimensions),[list(a@Vector(p)) for p in o.bound_box] if o.type=='MESH' else [], (list(o.data.color)+[o.data.energy] if o.type=='LIGHT' else [])])
  for o in s.objects:
   if o.instance_collection:d['cast'].append([o.name,'instance:'+o.instance_collection.name,len(o.instance_collection.all_objects),list(o.instance_collection.instance_offset),[v.name for v in o.instance_collection.all_objects]])
 meta[f]=d
Path('analysis/Door.json').write_text(json.dumps(meta,indent=1,ensure_ascii=False))
print('PROBE_OK',len(meta))
