"""Volumetric rough aggregate and broken concrete. Coordinates in metres."""
import bpy,bmesh,math,numpy as np
from mathutils import Matrix,Vector
def stone(name,c,image_tone=(.111,.119,.127),powder=.83):
    key=bpy.data.materials.new(name);key.diffuse_color=(*image_tone,1.)
    key.use_nodes=True
    t=key.node_tree;nodes=t.nodes;connect=t.links.new
    base=nodes.get('Principled BSDF')
    base.inputs['Roughness'].default_value=powder
    base.inputs['Specular IOR Level'].default_value=.168
    def node(kind,x,y):
        n=nodes.new('ShaderNode'+kind);n.location=(x,y);return n
    coord=node('TexCoord',-1521,168)
    macro=node('TexNoise',-1253,266)
    macro.inputs['Scale'].default_value=7.5
    macro.inputs['Detail'].default_value=5.7
    macro.inputs['Roughness'].default_value=.68
    connect(coord.outputs['Object'],macro.inputs['Vector'])
    pore=node('TexNoise',-1213,-186)
    pore.inputs['Scale'].default_value=416.
    pore.inputs['Detail'].default_value=2.86
    pore.inputs['Roughness'].default_value=.628
    connect(coord.outputs['Object'],pore.inputs['Vector'])
    sto=node('ValToRGB',-909,222)
    cr=sto.color_ramp;cr.interpolation='EASE'
    for elem,p,s in zip(cr.elements,[.253,.666],[.348,1.74]):
        elem.position=p;elem.color=(*(x*s for x in image_tone),1.)
    connect(macro.outputs[0],sto.inputs[0])
    wear=node('ValToRGB',-862,-204)
    cr=wear.color_ramp;cr.interpolation='EASE'
    cr.elements[0].position=.344;cr.elements[0].color=(.121,.121,.121,1.)
    cr.elements[1].position=.587;cr.elements[1].color=(1.,1.,1.,1.)
    connect(pore.outputs[0],wear.inputs[0])
    mix=node('MixRGB',-406,201);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.52
    connect(sto.outputs[0],mix.inputs[1]);connect(wear.outputs[0],mix.inputs[2])
    connect(mix.outputs[0],base.inputs['Base Color'])
    bump=node('Bump',-371,-208)
    bump.inputs['Strength'].default_value=.47;bump.inputs['Distance'].default_value=.0016
    connect(wear.outputs[0],bump.inputs['Height']);connect(bump.outputs['Normal'],base.inputs['Normal'])
    return key
class Scree:
    def __init__(self,mats,rng):
        self.rng=rng;self.mats=mats
        self.vertices=[];self.faces=[];self.idx=[];self.count=0
    def block(self,position,dims,angle,mat=0,rough=.153,ragged=1,rotation=None):
        # Three distinct transverse rings; interrupted chamfers, inset broken corners, solid backs.
        rng=self.rng;n=4*ragged
        dims=np.asarray(dims)*.5
        if rotation is None:
            from mathutils import Euler
            rotation=Euler(tuple(np.radians(angle)),'XYZ').to_matrix()
        base=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float)
        cut=rng.uniform(.045,.994,(4,2))*rough*1.76
        shape=[]
        for i,(v,u) in enumerate(zip(base,np.roll(base,-1,axis=0))):
            t=np.linspace(cut[i,0],1.-cut[i,1],ragged)
            if ragged==1:t[0]=min(.205,t[0])
            shape.extend((1-a)*v+a*u for a in t)
        shape=np.asarray(shape)*(1.+rng.uniform(-rough*.317,rough*.158,(n,2)))
        start=len(self.vertices)
        # Convex angular outlines prevent inverted sides when a visible edge chips away.
        for j,h in enumerate([-1.,-.71,.67,1.]):
            a=shape.copy()
            edge=1 if j in (1,2) else 1.-rng.uniform(rough*.14,rough*.574,(n,1))
            a*=edge;a+=rng.uniform(-.137*rough,.137*rough,a.shape)
            pts=np.column_stack([a,h+rng.uniform(-rough*.47,rough*.31,n)])*dims
            self.vertices.extend(pts@np.asarray(rotation).T+position)
        for j in range(3):
            for i in range(n):
                a=start+j*n+i;b=start+j*n+(i+1)%n
                face=[a,b,b+n,a+n]
                if rng.random()<.681:
                    self.faces.extend(((a,b,b+n),(b+n,a+n,a)));self.idx.extend((mat,mat))
                else:self.faces.append(tuple(face));self.idx.append(mat)
        for side in range(2):
            row=start+3*side*n
            ctr=np.mean(self.vertices[row:row+n],axis=0)
            center=len(self.vertices);self.vertices.append(ctr)
            for i in range(n):
                a,b=row+i,row+(i+1)%n
                self.faces.append((a,b,center) if side else (a,center,b));self.idx.append(mat)
        self.count+=1
    def build(self,name,c,bevel=0.):
        me=bpy.data.meshes.new(name);me.from_pydata(self.vertices,[],self.faces);me.update()
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(self.idx,np.int32))
        o=bpy.data.objects.new(name,me);c.objects.link(o)
        o['Pieces']=self.count
        if bevel>0:
            mod=o.modifiers.new('Broken margins','BEVEL');mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE'
        return o
