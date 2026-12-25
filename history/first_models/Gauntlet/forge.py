"""Small native Blender fabrication helpers. All build coordinates here are mm."""
import math,bpy,bmesh
import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
from math import pi,sin,cos,radians as rad,sqrt
from pathlib import Path

HERE=Path(__file__).resolve().parent
MM=.001
TAU=2*pi
X=Vector((1,0,0));Y=Vector((0,1,0));Z=Vector((0,0,1));O=Vector((0,0,0))
V=Vector
def unit(v):return Vector(v).normalized()
def R(x=0,y=0,z=0):
    return Euler(tuple(map(rad,(x,y,z))),'XYZ').to_matrix()
def frame(n,guide=Z):
    x=unit(n)
    if abs(x.dot(guide))>.97:guide=X
    y=guide.cross(x).normalized()
    return Matrix((x,y,x.cross(y))).transposed()
def col(name,parent=None):
    c=bpy.data.collections.new(name)
    if parent:parent.children.link(c)
    return c
def empty(name,collection,parent=None,p=(0,0,0),size=15,display='PLAIN_AXES'):
    ob=bpy.data.objects.new(name,None)
    collection.objects.link(ob)
    ob.empty_display_type=display;ob.empty_display_size=size*MM
    ob.parent=parent;ob.location=V(p)*MM
    return ob
def instance(name,source,dest,parent=None):
    ob=empty(name,dest,parent)
    ob.instance_type='COLLECTION';ob.instance_collection=source
    return ob
def prop(obj,name,v,lo,hi,desc):
    obj[name]=float(v)
    obj.id_properties_ui(name).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=desc,default=float(v))
def drive(ob,dp,idx,ctrl,formula,variables):
    fc=ob.driver_add(dp,idx) if idx is not None else ob.driver_add(dp)
    d=fc.driver;d.type='SCRIPTED'
    for k in variables:
        v=d.variables.new();v.name=k;v.type='SINGLE_PROP'
        tg=v.targets[0];tg.id=ctrl;tg.data_path='["'+k+'"]'
    d.expression=formula
    return d
def key(ob,dp,pts):
    for f,val in pts:
        if dp.startswith('["'): ob[dp[2:-2]]=val
        else:setattr(ob,dp,val)
        ob.keyframe_insert(data_path=dp,frame=f)
def at(mm):
    return V(mm)*MM
def aim(o,t):
    o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
def material(name,color,metal=0.,rough=.49,grain=0.,height=.000045,scale=630.,coating=0.,glow=None):
    if name in bpy.data.materials:return bpy.data.materials[name]
    ma=bpy.data.materials.new(name);ma.use_nodes=True
    ma.diffuse_color=(*color,1);ma.metallic=metal;ma.roughness=rough
    n=ma.node_tree.nodes;wire=ma.node_tree.links.new
    bs=n.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    if coating:
        bs.inputs['Coat Weight'].default_value=coating
        bs.inputs['Coat Roughness'].default_value=rough*.69
    def node(k,x,y):
        a=n.new('ShaderNode'+k);a.location=(x,y);return a
    if grain:
        t=node('TexCoord',-1160,230)
        q=node('TexNoise',-891,295)
        q.inputs['Scale'].default_value=scale*.061
        q.inputs['Detail'].default_value=4.5;q.inputs['Roughness'].default_value=.67
        wire(t.outputs['Object'],q.inputs[0])
        a=node('ValToRGB',-550,410)
        for el,v,p in zip(a.color_ramp.elements,[1-grain*.53,1+grain*.32],[.218,.798]):
            el.position=p;el.color=(*[c*v for c in color],1)
        wire(q.outputs['Fac'],a.inputs[0]);wire(a.outputs[0],bs.inputs['Base Color'])
        r=node('MapRange',-480,100)
        r.inputs[1].default_value=.18;r.inputs[2].default_value=.82
        r.inputs[3].default_value=max(.01,rough-grain*.111)
        r.inputs[4].default_value=min(.98,rough+grain*.145)
        wire(q.outputs['Fac'],r.inputs[0]);wire(r.outputs[0],bs.inputs['Roughness'])
        q=node('TexNoise',-830,-174)
        q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=3.15
        q.inputs['Roughness'].default_value=.677
        wire(t.outputs['Object'],q.inputs[0])
        bump=node('Bump',-390,-246)
        bump.inputs['Strength'].default_value=.335*grain
        bump.inputs['Distance'].default_value=height
        wire(q.outputs['Fac'],bump.inputs['Height']);wire(bump.outputs['Normal'],bs.inputs['Normal'])
    if glow:
        color,level=glow
        bs.inputs['Emission Color'].default_value=(*color,1)
        bs.inputs['Emission Strength'].default_value=level
    return ma
