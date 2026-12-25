"""Native set-building primitives shared by the two location stages. Blender 4.5."""
import bpy,math,random
from math import sin,cos,pi,radians
from mathutils import Vector, Matrix, Euler, Quaternion
seed=random.Random(41430013)
R=seed.random; I=seed.randint; C=seed.choice; U=seed.uniform
def obj(name,data,col,loc=(0,0,0)):
    b=bpy.data.objects.new(name,data);col.objects.link(b);b.location=loc;return b
def ntmat(n):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    op=t.nodes.new('ShaderNodeOutputMaterial');op.location=(680,100)
    return m,t,op
def node(t,kind,x,y,inputs=None):
    n=t.nodes.new('ShaderNode'+kind);n.location=(x,y)
    for k,v in (inputs or {}).items():
        if isinstance(v,bpy.types.NodeSocket):t.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n
def rgba(col):
    if isinstance(col,(float,int)):return (col,col,col,1.)
    return (*col,1.)
def mult(col,f):return tuple(v*f for v in col)
def ramp(t,x,y,values,inp,interp='LINEAR'):
    n=node(t,'ValToRGB',x,y,{0:inp});rr=n.color_ramp;rr.interpolation=interp
    rr.elements.remove(rr.elements[1]);el=rr.elements[0];el.position=values[0][0];el.color=rgba(values[0][1])
    for a,v in values[1:]:rr.elements.new(a).color=rgba(v)
    return n.outputs[0]
def op(t,operation,x,y,a,b=0.):
    n=node(t,'Math',x,y,{0:a,1:b});n.operation=operation;return n.outputs[0]
def mix(t,mode,x,y,factor,a,b):
    n=node(t,'MixRGB',x,y,{0:factor,1:a,2:b});n.blend_type=mode;return n.outputs[0]
def tex(t,x,y,coord,scale,detail=4,rough=.66):
    n=node(t,'TexNoise',x,y,{'Vector':coord,'Scale':scale,'Detail':detail,'Roughness':rough})
    return n.outputs[0]
def finish(t,op,shader):t.links.new(shader.outputs[0],op.inputs[0])
def glow(n,color,strength=1.):
    m,t,out=ntmat(n);m.diffuse_color=rgba(color)
    finish(t,out,node(t,'Emission',350,100,{0:rgba(color),1:strength}));m.cycles.emission_sampling='NONE'
    return m
def solid(n,color,rough=.75,metal=.0):
    m,t,out=ntmat(n);m.diffuse_color=rgba(color)
    pr=node(t,'BsdfPrincipled',320,100,{'Base Color':rgba(color),'Roughness':rough,'Metallic':metal})
    finish(t,out,pr);return m
def substance(n,col,rough=.76,met=0,grain=1.,depth=.01,dirt=.65,tint=None):
    # The coordinates are true scene meters: mineral aggregate continues across neighboring shards.
    m,t,out=ntmat(n);m.diffuse_color=rgba(col)
    pos=node(t,'NewGeometry',-1220,190).outputs['Position']
    mottled=tex(t,-1020,380,pos,2.2*grain,6,.72)
    grit=tex(t,-1020,90,pos,35*grain,6,.75)
    fines=tex(t,-1020,-230,pos,185*grain,2,.67)
    gr_mix=mix(t,'MIX',-790,330,.48,mottled,grit)
    gr_mix=mix(t,'MIX',-570,290,.18,gr_mix,fines)
    color=ramp(t,-330,350,[(.31,mult(col,1.-dirt)),(.48,mult(col,.72)),(.56,tint or mult(col,1.25)),(.69,mult(col,1.+dirt*1.3))],gr_mix,'EASE')
    if depth>0:
        dents=node(t,'Bump',-550,-230,{'Height':grit,'Distance':depth,'Strength':.47})
        pores=node(t,'Bump',-320,-230,{'Height':fines,'Distance':depth*.16,'Strength':.41,'Normal':dents.outputs[0]})
    pr=node(t,'BsdfPrincipled',320,100,{'Base Color':color,'Metallic':met,'Roughness':rough})
    if depth>0:t.links.new(pores.outputs[0],pr.inputs['Normal'])
    finish(t,out,pr);return m
