"""Reopen the native shot, replay pose and grip, and inspect render dependencies."""
from pathlib import Path
import sys,json,math
import bpy
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1];s=bpy.context.scene
p=json.loads((root/'sources/timing.json').read_text());D=np.load(root/'sources/motions.npy')
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
full='--quick' not in args;dense='--dense' in args
sample=list(range(2667,2702)) if full else [2667,2675,2676,2677,2680,2685,2687,2692,2695,2701]
shot=bpy.data.collections['01   /   Interception'];cam=bpy.data.objects['A • Contact aperture']
gx=bpy.data.collections['GX | Wrist module'];ctrl=gx.all_objects['GX | CONTROL']
carriage=gx.all_objects['GX • Deployment carriage']
assert s.camera==cam
assert [s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage]==[3840,1608,100]
assert s.frame_start==2667 and s.frame_end==2701 and abs(s.render.fps/s.render.fps_base-24000/1001)<1.e-5
assert not [x for x in shot.all_objects if x.type=='CAMERA']
assert len(bpy.data.libraries)==len(bpy.data.movieclips)==len(bpy.data.sounds)==0 and (not s.sequence_editor or not len(s.sequence_editor.strips_all))
assert not [i for i in bpy.data.images if i.source in ('MOVIE','SEQUENCE') or (i.filepath and not i.packed_file)]
report=dict(blender=bpy.app.version_string,scene=s.name,file=Path(bpy.data.filepath).name,
  frames=sample,resolution=[3840,1608],fps=round(s.render.fps/s.render.fps_base,7),collection=shot.name,
  cameras=sorted(o.name for o in s.objects if o.type=='CAMERA'),external_libraries=0,movies=0,sounds=0,picture_assets=0,
  actors=[],wrist_mount={},fx=[])
rigs=[];surfaces=[]
for j,actor in enumerate(p['actors']):
    label=actor['label'];r=shot.all_objects['RIG • '+label];rigs.append(r)
    assert len(r.data.bones)==len(r.pose.bones)==49
    assert r.animation_data.action_slot is not None
    channels=r.animation_data.action.fcurves;assert all(set(range(2667,2702)).issubset({pt.co[0] for pt in fc.keyframe_points}) for fc in channels)
    col=bpy.data.collections[f'0{j+1}   /   '+label];meshes=[o for o in col.all_objects if o.type=='MESH']
    assert all(o.parent==r and any(m.type=='ARMATURE' and m.object==r for m in o.modifiers) for o in meshes)
    surfaces.append(meshes)
    report['actors'].append(dict(actor=label,scale=actor['scale'],bones=49,channels=len(channels),animated_keys=sum(len(fc.keyframe_points) for fc in channels),
        meshes=len(meshes),base_verts=sum(len(m.data.vertices) for m in meshes),base_faces=sum(len(m.data.polygons) for m in meshes),
        matrix_error=0.,reprojection_error_px=0.,minimum_z_per_frame={},bounds_min=[100.]*3,bounds_max=[-100.]*3))
for name in ['Crown   /   Radial sparks','Crown   /   Dielectric flashover','Silk   /   Straining tethers']:
    m=shot.all_objects[name].data
    assert len(m.shape_keys.key_blocks)==35
    report['fx'].append(dict(mesh=name,keys=35,vertices=len(m.vertices),faces=len(m.polygons)))
def verts(o,dg,mat=None):
    g=o.evaluated_get(dg)
    v=np.empty((len(g.data.vertices),3),'f');g.data.vertices.foreach_get('co',v.ravel())
    A=np.array(g.matrix_world if mat is None else mat@g.matrix_world,dtype='f')
    q=np.einsum('vi,ji->vj',v,A[:3,:3])+A[:3,3]
    assert np.isfinite(q).all(),o.name
    return q
def audit_hand(f,dg):
    C=ctrl.matrix_world.inverted_safe();names=[];pieces=[]
    for ob in gx.all_objects:
        if ob.type!='MESH' or ob.hide_render:continue
        if any(item in ob.name.lower() for item in ['arc','spark','lightning']):continue
        piece=verts(ob,dg,C)
        if len(piece):
            pieces.append(piece)
            names.append((ob.name,len(piece)))
    glove=shot.all_objects['H  /  Sculpted hand.R']
    v=verts(glove,dg,C)
    if f==2687:
        idx=[max(z.groups,key=lambda g:g.weight).group for z in glove.data.vertices]
        labels=np.array([glove.vertex_groups[i].name for i in idx])
        np.savez_compressed(root/'scratch'/'interface.npz',module=np.vstack(pieces),parts=json.dumps(names),hand=v,groups=labels)
    np.save(root/'scratch'/f'hand{f}.npy',v)
