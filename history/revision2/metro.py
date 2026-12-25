"""October exterior set: window grids, atmospheric perspective and a detailed park.
Everything below eye level is modelled; values here are world-space metres."""
import bpy,numpy as np
from math import sin,cos,pi
from random import Random
from mathutils import Vector
def shader(name,base,kind='tower'):
    mat=bpy.data.materials.new('Metropolis   /   '+name);mat.use_nodes=True
    n=mat.node_tree.nodes;wire=mat.node_tree.links;n.clear()
    def node(kind,x,y):
        d=n.new('ShaderNode'+kind);d.location=(x,y);return d
    def link(v,b,port):
        if isinstance(v,bpy.types.NodeSocket):wire.new(v,b.inputs[port])
        else:b.inputs[port].default_value=v
    def calc(op,a,b,x,y):
        d=node('Math',x,y);d.operation=op;link(a,d,0);link(b,d,1);return d.outputs[0]
    def mix(a,b,w,x,y,op='MIX'):
        m=node('MixRGB',x,y);m.blend_type=op;link(w,m,0);link(a,m,1);link(b,m,2);return m.outputs[0]
    geo=node('NewGeometry',-1600,340);pos=geo.outputs['Position'];norm=geo.outputs['Normal']
    split=node('SeparateXYZ',-1390,520);link(pos,split,0);xx,yy,zz=split.outputs
    normal=node('SeparateXYZ',-1390,730);link(norm,normal,0)
    L=node('LightPath',-1620,-660)
    rng=node('MapRange',-1320,-600);rng.clamp=True;link(L.outputs['Ray Length'],rng,0)
    for p,v in enumerate([24,340,.024,.69],1):rng.inputs[p].default_value=v
    mist=rng.outputs[0]
    noise=node('TexNoise',-1350,-254);noise.inputs['Scale'].default_value=.19 if kind=='tower' else 1.86
    noise.inputs['Detail'].default_value=5.7;noise.inputs['Roughness'].default_value=.647;link(pos,noise,0)
    fac=noise.outputs[0]
    var=calc('MULTIPLY_ADD',fac,1.83,-1015,-148)
    var.node.inputs[2].default_value=.064
    if kind=='tower':
        lateral=calc('ADD',xx,yy,-1200,932)
        gx=calc('FRACT',calc('MULTIPLY',lateral,.518,-1010,902),0,-805,902)
        gz=calc('FRACT',calc('MULTIPLY',zz,.308,-1010,714),0,-805,714)
        inside=calc('MULTIPLY',calc('LESS_THAN',gx,.721,-610,913),calc('LESS_THAN',gz,.617,-610,730),-403,820)
        visible=calc('LESS_THAN',calc('ABSOLUTE',normal.outputs[2],0.,-815,544),.64,-645,571)
        panes=calc('MULTIPLY',inside,visible,-190,825)
        cold=(.027,.059,.084,1)
        panes_col=mix(cold,(.46,.54,.61,1),calc('GREATER_THAN',fac,.59,-598,335),-373,335)
        albedo=mix((*base,1.),panes_col,panes,2,808)
        albedo=mix(albedo,var,1.,175,570,'MULTIPLY')
        rough=.38
    else:
        rich=node('ValToRGB',-721,254);rc=rich.color_ramp
        rc.elements[0].position=.28;rc.elements[0].color=(*[max(.0001,v*.172) for v in base],1.)
        rc.elements[1].position=.718;rc.elements[1].color=(*[v*1.47 for v in base],1.)
        link(fac,rich,0);albedo=rich.outputs[0];rough=.876 if kind!='lake' else .235
    surface=node('BsdfPrincipled',434,365);link(albedo,surface,'Base Color');link(rough,surface,'Roughness')
    if kind=='tower':link(.285,surface,'Metallic')
    if kind in ('leaf','lake'):
        b=node('Bump',85,-187);link(fac,b,'Height');link(.52,b,'Strength');link(.143 if kind=='leaf' else .052,b,'Distance');link(b.outputs[0],surface,'Normal')
    haze=node('Emission',559,-350)
    link((.111,.176,.245,1.) if kind=='tower' else (.047,.079,.109,1.),haze,'Color')
    link(.81,haze,'Strength')
    k=node('MixShader',784,193);link(mist,k,0);link(surface.outputs[0],k,1);link(haze.outputs[0],k,2)
    output=node('OutputMaterial',1008,117);link(k.outputs[0],output,'Surface')
    return mat
