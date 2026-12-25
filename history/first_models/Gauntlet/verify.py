"""Read back the native shots, pose controls, correspondence and floor clearance after reopening."""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Matrix,Vector
here=Path(__file__).resolve().parent
insert=next(s for s in bpy.data.scenes if s.name.startswith('01 |'))
table=next(s for s in bpy.data.scenes if s.name.startswith('02 |'))
report={'file':Path(bpy.data.filepath).name,
    'external_libraries':[l.name for l in bpy.data.libraries],
    'image_files':[i.filepath for i in bpy.data.images if i.source in {'MOVIE','FILE'}],
    'movie_clips':[i.name for i in bpy.data.movieclips],
    'objects':len(bpy.data.objects),'meshes':len(bpy.data.meshes),
    'base_vertices':sum(len(m.vertices) for m in bpy.data.meshes),
    'materials':len(bpy.data.materials),'camera_count':len(bpy.data.cameras),
    'shot_frames':[insert.frame_start,insert.frame_end],'calibration_960':[],
    'registration_notes':'Projected extents use evaluated vertices excluding filament FX. Bounds are not a pixel comparison. 960 × 540 includes letterbox.'}
assert not report['external_libraries'] and not report['movie_clips'] and not report['image_files'],report
assert (insert.render.resolution_x,insert.render.resolution_y,insert.render.resolution_percentage)==(3840,2160,100)
assert report['shot_frames']==[1075,1150]
assert insert.render.use_motion_blur
assert insert.render.engine=='CYCLES'
assert len(bpy.data.collections['GX | Wrist module'].all_objects)==81
assert bpy.data.texts.get('START HERE')
rig=bpy.data.collections['GX | Wrist module']
asset=bpy.data.objects['GX | Launch trajectory'];assert asset.instance_collection==rig
spider=bpy.data.objects['S20 | Spider-Man • FK']
line=bpy.data.objects['S20 | Shot line'];assert len(line.data.shape_keys.key_blocks)==13
visor=bpy.data.objects['VISOR | Gauntlet X']
mesh_objects=[o for o in rig.all_objects if o.type=='MESH' and not o.name.startswith('50 | Emitter')]
def vertices(obj,m):
    p=np.empty(len(obj.data.vertices)*3,dtype='f')
    obj.data.vertices.foreach_get('co',p)
    m=np.asarray(m@obj.matrix_world,dtype=float)
    return np.einsum('ij,kj->ik',p.reshape(-1,3),m[:3,:3])+m[:3,3][None,:]
def project(points,camera,dg,w=960,h=540):
    c=camera.evaluated_get(dg)
    p=np.asarray(c.calc_matrix_camera(dg,x=w,y=h,scale_x=1.,scale_y=1.)@c.matrix_world.inverted_safe())
    homo=np.einsum('ij,kj->ik',points,p[:,:3])+p[:,3][None,:]
    assert np.all(homo[:,3]>.001)
    xy=homo[:,:2]/homo[:,3:]
    return (xy*np.array([.5,-.5])+.5)*np.array([w,h])
def bounds(xy):
    return [*xy.min(axis=0).round(2).tolist(),*xy.max(axis=0).round(2).tolist()]
bpy.context.window.scene=insert
for f in [1075,1084,1091,1105,1119,1120,1127,1138,1139,*range(1140,1151)]:
    insert.frame_set(f);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    assert insert.camera.name.startswith('19 |' if f<=1119 else '20 |'),(f,insert.camera.name)
    assert bool(visor.hide_render)!=(1087<=f<=1119)
    assert bool(line.hide_render)==(f<=1138)
    world=asset.evaluated_get(dg).matrix_world
    p=np.vstack([vertices(o.evaluated_get(dg),world) for o in mesh_objects])
    assert np.isfinite(p).all()
    mm=round(float(np.min(p[:,2]))*1000,3)
    assert mm>-.15,(f,mm)
    if f<=1144:assert mm<=.54,(f,mm)
    xy=project(p,insert.camera,dg)
    row={'frame':f,'xyxy':bounds(xy),'clearance_mm':mm,'camera':insert.camera.name[:2]}
    if f>=1120:
        hero=spider.evaluated_get(dg)
        joints=np.asarray([hero.matrix_world@hero.pose.bones[name].head for name in ('Head','Hand.R','Hand.L','Foot.R','Foot.L')])
        row['actor_head_RLwrists_RLheels']=project(joints,insert.camera,dg).round(1).tolist()
        assert np.all(np.isfinite(joints))
    if f in [1105,1138,1147]:
        guide={1105:[229,248,475,394],1138:[599,294,802,439],1147:[483,205,726,354]}[f]
        row['guide_approx_xyxy']=guide
        row['box_center_difference_px']=np.round((np.array(row['xyxy'])-np.array(guide)).reshape(2,2).mean(0),2).tolist()
        assert max(map(abs,row['box_center_difference_px']))<12,(f,row)
    report['calibration_960'].append(row)
    if f in (1105,1138,1144,1147,1150):print('SHOT',row)
assert report['calibration_960'][-1]['clearance_mm']>440
bpy.context.window.scene=table
smallest=[1000,None]
for f in sorted(set([1075,1105,1132,1155,1164,1304,1912,2257,2289,2516,2604,2693,2759,2796,2805,2810]+list(range(1075,2811,38)))):
    table.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    p=np.vstack([vertices(o.evaluated_get(dg),Matrix.Identity(4)) for o in mesh_objects])
    xy=project(p,table.camera,dg,1920,1300)
    margin=float(np.min(np.concatenate([xy, np.array([1920,1300])-xy])))
    if margin<smallest[0]:smallest=[round(margin,1),f]
report['turntable_minimum_sampled_margin_px_frame']=smallest
assert smallest[0]>0,smallest
all_drivers=[(q,fc) for q in [*bpy.data.objects,*bpy.data.lights,*[q.node_tree for q in bpy.data.materials if q.node_tree]]
    if q.animation_data for fc in q.animation_data.drivers]
assert all(fc.driver.is_valid and fc.driver.is_simple_expression for q,fc in all_drivers)
report['drivers']=len(all_drivers)
report['actor_bones']=len(spider.pose.bones)
report['actor_action']=spider.animation_data.action.name
report['web_samples']=len(line.data.shape_keys.key_blocks)
report['visor_meshes']=sum(o.name.startswith('VISOR |') for o in insert.objects)
(here/'proof').mkdir(exist_ok=True)
(here/'proof'/'check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('VERIFIED',report['objects'],'objects',report['base_vertices'],'vertices',smallest,'orbit margin; no external footage or libraries')