def emit_driver(ma,ctrl,formula,variables):
    n=ma.node_tree.nodes.get('Principled BSDF')
    return drive(n.inputs['Emission Strength'],'default_value',None,ctrl,formula,variables)
def area(name,collection,p,t,power,w,c=(1,1,1),h=None):
    la=bpy.data.lights.new(name,'AREA')
    o=bpy.data.objects.new(name,la);collection.objects.link(o)
    o.location=V(p);aim(o,t);la.energy=power;la.color=c
    la.shape='RECTANGLE' if h else 'DISK'
    la.size=w
    if h:la.size_y=h
    return o
def point(name,collection,p,power,radius,c,parent=None):
    la=bpy.data.lights.new(name,'POINT');la.energy=power;la.color=c
    la.shadow_soft_size=radius
    o=bpy.data.objects.new(name,la);collection.objects.link(o);o.parent=parent
    o.location=V(p);return o
def camera(name,collection,p,t,lens=58):
    cm=bpy.data.cameras.new(name)
    cm.lens=lens;cm.sensor_width=36;cm.clip_start=.009;cm.clip_end=280
    cm.passepartout_alpha=1.
    o=bpy.data.objects.new(name,cm);collection.objects.link(o)
    o.location=V(p);aim(o,t)
    return o
def world(scene,color=(.04,.047,.057),level=.37):
    w=bpy.data.worlds.new(scene.name+' | Atmosphere');w.use_nodes=True
    bg=w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(*color,1);bg.inputs[1].default_value=level
    scene.world=w
def setup(scene,res=(3840,2160),samples=12,proof=False,exposure=0.,matte=False):
    scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.render.threads_mode='FIXED';scene.render.threads=3
    scene.cycles.samples=min(samples,2 if proof else samples)
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.071
    scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=2;scene.cycles.transmission_bounces=2
    scene.cycles.sample_clamp_indirect=5
    scene.render.fps=24;scene.render.fps_base=1.001
    scene.render.resolution_x,scene.render.resolution_y=res
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8';scene.render.image_settings.compression=11
    scene.render.filepath='//renders/'+scene.name[0:2]+'_'
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=exposure
    if matte:
        scene.render.use_border=True;scene.render.use_crop_to_border=False
        scene.render.border_min_y=278/2160;scene.render.border_max_y=1882/2160
