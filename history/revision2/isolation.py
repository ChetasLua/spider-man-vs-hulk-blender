"""Build guard for the geometry-only revision, Blender 4.5.
Eliminate all raster texture sources, even still and generated tiles, before look development.
This code never reads the decoded reference or color tables.
"""
import bpy,os,re,math,sys,json
from pathlib import Path
def trees():
    seen=set()
    for group in (bpy.data.materials,bpy.data.worlds,bpy.data.lights,bpy.data.scenes,bpy.data.node_groups,bpy.data.textures):
        for id in group:
            g=id if isinstance(id,bpy.types.NodeTree) else getattr(id,'node_tree',None)
            if g and g.as_pointer() not in seen:
                seen.add(g.as_pointer());yield g,id
def linked(socket):
    return socket.links[0].from_socket if socket.is_linked else None
def replace(g,orig,native):
    for edge in list(orig.links):
        g.links.new(native,edge.to_socket)
def untap(g,item):
    n=item.node
    if item.is_linked:g.links.remove(item.links[0])
def trim(g):
    # Remove only orphaned branches made by the old optical finish. An unused node can
    # still drive another datablock; do not strip arbitrary material animation.
    outputs=[n for n in g.nodes if n.type in {'OUTPUT_MATERIAL','OUTPUT_WORLD','OUTPUT_LIGHT','GROUP_OUTPUT','OUTPUT_AOV'}]
    if not outputs:return
    found=set();stack=outputs[:]
    while stack:
        q=stack.pop()
        if q in found:continue
        found.add(q)
        if q.parent:found.add(q.parent)
        for pin in q.inputs:
            stack.extend(e.from_node for e in pin.links)
    for n in list(g.nodes):
        if n not in found and n.type!='FRAME':
            if g.animation_data:
                ref=n.path_from_id()
                for d in list(g.animation_data.drivers):
                    if d.data_path.startswith(ref+'.'):g.animation_data.drivers.remove(d)
                act=g.animation_data.action
                if act and hasattr(act,'fcurves') and act.users<=1:
                    for d in list(act.fcurves):
                        if d.data_path.startswith(ref+'.'):act.fcurves.remove(d)
            g.nodes.remove(n)
def fabric(g,n,desc,vector,origin):
    def new(kind,dx,dy):
        a=g.nodes.new('ShaderNode'+kind);a.location=(origin[0]+dx,origin[1]+dy);a.label='R2  /  procedural';return a
    w=g.links.new
    if vector is None:
        tex=new('TexCoord',-1210,320)
        vector=tex.outputs['Generated']
    if any(m in desc for m in ('derivative','03295','3295.png','exposure 3295')):
        # Retire the photographed skin-grain ratio. All five taps identically neutral.
        v=new('Value',-30,0);v.outputs[0].default_value=.5;return v.outputs[0]
    if any(m in desc for m in ('granite','gravel','sealer')):
        geo=new('NewGeometry',-1440,346);p=geo.outputs['Position']
        def grit(freq,dy):
            v=new('TexNoise',-1180,dy);v.inputs['Scale'].default_value=freq;v.inputs['Detail'].default_value=5.8
            v.inputs['Roughness'].default_value=.669;w(p,v.inputs['Vector']);return v.outputs['Fac']
        mix=new('MixRGB',-790,267);mix.inputs[0].default_value=.47
        w(grit(71,560),mix.inputs[1]);w(grit(618,70),mix.inputs[2])
        rx=new('ValToRGB',-407,97);w(mix.outputs[0],rx.inputs[0]);r=rx.color_ramp
        r.elements[0].position=.267;r.elements[0].color=(.013,.011,.014,1.)
        r.elements[1].position=.774;r.elements[1].color=(.298,.25,.181,1.)
        for t,c in [(.379,(.03,.025,.021)),(.465,(.078,.058,.039)),(.54,(.129,.112,.089)),(.609,(.17,.163,.158))]:
            e=r.elements.new(t);e.color=(*c,1.)
        return rx.outputs[0]
    if any(m in desc for m in ('lens','perfor','holes','diffus','mesh tile','lentic','micropore','eyepiece','optical stop','mesh light')):
        # Soft punched apertures, using the original UV coordinates, no tiles.
        a=new('VectorMath',-920,173);a.operation='ADD';w(vector,a.inputs[0]);a.inputs[1].default_value=(.5,.5,0)
        b=new('VectorMath',-716,173);b.operation='FRACTION';w(a.outputs[0],b.inputs[0])
        d=new('VectorMath',-523,173);d.operation='DISTANCE';w(b.outputs[0],d.inputs[0]);d.inputs[1].default_value=(.5,.5,0)
        c=new('MapRange',-310,173);c.interpolation_type='SMOOTHSTEP';c.clamp=True
        for i,x in enumerate((.185,.302,.17,.922)):c.inputs[i+1].default_value=x
        w(d.outputs['Value'],c.inputs[0]);return c.outputs[0]
    if any(m in desc for m in ('weave','woven','knit','microtexture','hosiery','filament','warp','braid')):
        a=new('VectorMath',-850,180);a.operation='SCALE';a.inputs['Scale'].default_value=6.283185;w(vector,a.inputs[0])
        b=new('VectorMath',-654,180);b.operation='COSINE';w(a.outputs[0],b.inputs[0])
        d=new('VectorMath',-440,180);d.operation='DOT_PRODUCT';d.inputs[1].default_value=(.53,.47,0);w(b.outputs[0],d.inputs[0])
        c=new('MapRange',-243,180);c.interpolation_type='SMOOTHSTEP';c.clamp=True
        for i,x in enumerate((-.71,.44,.49,.934)):c.inputs[i+1].default_value=x
        w(d.outputs['Value'],c.inputs[0]);return c.outputs[0]
    t=new('TexNoise',-296,152);t.noise_dimensions='3D'
    t.inputs['Scale'].default_value=54. if linked(n.inputs[0]) else 190.
    t.inputs['Detail'].default_value=4.3;t.inputs['Roughness'].default_value=.684
    t.inputs['Distortion'].default_value=.31;w(vector,t.inputs['Vector'])
    return t.outputs['Fac']
