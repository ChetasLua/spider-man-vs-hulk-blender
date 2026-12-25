"""Offline Resolve.blend read-back audit. Does not modify the .blend."""
from pathlib import Path
import json,bpy,numpy as np,math
from bpy_extras.object_utils import world_to_camera_view
here=Path(__file__).resolve().parent
sc=bpy.context.scene;data=bpy.data
assert (sc.frame_start,sc.frame_end,sc.frame_current)==(3269,3347,3295)
assert sc.render.engine=='CYCLES' and sc.render.use_motion_blur
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(3840,2160,100)
assert abs(sc.render.fps/sc.render.fps_base-24000/1001)<1.e-5
assert sc.camera.name.startswith('S68') and sc.camera.data.type=='ORTHO'
assert not data.movieclips and not data.sounds and not data.libraries
assert not sc.sequence_editor or not sc.sequence_editor.strips
pic=[i for i in data.images if i.type=='IMAGE']
assert len(pic)==9 and all(i.source=='FILE' and i.packed_file for i in pic),[(i.name,i.source) for i in pic]
meshes=[o for o in sc.objects if o.type=='MESH']
def ob(tag):return next(o for o in sc.objects if tag in o.name)
base,face,neck,jaw,maxilla=[ob(x) for x in ['00 | Base','Face   ','02 | Posture','03 | Mandible','04 | Maxilla']]
nail=face.data.shape_keys.key_blocks
assert len(face.data.vertices)==201618 and len(nail)==8
assert sum(any(t in o.name for t in ('Lower   |','Upper   |')) for o in meshes)==23
assert len([o for o in meshes if 'Bay |' not in o.name])==48
drivers=[]
for o in [*sc.objects,*data.shape_keys,*[m.node_tree for m in data.materials if m.node_tree]]:
    if o.animation_data:drivers+=list(o.animation_data.drivers)
assert len(drivers)>=24
report={'scene':sc.name,'version':bpy.app.version_string,'camera':sc.camera.name,'range':[3269,3347],'objects':len(sc.objects),
   'meshes':len(meshes),'vertices':sum(len(o.data.vertices) for o in meshes),'actor_vertices':sum(len(o.data.vertices) for o in meshes if 'Bay |' not in o.name),
   'dentition':23,'facial_controls':[k.name for k in list(nail)[1:]],'valid_drivers':len(drivers),'external_libraries':len(data.libraries),
   'packed':{i.name:list(i.size) for i in pic},'monitor':'Cranial origin on 960 x 540 timing grid; in-file transport versus fitted trajectory, not plate likeness.','poses':{}}
track=json.loads((here.parent/'Giant'/'motion.json').read_text())
for f in range(sc.frame_start,sc.frame_end+1):
    sc.frame_set(f);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    v=world_to_camera_view(sc,sc.camera,base.matrix_world.translation)
    x=v.x*960.;y=540.*(1-v.y)
    err=math.dist((x,y),(466.+track[str(f)]['dx'],155.+track[str(f)]['dy']))
    depth=world_to_camera_view(sc,sc.camera,neck.matrix_world.translation).z-v.z
    assert abs(depth)<.0001,(f,depth)
    assert err<.004,(f,err)
    invalid=[(d.data_path,d.driver.expression) for d in drivers if not d.is_valid or (d.driver.type=='SCRIPTED' and not d.driver.is_simple_expression)]
    assert not invalid,invalid
    report['poses'][f]={'field_m':round(sc.camera.data.ortho_scale,6),'cranial_pivot':[round(x,3),round(y,3),round(v.z,6)],
        'control_error_px':round(err,6),'throat_depth_offset_m':round(depth,6),'lid_R':round(nail[1].value,4),
        'lid_L':round(nail[2].value,4),'seal':round(nail[3].value,4),'snarl':round(nail[6].value,4)}
assert report['poses'][3269]['snarl']>.8 and report['poses'][3317]['lid_R']>.99
assert report['poses'][3326]['seal']>.94
report['max_control_error_px']=max(v['control_error_px'] for v in report['poses'].values())
out=here/'proof';out.mkdir(exist_ok=True)
(out/'check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('PASS',json.dumps({k:v for k,v in report.items() if k!='poses'},ensure_ascii=False),flush=True)
