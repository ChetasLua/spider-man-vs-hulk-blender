"""Shared geometry helpers for cc_collapse, cc_gravity and cc_collision. Built geometry only."""
import bpy,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler,noise
from keyring import appearance,curves
V=Vector
def apply(s,c):return {}
def group(s,name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
class Lens:
    """Pixel marks are given in the 480 x 200 review gate."""
    def __init__(self,s,f):
        s.frame_set(f);bpy.context.view_layer.update();c=s.camera
        self.m=c.matrix_world.normalized().copy();self.p=self.m.translation.copy()
        tr,br,bl,tl=c.data.view_frame(scene=s);self.tl=tl.copy();self.r=tr-tl;self.d=bl-tl
        self.H=480*s.render.resolution_y/s.render.resolution_x
    def ray(self,x,y):
        p=self.tl+self.r*(x/480)+self.d*((y-100)/self.H+.5)
        return self.m.to_3x3()@(p/-p.z)
    def at(self,x,y,z):return self.p+self.ray(x,y)*z
    def plane(self,x,y,axis,val):
        d=self.ray(x,y);return self.p+d*((val-self.p[axis])/d[axis])
def mat(name,c,r=.88,grain=3.,vary=.45,bump=.012,attr=None):
    m=bpy.data.materials.new('CC / '+name);m.use_nodes=True;m.diffuse_color=(*c,1);g=m.node_tree
    b=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Roughness'].default_value=r;b.inputs['Base Color'].default_value=(*c,1)
    b.inputs['Specular IOR Level'].default_value=.25
    if grain:
        t=g.nodes.new('ShaderNodeTexCoord');n=g.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=grain;n.inputs['Detail'].default_value=7;n.inputs['Roughness'].default_value=.66
        q=g.nodes.new('ShaderNodeValToRGB');q.color_ramp.elements[0].position=.3;q.color_ramp.elements[1].position=.7
        q.color_ramp.elements[0].color=(*[k*(1-vary) for k in c],1);q.color_ramp.elements[1].color=(*[min(1,k*(1+vary)) for k in c],1)
        g.links.new(t.outputs['Object'],n.inputs[0]);g.links.new(n.outputs[0],q.inputs[0]);g.links.new(q.outputs[0],b.inputs['Base Color'])
        if bump:
            u=g.nodes.new('ShaderNodeBump');u.inputs['Distance'].default_value=bump;u.inputs['Strength'].default_value=.7
            g.links.new(n.outputs[0],u.inputs['Height']);g.links.new(u.outputs[0],b.inputs['Normal'])
    return m
def jag(pts,n=4,amp=.16,rng=random,closed=True):
    """fractal broken edge"""
    pts=[V(p) for p in pts]
    for k in range(n):
        out=[];L=len(pts)
        for i in range(L if closed else L-1):
            a,b=pts[i],pts[(i+1)%L];d=b-a;out.append(a)
            out.append((a+b)/2+V((-d.y,d.x))*rng.uniform(-amp,amp)+d*rng.uniform(-.12,.12))
        if not closed:out.append(pts[-1])
        pts=out;amp*=.92
    return pts
class Heap:
    def __init__(self,name,mats):self.n=name;self.m=mats;self.v=[];self.f=[];self.k=[]
    def poly(self,pts,k=0):
        j=len(self.v);self.v+=[tuple(p) for p in pts];self.f.append(tuple(range(j,j+len(pts))));self.k.append(k)
    def slab(self,outline,mtx,thick,rng,face=0,edge=1,rough=.3):
        """jagged plate: outline in local xy, thickness along z, ragged rim in 3 rows"""
        j=len(self.v);n=len(outline);c=sum(outline,V((0,0)))/n
        for z,sc in ((-.5,1.),(-.12,1.03),(.2,.97),(.5,1.01)):
            for p in outline:
                q=c+(p-c)*(sc+rng.uniform(-.03,.03)*rough*3);self.v.append(tuple(mtx@V((q.x,q.y,thick*(z+rng.uniform(-.09,.09)*rough*2)))))
        self.f.append(tuple(j+i for i in reversed(range(n))));self.k.append(face)
        self.f.append(tuple(j+3*n+i for i in range(n)));self.k.append(face)
        for r in range(3):
            for i in range(n):
                a=j+r*n+i;b=j+r*n+(i+1)%n;self.f.append((a,b,b+n,a+n));self.k.append(edge)
    def rock(self,p,r,k,rng,flat=(1,1,1)):
        t=(1+5**.5)/2;j=len(self.v);R=Euler([rng.uniform(-3,3) for _ in range(3)]).to_matrix()
        for q in [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]:
            w=V(q)*(r*.526*rng.uniform(.6,1.25));w=V((w.x*flat[0],w.y*flat[1],w.z*flat[2]));self.v.append(tuple(V(p)+R@w))
        for f in [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]:
            self.f.append(tuple(j+i for i in f));self.k.append(k)
    def rod(self,a,b,r,k):
        a,b=V(a),V(b);d=b-a
        if d.length<1e-5:return
        q=d.to_track_quat('Z','Y').to_matrix();j=len(self.v)
        for e in (a,b):
            for i in range(5):self.v.append(tuple(e+q@V((r*math.cos(i*1.2566),r*math.sin(i*1.2566),0))))
        for i in range(5):self.f.append((j+i,j+(i+1)%5,j+5+(i+1)%5,j+5+i));self.k.append(k)
    def box(self,x0,x1,y0,y1,z0,z1,k,top=None):
        j=len(self.v);self.v+=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for f,t in (((4,5,6,7),1),((0,1,5,4),0),((1,2,6,5),0),((2,3,7,6),0),((3,0,4,7),0)):self.f.append(tuple(j+i for i in f));self.k.append(top if t and top is not None else k)
    def done(self,col,span,origin=None):
        me=bpy.data.meshes.new('CC / '+self.n);v=self.v
        if origin is not None:v=[tuple(V(p)-V(origin)) for p in v]
        me.from_pydata(v,[],self.f)
        for m in self.m:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(self.k,'i'));me.update()
        o=bpy.data.objects.new('CC / '+self.n,me);col.objects.link(o)
        if origin is not None:o.location=origin
        if span:appearance(o,*span)
        return o