def isolate(scene):
    b=bpy.data
    logs=dict(external_libraries=[x.filepath for x in b.libraries],retired_images=[k.name for k in b.images if k.source!='VIEWER'],controls=0,mixes=0,substitutions=[],linked_objects=0)
    assert not any(o.is_missing for o in b.objects),'absent library assets'
    for lib in b.libraries:
        ref=Path(bpy.path.abspath(lib.filepath,library=lib.parent))
        assert ref.is_file(),('absent library',ref)
    if len(b.libraries):
        logs['linked_objects']=sum(o.library is not None for o in scene.objects)
        bpy.context.window.scene=scene
        bpy.ops.object.make_local(type='ALL')
        bpy.context.view_layer.update()
    for s in list(b.scenes):
        if s!=scene:b.scenes.remove(s,do_unlink=True)
    for t in list(b.texts):b.texts.remove(t,do_unlink=True)
    for o in b.objects:
        if o.type=='CAMERA':o.data.show_background_images=False
        for k in ('registration','pigment','Dye','Surface','Capture'):
            if k in o and isinstance(o[k],(float,int)):
                o[k]=0.;logs['controls']+=1
        for mod in list(o.modifiers):
            if mod.type in ('UV_PROJECT',):o.modifiers.remove(mod)
    for g,owner in list(trees()):
        imgs=[n for n in g.nodes if n.type in {'TEX_IMAGE','TEX_ENVIRONMENT','IMAGE','MOVIECLIP','TEX_IES'}]
        if not imgs:continue
        # Peel a stack in reverse so that each previous physical shader becomes visible.
        for node in list(g.nodes)[::-1]:
            if node.type!='MIX_SHADER':continue
            x=linked(node.inputs[2]);base=linked(node.inputs[1])
            if x is None or base is None or x.node.type!='EMISSION':continue
            source=linked(x.node.inputs['Color'])
            if source is not None and source.node in imgs:
                replace(g,node.outputs[0],base);logs['mixes']+=1
        for n in imgs:
            if n.type not in ('TEX_IMAGE','TEX_ENVIRONMENT'):
                raise ValueError('Non-shader external node '+owner.name+' '+n.name)
            label=' '.join([owner.name,n.label,n.parent.label if n.parent else '',n.image.name if n.image else '',n.image.filepath if n.image else '']).lower()
            logs['substitutions'].append([owner.name,n.image.name if n.image else 'empty'])
            if 'Alpha' in n.outputs:
                for edge in list(n.outputs['Alpha'].links):
                    socket=edge.to_socket;g.links.remove(edge)
                    try:socket.default_value=0.
                    except (TypeError,ValueError):pass
            if n.outputs[0].is_linked:
                p=linked(n.inputs['Vector'])
                out=fabric(g,n,label,p,n.location.copy())
                replace(g,n.outputs[0],out)
            g.nodes.remove(n)
        if isinstance(owner,bpy.types.Material):trim(g)
    for group in (b.movieclips,b.sounds,b.images):
        for item in list(group):
            if getattr(item,'source',None)=='VIEWER':continue
            group.remove(item,do_unlink=True)
    for tex in list(b.textures):
        if tex.type=='IMAGE':b.textures.remove(tex,do_unlink=True)
    if scene.sequence_editor:scene.sequence_editor_clear()
    scene.render.use_sequencer=False
    b.orphans_purge(do_recursive=True)
    if b.libraries:
        for lib in list(b.libraries):
            if not lib.users_id:b.libraries.remove(lib)
    bpy.context.view_layer.update()
    return logs
def audit(scene):
    b=bpy.data
    banned=[(owner.name,n.name) for g,owner in trees() for n in g.nodes if n.type in {'IMAGE','TEX_IMAGE','TEX_ENVIRONMENT','MOVIECLIP','TEX_IES'}]
    x=dict(scene=scene.name,external=[q.name for q in b.libraries],raster_nodes=banned,
      images=[q.name for q in b.images if q.source!='VIEWER'],videos=len(b.movieclips),audio=len(b.sounds),
      strips=sum(len(q.sequence_editor.strips) for q in b.scenes if q.sequence_editor),missing=[q.name for q in b.objects if q.is_missing],
      projectors=[[o.name,m.name] for o in b.objects for m in o.modifiers if m.type=='UV_PROJECT'],
      objects=len(scene.objects),render_meshes=sum(o.type=='MESH' and not o.hide_render for o in scene.objects),
      vertices=sum(len(q.vertices) for q in b.meshes),materials=len(b.materials),actions=len(b.actions),
      lights=len(b.lights),rigs=len(b.armatures),bones=sum(len(z.bones) for z in b.armatures))
    for k in ('external','raster_nodes','images','videos','audio','strips','projectors','missing'):assert not x[k],(k,x[k][:12] if isinstance(x[k],list) else x[k])
    assert x['render_meshes'] and x['vertices']>200 and scene.camera
    return x
