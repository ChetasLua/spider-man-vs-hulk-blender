import bpy
def apply(s,ctx):
    for m in bpy.data.materials:
        if not m.use_nodes or not any(k in m.name for k in ('Ashlar','Torn umber','Skin   •   live','Face   •   live','Thermal glazing  03','Scoring')):continue
        print('ND ##',m.name,m.users)
        nt=m.node_tree
        for n in nt.nodes:
            if n.type in('BSDF_PRINCIPLED',):
                i=n.inputs['Base Color'];print('ND  base',i.is_linked and (i.links[0].from_node.type,i.links[0].from_node.label,i.links[0].from_node.name),tuple(round(x,3) for x in i.default_value),'rough',n.inputs['Roughness'].default_value,'emis',n.inputs['Emission Strength'].default_value)
            if 'Ashlar' in m.name or 'umber' in m.name:
                if n.type in('MIX_RGB','VALTORGB','ATTRIBUTE','TEX_NOISE','TEX_VORONOI','MAP_RANGE','OBJECT_INFO','NEW_GEOMETRY','TEX_WHITE_NOISE','RGB','HUE_SAT','TEX_BRICK','VERTEX_COLOR','GROUP'):
                    print('ND   ',n.type,n.name,'|',n.label,'|',getattr(n,'attribute_name',''),getattr(n,'blend_type',''),[ (i.name,('<-'+i.links[0].from_node.name) if i.is_linked else (tuple(round(x,3) for x in i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else round(i.default_value,3) if isinstance(i.default_value,float) else i.default_value)) for i in n.inputs if hasattr(i,'default_value')][:6],[(round(e.position,2),tuple(round(x,3) for x in e.color)) for e in n.color_ramp.elements] if n.type=='VALTORGB' else '')
    ad=s.animation_data
    print('ND scene',[(f.data_path,[(k.co[0],round(k.co[1],3)) for k in f.keyframe_points][:40]) for f in ad.action.fcurves] if ad and ad.action else None)
    for o in bpy.data.objects:
        if 'panels' in o.name:print('ND attr',o.name,[a.name for a in o.data.color_attributes],[a.name for a in o.data.attributes][:12])
    return {}
