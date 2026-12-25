"""Run in Blender 4.5.9, in background, at most four CPU threads.
See README.md. All vertices, shader nodes, actions, cameras and lights are native datablocks.
"""
from pathlib import Path
import sys,json,math,os
from math import pi
import bpy
from mathutils import Matrix,Vector
import numpy as np
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import sculpt as s
import detail
FAST='--test' in sys.argv
ARG=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
(B/'proof').mkdir(exist_ok=True)
(B/'build').mkdir(exist_ok=True)
sc=bpy.context.scene
sc.name='01   /   MATCH   •   3295'
def settings(scene,wh,samples=7):
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=samples if not FAST else min(2,samples)
    scene.cycles.use_denoising=(samples>1)
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=3
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=1
    scene.cycles.transmission_bounces=1
    scene.cycles.transparent_max_bounces=4
    scene.render.threads_mode='FIXED'
    scene.render.threads=4
    scene.render.resolution_x,scene.render.resolution_y=wh
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.render.fps_base=1.001
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.compression=15
    scene.render.film_transparent=False
    scene.render.filepath='//renders/'+scene.name[:2]+'_'
    scene.frame_start=3269
    scene.frame_end=3347
    scene.view_settings.view_transform='Standard'
    for f,name in [(3269,'IN   |   snarl'),(3282,'Release incisors'),(3295,'MATCH • registration'),(3318,'Eye closure'),(3330,'Lift'),(3347,'OUT')]:
        scene.timeline_markers.new(name,frame=f)
def col(name,scene=sc):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c
def blank(name,collection,parent=None):
    obj=bpy.data.objects.new(name,None)
    collection.objects.link(obj)
    obj.empty_display_type='CIRCLE'
    obj.empty_display_size=.19
    obj.parent=parent
    return obj
def camera(name,p,target,collection,ortho=None,lens=60):
    cam=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,cam)
    collection.objects.link(obj)
    obj.location=s.point(*p)
    obj.rotation_euler=(Vector(s.point(*target))-obj.location).to_track_quat('-Z','Y').to_euler()
    cam.lens=lens
    cam.clip_start=.05
    cam.clip_end=200
    cam.passepartout_alpha=1
    if ortho:
        cam.type='ORTHO'
        cam.ortho_scale=ortho
    return obj