angles=[];mount=[];crown=[];tracks=[];palm=[];left=[];right=[];plant=[];gstate=[]
if dense:coverage=np.zeros((35,2,402,120),dtype='uint8')
for f in sample:
    s.frame_set(f);i=f-2667;dg=bpy.context.evaluated_depsgraph_get()
    for j,r in enumerate(rigs):
        m=p['actors'][j];rec=report['actors'][j]
        for k,b in enumerate(m['bones']):
            actual=r.pose.bones[b].matrix@r.data.bones[b].matrix_local.inverted_safe()
            err=float(np.abs(np.array(actual)-D[j,i,k]).max())
            rec['matrix_error']=max(err,rec['matrix_error'])
        assert rec['matrix_error']<1.e-4,rec['matrix_error']
        meta=m['frames'][i]
        for key,pos in meta['world'].items():
            co=world_to_camera_view(s,cam,Vector(pos));uv=meta['xy'][key]
            err=float(np.linalg.norm([co.x*960-uv[0],(1.-co.y)*402-uv[1]]))
            rec['reprojection_error_px']=max(err,rec['reprojection_error_px'])
        assert rec['reprojection_error_px']<.03,rec['reprojection_error_px']
        bounds=[]
        if dense:
            P=np.array(cam.calc_matrix_camera(dg,x=960,y=402)@cam.matrix_world.inverted_safe(),dtype='f')
            raster=np.zeros((402,960),np.uint8)
        for ob in surfaces[j]:
            g=ob.evaluated_get(dg);bounds.extend([g.matrix_world@Vector(v) for v in g.bound_box])
            if dense and len(g.data.vertices)>=2600:
                world=verts(ob,dg);x,y,_,d=np.einsum('ij,kj->ik',P[:,:3],world)+P[:,3,None]
                ix=(480+480*x/d).astype(int);iy=(201-201*y/d).astype(int)
                ok=(ix>=0)&(ix<960)&(iy>=0)&(iy<402)&(d>.01);raster[iy[ok],ix[ok]]=1
        if dense:coverage[i,j]=np.packbits(raster,axis=-1)
        lower=np.min(bounds,axis=0);upper=np.max(bounds,axis=0)
        rec['minimum_z_per_frame'][str(f)]=round(float(lower[2]),6)
        rec['bounds_min']=np.minimum(rec['bounds_min'],lower).tolist()
        rec['bounds_max']=np.maximum(rec['bounds_max'],upper).tolist()
    left.append(np.array(rigs[1].matrix_world@rigs[1].pose.bones['Foot.L'].head))
    right.append(np.array(rigs[1].matrix_world@rigs[1].pose.bones['Foot.R'].head))
    if f>=2695:plant.append(np.array(rigs[0].matrix_world@rigs[0].pose.bones['Foot.L'].head))
    found=ctrl.matrix_world.copy();q=p['gx'][i]
    mount.append((found.translation-Vector(q['origin'])).length)
    angles.append(float(np.abs(np.array(found.to_3x3())-np.array(q['matrix'])).max()))
    crest=found@Vector((.248,0,0))
    crown.append((crest-Vector(q['contact'])).length)
    assert abs(float(carriage.location.x)-.094*ctrl['deploy'])<5.e-6
    gstate.append([ctrl[k] for k in ['charge','deploy','jaw']])
    if f>=2676:
        giant=rigs[1];bone=giant.pose.bones['Hand.R']
        wrist=giant.matrix_world@bone.head
        palm.append((wrist-Vector(q['hw'])).length);tracks.append(np.array(found.inverted_safe()@wrist))
    if '--interface' in args:
        if f in (2676,2677,2678,2687,2701):audit_hand(f,dg)
        if 2685<=f<=2691:
            free=verts(shot.all_objects['S  /  Glove.L'],dg)
            other=verts(shot.all_objects['H  /  Sculpted hand.R'],dg)
            np.savez(root/'scratch'/f'brace{f}.npz',free=free,other=other)
    print('REPLAY',f,'mount %.4f mm'%(mount[-1]*1000),'ground',*(a['minimum_z_per_frame'][str(f)] for a in report['actors']),flush=True)
assert max(mount)<.00002 and max(crown)<.00002 and max(angles)<.00003 and max(palm)<.00002
travel=lambda v:float(np.max(np.linalg.norm(np.asarray(v)-v[0],axis=1)))
drivers=[]
for ob in [*bpy.data.objects,*bpy.data.lights,*[m.node_tree for m in bpy.data.materials if m.node_tree]]:
    if not ob.animation_data:continue
    for d in ob.animation_data.drivers:
        assert d.driver.is_valid and d.driver.is_simple_expression,ob.name
        drivers.append(d)
report['wrist_mount']=dict(unit='millimeters unless noted',module_objects=len(gx.all_objects),
    simple_drivers=len(drivers),axis_matrix_error=max(angles),wrist=max(mount)*1000.,crest=max(crown)*1000.,
    hand_target=max(palm)*1000.,relative_wrist_drift_from_2676=travel(tracks)*1000.,
    state_order=['charge','deploy','jaw'],states=np.asarray(gstate).round(5).tolist())
report['plants_mm']=dict(Hulk_L=travel(left)*1000.,Hulk_R=travel(right)*1000.,Spider_Man_L_since_2695=travel(plant)*1000.)
assert max(report['plants_mm'].values())<.03
assert report['wrist_mount']['relative_wrist_drift_from_2676']<.05
if dense:np.save(root/'scratch'/'native_coverage.npy',coverage)
dest=root/('proofs/validation.json' if report['file']=='Catch.blend' and full else 'scratch/validation.json')
dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('Wrist drift mm',report['wrist_mount']['relative_wrist_drift_from_2676'],'plants',report['plants_mm'])
print('PASS',dest)
