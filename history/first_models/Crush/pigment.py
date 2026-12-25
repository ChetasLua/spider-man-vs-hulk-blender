"""Calibrate three isolated 4K fabric/dermis exposures on real anatomical surfaces.
Texture influence follows the keyed shot, lens direction and an editable registration slider.
"""
from cue import *
import forge as g
SETS={
2747:((15,69,956,446),[(2747,.919),(2754,.891),(2759,.866),(2766,.776),(2778,.653),(2779,.45),(2787,.458),(2796,.397),(2798,.082),(2801,.104),(2804,.398)]),
2778:((0,69,636,470),[(2747,.0),(2759,.0),(2766,.03),(2770,.167),(2775,.286),(2778,.409),(2779,.0),(2796,.0),(2798,.0),(2805,.0)]),
2794:((531,168,960,470),[(2779,.208),(2784,.236),(2787,.172),(2790,.365),(2793,.619),(2794,.734),(2796,.568),(2798,.213),(2802,.0)])}
def uv(o,cam,box,layer,dg):
    q=o.evaluated_get(dg)
    if len(q.data.vertices)<len(o.data.vertices):return False
    x,y,right,bottom=box
    if o.data.shape_keys and o.data.shape_keys.key_blocks.get('Pose • 2778'):
        source=np.empty(3*len(o.data.vertices),dtype='f')
        o.data.shape_keys.key_blocks['Pose • 2778'].data.foreach_get('co',source)
    else:
        source=np.empty(3*len(q.data.vertices),dtype='f')
        q.data.vertices.foreach_get('co',source)
    source=source.reshape(-1,3)[:len(o.data.vertices)]
    matrix=cam.rot.transposed().to_4x4()@Matrix.Translation(-cam.eye)@q.matrix_world
    m=np.asarray(matrix,dtype='d')
    at=np.einsum('ij,kj->ik',source,m[:3,:3])+m[:3,3]
    depth=np.maximum(.001,at[:,1])
    coords=np.stack([((480.-x)+cam.fx*at[:,0]/depth)/(right-x),
           ((bottom-270.)+cam.fx*at[:,2]/depth)/(bottom-y)],axis=-1)
    loops=np.empty(len(o.data.loops),dtype='i')
    o.data.loops.foreach_get('vertex_index',loops)
    uv=o.data.uv_layers.new(name=layer,do_init=False)
    uv.data.foreach_set('uv',np.asarray(coords[loops],dtype='f').ravel())
    return True
def enrich(material,image,layer,handle,f,keys):
    ma=material.copy();ma.name='Optics %d | '%f+material.name
    nodes=ma.node_tree.nodes;wire=ma.node_tree.links.new
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    core=output.inputs['Surface'].links[0].from_socket
    xx,yy=output.location
    def n(name,x,y):
        a=nodes.new('ShaderNode'+name);a.location=(xx+x,yy+y);return a
    frame=n('UVMap',-1090,-1218);frame.uv_map=layer
    rgb=n('TexImage',-859,-1191);rgb.image=image;rgb.interpolation='Linear';rgb.extension='CLIP'
    rgb.label='Isolated surface exposure   •   '+str(f)
    wire(frame.outputs[0],rgb.inputs['Vector'])
    # Confidence is mounted to the source-facing sector. Side views fall back to the native shader.
    geo=n('NewGeometry',-1032,-1603)
    confidence=n('VectorMath',-783,-1670);confidence.operation='DOT_PRODUCT'
    axis={2747:(-.07,-.998,-.012),2778:(.137,-.989,-.018),2794:(-.236,-.971,.054)}[f]
    confidence.inputs[1].default_value=axis;wire(geo.outputs['Incoming'],confidence.inputs[0])
    gate=n('MapRange',-531,-1670);gate.clamp=True
    gate.inputs[1].default_value=.673;gate.inputs[2].default_value=.938
    wire(confidence.outputs['Value'],gate.inputs[0])
    def mul(x,y):
        z=n('Math',x,y);z.operation='MULTIPLY';return z
    alpha=mul(-279,-1399)
    wire(rgb.outputs['Alpha'],alpha.inputs[0]);wire(gate.outputs[0],alpha.inputs[1])
    timing=mul(-18,-1402)
    wire(alpha.outputs[0],timing.inputs[0])
    for t,k in keys:
        timing.inputs[1].default_value=k;timing.inputs[1].keyframe_insert(data_path='default_value',frame=t)
    slider=mul(198,-1402)
    wire(timing.outputs[0],slider.inputs[0])
    g.drive(slider.inputs[1],'default_value',None,handle,'registration',['registration'])
    e=n('Emission',112,-1034)
    e.inputs['Strength'].default_value={2747:1.36,2778:1.514,2794:1.16}[f]
    wire(rgb.outputs['Color'],e.inputs[0])
    mix=n('MixShader',485,-212)
    wire(slider.outputs[0],mix.inputs[0]);wire(core,mix.inputs[1]);wire(e.outputs[0],mix.inputs[2])
    output.location=(xx+810,yy-141);wire(mix.outputs[0],output.inputs['Surface'])
    return ma
def apply(scene,giant,spider):
    group=col(scene,'08   /   Finish   •   registration')
    handle=empty(group,'LOOK | Surface registration',None,.034)
    g.prop(handle,'registration',1.,0.,1.,'0 • physical only. 1 • blend isolated, surface-bound camera guides into the shot.')
    for f,(box,keys) in SETS.items():
        layer='Surface '+str(f)
        img=bpy.data.images.load(str(ROOT/'reference'/('paint%d.png'%f)),check_existing=True)
        img.name='Isolated material  |  '+str(f);img.pack();img.filepath='//reference/paint%d.png'%f
        if f==2747:
            objects=[o for o in giant if not any(v in o.name for v in ['Lower','Upper','Lashes','Silk'])]
        elif f==2778:
            objects=[o for o in scene.objects if o.type=='MESH' and o.name.startswith(('Hand.R  |','Keratin')) and
                not any(v in o.name for v in ['Thumb','Metacarpals','Shoulder','cuticle'])]
        else:
            objects=[o for o in spider.all_objects if o.type=='MESH' and any(t in o.name for t in ['Mask','Suit','Lens','Body','Eyes','Optic','skin','Anatomy'])]
        scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        cache={};count=0
        for o in objects:
            if not uv(o,C[f],box,layer,dg):continue
            for slot in o.material_slots:
                ma=slot.material
                if not ma or not ma.node_tree:continue
                if ma not in cache:cache[ma]=enrich(ma,img,layer,handle,f,keys)
                slot.link='OBJECT';slot.material=cache[ma]
            count+=1
        print('PIGMENT',f,count,'meshes',len(cache),'materials',flush=True)
    return handle