class Batch:
    def __init__(self,n,col,bvl=0.,smooth=False):
        self.n=n;self.col=col;self.v=[];self.f=[];self.ma=[];self.idx=[];self.bvl=bvl;self.smooth=smooth
    def mesh(self,verts,faces,m):
        off=len(self.v);self.v.extend(verts)
        self.f.extend(tuple(k+off for k in face) for face in faces)
        if m not in self.ma:self.ma.append(m)
        self.idx.extend([self.ma.index(m)]*len(faces))
    def box(self,center,dims,m,rot=None):
        a,b,c=[v*.5 for v in dims]
        xyz=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
        if rot is not None:
            M=Euler(rot).to_matrix() if isinstance(rot,(tuple,list)) else rot
            xyz=[M@Vector(v) for v in xyz]
        x,y,z=center
        self.mesh([(x+i,y+j,z+k) for i,j,k in xyz],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def rail(self,p,q,w,h,m,roll=0):
        p,q=Vector(p),Vector(q);v=q-p
        if v.length<.000001:return
        self.box((p+q)*.5,(w,h,v.length),m,v.to_track_quat('Z','Y').to_matrix()@Matrix.Rotation(roll,3,'Z'))
    def pole(self,p,q,r1,r2,m,segs=8):
        a=Vector(p);b=Vector(q);vec=b-a
        if vec.length<.000001:return
        rot=vec.to_track_quat('Z','Y')
        tangents=[rot@Vector((cos(2*pi*j/segs),sin(2*pi*j/segs),0)) for j in range(segs)]
        vs=[a+t*r1 for t in tangents]+[b+t*r2 for t in tangents]
        faces=[tuple(reversed(range(segs))),tuple(range(segs,2*segs))]
        for j in range(segs):
            k=(j+1)%segs;faces.append((j,k,k+segs,j+segs))
        self.mesh(vs,faces,m)
    def slab(self,pts,down,up,m):
        n=len(pts);lo=down if isinstance(down,(tuple,list)) else [down]*n
        high=up if isinstance(up,(tuple,list)) else [up]*n
        vs=[(x,y,z) for zseq in (lo,high) for (x,y),z in zip(pts,zseq)]
        fs=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.mesh(vs,fs,m)
    def chip(self,loc,size,m,rot=None,n=6,sh=.28):
        x,y,z=size;t=U(-pi,pi);vs=[]
        corners=[]
        for i in range(n):
            a=t+(i+U(-.18,.18))*2*pi/n;w=U(.73,1.23)
            corners.append((cos(a)*x*.5*w,sin(a)*y*.5*w))
        for k in (-1,1):
            for u,v in corners:
                vs.append(Vector((u+U(-sh,sh)*x*.32,v+U(-sh,sh)*y*.32,z*(k*.5+U(-sh,sh)))))
        if rot:vs=[Euler(rot).to_matrix()@v for v in vs]
        vs=[v+Vector(loc) for v in vs]
        fs=[]
        for i in range(n):
            j=(i+1)%n
            fs.extend(((i,j,j+n),(i,j+n,i+n)))
        for i in range(1,n-1):fs.extend(((0,i+1,i),(n,n+i,n+i+1)))
        self.mesh(vs,fs,m)
    def finish(self,origin=None):
        if not self.v:return None
        me=bpy.data.meshes.new(self.n)
        if origin is not None:
            p=Vector(origin);self.v=[Vector(v)-p for v in self.v]
        me.from_pydata(self.v,[],self.f)
        for m in self.ma:me.materials.append(m)
        if len(self.ma)>1:me.polygons.foreach_set('material_index',self.idx)
        if self.smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        me.update()
        ob=obj(self.n,me,self.col,origin if origin is not None else (0,0,0))
        if self.bvl:
            b=ob.modifiers.new('Roundovers','BEVEL');b.width=self.bvl;b.segments=2;b.limit_method='ANGLE'
            b.angle_limit=.36;b.harden_normals=True
            ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
        self.ob=ob;return ob
def cable(name,pts,rad,mat,co,smooth=True,tip=1.0):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_resolution=2
    data.bevel_depth=rad;data.resolution_u=5;data.materials.append(mat);data.use_fill_caps=True
    spl=data.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        spl.bezier_points.add(len(pts)-1)
        for v,p in zip(spl.bezier_points,pts):
            v.co=p;v.handle_left_type=v.handle_right_type='AUTO'
        spl.bezier_points[-1].radius=tip
    else:
        spl.points.add(len(pts)-1)
        for v,p in zip(spl.points,pts):v.co=(*p,1.)
        spl.points[-1].radius=tip
    return obj(name,data,co)