def linear(o):
    ad=o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if 'hide' in fc.data_path:continue
            for k in fc.keyframe_points:k.interpolation='LINEAR'
def smoke(col,name,span,keys,rgb,seed,scale=2.1,emit=0.,edge=.62,power=1.7,aniso=.1):
    """Eroded billow in a unit ball: keys = (frame, position, radii, density per metre)."""
    m=bpy.data.materials.new('CC / '+name);m.use_nodes=True;g=m.node_tree;g.nodes.clear()
    def N(t):return g.nodes.new('ShaderNode'+t)
    def M(op,a,b):
        q=N('Math');q.operation=op
        for i,x in enumerate((a,b)):
            if hasattr(x,'is_output'):g.links.new(x,q.inputs[i])
            else:q.inputs[i].default_value=x
        return q.outputs[0]
    t=N('TexCoord');L=N('VectorMath');L.operation='LENGTH';g.links.new(t.outputs['Object'],L.inputs[0])
    n=N('TexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=6.5;n.inputs['Roughness'].default_value=.6;n.inputs['Distortion'].default_value=.35
    ad=N('VectorMath');ad.operation='ADD';ad.inputs[1].default_value=(seed*1.7,seed*.9,seed*2.3);g.links.new(t.outputs['Object'],ad.inputs[0]);g.links.new(ad.outputs[0],n.inputs['Vector'])
    q=M('ADD',M('SUBTRACT',edge,L.outputs['Value']),M('MULTIPLY',M('SUBTRACT',n.outputs[0],.5),power))
    q=M('MULTIPLY',M('MINIMUM',M('MAXIMUM',q,0.),.45),2.2)
    rim=N('MapRange');rim.clamp=True;rim.inputs[1].default_value=.98;rim.inputs[2].default_value=.8;g.links.new(L.outputs['Value'],rim.inputs[0])
    q=M('MULTIPLY',q,rim.outputs[0]);d=M('MULTIPLY',q,1.)
    b=N('VolumePrincipled');b.inputs['Color'].default_value=(*rgb,1);b.inputs['Anisotropy'].default_value=aniso;g.links.new(d,b.inputs['Density'])
    if emit:
        b.inputs['Emission Color'].default_value=(*rgb,1);g.links.new(M('MULTIPLY',d,emit),b.inputs['Emission Strength'])
    o_=N('OutputMaterial');g.links.new(b.outputs[0],o_.inputs['Volume'])
    h=Heap(name,[m]);h.box(-1,1,-1,1,-1,1,0);h.f.append((3,2,1,0));h.k.append(0);o=h.done(col,span);o.display_type='WIRE'
    pin=d.node.inputs[1]
    for f,p,r,dens in keys:
        o.location=p;o.scale=r;o.rotation_euler=(0,0,(f-keys[0][0])*.008);pin.default_value=dens;n.inputs['W'].default_value=seed+(f-keys[0][0])*.022
        for path in ('location','scale','rotation_euler'):o.keyframe_insert(path,frame=f)
        pin.keyframe_insert('default_value',frame=f);n.inputs['W'].keyframe_insert('default_value',frame=f)
    linear(o)
    for fc in g.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    return o
def fall(o,f0,f1,p,v,spin,birth=None,g=9.81,step=4):
    """ballistic keys for one batch whose origin is p at frame f0"""
    for f in sorted({*range(f0,f1+1,step),f1+1}):
        t=(f-f0)/24;o.location=V(p)+V(v)*t-V((0,0,g/2*t*t));o.rotation_euler=[a*t for a in spin]
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        if birth is not None:
            o.scale=(1e-4 if f<birth else 1.,)*3;o.keyframe_insert('scale',frame=f)
    linear(o)
def hazy(name,tint=1.):
    """Lit colour and distance air are baked in the vertex colour, so far roofs cost no light samples."""
    m=bpy.data.materials.new('CC / '+name);m.use_nodes=True;g=m.node_tree;g.nodes.clear()
    a=g.nodes.new('ShaderNodeVertexColor');a.layer_name='Air';e=g.nodes.new('ShaderNodeEmission');e.inputs[1].default_value=tint
    o=g.nodes.new('ShaderNodeOutputMaterial');g.links.new(a.outputs[0],e.inputs[0]);g.links.new(e.outputs[0],o.inputs[0]);return m
def town(col,name,span,blocks,eye,air,reach,sun=(-.6,-.35,.72),tint=1.,seed=1,floor=None):
    """blocks = (x0,x1,y0,y1,z0,z1,rgb). Windows are bands cut in the wall colour."""
    rng=random.Random(seed);v=[];f=[];C=[];air=np.array(air);eye=V(eye);sd=V(sun).normalized()
    def quad(p,rgb,dist):
        j=len(v);v.extend(p);f.append((j,j+1,j+2,j+3));w=1-math.exp(-dist/reach);C.append(tuple(np.array(rgb)*(1-w)+air*w))
    for x0,x1,y0,y1,z0,z1,rgb in blocks:
        d=(V(((x0+x1)/2,(y0+y1)/2,z1))-eye).length;rgb=np.array(rgb)
        quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],rgb*(.55+.75*max(0,sd.z)),d)
        for q,n in (([(x0,y0),(x1,y0)],V((0,-1,0))),([(x1,y0),(x1,y1)],V((1,0,0))),([(x1,y1),(x0,y1)],V((0,1,0))),([(x0,y1),(x0,y0)],V((-1,0,0)))):
            if (eye-V((*q[0],z1))).dot(n)<0:continue
            sh=.38+.85*max(0,n.dot(sd));rows=1 if d>5200 else min(9,max(2,int((z1-z0)/(6 if d<500 else 13))))
            for i in range(rows):
                a=z0+(z1-z0)*i/rows;b=z0+(z1-z0)*(i+1)/rows;mid=a+(b-a)*.45
                (ax,ay),(bx,by)=q
                if rows==1:quad([(ax,ay,a),(bx,by,a),(bx,by,b),(ax,ay,b)],rgb*sh*rng.uniform(.8,1.1),d);continue
                quad([(ax,ay,a),(bx,by,a),(bx,by,mid),(ax,ay,mid)],rgb*sh*rng.uniform(.38,.62),d)
                quad([(ax,ay,mid),(bx,by,mid),(bx,by,b),(ax,ay,b)],rgb*sh*rng.uniform(.9,1.08),d)
    if floor:
        for p,rgb in floor:quad(p,rgb,(sum((V(k) for k in p),V())/4-eye).length)
    me=bpy.data.meshes.new('CC / '+name);me.from_pydata(v,[],f);a=me.color_attributes.new('Air','FLOAT_COLOR','CORNER')
    c=np.repeat(np.c_[np.array(C),np.ones(len(C))],4,0);a.data.foreach_set('color',c.astype('f').ravel());me.materials.append(hazy(name,tint));me.update()
    o=bpy.data.objects.new('CC / '+name,me);col.objects.link(o);appearance(o,*span)
    for k in ('visible_diffuse','visible_glossy','visible_shadow','visible_volume_scatter'):setattr(o,k,False)
    return o
