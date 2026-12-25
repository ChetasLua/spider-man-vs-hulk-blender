"""Readback checks: Blender -b Crush.blend -t 3 --disable-autoexec --python-exit-code 1 -P verify.py"""
from pathlib import Path
import json, bpy, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as project
sc=bpy.context.scene;data=bpy.data;allobj=list(sc.objects)
assert (sc.frame_start,sc.frame_end,sc.frame_current)==(2747,2805,2778)
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(3840,2160,100)
assert not data.libraries and not data.movieclips and not data.sounds and (not sc.sequence_editor or len(sc.sequence_editor.strips)==0)
assert sc.render.use_motion_blur and sc.cycles.device=='CPU'
pics=[i for i in data.images if i.type=='IMAGE']
assert all(i.packed_file and i.source=='FILE' for i in pics)
assert len(pics)==4,[(i.name,i.source) for i in pics]
def ob(name):return data.objects[name]
def at(prefix):return [o for o in allobj if o.name.startswith(prefix)]
plates=at('Keratin  |  ');debris=at('Chip  |');grip=ob('GX | CONTROL')
assert len(plates)==5 and len(debris)==19
assert len(at('Ionisation   |'))==3 and len(at('Spall   |'))==1
assert len([o for o in allobj if o.type=='CAMERA'])==2
assert len([o for o in allobj if o.type=='ARMATURE'])==1
arm=next(o for o in allobj if o.type=='ARMATURE')
assert len(arm.pose.bones)==49
wrist=ob('GX | Choreography • wrist axis')
brow=ob('Giant | Centre of brow')
def loc(p):
    xx,yy,d=project(sc,sc.camera,p)
    return [round(xx*960,3),round((1-yy)*540,3),round(d,4)]
def pm(o):
    q=o.evaluated_get(dg)
    return loc(q.matrix_world @ o.data.shape_keys.key_blocks['Pose • 2778'].data[len(o.data.vertices)//2].co)
shapes=[o for o in allobj if o.type=='MESH' and o.data.shape_keys]
assert all(len(o.data.shape_keys.key_blocks)==46 for o in plates)
drivers=[]
for ID in [*data.objects,*data.shape_keys,*data.lights,*data.cameras,*[m.node_tree for m in data.materials if m.use_nodes],sc.node_tree]:
    if ID and ID.animation_data:drivers.extend(ID.animation_data.drivers)
assert len(drivers)>10
cam={m.frame:m.camera.name for m in sc.timeline_markers if m.camera}
report={
    'Blender':bpy.app.version_string,'scene':sc.name,'frames':[2747,2805], 'cameras':cam,
    'objects':len(sc.objects),'mesh_objects':sum(o.type=='MESH' for o in allobj),
    'verts_before_modifiers':sum(len(o.data.vertices) for o in allobj if o.type=='MESH'),
    'anatomical_hand_vertices':sum(len(o.data.vertices) for o in allobj if o.name.startswith(('Hand.R  |','Keratin  |'))),
    'shape_key_meshes':len(shapes),'shape_key_samples':sum(len(o.data.shape_keys.key_blocks)-1 for o in shapes),
    'drivers':len(drivers),'external_libraries':len(data.libraries),'packed_stills':{i.name:list(i.size) for i in pics},
    'bones':len(arm.pose.bones),'chips':len(debris),'poses':{},'camera_monitor':'Projected coordinates at 960 x 540, positive depth in metres'}
assert set(cam)=={2747,2779}
errors=[]
for f in [2747,2750,2759,2766,2777,2778,*range(2779,2806)]:
    sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    expect=cam[2747 if f<2779 else 2779]
    assert sc.camera.name==expect,(f,sc.camera.name,expect)
    state={'camera':sc.camera.name,'focal_mm':round(sc.camera.data.lens,3),'active_focus':round(sc.camera.data.dof.focus_distance,4),
         'shutter':round(sc.render.motion_blur_shutter,4),'pressure':round(grip['pressure'],4),
         'scale':[round(v,4) for v in grip.scale],'brow':loc(brow.matrix_world.translation),
         'wrist':loc(wrist.matrix_world.translation),
         'visible_chips':sum(not o.hide_render for o in debris)}
    if f==2759:assert math.dist(state['brow'][:2],[584.,178.])<.1,state
    if f==2778:
        state['nail_midpoints']={o.name:pm(o) for o in plates}
        assert sc.render.motion_blur_shutter<.002
    if f>=2779:
        a=arm.evaluated_get(dg);w=a.matrix_world@a.pose.bones['Hand.R'].head
        state['hand_coupling_mm']=round((w-wrist.matrix_world.translation).length*1000,5)
        state['spider_skull_base']=loc(a.matrix_world@a.pose.bones['Head'].head)
        if f<=2798:errors.append(state['hand_coupling_mm'])
    if f==2805:assert state['visible_chips']==19 and grip['pressure']>.99
    bad=[(d.data_path,d.driver.expression) for d in drivers if not d.driver.is_simple_expression or not d.is_valid]
    assert not bad,bad
    report['poses'][f]=state
report['max_wrist_error_mm_through_2798']=max(errors)
report['evaluated_frames']=len(report['poses'])
out=Path(__file__).resolve().parent/'proof';out.mkdir(exist_ok=True)
(out/'check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('SUMMARY',json.dumps({k:v for k,v in report.items() if k!='poses'},ensure_ascii=False))
print('NAILS',report['poses'][2778]['nail_midpoints'])
assert max(errors)<.01,errors
print("PASS",flush=True)
