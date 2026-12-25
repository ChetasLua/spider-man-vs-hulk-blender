"""Validate the saved standalone film insert in a fresh offline Blender instance."""
from pathlib import Path
import bpy,json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
data=bpy.data;sc=bpy.context.scene;objects=list(sc.objects)
assert (sc.frame_start,sc.frame_end,sc.frame_current)==(2702,2746,2737)
assert not data.movieclips and not data.sounds and not data.libraries
assert not sc.sequence_editor or not sc.sequence_editor.strips
assert sc.render.engine=='CYCLES' and sc.render.use_motion_blur and sc.cycles.device=='CPU'
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(3840,2160,100)
imgs=[i for i in data.images if i.type=='IMAGE']
assert len(imgs)==9 and all(i.packed_file and i.source in {'FILE','GENERATED'} for i in imgs),[(i.name,i.source) for i in imgs]
def ob(name):return data.objects[name]
rig=ob('RIG | Shoulder line')
mount=ob('GX | WRIST AXES')
face=ob('CTRL | Cranial trajectory')
assert len(rig.pose.bones)==49
assert len([o for o in objects if o.name.startswith('Nail |')])==5
assert len([o for o in objects if o.name.startswith('Induction |')])==3
drivers=[]
for item in [*objects,*data.shape_keys,*[m.node_tree for m in data.materials if m.node_tree],*data.lights]:
    if item.animation_data:drivers.extend(item.animation_data.drivers)
assert len(drivers)>25
def point(pos):
    v=world_to_camera_view(sc,sc.camera,pos)
    return [round(v.x*960.,3),round((1.-v.y)*540.,3),round(v.z,5)]
report={'version':bpy.app.version_string,'scene':sc.name,'range':[2702,2746],'camera':sc.camera.name,'lens':sc.camera.data.lens,
 'object_count':len(objects),'mesh_count':sum(o.type=='MESH' for o in objects),'vertices':sum(len(o.data.vertices) for o in objects if o.type=='MESH'),
 'bones':len(rig.pose.bones),'shape_key_samples':sum(len(k.key_blocks)-1 for k in data.shape_keys),
 'drivers':len(drivers),'packed':{i.name:list(i.size) for i in imgs},'external_libraries':len(data.libraries),
 'fragments':sum(o.get('Pieces',0) for o in objects),'sampling':'cranial pivot coordinates at 960 x 540, depth in metres','poses':{}}
for f in range(sc.frame_start,sc.frame_end+1):
    sc.frame_set(f);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    actor=rig.evaluated_get(dg)
    wrist=actor.matrix_world@actor.pose.bones['Hand.R'].head
    error=(wrist-mount.evaluated_get(dg).matrix_world.translation).length*1000
    assert error<.01,(f,error)
    invalid=[(d.data_path,d.driver.expression) for d in drivers if not d.is_valid or (d.driver.type=='SCRIPTED' and not d.driver.is_simple_expression)]
    assert not invalid,invalid
    report['poses'][f]={'wrist_error_mm':round(error,6),'head':point(face.matrix_world.translation),'focus_m':round(sc.camera.data.dof.focus_distance,6),
       'charge':round(ob('GX | CONTROL')['charge'],4),'aperture_R':round(ob('CTRL | Optical stop.R')['Shutter'],4),'aperture_L':round(ob('CTRL | Optical stop.L')['Shutter'],4)}
    if f==2737:assert abs(report['poses'][f]['head'][0]-491.83)<.02
report['max_wrist_error_mm']=max(a['wrist_error_mm'] for a in report['poses'].values())
out=Path(__file__).resolve().parent/'proof';out.mkdir(exist_ok=True)
(out/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('PASS',json.dumps({k:v for k,v in report.items() if k!='poses'},ensure_ascii=False),flush=True)
