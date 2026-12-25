"""cc_nail.py: Hulk's nails take the skin tone of the shot instead of pale horn."""
import bpy
def apply(s,c):
    r=[]
    for m in bpy.data.materials:
        if not m.use_nodes or not any(k in m.name.lower() for k in ('nail','horn','keratin')):continue
        for n in list(m.node_tree.nodes):
            if n.type=='BSDF_PRINCIPLED':
                b=n.inputs['Base Color']
                if b.is_linked:
                    x=m.node_tree.nodes.new('ShaderNodeMixRGB');x.blend_type='MULTIPLY';x.inputs[0].default_value=1.;x.inputs[2].default_value=(.22,.33,.30,1);m.node_tree.links.new(b.links[0].from_socket,x.inputs[1]);m.node_tree.links.new(x.outputs[0],b)
                else:b.default_value=(b.default_value[0]*.22,b.default_value[1]*.33,b.default_value[2]*.30,1)
                r.append(m.name)
    return {'nails':r,'all':[m.name for m in bpy.data.materials if any(o.data.materials and m.name in [q.name for q in o.data.materials if q] for o in s.objects if o.type=='MESH' and ('H' in o.name[:3] or 'ulk' in o.name))][:40] if not r else []}
