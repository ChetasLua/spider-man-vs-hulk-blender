"""Open the delivered file in Blender, check both native rigs, geometry and camera paths."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
root=Path(__file__).resolve().parents[1];s=bpy.context.scene
p=json.loads((root/'sources/performance.json').read_text());D=np.load(root/'sources/performance.npy')
res=[s.render.resolution_x,s.render.resolution_y]
checks=dict(blender=bpy.app.version_string,scene=s.name,file=Path(bpy.data.filepath).name,frames=[s.frame_start,s.frame_end],fps=round(s.render.fps/s.render.fps_base,6),resolution=res,actors=[],cameras=[],animated_video_textures=[],external_assets=[])
assert res==[3840,2160] and s.frame_start==1 and s.frame_end==131 and s.render.resolution_percentage==100
for o in s.objects:
    if o.type=='CAMERA':checks['cameras'].append(o.name)
checks['cameras'].sort()
for im in bpy.data.images:
    if im.source in ('MOVIE','SEQUENCE'):checks['animated_video_textures'].append(im.name)
    if im.filepath and not im.packed_file:checks['external_assets'].append(im.filepath)
assert not checks['animated_video_textures'] and not checks['external_assets'] and len(bpy.data.libraries)==0
checks['movie_clips']=len(bpy.data.movieclips)
checks['sounds']=len(bpy.data.sounds)
checks['vse_strips']=len(s.sequence_editor.strips_all) if s.sequence_editor else 0
print('External reference check',checks,flush=True)
assert checks['movie_clips']==checks['sounds']==checks['vse_strips']==0
rigs=[];parts=[];weights=[]
for j,m in enumerate(p['cast']):
    label=m['name'];r=bpy.data.objects['RIG • '+label];rigs.append(r)
    c=bpy.data.collections['0'+str(j+1)+'   /   '+label]
    objects=[o for o in c.all_objects if o.type=='MESH']
    assert len(r.pose.bones)==len(m['bones'])==49
    assert r.animation_data.action_slot is not None
    keys=r.animation_data.action.fcurves
    assert all(len(k.keyframe_points)==131 for k in keys)
    assert all(o.parent is r for o in objects) or all(o.parent==r for o in objects)
    assert all(sum(o1.type=='ARMATURE' and o1.object==r for o1 in o.modifiers)==1 for o in objects)
    parts.append(objects)
    n=sum(len(o.data.vertices) for o in objects)
    expression_keys=[k for o in objects if o.data.shape_keys for k in o.data.shape_keys.key_blocks if k.name!='Basis']
    rec=dict(label=label,collection=c.name,armature=r.name,bones=len(r.pose.bones),action=r.animation_data.action.name,channels=len(keys),keys=sum(len(k.keyframe_points) for k in keys),
             meshes=len(objects),facial_shape_keys=len(expression_keys),rest_vertices=n,rest_faces=sum(len(o.data.polygons) for o in objects),max_bone_matrix_error=0.,max_projected_error_px=0.,bounds_min=[999.]*3,bounds_max=[-999.]*3,ground_samples={})
    checks['actors'].append(rec)
extensive='--extensive' in sys.argv
sample=list(range(1,132)) if extensive else [1,8,15,23,31,40,48,54,65,75,85,93,100,107,114,119,125,131]
if extensive:mesh_samples=np.zeros((len(sample),2,402,120),dtype=np.uint8)
cam=bpy.data.objects['F • Source aperture'];s.render.resolution_y=1608
for f in sample:
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for j,r in enumerate(rigs):
        rec=checks['actors'][j];man=p['cast'][j]
        for b,bone in enumerate(man['bones']):
            nm=bone['name']
            actual=r.pose.bones[nm].matrix @ r.data.bones[nm].matrix_local.inverted_safe()
            e=np.abs(np.array(actual)-D[j,f-1,b]).max()
            rec['max_bone_matrix_error']=max(rec['max_bone_matrix_error'],float(e))
        assert rec['max_bone_matrix_error']<1.e-4,rec
        for world,xy in zip(man['frames'][f-1]['world'],man['frames'][f-1]['xy']):
            co=world_to_camera_view(s,cam,Vector(world))
            err=np.linalg.norm([co.x*960-xy[0],(1-co.y)*402-xy[1]])
            rec['max_projected_error_px']=max(rec['max_projected_error_px'],float(err))
        bounds=[]
        if extensive:
            bitmap=np.zeros((402,960),dtype=np.uint8)
            P=np.array(cam.calc_matrix_camera(dg,x=960,y=402)@cam.matrix_world.inverted_safe(),dtype='f')
        for ob in parts[j]:
            oq=ob.evaluated_get(dg)
            bounds.extend([oq.matrix_world@Vector(vert) for vert in oq.bound_box])
            if extensive:
                # Small decorative edges can be subpixel. Keep the sculpted
                # surfaces, garment, outlines, skull and hair in this diagnostic.
                if len(oq.data.vertices)<3000:continue
                v=np.empty((len(oq.data.vertices),3),dtype='f')
                oq.data.vertices.foreach_get('co',v.ravel())
                M=P@np.array(oq.matrix_world,dtype='f')
                x,y,_,d=M[:,:3]@v.T+M[:,3,None]
                x=np.floor(480+480*x/d).astype(int);y=np.floor(201-201*y/d).astype(int)
                ok=(x>=0)&(x<960)&(y>=0)&(y<402)&(d>0)
                bitmap[y[ok],x[ok]]=1
        if extensive:mesh_samples[f-1,j]=np.packbits(bitmap,axis=-1)
        low=np.min(bounds,axis=0);hi=np.max(bounds,axis=0)
        rec['bounds_min']=np.minimum(rec['bounds_min'],low).tolist();rec['bounds_max']=np.maximum(rec['bounds_max'],hi).tolist()
        rec['ground_samples'][str(f)]=round(float(low[2]),5)
    print('Sampled',f,flush=True)
if extensive:np.save(root/'scratch/native_coverage.npy',mesh_samples)
checks['sampled_frames']=sample
for rec in checks['actors']:
    for key in ['bounds_min','bounds_max']:rec[key]=[round(v,5) for v in rec[key]]
    rec['max_bone_matrix_error']=round(rec['max_bone_matrix_error'],8)
    rec['max_projected_error_px']=round(rec['max_projected_error_px'],6)
print(json.dumps(checks,indent=2),flush=True)
dest=root/('proofs/validation.json' if checks['file']=='Standoff.blend' else 'scratch/native_check.json')
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps(checks,indent=2,ensure_ascii=False)+'\n')
assert all(m['max_projected_error_px']<.08 for m in checks['actors'])
print('PASS',dest)