def off(o,a,b):
    """hide one object from a to b only, other shots keep their own keys"""
    old=o.hide_render;ad=o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path in('hide_render','hide_viewport'):
                was=fc.evaluate(b+1)
                for k in [k for k in fc.keyframe_points if a<=k.co.x<=b]:k.co.y=1
    for f,h in ((a-1,None),(a,True),(b+1,None)):
        for p in('hide_render','hide_viewport'):
            c=next(iter(curves(o,p)),None)
            val=h if h is not None else (bool(c.evaluate(f)) if c else old)
            setattr(o,p,val);o.keyframe_insert(p,frame=f)
    for p in('hide_render','hide_viewport'):
        for c in curves(o,p):
            for k in c.keyframe_points:k.interpolation='CONSTANT'
def gain(o,m,a,b,path='energy'):
    """scale a lamp between two frames with hard steps"""
    d=o.data;c=next(iter(curves(d,path)),None);g=(lambda f:c.evaluate(f)) if c else (lambda f,v=getattr(d,path):v)
    vals=[(f,g(f)*(m if a<=f<=b else 1)) for f in range(a-1,b+2)]
    for f,x in vals:setattr(d,path,x);d.keyframe_insert(path,frame=f)
    for c in curves(d,path):
        for k in c.keyframe_points:
            if a-1<=k.co.x<=b+1:k.interpolation='CONSTANT' if k.co.x in(a-1,b) else 'LINEAR'
