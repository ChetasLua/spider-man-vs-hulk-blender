"""Read both POV setups independently. Does not alter, upload or render the film."""
from pathlib import Path
import bpy,json,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
s=bpy.context.scene;db=bpy.data
first=s.frame_start==1924
a,b,k=(1924,1958,1939) if first else (1985,2027,2018)
assert (s.frame_start,s.frame_end,s.frame_current)==(a,b,k)
assert s.render.engine=='CYCLES' and s.render.use_motion_blur
assert abs(s.render.fps/s.render.fps_base-24000./1001)<1.e-5
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(3840,2160,100)
assert not db.libraries and not db.movieclips and not db.sounds
assert not s.sequence_editor or not s.sequence_editor.strips
imgs=[i for i in db.images if i.type=='IMAGE']
assert len(imgs)==2 and all(i.source=='FILE' and i.packed_file for i in imgs),[(i.name,i.source) for i in imgs]
meshes=[o for o in s.objects if o.type=='MESH']
rigs=[o for o in s.objects if o.type=='ARMATURE']
assert len(rigs)==2 and all(len(o.pose.bones)==18 for o in rigs)
beacon=db.objects['BEACON | CONTROL']
right=db.objects['WRIST | R']
plate=next(o for o in meshes if 'ATTACHMENT FAILURE' in o.name)
clock=[o for o in meshes if 'Clock /' in o.name]
assert len(clock)==(3 if first else 2)
val=[]
for o in [*db.objects,*db.lights,*db.shape_keys,*[m.node_tree for m in db.materials if m.node_tree]]:
    if o.animation_data:val+=list(o.animation_data.drivers)
report={'scene':s.name,'blender':bpy.app.version_string,'start':a,'end':b,'camera':s.camera.name,
'meshes':len(meshes),'objects':len(s.objects),'vertices':sum(len(o.data.vertices) for o in meshes),'rigs':{o.name:len(o.pose.bones) for o in rigs},
'packed':{m.name:list(m.size) for m in imgs},'drivers':len(val),'external_libraries':len(db.libraries),
'note':'Timing guide projected positions on 960x540, positive depth in metres. Not a source-fidelity metric.','frames':{}}
for f in range(a,b+1):
    s.frame_set(f);bpy.context.view_layer.update()
    p=world_to_camera_view(s,s.camera,beacon.matrix_world@Vector((0.,0.,.0039)))
    assert p.z>.1
    bad=[d.data_path for d in val if not d.is_valid or (d.driver.type=='SCRIPTED' and not d.driver.is_simple_expression)]
    assert not bad,bad
    show=[o.name[-2:] for o in clock if not o.hide_render];assert len(show)==1,show
    assert plate.hide_render==(f<(1943 if first else 2002))
    report['frames'][f]={'contact':[round(960.*p.x,2),round(540.*(1.-p.y),2),round(p.z,5)],'clock':show[0],
        'message':not plate.hide_render,'level':round(beacon['level'],3),'switch':round(beacon['press'],4)}
folder=root/'proof';folder.mkdir(exist_ok=True)
(folder/('S39.json' if first else 'S41.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('PASS',json.dumps({k:v for k,v in report.items() if k!='frames'},ensure_ascii=False),flush=True)

