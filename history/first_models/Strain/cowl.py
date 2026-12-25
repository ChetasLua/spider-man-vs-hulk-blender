"""Adapt the Mask workshop's seven anatomical head parts to the tracked S56 performance."""
from stage import *
import json,shading
SOURCE=D.parent/'Mask'/'Source'/'construction.npz'
def wardrobe():
    # Re-use only the physical weave and perforated diffuser networks, not the Mask sensor input.
    def relay(_):
        group=bpy.data.node_groups.new('Surface | physical relay','ShaderNodeTree')
        group.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
        group.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
        a=group.nodes.new('NodeGroupInput');b=group.nodes.new('NodeGroupOutput')
        group.links.new(a.outputs[0],b.inputs[0]);return group
    make=shading.calibration_group;shading.calibration_group=relay
    try:result=shading.materials(None)
    finally:shading.calibration_group=make
    for k,ma in result.items():
        t=ma.node_tree;bs=next(o for o in t.nodes if o.type=='BSDF_PRINCIPLED')
        for node in list(t.nodes):
            if node.type=='GROUP':t.nodes.remove(node)
        output=next(o for o in t.nodes if o.type=='OUTPUT_MATERIAL')
        t.links.new(bs.outputs[0],output.inputs[0]);output.location=(383,260)
        if k=='Suit':
            bs.inputs['Specular IOR Level'].default_value=.105
            bs.inputs['Roughness'].default_value=.631
            bs.inputs['Sheen Weight'].default_value=.037
        if k=='Mesh lens':
            bs.inputs['Emission Strength'].default_value=.181
            bs.inputs['Roughness'].default_value=.543
            bs.inputs['Coat Weight'].default_value=.047
        if k=='Bezel':bs.inputs['Base Color'].default_value=(.005,.009,.012,1.)
    return result
# Local rotations for the weight-painted jaw, paired optical stops and an additive neck tremor.
FACE=[(2702,1.46,.114,.058),(2705,3.08,.206,.097),(2707,3.66,.252,.154),(2709,2.4,.172,.176),
    (2712,1.12,.116,.114),(2714,2.46,.124,.072),(2716,1.99,.028,.047),(2719,2.61,.123,.014),
    (2722,3.56,.248,.181),(2724,2.1,.112,.071),(2727,1.83,-.027,.034),(2730,.361,-.071,-.021),
    (2734,.691,-.134,-.053),(2737,.71,-.101,-.018),(2740,.3,-.132,-.026),(2746,.199,-.157,-.039)]
def at(v):
    return (np.array(v)[...,[0,2,1]]*[S,S,-S]).astype('f')