def light(name,p,target,power,size,color,collection):
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.shape='DISK'
    lamp.energy=power
    lamp.size=size
    lamp.color=color
    obj=bpy.data.objects.new(name,lamp)
    collection.objects.link(obj)
    obj.location=s.point(*p)
    obj.rotation_euler=(Vector(s.point(*target))-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj
def lights():
    light('01 | Lantern   •   key',(1340,-405,810),(475,159,54),1430,3.94,(.93,.98,1.),lc)
    linen=light('02 | Linen   •   fill',(-283,273,748),(380,102,140),332,5.8,(.62,.76,1),lc)
    light('03 | Edge   •   silver',(8,-315,-495),(438,17,12),1260,3.8,(.59,.79,1),lc)
    light('04 | Edge   •   tungsten',(1350,326,-635),(465,99,-62),840,3.3,(.98,.77,.593),lc)
    catch=light('05 | Catchlight',(630,94,1062),(480,152,174),121,.365,(.933,.982,1.),lc)
    catch.visible_diffuse=False
    catch.visible_transmission=False
    card=light('06 | Bounce card',(439,242,813),(473,163,160),33,2.17,(.855,.938,1.),lc)
    alternate=light('07 | Warm glint',(124,113,907),(477,153,175),17.9,.249,(1.,.841,.698),lc)
    alternate.visible_diffuse=False
    alternate.visible_transmission=False
    low=light('08 | Bounce   •   jaw',(732,1046,332),(435,264,138),140,4.7,(.93,.715,.62),lc)
    for ob in [linen,card,low]:ob.visible_glossy=False
def world():
    w=bpy.data.worlds.new('Cyclorama   /   slate')
    w.use_nodes=True
    n=w.node_tree.nodes;lk=w.node_tree.links.new
    bg=n.get('Background')
    bg.inputs[1].default_value=.7
    t=n.new('ShaderNodeTexCoord');t.location=(-990,260)
    z=n.new('ShaderNodeSeparateXYZ');z.location=(-780,260)
    a=n.new('ShaderNodeMapRange');a.location=(-615,260)
    a.inputs[1].default_value=-.46
    a.inputs[2].default_value=.27
    cr=n.new('ShaderNodeValToRGB');cr.location=(-408,260)
    cr.color_ramp.elements[0].color=(.006,.009,.016,1)
    cr.color_ramp.elements[1].color=(.17,.198,.23,1)
    lk(t.outputs['Normal'],z.inputs[0]);lk(z.outputs['Z'],a.inputs[0])
    lk(a.outputs[0],cr.inputs[0]);lk(cr.outputs[0],bg.inputs[0])
    return w
settings(sc,(3840,2160),1)
sc.render.film_transparent=True
sc.cycles.filter_width=.012
sc.render.dither_intensity=0.
sc.cycles.max_bounces=1
sc.cycles.diffuse_bounces=0
sc.cycles.glossy_bounces=0
sc.cycles.transmission_bounces=0
# Keep the registered active picture with alpha beyond its upper and lower edges.
sc.render.use_border=True
sc.render.use_crop_to_border=False
sc.render.border_min_y=278./2160
sc.render.border_max_y=1882./2160
sc.world=world()
ctrl=col('00    /    RIG   •   tracked base / pose handles')
face=col('01    /    Cranium   •   ears / blend shapes')
eyes=col('02    /    Ocular   •   cornea / iris / pupil')
tooth=col('03    /    Dental arcade   •   23 separate crowns')
hair=col('04    /    Groom   •   scalp / brows / stubble')
body=col('05    /    Thorax   •   sternum / nape')
mc=col('06    /    Camera   •   registered 3840 × 2160')
lc=col('07    /    Lamps   •   portrait lighting')
sc.camera=camera('A   |   Source gate',(480,270,2000),(480,270,0),mc,ortho=960/s.S)
lights()
static=blank('00 | Base tracking',ctrl)
hero=blank('01 | Performance • face',ctrl,static)
throat=blank('02 | Posture • traps',ctrl)
mandible=blank('03 | Mandible • lower',ctrl,hero)
maxilla=blank('04 | Maxilla • upper',ctrl,hero)
photo=bpy.data.images.load(str(B/'reference'/'3295.png'),check_existing=True)
photo.name='EXPOSURE   |   Source 03295 • 3840×2160'
photo.pack()
photo.filepath='//reference/3295.png'
materials={}
def grain_shader(n,lk,basecoat,bump,bs):
    """Remove captured low-frequency lighting by dividing by four neighboring samples.
    Only selective, contrast-limited microdetail reaches the physical surface."""
    frame=n.new('NodeFrame')
    frame.label='DERIVATIVE • fine relief from the registered complexion • no emission'
    frame.label_size=24
    def node(label,x,y):
        a=n.new('ShaderNode'+label)
        a.location=(x,y)
        a.parent=frame
        return a
    uv=node('UVMap',-2250,-1360);uv.uv_map='Exposure 3295'
    taps=[]
    for j,(du,dv) in enumerate([(0,0),(-11.,-4.),(11.,4.),(-4.,13.),(4.,-13.)]):
        y=-631-295*j
        v=node('VectorMath',-2050,y);v.operation='ADD'
        lk(uv.outputs[0],v.inputs[0])
        v.inputs[1].default_value=(du/3840.,dv/2160.,0.)
        tex=node('TexImage',-1840,y);tex.image=photo;tex.extension='EXTEND'
        tex.interpolation='Linear'
        lk(v.outputs[0],tex.inputs[0])
        lum=node('RGBToBW',-1560,y);lk(tex.outputs['Color'],lum.inputs[0])
        bias=node('Math',-1386,y);bias.operation='ADD';bias.inputs[1].default_value=.003
        lk(lum.outputs[0],bias.inputs[0]);taps.append(bias.outputs[0])
    def mean(a,b,x,y):
        avg=node('MixRGB',x,y);avg.inputs[0].default_value=.5
        lk(a,avg.inputs[1]);lk(b,avg.inputs[2])
        return avg.outputs[0]
    baseline=mean(mean(taps[1],taps[2],-1200,-948),mean(taps[3],taps[4],-1200,-1540),-1009,-1200)
    div=node('Math',-813,-935);div.operation='DIVIDE'
    lk(taps[0],div.inputs[0]);lk(baseline,div.inputs[1])
    clip=node('Clamp',-641,-925)
    clip.inputs[1].default_value=.49;clip.inputs[2].default_value=1.53
    lk(div.outputs[0],clip.inputs[0])
    mask=node('Attribute',-650,-716);mask.attribute_name='Grain'
    weight=node('Math',-429,-721);weight.operation='MULTIPLY';weight.inputs[1].default_value=.59
    lk(mask.outputs['Fac'],weight.inputs[0])
    high=node('MixRGB',-244,-711)
    high.inputs[1].default_value=(1,1,1,1)
    lk(clip.outputs[0],high.inputs[2]);lk(weight.outputs[0],high.inputs[0])
    coat=n.new('ShaderNodeMixRGB');coat.location=(-83,119);coat.blend_type='MULTIPLY'
    coat.inputs[0].default_value=1.
    lk(basecoat.outputs[0],coat.inputs[1]);lk(high.outputs[0],coat.inputs[2])
    lk(coat.outputs[0],bs.inputs['Base Color'])
    relief=n.new('ShaderNodeBump');relief.location=(-89,-329)
    relief.inputs['Strength'].default_value=.29;relief.inputs['Distance'].default_value=.0029
    lk(bump.outputs['Normal'],relief.inputs['Normal'])
    lk(high.outputs[0],relief.inputs['Height']);lk(relief.outputs[0],bs.inputs['Normal'])
def basic(label,base,rough=.58,bump=.1,project=True,shade=False,spec=.28,tissue=False):
    m=bpy.data.materials.new('S   |   '+label);m.use_nodes=True
    m.diffuse_color=(*base,1)
    n=m.node_tree.nodes;lk=m.node_tree.links.new
    n.clear()
    def new(kind,pos):
        q=n.new('ShaderNode'+kind);q.location=pos
        return q
    dest=new('OutputMaterial',(850,80))
    bs=new('BsdfPrincipled',(70,20))
    bs.inputs['Base Color'].default_value=(*base,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Specular IOR Level'].default_value=spec
    lk(bs.outputs[0],dest.inputs[0])
    if bump>0:
        tx=new('TexCoord',(-1240,-170))
        coarse=new('TexNoise',(-1030,60))
        coarse.inputs['Scale'].default_value=8.8
        coarse.inputs['Detail'].default_value=4.9
        coarse.inputs['Roughness'].default_value=.73
        lk(tx.outputs['Object'],coarse.inputs['Vector'])
        remap=new('ValToRGB',(-771,25))
        a,b=remap.color_ramp.elements
        a.position=.251;b.position=.731
        a.color=(*[c*.761 for c in base],1)
        b.color=(*[c*1.159 for c in base],1)
        lk(coarse.outputs['Fac'],remap.inputs[0])
        if shade:
            att=new('Attribute',(-771,271));att.attribute_name='Creases'
            mix=new('MixRGB',(-327,52));mix.inputs[2].default_value=(.008,.004,.002,1)
            tint=new('Attribute',(-792,521));tint.attribute_name='Complexion'
            pigment=new('MixRGB',(-515,213));pigment.blend_type='MULTIPLY'
            pigment.inputs[0].default_value=1.
            lk(tint.outputs['Color'],pigment.inputs[2]);lk(remap.outputs[0],pigment.inputs[1])
            lk(att.outputs['Fac'],mix.inputs[0]);lk(pigment.outputs[0],mix.inputs[1])
            lk(mix.outputs[0],bs.inputs['Base Color'])
        else:lk(remap.outputs[0],bs.inputs['Base Color'])
        small=new('TexNoise',(-1001,-312))
        small.inputs['Scale'].default_value=184.0
        small.inputs['Detail'].default_value=3.1
        small.inputs['Roughness'].default_value=.71
        lk(tx.outputs['Object'],small.inputs['Vector'])
        p=new('Bump',(-435,-284))
        p.inputs['Strength'].default_value=bump
        p.inputs['Distance'].default_value=.003
        lk(small.outputs['Fac'],p.inputs['Height']);lk(p.outputs['Normal'],bs.inputs['Normal'])
    if shade:grain_shader(n,lk,mix,p,bs)
    if tissue:
        color=new('Attribute',(-659,315));color.attribute_name='Tissue'
        tinted=new('MixRGB',(-252,202));tinted.blend_type='MULTIPLY'
        tinted.inputs[0].default_value=1.
        if bump>0:
            lk(remap.outputs[0],tinted.inputs[1])
        else:tinted.inputs[1].default_value=(*base,1.)
        lk(color.outputs['Color'],tinted.inputs[2]);lk(tinted.outputs[0],bs.inputs['Base Color'])
    if label.startswith(('Iris','Sclera','Pupil')):
        bs.inputs['Coat Weight'].default_value=.316
        bs.inputs['Coat Roughness'].default_value=.078
        bs.inputs['Coat IOR'].default_value=1.377
    m.use_fake_user=True
    if not project:
        materials[m]=m
        return m
    m2=m.copy()
    m2.name='P   |   '+label
    m2.use_fake_user=False
    n=m2.node_tree.nodes;lk=m2.node_tree.links.new
    bs=next(nod for nod in n if nod.type=='BSDF_PRINCIPLED')
    out=next(nod for nod in n if nod.type=='OUTPUT_MATERIAL')
    mix=new('MixShader',(611,301));mix.label='Exposure / synthetic falloff'
    wt=new('Attribute',(48,599));wt.attribute_name='Registration'
    tx=new('TexImage',(-330,706));tx.image=photo;tx.extension='EXTEND';tx.interpolation='Linear'
    uv=new('UVMap',(-552,705));uv.uv_map='Exposure 3295'
    em=new('Emission',(337,464))
    lk(uv.outputs[0],tx.inputs['Vector']);lk(tx.outputs['Color'],em.inputs[0])
    lk(wt.outputs['Fac'],mix.inputs[0]);lk(bs.outputs[0],mix.inputs[1]);lk(em.outputs[0],mix.inputs[2])
    lk(mix.outputs[0],out.inputs[0])
    n.active=tx
    materials[m2]=m
    return m2
skin=basic('Oxide • face',(.061,.101,.068),.489,.339,shade=True)
bskin=basic('Oxide • deltoid',(.056,.095,.054),.581,.248,tissue=True)
white=basic('Sclera • warm white',(.183,.175,.154),.203,.01,spec=.383,tissue=True)
iris=basic('Iris • basalt',(.049,.078,.053),.136,.041,spec=.51,tissue=True)
pupil=basic('Pupil • glass',(.0013,.0018,.0016),.076,0,spec=.439)
enam=basic('Enamel',(.237,.229,.205),.303,.021,spec=.49,tissue=True)
coal=basic('Graphite • root',(.014,.016,.019),.623,.089,spec=.252)
locks=basic('Charcoal • wave',(.026,.028,.033),.51,0,spec=.31)
pewter=basic('Silver guard',(.145,.15,.163),.56,0,spec=.32)
speck=basic('Stubble',(.013,.016,.016),.674,0,spec=.24)
tear=basic('Waterline • lower',(.089,.061,.051),.221,.023,spec=.56)
webmat=basic('Silk • filaments',(.17,.197,.213),.374,.15,spec=.52)
default=basic('Clay • zinc',(.316,.311,.304),.751,0,project=False,spec=.261)
parts=[]
def bindAttr(me,name,values):
    a=me.attributes.new(name,'FLOAT','POINT')
    a.data.foreach_set('value',np.ascontiguousarray(values,dtype=np.float32).ravel())
def objectMesh(name,p,F,w,mat,collection,parent,extra=None):
    p=p.reshape(-1,3)
    me=bpy.data.meshes.new(name)
    pts=s.model(p)
    if type(F)==np.ndarray:
        me.vertices.add(len(pts));me.vertices.foreach_set('co',pts.ravel())
        F=F.reshape((-1,F.shape[-1])).astype('i')
        me.loops.add(F.size);me.loops.foreach_set('vertex_index',np.ascontiguousarray(F).ravel())
        me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(len(F),dtype='i')*F.shape[1])
    else:
        me.from_pydata(pts.tolist(),[],F)
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
    uv=me.uv_layers.new(name='Exposure 3295',do_init=False)
    ids=np.empty(len(me.loops),dtype='i')
    me.loops.foreach_get('vertex_index',ids)
    coords=np.column_stack((p[:,0]/960,1-p[:,1]/540)).astype('f')
    uv.data.foreach_set('uv',np.ascontiguousarray(coords[ids]).ravel())
    bindAttr(me,'Registration',w)
    if extra:
        for nm,a in extra.items():
            if a.ndim==3 and a.shape[-1]==3:
                attr=me.color_attributes.new(nm,'FLOAT_COLOR','POINT')
                col=np.column_stack((a.reshape(-1,3),np.ones((len(p),1)))).astype('f')
                attr.data.foreach_set('color',col.ravel())
            else:bindAttr(me,nm,a)
    me.materials.append(mat)
    obj=bpy.data.objects.new(name,me)
    collection.objects.link(obj)
    obj.parent=parent
    if name.startswith(('Brow','Shadow','Wet rim','Lashes')):
        obj.shape_key_add(name='Basis')
        for label,q in s.blendshapes(p.reshape(-1,1,3)):
            if name.startswith(('Brow','Wet rim','Lashes')) and label.startswith(('Chin','Lips')):continue
            if name.startswith('Shadow') and label.startswith(('Lids','Brow')):continue
            k=obj.shape_key_add(name=label,from_mix=False)
            k.data.foreach_set('co',np.ascontiguousarray(s.model(q)).ravel())
    parts.append(obj)
    return obj
def gridMesh(name,p,w,mat,collection,parent,reverse=False,caps=True,extra=None):
    return objectMesh(name,p,s.grid(*p.shape[:2],reverse=reverse,caps=caps),w,mat,collection,parent,extra)
def aperture(h):
    x,y,d=h.transpose(2,0,1)
    up,lo=s.mouth(x)
    mask=s.ramp(y,up-2.2,up+4.4)*s.ramp(y,lo+4.2,lo-3.1)*s.pulse(x,349,591,13)
    mask+=.34*s.g((y-(up-8))/11)*s.g((x-473)/99)
    mask+=.25*s.g((y-(lo+13))/14)*s.g((x-478)/98)
    mask+=.699*(s.G(x,y,455,233,16,5.2,.38)+s.G(x,y,543,239,9.5,5.1,-.31))
    for i,(cx,cy,cz,r) in enumerate(s.EYES):
        u,l=s.orbit(x,i)
        mask+=.622*s.ramp(y,u-3,u+1.9)*s.ramp(y,l+2.6,l-1.3)*s.g((x-cx)/50)
    return s.sat(mask)*s.ramp(d,70,125)
def rebuild():
    h,w=s.head()
    f=gridMesh('Sculpt   |   Face   •   201,618 vertices',h,w,skin,face,hero,extra={'Creases':aperture(h),'Complexion':s.complexion(h),'Grain':s.grain_mask(h)})
    x,y,d=h.transpose(2,0,1)
    for nm,flag in [('01   /   Orbital R',s.G(x,y,389,139,75,48)>.35),
                    ('02   /   Orbital L',s.G(x,y,578,162,67,46)>.35),
                    ('03   /   Cartilage',s.G(x,y,498,201,74,96)>.49),
                    ('04   /   Lip rim',s.G(x,y,474,376,125,57)>.245),
                    ('05   /   Nasolabial',s.G(x,y,462,288,160,83)>.263),
                    ('06   /   Chin',s.G(x,y,455,483,111,56)>.188)]:
        grp=f.vertex_groups.new(name=nm)
        grp.add(np.flatnonzero(flag & (d>88)).tolist(),1,'REPLACE')
    f.shape_key_add(name='Basis')
    for name,shape in s.blendshapes(h):
        k=f.shape_key_add(name=name,from_mix=False)
        k.data.foreach_set('co',np.ascontiguousarray(s.model(shape)).ravel())
    for side in [-1,1]:
        nm='R' if side<0 else 'L'
        p,w=s.ear(side)
        gridMesh('Pinna   |   '+nm,p,w,bskin,face,hero,reverse=side>0,extra={'Tissue':s.lower_tone(p,'ear')})
    for i,(cx,cy,cz,r) in enumerate(s.EYES):
        nm='R' if i==0 else 'L'
        latch=blank('Gaze | '+nm,ctrl,hero)
        latch.location=s.point(cx,cy,cz)
        glob=[]
        p=s.ball(cx,cy,cz,r,span=85)
        glob.append(gridMesh('Globe   |   '+nm,p,np.ones(p.shape[:2]),white,eyes,latch,extra={'Tissue':detail.sclera(p,i)}))
        ox,oy=(.44 if i else -.65,-.31 if i else -.46)
        for label,r0,ma,delta in [('Iris',17.39,iris,0),('Pupil',7.64,pupil,.099)]:
            p,w=s.iris(cx,cy,cz+delta,r,ox,oy,r0)
            extra={'Tissue':detail.irides(p,w,i,ox,oy)} if label=='Iris' else None
            glob.append(gridMesh(label+'   |   '+nm,p,np.ones_like(w),ma,eyes,latch,reverse=True,caps=False,extra=extra))
        for piece in glob:
            piece.matrix_parent_inverse=Matrix.Translation(-Vector(latch.location))
        # Restrained eye saccades; the insertion point is the center of each globe.
        for frame,pitch,yaw in [(3269,.86,-.51),(3275,.49,-.27),(3279,-.39,-1.44),(3289,-.18,-1.04),(3295,0,0),
                                (3308,-.32,.42),(3317,.94,.51),(3324,.36,.22),(3329,-.26,-1.02),(3336,-.28,-.93),(3347,-.04,-.49)]:
            latch.rotation_euler=(math.radians(pitch),0,math.radians(yaw))
            latch.keyframe_insert(data_path='rotation_euler',frame=frame)
        for label,source,ma in [('Wet rim',detail.blinkrim,tear),('Lashes',detail.lash,speck)]:
            p,quad=source(i)
            objectMesh(label+'   |   '+nm,p,quad,np.ones(p.shape[:-1]),ma,eyes,hero)
    for sign,j,p in s.teeth():
        x,y,d=p.transpose(2,0,1)
        strength=(1.-.78*s.ramp(np.abs(x-470),43.,93.))*(.68+.32*s.ramp(x,392,492))*(.64 if sign<0 else 1.)
        pigment={'Tissue':s.vec(strength,strength*.981,strength*.906)}
        gridMesh(('Lower' if sign==1 else 'Upper')+'   |   %02d'%(j+1),p,np.ones(p.shape[:2]),enam,tooth,mandible if sign==1 else maxilla,extra=pigment)
    p,w=s.body()
    gridMesh('Pectoral   |   trapezius & deltoids',p,w,bskin,body,throat,reverse=True,extra={'Tissue':s.lower_tone(p,'body')})
    p,w=s.neck()
    gridMesh('Nape   |   sternocleidomastoid',p,w,bskin,body,throat,extra={'Tissue':s.lower_tone(p,'neck')})
    from groom import tubes
    p,r=s.web()
    q,quad=tubes(p,r,5,.87)
    objectMesh('Silk   |   Frayed shoulder threads',q,quad,s.sheet(q[...,0],q[...,1]),webmat,body,throat)
    return f
def keys(actor,data):
    for dp,points in data.items():
        for frame,val in points:
            setattr(actor,dp,val)
            actor.keyframe_insert(data_path=dp,frame=frame)
def pose(f):
    track=json.loads((B/'motion.json').read_text())
    for key,b in track.items():
        frame=int(key)
        sx=b['scale']
        static.location=(b['dx']/s.S,0,-b['dy']/s.S)
        static.scale=(sx,)*3
        static.rotation_euler=(0,math.radians(b['roll']),0)
        for dp in ['location','scale','rotation_euler']:
            static.keyframe_insert(data_path=dp,frame=frame)
        throat.location=(.74*b['dx']/s.S,0,-.48*b['dy']/s.S)
        throat.rotation_euler=(0,math.radians(b['roll']*.39),0)
        for dp in ['location','rotation_euler']:
            throat.keyframe_insert(data_path=dp,frame=frame)
    rot=[(3269,-4.1,-3.1),(3276,-1.8,-2.5),(3282,-.35,-1.2),(3295,0,0),(3306,.8,.4),
         (3317,-3.4,1.5),(3327,-.96,1.03),(3338,.3,-.64),(3347,-1.,-.4)]
    keys(hero,{'rotation_euler':[(f,(math.radians(ax),0,math.radians(az))) for f,ax,az in rot]})
    lids=[(3269,.49),(3274,.36),(3282,.09),(3288,.03),(3295,0),(3299,.085),(3307,.243),(3311,.096),
          (3313,.33),(3315,.934),(3317,1.),(3321,.94),(3324,.33),(3327,.14),(3333,.28),(3341,.41),(3347,.18)]
    closure=[(3269,.087),(3274,.035),(3277,.0),(3282,.049),(3289,.097),(3295,0),(3302,.0),
             (3309,.185),(3315,.474),(3319,.601),(3323,.8),(3326,.946),(3330,.67),(3335,.33),(3342,.442),(3347,.57)]
    chin=[(3269,.655),(3276,.359),(3283,.08),(3295,.0),(3308,.078),(3319,.586),(3327,.904),(3334,.452),(3347,.338)]
    brow=[(3269,.79),(3277,.392),(3288,.097),(3295,.0),(3309,.18),(3318,.568),(3327,.227),(3337,.306),(3347,.142)]
    for j,curve in enumerate([lids,[(f,min(1,m*1.07)) for f,m in lids],closure,chin,brow]):
        k=f.data.shape_keys.key_blocks[j+1];keys(k,{'value':curve})
        for obj in parts:
            if obj==f or not obj.data.shape_keys:continue
            if k.name in obj.data.shape_keys.key_blocks:
                keys(obj.data.shape_keys.key_blocks[k.name],{'value':curve})
    for obj,deltas in [(mandible,[(3269,24),(3275,19),(3282,5),(3295,0),(3309,2),(3318,-5),(3325,-9),(3336,1),(3347,-2)]),
                       (maxilla,[(3269,21),(3274,16),(3277,10),(3281,5),(3288,1),(3295,0),(3312,-4),(3326,-6),(3347,-3)])]:
        amount=1.58 if obj==mandible else .351
        keys(obj,{'location':[(f,(0,amount*max(k,0.)/s.S,-k/s.S)) for f,k in deltas]})
def portrait(src,name,p,target,wh,lens,clay=False):
    cut=bpy.data.scenes.new(name)
    settings(cut,wh,samples=8)
    cut.world=src.world
    cut.view_settings.view_transform='AgX'
    cut.view_settings.exposure=-1.63
    cut.view_settings.look='AgX - Medium High Contrast'
    cut.collection.children.link(ctrl)
    cut.collection.children.link(lc)
    cc=col(name[:2]+'   /   Lens',cut)
    cut.camera=camera(name[0:2]+'   /   Portrait',p,target,cc,lens=lens)
    if clay:
        for c in (face,eyes,tooth,hair,body):cut.collection.children.link(c)
        cut.view_layers[0].material_override=default
    else:
        cc=col(name[:2]+'   /   Relightable mesh instances',cut)
        for obj in parts:
            inst=obj.copy()
            inst.name='•   '+obj.name
            cc.objects.link(inst)
            inst.material_slots[0].link='OBJECT'
            inst.material_slots[0].material=materials[obj.data.materials[0]]
    cut.frame_set(3295)
    return cut
def render(scene,name,frame=3295,pct=100):
    initial=bpy.context.window.scene
    bpy.context.window.scene=scene
    old=scene.render.filepath
    scene.render.filepath=str(B/('build' if FAST else 'proof')/(name+'.png'))
    scene.render.resolution_percentage=pct
    scene.frame_set(frame)
    bpy.ops.render.render(scene=scene.name,write_still=True)
    scene.render.filepath=old
    scene.render.resolution_percentage=100
    scene.frame_set(3295)
    bpy.context.window.scene=initial
    print('Rendered',name,flush=True)
f=rebuild()
from groom import style
style(gridMesh,objectMesh,hero,hair,coal,locks,pewter,speck)
pose(f)
sc.frame_set(3295)
sc.frame_start=3295;sc.frame_end=3295
rel=portrait(sc,'02   /   STUDIO   •   pigment',(1130,214,1940),(451,224,33),(1420,1220),63)
clay=portrait(sc,'03   /   FORM   •   untextured',(-1125,80,1320),(462,228,22),(1520,1180),55,clay=True)
def spin(scene):
    a=scene.camera
    target=(462,228,22)
    for fr in range(3269,3348):
        t=(fr-3269)/78.
        theta=np.interp(t,[0,26/78,.68,1.],[-82,-50.6,3.,67])
        theta=math.radians(theta)
        dist=2060-43*math.sin(pi*t)
        a.location=s.point(target[0]+dist*math.sin(theta),74.+110.*math.sin(pi*t),target[2]+dist*math.cos(theta))
        a.rotation_euler=(Vector(s.point(*target))-a.location).to_track_quat('-Z','Y').to_euler()
        a.keyframe_insert(data_path='location',frame=fr)
        a.keyframe_insert(data_path='rotation_euler',frame=fr)
    scene.frame_set(3295)
spin(clay)
second=camera('B2   |   Near gate   •   16:9',(480,270,2000),(480,270,0),rel.camera.users_collection[0],ortho=960/s.S)
sc['Role']='3295 / single UV registration, transparent outside the bust.'
rel['Role']='3269–3347 / studio relight, pose performance, secondary close-up lens B2 available.'
clay['Role']='3269–3347 / untextured form, 149-degree orbit.'
for item in [sc,rel,clay]:
    item.frame_set(3295)
if not FAST:
    bpy.context.window.scene=sc
    sc.frame_set(3295)
    bpy.context.view_layer.objects.active=f
    f.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=False
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=6.0
            sp.shading.type='SOLID'
            sp.shading.color_type='TEXTURE'
            sp.shading.light='FLAT'
            sp.shading.show_cavity=False;sp.shading.cavity_type='BOTH'
    if (B/'README.md').exists():
        note=bpy.data.texts.new('START HERE')
        note.write((B/'README.md').read_text())
    bpy.ops.wm.save_as_mainfile(filepath=str(B/'Giant.blend'),compress=True)
print('SUMMARY',sum(len(x.data.vertices) for x in parts),'vertices',len(parts),'independent meshes',flush=True)
if '--preview' in ARG or '--proof' in ARG:
    render(sc,'01_MATCH',pct=25 if FAST else 100)
    render(rel,'02_STUDIO',pct=55 if FAST else 100)
    render(clay,'03_FORM',pct=55 if FAST else 100)
if '--spin' in ARG:
    render(clay,'07_forms_start',frame=3269,pct=41 if FAST else 68)
    render(clay,'08_forms_front',frame=3320,pct=41 if FAST else 68)
    render(clay,'09_forms_end',frame=3347,pct=41 if FAST else 68)
if '--expression' in ARG:
    render(rel,'04_clenched',frame=3269,pct=49 if FAST else 100)
    render(rel,'05_closed',frame=3326,pct=49 if FAST else 100)
    render(rel,'06_blink_studio',frame=3318,pct=55 if FAST else 100)


if '--lens' in ARG:
    rel.camera=second
    rel.render.resolution_x=1920;rel.render.resolution_y=1080
    render(rel,'10_PHYSICAL',frame=3295,pct=50 if FAST else 100)
