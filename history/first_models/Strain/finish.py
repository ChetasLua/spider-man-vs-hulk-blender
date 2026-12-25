"""Fixed, model-space, alpha-limited surface swatches. No projector, movie or time-based image input."""
from pathlib import Path
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
def slider(c,name='LOOK | Optical pigment',amount=1.):
    handle=bpy.data.objects.new(name,None);c.objects.link(handle)
    handle.empty_display_type='CUBE';handle.empty_display_size=.034
    handle['pigment']=float(amount)
    handle.id_properties_ui('pigment').update(min=0.,max=1.,description='0 = physical. 1 = blend fitted still colors at the performance angle.')
    return handle
def project(scene,ob,box,layer,base=False,coords=None):
    # Build a frozen UV set. Sampling order is preserved through normal armature evaluation.
    cam=scene.camera
    dg=bpy.context.evaluated_depsgraph_get()
    q=ob.evaluated_get(dg)
    vertices=ob.data.vertices if base or len(q.data.vertices)!=len(ob.data.vertices) else q.data.vertices
    if coords is None:
        coords=np.empty(len(vertices)*3,dtype='f')
        vertices.foreach_get('co',coords)
        coords=coords.reshape(-1,3)
    assert len(coords)==len(ob.data.vertices)
    mm=cam.matrix_world.inverted_safe()@q.matrix_world
    m=np.asarray(mm,dtype='d')
    xyz=np.einsum('ij,kj->ik',coords,m[:3,:3])+m[:3,3]
    d=np.maximum(.001,-xyz[:,2])
    focal=cam.data.lens*960./cam.data.sensor_width
    px=(.5-cam.data.shift_x)*960.+focal*xyz[:,0]/d
    py=270.+960.*cam.data.shift_y-focal*xyz[:,1]/d
    left,top,right,bottom=box
    uv=np.stack([(px-left)/(right-left),(bottom-py)/(bottom-top)],axis=-1)
    idx=np.empty(len(ob.data.loops),dtype=np.int32)
    ob.data.loops.foreach_get('vertex_index',idx)
    dest=ob.data.uv_layers.new(name=layer,do_init=False)
    dest.data.foreach_set('uv',np.asarray(uv[idx],dtype=np.float32).ravel())
def layer(mat,img,key,handle,weights,aim=(0.,-1.,0.),power=1.,position=0):
    n=mat.node_tree.nodes;wire=mat.node_tree.links.new
    output=next(o for o in n if o.type=='OUTPUT_MATERIAL' and o.is_active_output)
    surface=output.inputs['Surface'].links[0].from_socket
    xx,yy=output.location
    xx+=149
    def N(cl,x,y,label=None):
        a=n.new('ShaderNode'+cl);a.location=(xx+x,yy+y);a.width=156.
        if label:a.label=label
        return a
    tag=N('UVMap',-987,-497);tag.uv_map=key
    tex=N('TexImage',-763,-479,'Fixed • '+key)
    tex.image=img;tex.extension='CLIP';tex.interpolation='Linear';tex.width=239.
    wire(tag.outputs[0],tex.inputs['Vector'])
    geo=N('NewGeometry',-763,-880)
    axis=N('VectorMath',-522,-882,'Front contribution');axis.operation='DOT_PRODUCT'
    axis.inputs[1].default_value=tuple(aim)
    wire(geo.outputs['Incoming'],axis.inputs[0])
    front=N('MapRange',-286,-891);front.clamp=True
    front.interpolation_type='SMOOTHSTEP'
    front.inputs[1].default_value=.724;front.inputs[2].default_value=.926
    wire(axis.outputs['Value'],front.inputs[0])
    camera=N('LightPath',-529,-1277)
    def mul(x,y):
        m=N('Math',x,y);m.operation='MULTIPLY';return m
    a=mul(-252,-540);wire(tex.outputs['Alpha'],a.inputs[0]);wire(front.outputs[0],a.inputs[1])
    b=mul(-46,-535);wire(a.outputs[0],b.inputs[0]);wire(camera.outputs['Is Camera Ray'],b.inputs[1])
    c=mul(166,-547);wire(b.outputs[0],c.inputs[0])
    if isinstance(weights,(float,int)):c.inputs[1].default_value=weights
    else:
        for frame,amount in weights:
            c.inputs[1].default_value=amount
            c.inputs[1].keyframe_insert(data_path='default_value',frame=int(frame))
    d=mul(395,-531);wire(c.outputs[0],d.inputs[0])
    drv=d.inputs[1].driver_add('default_value').driver
    drv.type='AVERAGE';v=drv.variables.new();v.name='pigment';v.type='SINGLE_PROP'
    v.targets[0].id=handle;v.targets[0].data_path='["pigment"]'
    color=N('Emission',77,-239);color.inputs['Strength'].default_value=power
    wire(tex.outputs['Color'],color.inputs[0])
    mix=N('MixShader',644,0,'Study / calibrated')
    wire(d.outputs[0],mix.inputs[0]);wire(surface,mix.inputs[1]);wire(color.outputs[0],mix.inputs[2])
    output.location=(xx+851,yy)
    wire(mix.outputs[0],output.inputs['Surface'])
def image(path,caption):
    pic=bpy.data.images.load(str(path),check_existing=True)
    pic.name=caption;pic.pack();pic.filepath='//reference/'+path.name
    return pic
def calibrate(scene,objects,captures,handle,label='Pigment',base=False):
    mats={};unique=[]
    for ob in objects:
        for slot in ob.material_slots:
            mat=slot.material
            if mat is None or not mat.use_nodes:continue
            if mat not in mats:
                local=mat.copy();local.name=label+' • '+mat.name
                mats[mat]=local;unique.append(local)
            slot.link='OBJECT';slot.material=mats[mat]
    for j,(f,path,box,weights,power) in enumerate(captures):
        scene.frame_set(f);bpy.context.view_layer.update()
        key=label+' / '+str(f)
        img=image(path,key)
        for ob in objects:project(scene,ob,box,key,base)
        cam=scene.camera;axis=(cam.matrix_world.to_3x3()@Vector((0.,0.,1.))).normalized()
        for m in unique:layer(m,img,key,handle,weights,axis,power,j)
        print('SWATCH',key,len(objects),'surfaces',len(unique),'shaders',flush=True)
    return unique