def setup(sc,lift=True):
    data=np.load(SOURCE);index=json.loads(str(data['index']))
    mats=wardrobe()
    ro=col(sc,'01   /   Mask  •  controls')
    c=col(sc,'02   /   Mask  •  cowl and optical stacks')
    root=empty(ro,'CTRL | Cranial trajectory',None,.125)
    pivot=empty(ro,'CTRL | Neck offset',root,.084);pivot.empty_display_type='CIRCLE';pivot.location=at([0.,53.,22.])
    head=empty(ro,'Mask | Cowl coordinates',pivot,.014);head.location=-pivot.location
    jaw=empty(ro,'CTRL | Jaw',head,.052);jaw.location=at([0.,29.,-16.]);jaw.empty_display_type='CIRCLE'
    parts={'Head':head};eyes=[]
    for a,s,name in [('Near',-1,'R'),('Far',1,'L')]:
        o=empty(ro,'CTRL | Optical stop.'+name,head,.02);o.empty_display_type='SPHERE'
        o.location=at([s*59.,-25.,-100.])
        g.prop(o,'Shutter',.0,-.25,1.,'Mechanical aperture closure independent of the other lens.')
        t=empty(ro,'Origin | Optics.'+name,o,.01);t.location=-o.location
        parts[a]=t;eyes.append(o)
    for f in T:
        e=VIEW[f];key(root,f,e.head,e.turn)
    action_name(root,'Cowl | 45-frame solve');linear(root)
    for f,j,a,b in FACE:
        jaw.rotation_euler.x=deg(j)
        jaw.keyframe_insert(data_path='rotation_euler',frame=f)
        for eye,t in zip(eyes,[a,b]):
            eye['Shutter']=float(t);eye.keyframe_insert(data_path='["Shutter"]',frame=f)
    items=[]
    for j,record in enumerate(index[:7]):
        name,k,channels,sub,solid,jawm,caps=record
        pts=data['v%d'%j][10]
        xyz=at(pts);faces=data['f%d'%j].tolist()
        if caps:
            end,n=caps
            if end=='both':faces.append(list(range(n)))
            faces.append(list(reversed(range(len(pts)-n,len(pts)))))
        ob=mesh(c,name,xyz,faces);ob.parent=parts[k];m=ob.data
        for a in ([channels] if isinstance(channels,str) else channels):m.materials.append(mats[a])
        if 'mat%d'%j in data:m.polygons.foreach_set('material_index',np.asarray(data['mat%d'%j],np.int32))
        if 'uv%d'%j in data:
            uv=m.uv_layers.new(name='Pattern')
            vi=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',vi)
            co=data['uv%d'%j][vi].copy()
            if k=='Head':
                q=co[:len(data['f%d'%j])*4].reshape(-1,4,2)
                seam=np.ptp(q[:,:,0],axis=1)>.6
                q[:,:,0]+=((q[:,:,0]<.2)&seam[:,None])
            uv.data.foreach_set('uv',co.astype('f').ravel())
        if 'focus%d'%j in data:
            ob.shape_key_add(name='Rest • open')
            sh=ob.shape_key_add(name='Aperture • close',from_mix=False)
            sh.data.foreach_set('co',at(data['focus%d'%j]).ravel())
            sh.slider_min=-.25
            g.drive(sh,'value',None,eyes[0 if k=='Near' else 1],'Shutter',['Shutter'])
        if jawm:
            vg=ob.vertex_groups.new(name='Jaw | weighted')
            x,y,z=pts.T
            w=np.rint(192*np.vectorize(soft)((y-27.)/68.)*np.vectorize(soft)((57.-z)/78.)).astype(np.int32)
            for v in np.unique(w):
                if v:vg.add(np.nonzero(w==v)[0].tolist(),v/192.,'REPLACE')
            hook=ob.modifiers.new('Jaw hinge','HOOK')
            hook.object=jaw;hook.vertex_group=vg.name;hook.falloff_type='NONE';hook.strength=1.
            hook.matrix_inverse=Matrix.Translation(-jaw.location)
        if sub:
            mod=ob.modifiers.new('Fabric continuity','SUBSURF');mod.levels=1;mod.render_levels=sub;mod.quality=3
        if solid:
            mod=ob.modifiers.new('Machined shell','SOLIDIFY');mod.thickness=solid*S;mod.offset=-1.
        items.append(ob)
    print('MASK',len(items),'parts',sum(len(o.data.vertices) for o in items),'vertices',flush=True)
    return items,root,head
def register(sc,items,handle):
    captures=[
      (2702,SRC/'face2702.png',(245,155,509,468),[(2702,.957),(2704,.81),(2706,.18),(2707,.0),(2746,.0)],1.008),
      (2709,SRC/'face2709.png',(399,69,682,270),[(2702,.0),(2705,.0),(2708,.548),(2709,.85),(2711,.67),(2714,.0),(2746,.0)],1.),
      (2716,SRC/'face2716.png',(335,119,602,454),[(2702,.0),(2712,.0),(2714,.331),(2716,.93),(2720,.676),(2723,.61),(2725,.0),(2746,.0)],1.),
      (2737,SRC/'face2737.png',(344,69,651,448),[(2702,.0),(2705,.0),(2706,.187),(2708,.0),(2711,.0),(2713,.44),(2715,.0),(2723,.0),(2725,.52),(2729,.73),(2734,.868),(2737,.974),(2740,.89),(2743,.689),(2746,.54)],1.)]
    finish.calibrate(sc,items,captures,handle,'Cowl',base=True)
