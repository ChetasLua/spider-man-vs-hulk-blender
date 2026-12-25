"""S67 • the eye behind the punched lacquer.  Physical eyelids, globe, silk
web and both movable eyelouvres are preserved. No plates or image textures."""
import bpy,numpy as np,math
from mathutils import Vector
from keyring import card,scale
def multiply(m,socket,factor,x=0,y=0,label=''):
    g=m.node_tree
    if not socket.is_linked:
        v=socket.default_value
        if isinstance(factor,tuple):socket.default_value=tuple(a*b for a,b in zip(v,(*factor,1.)))
        else:socket.default_value=v*factor
        return
    old=socket.links[0].from_socket
    if isinstance(factor,tuple):
        n=g.nodes.new('ShaderNodeMixRGB');n.blend_type='MULTIPLY';n.inputs[0].default_value=1.
        g.links.new(old,n.inputs[1]);n.inputs[2].default_value=(*factor,1.)
    else:
        n=g.nodes.new('ShaderNodeMath');n.operation='MULTIPLY'
        g.links.new(old,n.inputs[0]);n.inputs[1].default_value=factor
    n.label=label or 'Specimen • balance';n.location=socket.node.location+Vector((-381+x,y))
    g.links.new(n.outputs[0],socket)
def locate(s,tag):
    return next(o for o in s.objects if o.type=='MESH' and tag in o.name)
def shape(o,fn,label):
    me=o.data
    if not me.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    assert me.shape_keys.use_relative
    num=len(me.vertices);raw=np.empty(num*3,dtype='f')
    me.shape_keys.reference_key.data.foreach_get('co',raw);p=raw.reshape(-1,3)
    mid=.5*(p.max(axis=0)+p.min(axis=0));q=fn(p,mid)
    if not np.isfinite(q).all():raise ValueError(o.name)
    key=o.shape_key_add(name=label,from_mix=False)
    key.data.foreach_set('co',np.ascontiguousarray(q,'f').ravel())
    key.value=1.;return [num,np.round(mid,5).tolist(),round(float(np.linalg.norm(q-p,axis=1).max()*1000.),4)]
def apply(s,ctx):
    if ctx['take']!='Reflection' or s.get('Pearl'):return {}
    f=3220;s.frame_set(f);bpy.context.view_layer.update()
    ret={'keys':{},'bs':{},'lights':[],'errors':[]}
    iris=locate(s,'Iris • radial');flash=locate(s,'Corneal glint')
    ret['keys']['iris']=shape(iris,lambda p,c:c+(p-c)*[.919,.96,.918]+[.00013,-.000083,-.000024],'14  /  Revealed sclera')
    ret['keys']['reflection']=shape(flash,lambda p,c:c+(p-c)*[2.23,1.06,3.13]+[-.00034,-.000099,.000041],'14  /  Window echo')
    for m in list(bpy.data.materials):
        if not m.use_nodes:continue
        bs=next((q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
        label=m.name.split('/')[-1].strip()
        if not bs:ret['bs'][label]=None;continue
        def tint(c,w=1.):
            multiply(m,bs.inputs['Base Color'],c,-190,210)
            multiply(m,bs.inputs['Emission Color'],c,-212,-1056)
            multiply(m,bs.inputs['Emission Strength'],w,-357,-1257)
        e=bs.inputs['Emission Strength'];ret['bs'][label]=[round(e.default_value,5),e.is_linked]
        if 'Revealing mesh' in m.name:
            tint((1.25,.92,.985),.976)
            multiply(m,bs.inputs['Specular IOR Level'],.72)
            bs.inputs['Coat Weight'].default_value=.046
        if 'Diffuser' in m.name:
            tint((1.27,1.06,1.098),2.41)
            for name,val in [('Emission Strength',1.238),('Emission Color',(.212,.526,.729,1.))]:
                pin=bs.inputs[name]
                for edge in list(pin.links):m.node_tree.links.remove(edge)
                pin.default_value=val
        if 'Scarlet knit' in m.name:
            tint((.958,1.623,1.384))
            multiply(m,bs.inputs['Roughness'],.92,-75,-407)
        if 'Pewter web' in m.name:
            tint((1.44,1.63,1.73))
            multiply(m,bs.inputs['Roughness'],.917,-57,-347)
        if 'Palm' in m.name or 'Dorsum' in m.name:
            tint((1.046,.681,.653))
        if 'Sclera' in m.name:tint((1.036,1.04,.993))
        if 'Iris' in m.name or 'Limbal' in m.name:tint((1.561,1.47,1.461))
        if 'Catchlight' in m.name:tint((.856,.914,1.023),.39)
    col=bpy.data.collections.new('14  /  The broken skylight');s.collection.children.link(col)
    def lamp(key,p,t,size,watt,tint,angle,ratio,tags):
        src=card(s,col,67,key,p,t,size,watt,tint,angle,ratio,.72)
        recv=bpy.data.collections.new('14  /  '+key)
        for ob in [o for o in s.objects if o.type=='MESH' and any(n in o.name for n in tags)]:recv.objects.link(ob)
        src.light_linking.receiver_collection=recv
        ret['lights'].append([key,watt,len(recv.objects)])
    lamp('Behind the slab',(-.119,.024,-.371),(-.048,.011,-.461),.067,.285,(.693,.909,1.),42,.514,['Far ring','Far diffuser','Thumb'])
    lamp('Bridge • dusty crimson',(-.083,.032,-.382),(-.042,.017,-.425),.037,.0212,(.923,.933,1.),38,1.853,['Mask','Web •','Near ring','Far ring'])
    lamp('Glass • cold reflection',(.088,.019,-.468),(.038,-.002,-.431),.018,.0232,(.516,.765,1.),49,3.084,['Near ring','Web •'])
    lamp('Globe • bounced return',(.021,.023,-.399),(.005,.001,-.421),.022,.00104,(1.,.958,.923),54,.671,['Iris','sclera','Pupil'])
    scale(s.camera.data,'dof.aperture_fstop',.465)
    lamp('Return through glass',(-.108,.009,-.392),(-.047,.007,-.431),.022,.0747,(1.,.823,.763),31,3.318,['Mask','Web •','Near ring','Far ring'])
    # Slight negative lift of a one stop diffusion history on the cowl.
    # Two compression plates opposite the incident blue light.
    lamp('Cold thread',(-.064,-.063,-.39),(-.047,-.014,-.421),.016,.0118,(.612,.707,1.),64,3.7,['Mask','Web •','Far ring'])
    for o in s.objects:
        if o.type=='LIGHT':
            if o.name.endswith('Cape return'):scale(o.data,'energy',.354)
            if o.name.endswith('Flag edge'):scale(o.data,'energy',.916)
            if o.name.endswith('Back light'):scale(o.data,'energy',.869)
    scale(s.camera.data,'shift_x',1.,-.0037)
    scale(s.camera.data,'shift_y',1.,.0031)
    s['Pearl']='1.6 • physical eye and visor';s.frame_set(ctx['start']);bpy.context.view_layer.update();return ret
