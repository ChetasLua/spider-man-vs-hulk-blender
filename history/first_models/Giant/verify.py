"""Standalone readback: blender -b Giant.blend --offline-mode --disable-autoexec -t 4 --python-exit-code 1 -P verify.py"""
import bpy,bmesh,json
from pathlib import Path
from mathutils import Vector
from math import degrees,atan2
B=Path(__file__).resolve().parent
scenes=sorted(bpy.data.scenes,key=lambda x:x.name)
assert len(scenes)==3,[x.name for x in scenes]
match,studio,clay=scenes
assert (match.frame_start,match.frame_end)==(3295,3295)
assert (match.render.resolution_x,match.render.resolution_y)==(3840,2160)
assert all((s.frame_start,s.frame_end)==(3269,3347) for s in [studio,clay])
assert all(s.camera for s in scenes)
assert all(s.cycles.device=='CPU' and 1<=s.render.threads<=4 for s in scenes)
assert clay.view_layers[0].material_override.name.startswith('S   |   Clay')
assert all(node.type!='TEX_IMAGE' for node in clay.view_layers[0].material_override.node_tree.nodes)
assert not any(x.sequence_editor and len(x.sequence_editor.strips_all) for x in scenes)
assert not any(x.use_nodes for x in scenes)
assert not bpy.data.libraries
assert not bpy.data.movieclips
im=[a for a in bpy.data.images if a.source=='FILE' and a.packed_file]
assert len(im)==1 and tuple(im[0].size)==(3840,2160)
middle=((2160//2)*3840+1920)*4
assert max(im[0].pixels[middle:middle+3])>.0008
assert not any(a.source in ('MOVIE','SEQUENCE') for a in bpy.data.images)
objects=[o for o in match.objects if o.type=='MESH']
assert len(objects)==48,len(objects)
assert {o.data for o in objects}=={o.data for o in studio.objects if o.type=='MESH'}
assert len([o for o in objects if o.name.startswith(('Lower','Upper'))])==23
assert sum(len(o.data.vertices) for o in objects)==645543
assert len([o for o in objects if o.name.startswith(('Wet rim','Lashes'))])==4
assert len([o for o in match.objects if o.type=='LIGHT'])==8
assert all(o.data.uv_layers.get('Exposure 3295') for o in objects)
assert all(o.data.attributes.get('Registration') for o in objects)
for obj in studio.objects:
    if obj.type!='MESH':continue
    assert obj.material_slots[0].link=='OBJECT'
    mat=obj.active_material
    assert mat.name.startswith('S   |   '),mat.name
    assert not any(n.type=='EMISSION' for n in mat.node_tree.nodes)
focus=next(o for o in objects if o.name.startswith('Sculpt'))
assert len(focus.data.vertices)==201618,len(focus.data.vertices)
assert len(focus.data.shape_keys.key_blocks)==6
assert len(focus.vertex_groups)==6
shell=bmesh.new()
shell.from_mesh(focus.data)
open_edges=sum(not edge.is_manifold for edge in shell.edges)
signed_volume=float(shell.calc_volume(signed=True))
shell.free()
assert open_edges==0,open_edges
assert signed_volume>1.,signed_volume
assert all(x.animation_data and x.animation_data.action for x in (focus.data.shape_keys,clay.camera))
bpy.context.window.scene=studio
root_obj=bpy.data.objects.get('00 | Base tracking')
studio_obj=next(o for o in studio.objects if o.data==focus.data)
assert len(root_obj.animation_data.action.fcurves.find('location',index=0).keyframe_points)==79
companion=[o for o in studio.objects if o.type=='MESH' and o!=studio_obj and o.data.shape_keys]
assert len(companion)==7,len(companion)
gaze=[o for o in studio.objects if o.name.startswith('Gaze |')]
assert len(gaze)==2 and all(o.animation_data and o.animation_data.action for o in gaze)
poses=[]
for f in [3269,3295,3317,3326,3347]:
    studio.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    root=root_obj.evaluated_get(dg)
    vals=[round(b.value,4) for b in studio_obj.evaluated_get(dg).data.shape_keys.key_blocks[1:]]
    master_keys=studio_obj.evaluated_get(dg).data.shape_keys.key_blocks
    for accessory in companion:
        for k in accessory.evaluated_get(dg).data.shape_keys.key_blocks[1:]:
            assert abs(k.value-master_keys[k.name].value)<.0001
    if f==3295:
        assert all(max(map(abs,o.evaluated_get(dg).rotation_euler))<1.e-6 for o in gaze)
        assert max(map(abs,vals))<.0001,vals
        assert root.location.length<1.e-6
    if f==3317:assert min(vals[:2])>.98,vals
    if f==3326:assert vals[2]>.94,vals
    if f==3269:
        assert abs(root.rotation_euler.y)>.13
        assert all(abs(o.evaluated_get(dg).rotation_euler.x)>.01 for o in gaze)
    poses.append({'source_frame':f,'facial_weights':vals,'roll_degrees':round(degrees(root.rotation_euler.y),4)})
bpy.context.window.scene=clay
angles=[]
for f in [3269,3295,3347]:
    clay.frame_set(f)
    d=clay.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.to_3x3() @ Vector((0,0,-1))
    angles.append(round(degrees(atan2(-d.x,d.y)),2))
assert abs(angles[2]-angles[0])>148,angles
assert any(t.name=='START HERE' for t in bpy.data.texts)
result={
 'status':'PASS','blender':bpy.app.version_string,
 'scenes':[s.name for s in scenes],
 'geometry':{'independent_mesh_parts':len(objects),'unique_vertices':sum(len(o.data.vertices) for o in objects),
             'unique_polygons':sum(len(o.data.polygons) for o in objects),'face_vertices':len(focus.data.vertices),
             'face_nonmanifold_edges':open_edges,'face_signed_volume_in_cubic_blender_units':round(signed_volume,5)},
 'synchronized_secondary_meshes':len(companion),'animated_eye_pivots':len(gaze),'light_objects':8,
 'embedded_exposures':len(im),'movie_files':0,'master_gate':[3840,2160],'pose_checks':poses,'inspection_yaws':angles}
(B/'proof').mkdir(exist_ok=True)
(B/'proof'/'readback.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('GIANT • READBACK',json.dumps(result,ensure_ascii=False))