class Streets:
    def __init__(self,parent,mats):
        self.v=[];self.f=[];self.c=[];self.parent=parent;self.mats=mats
    def box(self,x,y,z,a,b,c,k):
        j=len(self.v);h=.5*a;w=.5*b;t=.5*c
        self.v.extend([(x+sx*h,y+sy*w,z+sz*t) for sz in (-1,1) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        self.f.extend([tuple(i+j for i in face) for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
        self.c.extend([k]*6)
    def done(self):
        me=bpy.data.meshes.new('Blocks • vertical streets');me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(self.c,dtype='i'));me.update()
        ob=bpy.data.objects.new('Metropolis   /   parapets • shafts • tanks',me);self.parent.objects.link(ob)
def trees(parent,mats,seed,amount=4742):
    gen=np.random.default_rng(seed)
    # Group the lobed crowns into a few interlocked colour families so the
    # park reads as a grove rather than an even field of random green dots.
    x=gen.uniform(-91.,91.,amount);y=gen.uniform(-133.,-9.7,amount)
    z=gen.uniform(-139.8,-137.6,amount)
    a=((x+.31*(y+75))/20.)**2+((y+76.)/25.)**2
    keep=(a>.81)&(np.abs((x+44.67*np.sin(.031*y))%42.-21.)>1.1)
    xyz=np.stack((x[keep],y[keep],z[keep]),axis=-1)
    for v in range(3):
        cnt=len(xyz);rad=gen.uniform(.64,2.81,cnt)
        cen=xyz+gen.normal(0.,.88,xyz.shape)
        # Irregular mini-crowns. Icosahedral geometry and anisotropic lift.
        a=(5**.5+1)/2
        pts=np.asarray([(-1,a,0),(1,a,0),(-1,-a,0),(1,-a,0),(0,-1,a),(0,1,a),(0,-1,-a),(0,1,-a),(a,0,-1),(a,0,1),(-a,0,-1),(-a,0,1)])/(1+a*a)**.5
        tri=np.array([[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]])
        pos=cen[:,None,:]+pts[None,:,:]*rad[:,None,None]*gen.uniform(.72,1.22,(cnt,12,1))*[1.,.93,.83]
        faces=tri[np.newaxis,:,:]+np.arange(cnt)[:,None,None]*12
        me=bpy.data.meshes.new('Grove • quivering lobes');me.from_pydata(pos.reshape(-1,3).tolist(),[],faces.reshape(-1,3).tolist())
        for m in mats:me.materials.append(m)
        idx=np.clip(2.2+1.74*np.sin(.14*cen[:,0])+.826*np.cos(.19*cen[:,1])+gen.normal(0.,.871,cnt),0,len(mats)-.01).astype('i')
        me.polygons.foreach_set('material_index',idx.repeat(20));me.polygons.foreach_set('use_smooth',np.ones(cnt*20,'?'));me.update()
        ob=bpy.data.objects.new('October   /   crowns • %d'%v,me);parent.objects.link(ob)
    return len(xyz)*3
def apply(scene,ctx):
    if ctx['take'] not in ('Inversion','Breakout','Lattice','Arrival','Gravity','Collapse'):return {}
    party=bpy.data.collections.new('07   /   Blue hour • metropolis');scene.collection.children.link(party)
    src=next((ob for ob in bpy.data.objects if 'park' in ob.name.lower() and 'paths' in ob.name.lower() and ob.type=='MESH'),None)
    rnd=Random(304);u=rnd.uniform
    colors=[(.094,.134,.154),(.19,.219,.222),(.226,.238,.247),(.162,.159,.143),(.249,.216,.178),(.117,.128,.122),(.32,.296,.253),(.092,.102,.111)]
    mats=[shader('Piers %d'%i,c) for i,c in enumerate(colors)]
    b=Streets(party,mats)
    foliage=[(.023,.052,.03),(.043,.057,.023),(.056,.039,.019),(.061,.036,.022),(.159,.046,.012),(.192,.131,.029)]
    report={'crowns':0,'resident':src.name if src else 'second unit'}
    if src:
        leaves=[shader('Autumn %d'%i,c,'leaf') for i,c in enumerate(foliage)]
        lake=shader('Jacqueline',(.012,.037,.057),'lake')
        for i,m in enumerate(list(src.data.materials)):
            if not m:continue
            src.data.materials[i]=leaves[i%4] if 'Canopy' in m.name else lake if 'Lake' in m.name else mats[i%len(mats)]
        if ctx['take'] in ('Inversion','Breakout'):report['crowns']=trees(party,leaves,3009)
    if not src:
        # A smaller secondary skyline. Never place this near an indoor set.
        return report
    for j in range(-24,25):
        for depth in range(3):
            x=j*7.17+u(-.45,.73);y=depth*7.81+u(.2,2.);w=u(4.861,6.49);d=u(4.79,6.86)
            roof=u(-119.,-71.)+depth*8
            if abs(x)<15:roof-=8.
            k=rnd.randrange(len(mats))
            b.box(x,y,(-143+roof)*.5,w,d,143+roof,k)
            b.box(x,y,roof,w+.21,d+.19,.38,1);b.box(x,y,roof+.19,w-.55,d-.53,.16,7)
            for i in range(rnd.randint(3,11)):
                b.box(x+u(-1.92,1.74),y+u(-1.75,1.73),roof+.41,u(.3,1.049),u(.61,1.42),u(.27,1.52),rnd.randint(0,6))
            if j%2==0:b.box(x+.98,y+.514,roof+1.73,1.61,1.39,3.461,k)
    for j in range(-17,18):
        for layer in range(19):
            x=-140-layer*14.71+u(-2.,2.);y=j*10.7+u(-3.1,3.);z=u(-58.,-12.)+15*sin(j*.48)
            if rnd.random()<.05:z+=u(8,31)
            h=u(26,74);w=u(6.,13.4);d=u(6.1,10.1);k=rnd.randrange(8)
            b.box(x,y,z-h*.5,w,d,h,k)
            for st in range(2):
                b.box(x,y,z+.64,w*.76,d*.83,1.31,k)
                if rnd.random()<.46:b.box(x+u(-1.,1.),y+u(-1.,1.),z+2.82,w*.51,d*.41,4.74,7)
            if rnd.random()<.1:b.box(x,y,z+4,.211,.215,14.3,2)
    b.done();report['buildings']=49*3+19*35
    return report