def glow(scene,gain=.41,threshold=1.5):
    scene.use_nodes=True;n=scene.node_tree.nodes;n.clear()
    l=scene.node_tree.links.new
    rl=n.new('CompositorNodeRLayers');rl.location=(-493,110);rl.scene=scene
    g=n.new('CompositorNodeGlare');g.location=(-148,110)
    g.glare_type='FOG_GLOW';g.quality='HIGH'
    if g.inputs.get('Threshold'):
        g.inputs['Threshold'].default_value=threshold
        if g.inputs.get('Size'):g.inputs['Size'].default_value=.424
        if g.inputs.get('Strength'):g.inputs['Strength'].default_value=gain
        if g.inputs.get('Smoothness'):g.inputs['Smoothness'].default_value=.47
    else:
        g.size=7;g.mix=-.46;g.threshold=threshold
    co=n.new('CompositorNodeComposite');co.location=(156,110)
    l(rl.outputs['Image'],g.inputs['Image'])
    if scene.render.use_border:
        st=n.new('CompositorNodeSetAlpha');st.mode='APPLY';st.location=(102,111)
        co.location=(384,110)
        result=g.outputs['Image']
        amber=rl.outputs.get('Amber lens')
        if amber:
            # A dedicated render pass from the actual emissive segments. Size is set for 4K.
            for j,(rx,ry,amount) in enumerate([(42.,41.,.292),(121.,103.,.245)]):
                b=n.new('CompositorNodeBlur');b.filter_type='FAST_GAUSS'
                b.inputs['Size'].default_value=(rx,ry);b.location=(-113+j*325,-282)
                b.label='Amber   /   '+('near' if j==0 else 'bloom')
                mix=n.new('CompositorNodeMixRGB');mix.blend_type='ADD'
                mix.inputs[0].default_value=amount;mix.location=(128+j*316,117.)
                l(amber,b.inputs['Image']);l(result,mix.inputs[1]);l(b.outputs[0],mix.inputs[2])
                result=mix.outputs[0]
            st.location=(713,119);co.location=(941,119)
        # A shallow cool film pedestal. No photographic plates are used.
        lift=n.new('CompositorNodeMixRGB');lift.blend_type='ADD';lift.location=(713,119)
        lift.label='Winter blacks';lift.inputs[0].default_value=1.
        lift.inputs[2].default_value=(.0044,.00704,.00625,1.)
        st.location=(947,119);co.location=(1196,119)
        l(result,lift.inputs[1]);l(lift.outputs[0],st.inputs['Image']);l(rl.outputs['Alpha'],st.inputs['Alpha'])
        l(st.outputs['Image'],co.inputs['Image'])
    else:l(g.outputs['Image'],co.inputs['Image'])
def render(scene,name,f,pct=100,testing=False):
    folder=HERE/('build' if testing else 'proof');folder.mkdir(exist_ok=True)
    init=bpy.context.window.scene;before=scene.frame_current;path=scene.render.filepath
    bpy.context.window.scene=scene;scene.frame_set(f)
    scene.render.resolution_percentage=pct;scene.render.filepath=str(folder/(name+'.png'))
    optics=[(a,tuple(a.inputs['Size'].default_value)) for a in scene.node_tree.nodes if a.type=='BLUR' and a.label.startswith('Amber')]
    for a,base in optics:a.inputs['Size'].default_value=tuple(v*pct*.01 for v in base)
    bpy.ops.render.render(write_still=True,scene=scene.name)
    for a,base in optics:a.inputs['Size'].default_value=base
    scene.render.filepath=path;scene.render.resolution_percentage=100;scene.frame_set(before)
    bpy.context.window.scene=init
    print('RENDERED',name,f,flush=True)

