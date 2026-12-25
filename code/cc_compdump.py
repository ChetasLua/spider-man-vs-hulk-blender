import bpy,sys
a=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.open_mainfile(filepath=a[0],load_ui=False);s=bpy.context.scene;s.frame_set(int(a[1]))
print('C use',s.render.use_compositing,s.use_nodes)
if s.node_tree:
    for n in s.node_tree.nodes:print('C',n.name,n.type,n.label,n.mute,[(i.name,(tuple(round(x,3) for x in i.default_value) if hasattr(i.default_value,'__len__') else round(i.default_value,3))) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked and not isinstance(i.default_value,(str,bool))][:6],[(k,getattr(n,k)) for k in ('x','y','width','height','mask_width','mask_height') if n.type in('ELLIPSEMASK','BOXMASK') and hasattr(n,k)])
for o in s.objects:
    if o.type=='MESH' and not o.hide_render:
        h=[m.name for m in o.data.materials if m]
        if any(k in (o.name+' '.join(h)).lower() for k in ('glow','flare','haze','veil','dust','card','soft','bloom','cheek','breath','mist')):print('C OBJ',o.name,h,[round(v,2) for v in o.dimensions])
