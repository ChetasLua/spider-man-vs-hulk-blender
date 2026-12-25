import bpy,sys,os
sys.path.insert(0,'code')
from lab import lampconfig
import numpy as np
a=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.open_mainfile(filepath=a[0],load_ui=False);s=bpy.context.scene;f=int(a[1]);s.frame_set(f);lampconfig(s,8,4,20)
v=s.view_layers[0];P=['diffuse_color','diffuse_direct','glossy_color','glossy_direct','subsurface_direct','emit','transmission_direct','subsurface_color','diffuse_indirect','glossy_indirect']
for p in P:
    if hasattr(v,'use_pass_'+p):setattr(v,'use_pass_'+p,True)
s.use_nodes=True;t=s.node_tree;r=next((n for n in t.nodes if n.type=='R_LAYERS'),None) or t.nodes.new('CompositorNodeRLayers');s.render.use_compositing=True;s.render.use_sequencer=False
o=t.nodes.new('CompositorNodeOutputFile');o.base_path='/tmp/pass';o.format.file_format='PNG';o.file_slots.clear()
for x in r.outputs:
    if x.enabled and any(k in x.name.lower() for k in ('diff','gloss','subsurf','emit','trans','volume')):
        o.file_slots.new(x.name.replace(' ',''));t.links.new(x,o.inputs[-1])
bpy.ops.render.render(write_still=False)
