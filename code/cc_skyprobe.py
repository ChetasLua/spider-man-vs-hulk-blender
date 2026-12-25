import bpy,sys
t=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=t[0],load_ui=False)
s=bpy.context.scene;w=s.world
print('WORLD',w.name if w else None,w.use_nodes if w else '')
if w and w.use_nodes:
    for n in w.node_tree.nodes:
        print('N',n.name,n.type,n.label,[ (i.name,(tuple(round(x,3) for x in i.default_value) if hasattr(i.default_value,'__len__') else round(i.default_value,3))) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked and not isinstance(i.default_value,str)][:8])
        if n.type=='VALTORGB':print('   RAMP',[(round(e.position,3),tuple(round(c,3) for c in e.color)) for e in n.color_ramp.elements])
    for l in w.node_tree.links:print('L',l.from_node.name,l.from_socket.name,'>',l.to_node.name,l.to_socket.name)
    ad=w.node_tree.animation_data
    if ad and ad.action:print('ANIM',[fc.data_path for fc in ad.action.fcurves][:20] if hasattr(ad.action,'fcurves') else 'x')
for o in s.objects:
    if any(k in o.name.lower() for k in ('sky','cloud','dome','horizon')):print('OBJ',o.name,o.type,o.hide_render,tuple(round(v,1) for v in o.dimensions),[m.name for m in o.data.materials] if o.type=='MESH' else '')