class Forge:
    """Accumulate local solids as a single selectable grouping with shared bevel settings."""
    def __init__(self):
        self.v=[];self.f=[];self.m=[];self.smooth=[];self.materials=[]
    def put(self,v,f,m,smooth=()):
        if m not in self.materials:self.materials.append(m)
        j=len(self.v)
        self.v.extend(v)
        self.f.extend([tuple(j+a for a in q) for q in f])
        self.m.extend([self.materials.index(m)]*len(f))
        self.smooth.extend([k in smooth for k in range(len(f))])
        return self
    def box(self,p,size,m,rot=None):
        x,y,z=[c*.5 for c in size];p=Vector(p)
        v=[Vector((i,j,k)) for k in [-z,z] for i,j in [(-x,-y),(x,-y),(x,y),(-x,y)]]
        v=[p+(rot@q if rot is not None else q) for q in v]
        return self.put(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def beam(self,a,b,w,h,m):
        a,b=Vector(a),Vector(b)
        return self.box((a+b)*.5,((a-b).length,w,h),m,frame(b-a))
    def profile(self,loop,n,w,m):
        n=unit(n)*(.5*w);c=len(loop)
        v=[Vector(p)+s*n for s in [-1,1] for p in loop]
        f=[tuple(range(c-1,-1,-1)),tuple(range(c,2*c))]
        for i in range(c):
            j=(i+1)%c;f.append((i,j,c+j,c+i))
        return self.put(v,f,m)
    def plate(self,xz,y,w,m):return self.profile([(x,y,z) for x,z in xz],Y,w,m)
    def pin(self,a,b,r,m,n=32,r2=None,soft=True):
        a,b=Vector(a),Vector(b)
        axis=frame(b-a)
        u=axis.col[1].copy();v=axis.col[2].copy()
        vs=[p+radius*(cos(TAU*i/n)*u+sin(TAU*i/n)*v) for p,radius in [(a,r),(b,r if r2 is None else r2)] for i in range(n)]
        f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        for i in range(n):
            j=(i+1)%n;f.append((i,j,j+n,i+n))
        return self.put(vs,f,m,range(2,n+2) if soft else ())
    def disk(self,p,d,w,r,m,n=32,soft=True):
        p=Vector(p);e=unit(d)*(.5*w)
        return self.pin(p-e,p+e,r,m,n,soft=soft)
    def loop(self,p,n,w,inner,outer,m,steps=64,start=0.,end=360.,basis=None):
        p=Vector(p);axis=unit(n)
        if basis:
            u,v=basis
        else:
            fr=frame(axis)
            u=fr.col[1].copy();v=fr.col[2].copy()
        if not isinstance(inner,(tuple,list)):inner=(inner,inner)
        if not isinstance(outer,(tuple,list)):outer=(outer,outer)
        wrap=end-start>359.9999
        n=steps if wrap else steps+1
        q=[]
        for i in range(n):
            a=rad(start+(end-start)*i/steps)
            for offset,r in [(-.5*w,inner),(.5*w,inner),(.5*w,outer),(-.5*w,outer)]:
                q.append(p+axis*offset+u*(r[0]*cos(a))+v*(r[1]*sin(a)))
        fs=[];sm=set()
        for i in range(steps):
            j=(i+1)%n
            for k in range(4):
                l=(k+1)%4
                if k in (0,2):sm.add(len(fs))
                fs.append((4*i+k,4*j+k,4*j+l,4*i+l))
        if not wrap:fs.extend([(3,2,1,0),tuple(range(4*steps,4*steps+4))])
        return self.put(q,fs,m,sm)
    def knurl(self,p,d,r0,r1,w,count,m):
        fr=frame(unit(d));p=V(p)
        for i in range(count):
            a=TAU*i/count
            normal=fr.col[1]*cos(a)+fr.col[2]*sin(a)
            orient=Matrix((fr.col[0],normal,fr.col[0].cross(normal))).transposed()
            self.box(p+normal*((r0+r1)*.5),(w,r1-r0,r1*TAU/count*.54),m,orient)
        return self
    def pill(self,a,b,r,w,m,sub=10):
        a,b=V(a),V(b)
        e=unit(b-a);n=unit(Y.cross(e))
        q=[b+r*(e*cos(pi*(i/sub-.5))+n*sin(pi*(i/sub-.5))) for i in range(sub+1)]
        q+=[a+r*(e*cos(pi*(i/sub+.5))+n*sin(pi*(i/sub+.5))) for i in range(sub+1)]
        return self.profile(q,Y,w,m)
    def bolt(self,p,n,r,h,outer,inner,hexagonal=True):
        p=Vector(p);n=unit(n)
        self.pin(p,p+n*h,r,outer,20)
        self.pin(p+n*h,p+n*(h+.087),r*.49,inner,6 if hexagonal else 20,soft=False)
        return self
    def bake(self,name,c,parent=None,width=.45,segs=3,pivot=(0,0,0),recalc=True):
        assert self.v and self.f,name
        p=Vector(pivot)
        me=bpy.data.meshes.new(name)
        me.from_pydata([tuple((V(v)-p)*MM) for v in self.v],[],self.f)
        me.update(calc_edges=True)
        for ma in self.materials:me.materials.append(ma)
        me.polygons.foreach_set('material_index',np.array(self.m,dtype='i'))
        me.polygons.foreach_set('use_smooth',np.asarray(self.smooth,dtype=bool))
        if recalc:
            bm=bmesh.new();bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
        obj=bpy.data.objects.new(name,me);c.objects.link(obj);obj.parent=parent
        if width:
            bv=obj.modifiers.new('Edge   /   %g mm'%width,'BEVEL')
            bv.width=width*MM;bv.segments=segs;bv.limit_method='ANGLE';bv.angle_limit=.49
            bv.use_clamp_overlap=True;bv.harden_normals=True
            wn=obj.modifiers.new('Area weighted','WEIGHTED_NORMAL')
            wn.keep_sharp=True;wn.weight=47
        return obj

