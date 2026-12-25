"""Reopen native Blender data, replay every pose and verify the three camera cuts."""
from pathlib import Path
import bpy,numpy as np,sys,json
from mathutils import Matrix,Vector
home=Path(__file__).resolve().parents[1]
src=home/'sources';s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
full='--quick' not in args
frames=list(range(623,840)) if full else [623,633,653,701,710,711,738,764,765,789,805,839]
shot=bpy.data.collections['01   /   Chase and bind'];camera_tracks=json.loads((src/'stage.json').read_text())['cameras']
assert len(camera_tracks)==len(s.timeline_markers)==3
assert [s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage]==[3840,1608,100]
assert s.frame_start==623 and s.frame_end==839 and abs(s.render.fps/s.render.fps_base-24000/1001)<1.e-5
assert not [x for x in shot.all_objects if x.type in ('CAMERA','LIGHT')]
assert len(bpy.data.libraries)==len(bpy.data.movieclips)==len(bpy.data.sounds)==0 and (not s.sequence_editor or not len(s.sequence_editor.strips_all))
assert not [i for i in bpy.data.images if i.source in ('MOVIE','SEQUENCE') or (i.filepath and not i.packed_file)]
casts=json.loads((src/'timing.json').read_text())['actors'];D=np.load(src/'motions.npy')
report=dict(blender=bpy.app.version_string,file=Path(bpy.data.filepath).name,scene=s.name,
            resolution=[3840,1608],fps=round(s.render.fps/s.render.fps_base,8),collection=shot.name,
            frames=frames,cameras=sorted(o.name for o in s.objects if o.type=='CAMERA'),cuts=[],
            external_libraries=0,movies=0,sounds=0,actors=[])
rigs=[];feet=[[],[]];surfaces=[]
for j,actor in enumerate(casts):
    label=actor['label'];r=shot.all_objects['RIG • '+label];rigs.append(r)
    assert len(r.data.bones)==len(r.pose.bones)==49
    assert r.animation_data.action_slot is not None
    channels=r.animation_data.action.fcurves
    assert all(len(fc.keyframe_points)==217 for fc in channels)
    meshes=[o for o in shot.all_objects if o.type=='MESH' and o.parent==r]
    assert len(meshes)>15 and all(any(m.type=='ARMATURE' and m.object==r for m in o.modifiers) for o in meshes)
    for m in meshes:
        vals=np.empty((len(m.data.vertices),3),'f');m.data.vertices.foreach_get('co',vals.ravel())
        assert np.isfinite(vals).all()
        if m.data.attributes.get('crease_axes'):
            m.data.attributes['crease_axes'].data.foreach_get('vector',vals.ravel());assert np.isfinite(vals).all()
    surfaces.append(meshes)
    info=dict(actor=label,scale=actor['scale'],bones=49,channels=len(channels),
          keys=sum(len(fc.keyframe_points) for fc in channels),meshes=len(meshes),
          base_vertices=sum(len(o.data.vertices) for o in meshes),base_faces=sum(len(o.data.polygons) for o in meshes),
          matrix_error=0.,uv_error_px_960=0.,min_z=100.,max_z=-100.,max_foot_excursion_mm=0.)
    report['actors'].append(info)
assert len([o for o in shot.all_objects if o.type=='MESH'])==sum(map(len,surfaces))
camera=None
for f in frames:
    s.frame_set(f);i=f-623;dg=bpy.context.evaluated_depsgraph_get()
    expected=next(r['shot'] for r in camera_tracks if r['start']<=f<=r['end'])
    if s.camera!=camera:
        camera=s.camera;report['cuts'].append(dict(first=f,camera=camera.name));print('CUT',f,camera.name,flush=True)
    assert camera.name.startswith(str(expected)+' •'),(f,camera.name,expected)
    proj=np.array(camera.calc_matrix_camera(dg,x=960,y=402)@camera.matrix_world.inverted_safe())
    for j,r in enumerate(rigs):
        info=report['actors'][j];meta=casts[j]['frames'][i]
        for k,b in enumerate(casts[j]['bones']):
            m=r.pose.bones[b].matrix@r.data.bones[b].matrix_local.inverted_safe()
            err=float(np.max(np.abs(np.array(m)-D[j,i,k])))
            info['matrix_error']=max(info['matrix_error'],err)
        assert info['matrix_error']<.0001,(f,info)
        pts=np.array(list(meta['world'].values()));uv=np.array(list(meta['xy'].values()))
        xy=np.einsum('ij,kj->ik',pts,proj[:,:3])+proj[:,3]
        actual=np.array([480.,201.])+xy[:,:2]*[480.,-201.]/xy[:,3:]
        valid=(xy[:,3]>.267)&(np.linalg.norm(uv-[480.,201.],axis=-1)<1300.)
        if valid.any():info['uv_error_px_960']=max(info['uv_error_px_960'],float(np.max(np.linalg.norm(actual[valid]-uv[valid],axis=1))))
        assert info['uv_error_px_960']<.083,(f,info)
        feet[j].append(np.array([r.matrix_world@r.pose.bones['Foot'+a].head for a in ('.R','.L')]))
        primary=next(o for o in surfaces[j] if ('athletic form' in o.name or 'sculpted musculature' in o.name))
        g=primary.evaluated_get(dg);bounds=np.array([g.matrix_world@Vector(v) for v in g.bound_box])
        info['min_z']=min(float(bounds[:,2].min()),info['min_z']);info['max_z']=max(float(bounds[:,2].max()),info['max_z'])
        if f in (623,653,704,711,756,789,825,839):
            for ob in surfaces[j]:
                g=ob.evaluated_get(dg);verts=np.empty((len(g.data.vertices),3),'f');g.data.vertices.foreach_get('co',verts.ravel())
                assert np.isfinite(verts).all() and np.abs(verts).max()<42.,(f,ob.name)
for j,p in enumerate(feet):
    report['actors'][j].pop('max_foot_excursion_mm')
    if j==1 and full:
        slips=[]
        for side in range(2):
            ankle=np.array(p)[:,side];contact=np.abs(ankle[:,2]-.127*1.135)<.0002
            speed=np.linalg.norm(np.diff(ankle,axis=0),axis=1)
            slips.extend(speed[contact[:-1]&contact[1:]])
        report['actors'][j]['grounded_ankle_step_max_mm']=round(1000.*max(slips),4)
report['objects']=len(s.objects)
report['animated_mesh_actions']=len([o for o in s.objects if o.animation_data and o.type=='MESH'])
if full:(home/'Validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('REPLAY',len(frames),'frames',json.dumps(report['actors']),flush=True)
