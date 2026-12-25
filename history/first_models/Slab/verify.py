"""Reopen test for S60: both performers, native sockets, rubble motion and asset packing."""
import bpy,json,math
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view as project
sc=bpy.context.scene;db=bpy.data
assert (sc.frame_start,sc.frame_end,sc.frame_current)==(2829,2848,2841)
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(3840,2160,100)
assert sc.render.engine=='CYCLES' and sc.render.use_motion_blur
assert abs(sc.render.fps/sc.render.fps_base-24000./1001)<1.e-5
assert not db.libraries and not db.movieclips and not db.sounds
assert not sc.sequence_editor or not sc.sequence_editor.strips
photos=[i for i in db.images if i.type=='IMAGE']
assert len(photos)==5 and all(p.source=='FILE' and p.packed_file for p in photos)
def ob(name):return db.objects[name]
meshes=[o for o in sc.objects if o.type=='MESH']
chips=[o for o in meshes if o.name.startswith('Break | chip')]
dust=[o for o in meshes if o.name.startswith('Ash | bank')]
h=ob('RIG | Hulk');s=ob('RIG | Spider-Man');slab=ob('CTRL | Slab trajectory')
assert len(h.pose.bones)==49 and len(s.pose.bones)==49
assert len(chips)==72 and len(dust)==11
drivers=[]
for item in [*sc.objects,*db.shape_keys,*[ma.node_tree for ma in db.materials if ma.node_tree]]:
    if item.animation_data:drivers.extend(item.animation_data.drivers)
def xy(loc):
    p=project(sc,sc.camera,loc)
    return [round(p.x*960,2),round(540*(1.-p.y),2),round(p.z,4)]
report={'scene':sc.name,'frames':[2829,2848],'camera':sc.camera.name,'version':bpy.app.version_string,
   'objects':len(sc.objects),'mesh_objects':len(meshes),'vertices':sum(len(o.data.vertices) for o in meshes),
   'cast_bones':[len(h.pose.bones),len(s.pose.bones)],'chips':len(chips),'dust_fields':len(dust),
   'drivers':len(drivers),'libraries':len(db.libraries),'packed':{p.name:list(p.size) for p in photos},
   'note':'3D wrist-origin registration to physical slab sockets; not a guarantee of skin contact.',
   'measurements':'Projected positions are 960x540 with positive depth, world and z in metres.','poses':{}}
for f in range(2829,2849):
    sc.frame_set(f);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    a=h.evaluated_get(dg);b=s.evaluated_get(dg)
    pos=slab.matrix_world.translation
    state={'lens':round(sc.camera.data.lens,3),'slab_world':[round(t,4) for t in pos],
           'slab_pivot':xy(pos),'giant':xy(a.matrix_world@a.pose.bones['Head'].head),
           'mask':xy(b.matrix_world@b.pose.bones['Head'].head),'visible_chips':sum(not o.hide_render for o in chips),
           'dust':sum(not o.hide_render for o in dust)}
    for side,start in [('R',2833),('L',2836)]:
        w=a.matrix_world@a.pose.bones['Hand.'+side].head
        grip=ob('Socket | '+side).matrix_world.translation
        state['wrist_'+side]=xy(w)
        if start<=f<=2846:
            err=(w-grip).length*1000.
            assert err<.01,(f,side,err)
            state['socket_'+side+'_mm']=round(err,6)
    assert not any(not d.is_valid or (d.driver.type=='SCRIPTED' and not d.driver.is_simple_expression) for d in drivers)
    report['poses'][f]=state
report['travel_z_m']=round(report['poses'][2829]['slab_world'][2]-report['poses'][2848]['slab_world'][2],5)
report['max_socket_error_mm']=max(v for p in report['poses'].values() for k,v in p.items() if k.startswith('socket_'))
assert report['travel_z_m']>1.8 and report['poses'][2848]['visible_chips']==72
out=Path(__file__).resolve().parent/'proof';out.mkdir(exist_ok=True)
(out/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('PASS',json.dumps({k:v for k,v in report.items() if k!='poses'},ensure_ascii=False),flush=True)
