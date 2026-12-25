"""Audit 154 frames after reopening the .blend; no generated control objects or scene edits."""
import bpy,numpy as np,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'Source'))
import flight as ft
bpy.ops.wm.open_mainfile(filepath=str(base/'Gravity.blend'),load_ui=False)
s=bpy.context.scene
assert (s.frame_start,s.frame_end)==(2188,2341) and not any(o.library for o in s.objects)
assert not bpy.data.libraries and not bpy.data.movieclips and not bpy.data.sounds
print('INPUTS',s.sequence_editor,[(i.name,i.source,i.filepath,i.type) for i in bpy.data.images],flush=True)
assert (not s.sequence_editor or not s.sequence_editor.strips) and not any(im.source in ['MOVIE','SEQUENCE'] or im.source=='FILE' and im.filepath for im in bpy.data.images)
stunt=np.load(base/'Source'/'body.npy')
rigs=[s.objects['RIG • '+n] for n in ('Spider-Man','Hulk')]
socket=s.objects['GX | WRIST AXES']
contact=[];clips={i:0 for i in ft.ranges}
drivers=0;max_drift=0.;socket_drift=0.
for ob in s.objects:
    if ob.animation_data:drivers+=len(ob.animation_data.drivers)
def remap(rig,joint):
    return rig.matrix_world@rig.pose.bones[joint].matrix@rig.data.bones[joint].matrix_local.inverted()
for f in range(2188,2342):
    s.frame_set(f);bpy.context.view_layer.update()
    part=ft.nshot(f)
    assert int(s.camera.name[:2])==part,(f,s.camera.name)
    clips[part]+=1
    live=[o for o in s.objects if o.instance_type=='COLLECTION' and not o.hide_render]
    assert len(live)==1 and int(live[0].name[:2])==part,(f,live)
    Q=ft.shoot(f)[2]
    for idx,(rig,hero) in enumerate(zip(rigs,('Spider-Man','Hulk'))):
        assert len(rig.pose.bones)==49
        sk=ft.Skeleton(hero)
        for j,nm in enumerate(sk.bones):
            predicted=Q@Matrix(stunt[f-2188,idx,j])
            measured=remap(rig,nm)
            err=max((predicted@Vector(pt)-measured@Vector(pt)).length for pt in [sk.origin[nm],sk.tail[nm]])
            max_drift=max(max_drift,err)
    wrist=rigs[0].matrix_world@rigs[0].pose.bones['Hand.R'].head
    socket_drift=max(socket_drift,(socket.matrix_world.translation-wrist).length)
    if 2309<=f<=2312:
        collar=remap(rigs[1],'Chest')@Vector((-.396,-.263,2.356))
        tip=socket.matrix_world@Vector((.214,0.,0.))
        contact.append({'frame':f,'marker_error_mm':round((collar-tip).length*1000,4)})
    if (f-2188)%20==0:print('AUDIT',f,max_drift,socket_drift,flush=True)
report=dict(frames=154,visible_shot_frames=clips,rigs=len(rigs),bones=sum(len(o.pose.bones) for o in rigs),
            poses_checked=154*98,peak_solved_vs_reloaded_endpoint_mm=round(max_drift*1e3,4),
            peak_wrist_mount_drift_mm=round(socket_drift*1e3,4),contact=contact,object_drivers=drivers,
            linked_files=0,external_images=0,video_inputs=0)
print('AUDITED',report)
assert max_drift<.002 and socket_drift<.0001,(max_drift,socket_drift)
assert max(pt['marker_error_mm'] for pt in contact)<.8,contact
(base/'Review'/'Replay.json').write_text(json.dumps(report,indent=2))

