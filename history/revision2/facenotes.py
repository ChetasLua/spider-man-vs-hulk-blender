import bpy
sc=bpy.context.scene;sc.frame_set(3143)
C=sc.camera
print('CAMERA',C.name,C.matrix_world, C.data.lens, C.data.dof.use_dof,C.data.dof.focus_distance, sc.view_settings.view_transform,sc.view_settings.exposure,sc.view_settings.look,sc.render.resolution_x,sc.render.resolution_y)
for o in sc.objects:
 if o.hide_render:continue
 if o.type=='LIGHT':print('KEY',o.name, o.data.type, tuple(round(p,3) for p in o.matrix_world.translation),o.data.energy, o.data.color[:])
 elif o.type=='ARMATURE':print('ARM',o.name,[(b.name,tuple(o.matrix_world@b.head)) for b in o.pose.bones if any(t in b.name.lower() for t in ('head','eye'))])
 elif o.name.startswith('H  ') or any(t in o.name.lower() for t in ('eye','iris','brow','cheek','lid','tear','tooth','teeth','face','jaw','lip')): print('OBJ',o.name,[p.name for p in o.material_slots],tuple(round(x,4) for x in o.dimensions))
for m in bpy.data.materials:
 if not m.use_nodes or not any(x in m.name.lower() for x in ['skin','iris','eye','tear','mouth','brow','lip','face','gum','hair','enamel','teeth','tooth']):continue
 print('MAT',m.name,[(n.label or n.name,[(p.name, str(p.default_value) if not p.is_linked else 'L') for p in n.inputs if p.name in ('Base Color','Roughness','Specular IOR Level','Subsurface Weight','Normal','IOR','Coat Weight')]) for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'])
