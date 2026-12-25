"""FirstStrike / replacement physical stage, Blender 4.5.9 LTS.

Install last, AFTER blocking. The five markers are read only for construction
measurements. The sets do not follow the lens. No pixels, reference materials,
media, texture files, billboard meshes, projectors or compositor edits.
"""
import bpy
from math import radians, pi, sin, cos, atan2
from mathutils import Vector as V, Matrix, Euler
from random import Random

TITLE = 'R2  /  Atrium • photographic unit'
VERSION = 'Atrium 2.4'
CUTS = {2:(132,194),3:(195,269),4:(270,285),5:(286,410),6:(411,455)}
ALL = (2,3,4,5,6)
REVERSE = (2,4)
LONG = (3,5)
Z = V((0,0,1))
X = V((1,0,0))
Y = V((0,1,0))
I = Matrix.Identity(3)
rng = Random(128)
U = rng.uniform
C = rng.choice
MAT = {}


def clamp(x,lo,hi):
    return min(max(x,lo),hi)


def norm(n):
    return ' '.join(n.casefold().split())


def label(s):
    return 'A2 · '+s


def dark(idnum):
    return tuple(q/255. for q in idnum)


def rgb(key):
    a = [int(key[i:i+2],16)/255. for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in a)+(1.,)


def constant(data):
    act = data.animation_data and data.animation_data.action
    if act:
        for fc in act.fcurves:
            if fc.data_path in {'hide_render','hide_viewport'}:
                for p in fc.keyframe_points:
                    p.interpolation = 'CONSTANT'


def show(ob,cuts):
    slots = [(CUTS[j][0],j not in cuts) for j in ALL]
    if tuple(cuts)==ALL:
        return
    prev = None
    for f,off in slots:
        if off!=prev:
            ob.hide_render = off
            ob.hide_viewport = off
            ob.keyframe_insert(data_path='hide_render',frame=f)
            ob.keyframe_insert(data_path='hide_viewport',frame=f)
        prev = off
    constant(ob)


class Survey:
    """Read a marker at one chosen key. Intersect real horizontal or vertical planes."""
    def __init__(self,scene,frame):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        marks = [m for m in scene.timeline_markers if m.camera and m.frame<=frame]
        cam = max(marks,key=lambda m:m.frame).camera if marks else scene.camera
        self.name = cam.name
        self.origin = cam.matrix_world.translation.copy()
        self.R = cam.matrix_world.to_quaternion().to_matrix()
        self.f = float(cam.data.lens)
        corners = [v/max(.001,-v.z) for v in cam.data.view_frame(scene=scene)]
        self.l = min(v.x for v in corners)
        self.r = max(v.x for v in corners)
        self.bottom = min(v.y for v in corners)
        self.top = max(v.y for v in corners)

    def ray(self,x,y):
        return self.R@V((self.l+(self.r-self.l)*x,self.top+(self.bottom-self.top)*y,-1.))

    def at(self,u,v,axis,value):
        direction = self.ray(u,v)
        if abs(direction[axis])<.002:
            raise ValueError('Parallel stage ray for '+self.name)
        return self.origin+direction*((value-self.origin[axis])/direction[axis])

    def floor(self,u,v):
        d = self.ray(u,v)
        drop = clamp(self.origin.z/max(.075,-d.z),1.1,15.3)
        a = self.origin+d*drop
        return V((clamp(a.x,-7.94,7.94),clamp(a.y,-12.6,4.),0.))

    def mark(self):
        return [self.name, [round(float(q),3) for q in self.origin],round(self.f,3)]


def make_collection(scene,name,parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


class Batch:
    """Geometry batches by construction trade and lighting cue. All distances in metres."""
    def __init__(self,col,name,cuts=ALL,bevel=0.):
        self.col = col
        self.name = name
        self.cuts = cuts
        self.bevel = bevel
        self.v,self.f,self.ix,self.mx = [],[],[],[]
        self.smooth = []

    def poly(self,ids,m,smooth=False):
        if m not in self.mx:
            self.mx.append(m)
        self.f.append(tuple(ids))
        self.ix.append(self.mx.index(m))
        self.smooth.append(smooth)

    def push(self,verts):
        i=len(self.v)
        self.v.extend(tuple(q) for q in verts)
        return i

    def box(self,p,size,m,rot=None):
        p = V(p)
        a,b,c = (t*.5 for t in size)
        R = I if rot is None else rot if isinstance(rot,Matrix) else Euler(rot).to_matrix()
        i = self.push(p+R@V((x*a,y*b,z*c)) for z in (-1.,1.)
                      for x,y in ((-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.)))
        for ids in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.poly([i+j for j in ids],m)

    def bar(self,p,q,a,b,m):
        u,w = V(p),V(q)
        z = w-u
        if z.length>.00001:
            self.box((u+w)*.5,(a,b,z.length),m,z.to_track_quat('Z','Y').to_matrix())

    def rod(self,p,q,r,m,n=10,r2=None,cap=True):
        u,w = V(p),V(q)
        z = w-u
        if z.length<.000001:
            return
        R = z.to_track_quat('Z','Y').to_matrix()
        if r2 is None:
            r2 = r
        circ = [R@V((cos(2*pi*k/n),sin(2*pi*k/n),0)) for k in range(n)]
        i = self.push([u+r*v for v in circ]+[w+r2*v for v in circ])
        for k in range(n):
            j = (k+1)%n
            self.poly((i+k,i+j,i+j+n,i+k+n),m,True)
        if cap:
            self.poly([i+k for k in range(n-1,-1,-1)],m)
            self.poly([i+n+k for k in range(n)],m)

    def line(self,path,r,m,n=6):
        pts=[V(p) for p in path]
        for a,b in zip(pts[:-1],pts[1:]):
            self.rod(a,b,r,m,n)

    def round(self,p,r,m,n=20,k=10):
        a = V(p)
        rx,ry,rz = r if isinstance(r,(tuple,list)) else (r,r,r)
        start = len(self.v)
        for j in range(k+1):
            t = -.49991*pi+.99982*pi*j/k
            for i in range(n):
                q = 2*pi*i/n
                self.v.append(tuple(a+V((rx*cos(q)*cos(t),ry*sin(q)*cos(t),rz*sin(t)))))
        for j in range(k):
            for i in range(n):
                u = start+n*j+i
                v = start+n*j+(i+1)%n
                self.poly((u,v,v+n,u+n),m,True)
        self.poly([start+i for i in reversed(range(n))],m)
        self.poly([start+k*n+i for i in range(n)],m)

    def grid(self,rows,m):
        w = len(rows[0])
        start = self.push(v for row in rows for v in row)
        for j in range(len(rows)-1):
            for i in range(w-1):
                q = start+w*j+i
                self.poly((q,q+1,q+w+1,q+w),m,True)

    def finish(self):
        if not self.v:
            return
        me = bpy.data.meshes.new(label(self.name))
        me.from_pydata(self.v,[],self.f)
        me.update()
        for k in self.mx:
            me.materials.append(MAT[k])
        me.polygons.foreach_set('material_index',self.ix)
        me.polygons.foreach_set('use_smooth',self.smooth)
        o = bpy.data.objects.new(me.name,me)
        self.col.objects.link(o)
        if self.bevel:
            md = o.modifiers.new('Eased arrises','BEVEL')
            md.width = self.bevel
            md.segments = 2
            md.limit_method = 'ANGLE'
            md.use_clamp_overlap = True
            md.harden_normals = True
        show(o,self.cuts)
        return o


def lamp(col,cuts,name,p,q,watt,color,size=.25,kind='AREA',spread=75.):
    data = bpy.data.lights.new(label(name),kind)
    ob = bpy.data.objects.new(data.name,data)
    col.objects.link(ob)
    ob.location = V(p)
    if q is not None:
        ob.rotation_euler = (V(q)-V(p)).to_track_quat('-Z','Y').to_euler()
    data.energy = watt
    data.color = color
    if kind=='AREA':
        if isinstance(size,(tuple,list)):
            data.shape='RECTANGLE'
            data.size,data.size_y = size
        else:
            data.shape='DISK'
            data.size=size
    else:
        data.shadow_soft_size=size
    if kind=='SPOT':
        data.spot_size=radians(spread)
        data.spot_blend=.79
    show(ob,cuts)
    return ob




def node(g,kind,name,x,y):
    q = g.nodes.new('ShaderNode'+kind)
    q.name = q.label = name
    q.location = (x,y)
    return q


def wire(g,x,op,y,ip):
    g.links.new(x.outputs[op],y.inputs[ip])


def mat(name,col,rough=.48,metal=0.,other=None,grain=None,em=0.,lamp_col=None):
    m = MAT[name] = bpy.data.materials.new(label(name))
    m.diffuse_color = rgb(col)
    m.use_nodes=True
    g=m.node_tree
    p=g.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = rgb(col)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = .32
    if grain:
        c=node(g,'TexCoord','Mill coordinates',-1260,450)
        r=node(g,'VectorMath','Grain direction',-1040,470)
        r.operation='MULTIPLY'
        r.inputs[1].default_value=grain
        wire(g,c,'Object',r,0)
        t=node(g,'TexNoise','Surface variation',-817,443)
        wire(g,r,0,t,'Vector')
        t.inputs['Scale'].default_value=1.
        t.inputs['Detail'].default_value=3.2
        t.inputs['Roughness'].default_value=.673
        ramp=node(g,'ValToRGB','Weathering',-573,483)
        ramp.color_ramp.elements[0].position=.294
        ramp.color_ramp.elements[1].position=.705
        ramp.color_ramp.elements[0].color=rgb(other or col)
        ramp.color_ramp.elements[1].color=rgb(col)
        wire(g,t,'Fac',ramp,'Fac')
        wire(g,ramp,0,p,'Base Color')
        bump=node(g,'Bump','Raised fibres',-370,-27)
        bump.inputs['Strength'].default_value=.219
        bump.inputs['Distance'].default_value=.00087
        wire(g,t,'Fac',bump,'Height')
        wire(g,bump,'Normal',p,'Normal')
    if em:
        if grain and lamp_col is None:
            wire(g,ramp,0,p,'Emission Color')
        else:
            p.inputs['Emission Color'].default_value=rgb(lamp_col or col)
        p.inputs['Emission Strength'].default_value=em
        if hasattr(m.cycles,'emission_sampling'):
            m.cycles.emission_sampling='NONE'
    return m


def terrazzo(name,lo,hi,cold=False):
    m=mat(name,hi,.41,.063)
    g=m.node_tree
    p=g.nodes.get('Principled BSDF')
    p.location=(328,180)
    g.nodes.get('Material Output').location=(655,179)
    c=node(g,'TexCoord','Screed metres',-1565,397)
    def texture(title,scale,octaves,y):
        n=node(g,'TexNoise',title,-1275,y)
        wire(g,c,'Object',n,'Vector')
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=octaves
        n.inputs['Roughness'].default_value=.712
        return n
    t=texture('Dragged cement',1.42,5.,511)
    chip=texture('Sand, quartz and mica',61.,2.3,99)
    dirt=texture('Stones underfoot',15.3,3.,-319)
    base=node(g,'ValToRGB','Old wax and capillary staining',-964,496)
    for e,k,d in zip(base.color_ramp.elements,[lo,hi],[.258,.687]):
        e.position=d;e.color=rgb(k)
    wire(g,t,0,base,'Fac')
    flakes=node(g,'ValToRGB','Exposed chips',-935,116)
    for e,k,d in zip(flakes.color_ramp.elements,['28242a','fff6dc'],[.326,.591]):
        e.position=d;e.color=rgb(k)
    wire(g,chip,0,flakes,'Fac')
    stain=node(g,'MixRGB','Patchy gravel',-537,513)
    stain.blend_type='MULTIPLY';stain.inputs[0].default_value=.68
    wire(g,base,0,stain,1);wire(g,flakes,0,stain,2)
    dark=node(g,'MapRange','Compression scar',-725,-269)
    dark.inputs[1].default_value=.318;dark.inputs[2].default_value=.579
    dark.inputs[3].default_value=.193;dark.inputs[4].default_value=1.
    dark.clamp=True;wire(g,dirt,0,dark,0)
    final=node(g,'MixRGB','Patina',-245,583)
    final.blend_type='MULTIPLY';final.inputs[0].default_value=.78
    wire(g,stain,0,final,1);wire(g,dark,0,final,2);wire(g,final,0,p,'Base Color')
    polish=node(g,'MapRange','Polished tracks',-263,84)
    vals=(.271,.649,.22 if cold else .417,.523 if cold else .72)
    for i,v in enumerate(vals):
        polish.inputs[i+1].default_value=v
    wire(g,t,0,polish,0);wire(g,polish,0,p,'Roughness')
    height=node(g,'Bump','Grit and stipple',-34,-295)
    height.inputs['Strength'].default_value=.368
    height.inputs['Distance'].default_value=.00274
    wire(g,chip,0,height,'Height');wire(g,height,'Normal',p,'Normal')
    p.inputs['Specular IOR Level'].default_value=.184 if not cold else .065
    if cold:
        matte=node(g,'BsdfDiffuse','Ground-in walnut dust',78,597)
        matte.inputs['Roughness'].default_value=.736
        wire(g,final,0,matte,'Color');wire(g,height,'Normal',matte,'Normal')
        mix=node(g,'MixShader','Worn matte finish',629,490)
        mix.inputs[0].default_value=.93
        wire(g,p,0,mix,1);wire(g,matte,0,mix,2)
        wire(g,mix,0,g.nodes.get('Material Output'),'Surface')


def library():
    MAT.clear()
    terrazzo('Terrazzo','44392c','a79074')
    terrazzo('Waxed stone','302419','76614b',True)
    mat('Shadow','080909',.72)
    mat('Render','373c3f',.7,0.,'202020',(4.3,4.3,4.3))
    mat('Lime','646160',.634,0.,'35383a',(3.71,3.77,3.2))
    mat('Vault','25292c',.652,0.,'13191c',(2.,3.,3.))
    mat('Rosewood','49291e',.38,.029,'180e0a',(44.,37.,2.3))
    mat('Desk','2c1d1b',.359,.029,'140f0c',(2.46,36.,21.))
    mat('Pitch','131417',.477,.213)
    mat('Wire','0f1012',.425,.033)
    mat('Rails','151e24',.341,.498)
    mat('Nickel','807e74',.318,.718)
    mat('Oxide','363736',.384,.55,'1d1f24',(22.,23.,14.))
    mat('Bronze','997045',.379,.674,'57402c',(19.,27.,7.))
    mat('Saddle','271d18',.585)
    mat('Slates','2b3335',.6)
    mat('Ebon','0a0c0d',.6,.1)
    mat('Canvas','717b7e',.8,0.,'565d65',(58.,7.,73.))
    mat('Ivory','c3bca1',.61)
    mat('Felt','2e3232',.821,0.,'12181b',(109.,129.,135.))
    mat('Steel','53606b',.259,.811)
    mat('Rubble','70624f',.748,.0,'403327',(21.,21.,22.))
    mat('Glint','777f7e',.125,.86)
    mat('Wirescreen','21282d',.43,.446,em=.025,lamp_col='7798a2')
    mat('Tube','f2c995',.478,.011,em=3.516,lamp_col='ffb469')
    mat('Opal','fcd6a9',.632,0.,em=1.233,lamp_col='ffbc82')
    mat('Diode','ffa75b',.349,em=6.17)
    mat('Cold spark','dcfcff',.313,em=21.5)
    mat('Condenser','8ebdd2',.205,em=3.9)
    mat('Pane','ebf1ed',.327,.023,'b6d3de',(.913,.782,.862),em=2.88)
    mat('Lint','c8dadc',.348,.327,em=.45)
    for k,(dark_,hi_,gain) in enumerate((('c9cfd0','e6eae8',1.102),('d2d5cf','eff1ee',1.6),
                                        ('a9b6bb','cad8da',.863),('a2b1b6','e8ecec',1.19))):
        mat('Linen'+str(k),hi_,.801,0.,dark_,(33.,38.,416.),em=gain)


def volume(name,color,glow,density,taper=False,fall=2.5):
    # A bounded bulb of dusty air, or a divergent beam in its own physical volume.
    m=MAT[name]=bpy.data.materials.new(label(name))
    m.use_nodes=True
    g=m.node_tree
    g.nodes.clear()
    op=node(g,'OutputMaterial','Volume only',993,223)
    pv=node(g,'VolumePrincipled','Dust in suspension',729,241)
    pv.inputs['Density'].default_value=0.
    pv.inputs['Color'].default_value=(.416,.625,.697,1.)
    pv.inputs['Anisotropy'].default_value=.276
    pv.inputs['Emission Color'].default_value=rgb(color)
    if 'Density Attribute' in pv.inputs:
        pv.inputs['Density Attribute'].default_value=''
    c=node(g,'TexCoord','Beam domain',-1297,326)
    sub=node(g,'VectorMath','Aperture axis',-1064,311)
    sub.operation='SUBTRACT';sub.inputs[1].default_value=(.5,.5,.5)
    wire(g,c,'Generated',sub,0)
    radius=node(g,'VectorMath','Axis distance',-558,376);radius.operation='LENGTH'
    if taper:
        mask=node(g,'VectorMath','Normal section',-794,373)
        mask.operation='MULTIPLY';mask.inputs[1].default_value=(1.,1.,0.)
        wire(g,sub,0,mask,0);wire(g,mask,0,radius,0)
        sep=node(g,'SeparateXYZ','Axial station',-829,-110)
        wire(g,c,'Generated',sep,0)
        gain=node(g,'Math','Throat',-582,-76);gain.operation='ADD'
        gain.inputs[1].default_value=.094
        wire(g,sep,'Z',gain,0)
        factor=node(g,'Math','Cone angle',-333,296);factor.operation='DIVIDE'
        wire(g,radius,'Value',factor,0);wire(g,gain,0,factor,1)
    else:
        wire(g,sub,0,radius,0)
    fade=node(g,'MapRange','Penumbra',-103,309)
    for i,w in enumerate((.005,.49,1.,0.)):
        fade.inputs[i+1].default_value=w
    fade.clamp=True
    if taper:
        wire(g,factor,0,fade,0)
    else:
        wire(g,radius,'Value',fade,0)
    soft=node(g,'Math','Photometric rolloff',119,352)
    soft.operation='POWER';soft.inputs[1].default_value=fall
    wire(g,fade,0,soft,0)
    for j,(power,slot) in enumerate(((glow,'Emission Strength'),(density,'Density'))):
        n=node(g,'Math',slot+' · local',395,315-219*j)
        n.operation='MULTIPLY';n.inputs[1].default_value=power
        wire(g,soft,0,n,0);wire(g,n,0,pv,slot)
    wire(g,pv,0,op,'Volume')
    if hasattr(m.cycles,'emission_sampling'):
        m.cycles.emission_sampling='NONE'


def mist(col,cuts,name,p,radii,vector=None):
    b=Batch(col,name,cuts)
    if vector is None:
        b.round((0,0,0),radii,name,28,16)
    else:
        b.rod((0,0,0),(0,0,V(vector).length),.034,name,32,radii)
    fog=b.finish()
    fog.location=V(p)
    fog.display_type='WIRE'
    if vector is not None:
        fog.rotation_euler=V(vector).to_track_quat('Z','Y').to_euler()
    return fog




def crown(b,x,y,z,w,h):
    for a,d,t,key in ((.0,.088,.101,'Render'),(.098,.032,.045,'Lime'),(.207,.059,.057,'Vault'),(.268,.029,.033,'Render')):
        for s in (-1,1):
            b.box((x+s*(w/2-a),y,z-t*.5),(d,h-2*a,t),key)
            b.box((x,y+s*(h/2-a),z-t*.5),(w-2*a,d,t),key)


def shell(col):
    # Two practical floor finishes: cooler worn traffic path toward the windows,
    # more porous and amber beside the electrical cabinets at the reverse end.
    for cuts,key in ((REVERSE,'Terrazzo'),((3,5,6),'Waxed stone')):
        b=Batch(col,key+' / floor slab',cuts)
        b.box((0,-3.71,-.133),(19.4,19.62,.266),key)
        b.finish()
    b=Batch(col,'Interior box • dust seals')
    b.box((0.,-13.66,2.62),(20.,.29,5.6),'Render')
    b.box((0.,5.67,2.62),(20.,.29,5.6),'Shadow')
    for x in (-9.23,9.23):
        b.box((x,-4.,2.62),(.28,19.4,5.6),'Render')
    b.box((0.,-3.81,5.444),(19.6,19.8,.33),'Vault')
    b.finish()
    c=Batch(col,'Recessed ceiling • plaster and black nickel',(2,3,4,5),.003)
    c.box((0.,-3.64,4.947),(18.36,19.61,.28),'Render')
    for x in (-6.,-2.,2.,6.):
        for y in (-10.5,-7.19,-3.88,-.57,2.74):
            crown(c,x,y,4.809,3.87,3.179)
            c.rod((x,y,4.763),(x,y,4.803),.084,'Rails',20)
            c.rod((x,y,4.758),(x,y,4.765),.056,'Nickel',20)
    for y in (-12.18,-8.86,-5.55,-2.24,1.07,4.38):
        c.box((0.,y,4.706),(18.36,.124,.21),'Rosewood')
    c.finish()
    b=Batch(col,'Skirting • bronze to stone',(3,5),.002)
    for x in (-4.36,-2.317,2.477,4.523):
        b.box((x,.37,.0006),(.007,7.64,.0012),'Bronze')
    for y in (-2.215,2.39):
        b.box((0.,y,.00066),(11.15,.007,.00131),'Bronze')
    b.finish()
    # Hairline stress cracks cut through the poured bed around the collapsed frame.
    b=Batch(col,'Bed • cracked grout',(2,3,4,5))
    for k in range(33):
        v=V((C((-1,1))*U(1.05,6.76),U(-8.,3.53),.00044))
        t=U(0.,6.283)
        path=[v]
        for j in range(rng.randint(4,13)):
            t+=U(-.63,.63)
            v=v+V((cos(t),sin(t),0))*U(.038,.171)
            path.append(v)
        b.line(path,U(.00087,.00215),'Saddle',4)
    b.finish()


def bay(wood,bars,blinds,x0,x1,wall,base,top,index):
    # +Y is outdoors. Pane thickness, two staggered casements, steel subframe,
    # curved vertical blinds and a folded return create the parallax at the side angle.
    mid = (x0+x1)*.5
    w,h = x1-x0,top-base
    z=(base+top)*.5
    wood.box((mid,wall+.235,z),(w,.026,h),'Pane')
    wood.box((mid,wall+.078,base*.5),(w+.034,.414,base+.013),'Render')
    wood.box((mid,wall+.078,(top+5.186)*.5),(w+.032,.416,5.186-top),'Render')
    wood.box((mid,wall-.113,base),(w+.286,.315,.084),'Rosewood')
    wood.box((mid,wall-.134,base+.041),(w+.221,.334,.018),'Nickel')
    for a,sg in ((x0,-1),(x1,1)):
        wood.box((a,wall-.119,z),(.111,.21,h+.17),'Rosewood')
        wood.box((a+sg*.073,wall-.166,z),(.036,.126,h+.24),'Rails')
        wood.box((a+sg*.046,wall-.235,z),(.015,.029,h+.163),'Bronze')
        wood.box((a-sg*.038,wall+.071,z),(.055,.247,h+.007),'Rails')
        for zz in (base+.18,top-.18):
            bars.rod((a,wall-.237,zz),(a,wall-.249,zz),.006,'Bronze',8)
    for zd,d,s0,s1,m in ((top,.09,.176,.108,'Rails'),(top+.082,.024,.26,.143,'Rosewood'),
                         (base+.05,.027,.164,.066,'Rails'),(top-.054,.018,.061,.0,'Nickel')):
        wood.box((mid,wall-s1,zd),(w+.18,s0,d),m)
    for j in range(1,5):
        bars.box((x0+w*j/5.,wall+.124,z),(.024,.067,h),'Lint')
    for j in range(1,7):
        bars.box((mid,wall+.112,base+j*h/7.),(w,.071,.022),'Lint')
    count = max(10,round((w-.084)/.105))
    step=(w-.084)/count
    # A few warped slats in the nearest bay, straight ones on the return.
    for j in range(count):
        x=x0+.042+(j+.5)*step
        a=U(-.71,-.31)
        bend=U(-.018,.021)
        twist=U(-.234,.234)
        fray=index==2 and j in (1,4,7,8,11,12)
        if fray:
            bend+=U(.053,.152)
            twist+=U(-.9,.98)
        rails=[]
        for k in range(21):
            t=k/20
            s=t*pi
            wave=sin(s)*sin(4.7*t+.27*j)
            u=x+(.19*bend+.002)*sin(2*s)
            y=wall-.067-.445*abs(bend)-bend*wave
            q=a+twist*sin(s)+.059*wave
            zz=top-.098-(h-.181)*t
            rails.append([(u+r*step*cos(q),y+r*step*sin(q)-.0034*(1.-4*r*r),zz)
                          for r in (-.46,0.,.46)])
        blinds.grid(rails,'Linen'+str(C([0,0,1,1,2,3])))
        bars.rod((x,wall-.071,top-.048),(x,wall-.071,top-.102),.004,'Nickel',6)
        bars.box((x,wall-.071,top-.102),(.048,.019,.024),'Lime')
    # Two loose linen folds in the right bay.
    if index==2:
        for k in range(2):
            rows=[]
            for j in range(28):
                t=j/27.
                zz=top-.08-t*(h-.13-k*.22)
                rows.append([(x1-.044-.094*k-.208*t*t+.065*sin(t*5.4+k)+.16*(i/14.-.5),
                              wall-.225-.071*sin(3.5*t+k)-.035*cos(i*.49+.17*t),zz)
                              for i in range(15)])
            blinds.grid(rows,'Linen2')
    return mid


def north(col,view):
    wall=4.416
    # F239: three separate windows cover 40% of the width, not five across the room.
    f3=[(.349,.464,.139,.721),(.497,.631,.099,.721),(.697,.842,.059,.707)]
    openings=[]
    for lo,hi,top,bottom in f3:
        x0=view.at(lo,.48,1,wall).x
        x1=view.at(hi,.48,1,wall).x
        z0=clamp(view.at((lo+hi)*.5,bottom,1,wall).z,.415,1.13)
        z1=clamp(view.at((lo+hi)*.5,top,1,wall).z,3.28,4.617)
        openings.append((x0,x1,z0,z1))
    if any(not (.74<b-a<3.4 and -6.75<a and b<6.95) for a,b,_,_ in openings):
        openings=[(-1.78,-.44,.70,3.74),(-.081,1.47,.72,3.78),(2.19,3.91,.71,3.93)]
    body=Batch(col,'North • splayed limestone reveals',LONG,.004)
    bars=Batch(col,'North • casements & carriers',LONG)
    fabric=Batch(col,'North • distorted linen louvers',LONG)
    prev=-8.2
    for i,(x0,x1,z0,z1) in enumerate(openings):
        if x0>prev:
            body.box(((x0+prev)*.5,wall+.06,2.572),(x0-prev,.422,5.16),'Render')
        bay(body,bars,fabric,x0,x1,wall,z0,z1,i)
        prev=x1
    body.box(((8.3+prev)*.5,wall+.06,2.572),(8.3-prev,.422,5.16),'Render')
    body.box((0.,wall-.194,.098),(16.5,.106,.196),'Rosewood')
    body.box((0.,wall-.249,.187),(16.5,.027,.012),'Bronze')
    body.box((0.,wall-.147,4.561),(16.5,.273,.131),'Rosewood')
    body.box((0.,wall-.202,4.481),(16.5,.172,.037),'Nickel')
    x=clamp(openings[0][0]-.71,-4.9,-1.97)
    for k in (-.257,0.,.257):
        body.box((x+k,wall-.176,2.284),(.087,.163,4.569),'Rosewood')
    sconce(body,x,wall-.277,2.306)
    body.finish();bars.finish();fabric.finish()
    lamp(col,(3,),'North • antique lantern',(x,wall-.53,2.318),None,11.2,(1.,.426,.173),.16,'POINT')
    return openings


def sconce(b,x,y,z,R=I):
    def place(p,s,m):
        b.box(V((x,y,z))+R@V(p),s,m,R)
    place((0.,0.,0.),(.255,.08,.36),'Rails')
    place((0.,-.044,0.),(.218,.044,.325),'Bronze')
    for sg in (-1,1):
        place((0.,-.088,.078*sg),(.177,.078,.121),'Tube')
        place((0.,-.134,.151*sg),(.217,.071,.024),'Bronze')
        place((.103*sg,-.107,0.),(.016,.069,.307),'Rosewood')
        for i in range(16):
            place(((i-7.5)*.0108,-.129,.078*sg),(.002,.009,.119),
                  'Bronze' if i%4==0 else 'Opal')
    place((0.,-.147,0.),(.219,.05,.038),'Rosewood')
    place((0.,-.175,0.),(.176,.009,.018),'Bronze')


def east(col,v):
    sg=1. if v.ray(.5,.5).x>0 else -1.
    x=sg*5.971
    R=Matrix.Rotation(-sg*pi*.5,3,'Z')
    b=Batch(col,'East • fluted walnut and marble reveals',LONG,.002)
    b.box((x+sg*.137,-3.27,2.537),(.265,15.6,5.137),'Shadow')
    for i in range(164):
        y=4.422-.081*i
        b.box((x-sg*.025,y,2.305),(U(.044,.066),.075,4.63),'Rosewood')
    for h,w,t,m in ((.092,.16,.183,'Rosewood'),(.21,.069,.024,'Bronze'),
                    (.967,.116,.089,'Pitch'),(4.368,.17,.142,'Rosewood'),
                    (4.481,.123,.053,'Lime')):
        b.box((x-sg*w*.5,-2.335,h),(w,13.57,t),m)
    # Retractable projection screen left blank: satin canvas with a weighted lower rail.
    cy=clamp(v.at(.588,.4,0,x).y,-1.3,1.69)
    for j in (-1,1):
        u=cy+j*2.043
        b.box((x-sg*.128,u,2.193),(.237,.412,4.41),'Lime')
        for k in range(6):
            b.box((x-sg*.259,u+(k-2.5)*.061,2.182),(.041,.033,4.018),'Render')
        b.box((x-sg*.197,u,.104),(.392,.499,.211),'Render')
        b.box((x-sg*.194,u,4.193),(.403,.503,.226),'Render')
    b.box((x-sg*.119,cy,2.326),(.085,3.66,2.329),'Rails')
    b.box((x-sg*.167,cy,2.326),(.019,3.494,2.224),'Canvas')
    b.box((x-sg*.18,cy,1.19),(.045,3.593,.042),'Nickel')
    b.box((x-sg*.182,cy,3.531),(.155,3.735,.137),'Pitch')
    for j in (1,-1):
        u=cy+j*2.814
        sconce(b,x-sg*.101,u,2.064,R)
        lamp(col,(5,),'East • bracket lamp',(x-sg*.484,u,2.062),None,12.6,(1.,.432,.151),.138,'POINT')
    b.finish()
    b=Batch(col,'East • turntable and low storage',LONG,.004)
    b.box((x-sg*.425,cy,.431),(.679,4.37,.749),'Desk')
    b.box((x-sg*.43,cy,.824),(.767,4.46,.053),'Rosewood')
    for j in range(6):
        y=cy+(j-2.5)*.714
        b.box((x-sg*.794,y,.456),(.056,.689,.666),'Rosewood')
        b.box((x-sg*.841,y+.133,.709),(.052,.177,.013),'Bronze')
        if j%2:
            b.box((x-sg*.532,y,.923),(.405,.562,.142),'Pitch')
            b.box((x-sg*.741,y,.94),(.011,.391,.017),'Nickel')
            b.rod((x-sg*.739,y-.211,.923),(x-sg*.761,y-.211,.923),.006,'Diode',6)
    b.finish()
    return x,cy




def chair(b,p,ang=0.):
    p=V(p)
    R=Matrix.Rotation(ang,3,'Z')
    def a(u,v,z):
        return p+R@V((u,v,z))
    for x in (-.229,.229):
        for y in (-.218,.214):
            b.rod(a(x*1.074,y*1.06,.022),a(x,y,.408),.013,'Nickel',9)
            b.rod(a(x*1.074,y*1.06,.003),a(x*1.074,y*1.06,.022),.016,'Wire',7)
        b.rod(a(x,.216,.367),a(x,.282,.782),.014,'Steel',9)
        b.rod(a(x,-.189,.039),a(x,.199,.039),.012,'Nickel',9)
    for z,w,t,m in ((.397,.516,.048,'Pitch'),(.437,.532,.072,'Felt')):
        b.box(a(0.,0.,z),(w,.497,t),m,R)
    r=R@Matrix.Rotation(-.164,3,'X')
    b.box(a(0.,.252,.686),(.583,.091,.376),'Felt',r)
    b.box(a(0.,.194,.691),(.499,.021,.275),'Slates',r)
    for i in range(7):
        b.box(a((i-3)*.069,.175,.686),(.004,.009,.242),'Pitch',r)


def table_lamp(b,p,tilt=0.):
    p=V(p)
    r=Matrix.Rotation(tilt,3,'Y')
    u=r@Z
    for i,j,w,m in ((-.485,-.467,.106,'Pitch'),(-.467,-.442,.093,'Bronze'),
                    (-.442,-.325,.047,'Saddle'),(-.325,-.051,.014,'Bronze')):
        b.rod(p+u*i,p+u*j,w,m,19)
    b.rod(p-u*.125,p+u*.139,.185,'Opal',36,.139,False)
    b.rod(p-u*.122,p-u*.117,.185,'Tube',36)
    b.rod(p+u*.125,p+u*.132,.139,'Tube',36)
    b.rod(p-u*.137,p-u*.129,.19,'Bronze',36)
    b.rod(p+u*.137,p+u*.142,.14,'Bronze',36)
    for j in range(28):
        q=r@V((cos(j*pi/14),sin(j*pi/14),0.))
        b.rod(p-u*.124+q*.185,p+u*.138+q*.14,.0014,'Ivory',5)


def monitor(b,center,rot,scale=1.):
    R=Euler(rot).to_matrix()
    center=V(center)
    def pt(x,y,z):
        return center+R@(V((x,y,z))*scale)
    def box(x,y,z,w,d,h,m):
        b.box(pt(x,y,z),(w*scale,d*scale,h*scale),m,R)
    box(0.,.084,-.211,.071,.089,.341,'Pitch')
    box(.0,.057,-.393,.332,.233,.021,'Rails')
    box(0.,0.,0.,.632,.073,.41,'Pitch')
    box(0.,-.041,.007,.588,.008,.351,'Wirescreen')
    box(-.177,-.049,.006,.01,.008,.344,'Rails')
    box(.061,-.048,.018,.481,.007,.008,'Rails')
    for k in range(19):
        w=C([.021,.043,.059,.079])
        box(-.265+.5*w,-.049,.15-.014*k,w,.004,.0034,'Steel')
    for j in range(3):
        box(.231+j*.015,-.044,-.181,.007,.009,.002,'Nickel')
    box(.289,-.044,-.183,.007,.009,.004,'Diode')


def standoff(col,v,bays):
    # Folded chairs, a fallen adjustable drafting table, two tilted displays at the aisle.
    b=Batch(col,'Upholstered gallery chairs',LONG,.009)
    xedge=bays[-1][1]
    for j in range(3):
        chair(b,(xedge-.24-.674*j,3.523+.073*sin(j),0),(.042,-.273,.11)[j])
    for j in range(2):
        chair(b,(bays[0][0]-.17-.625*j,3.74,0),-.04*j)
    b.finish()
    b=Batch(col,'Drafting table • buckled frame',LONG,.003)
    p=V((bays[0][0]+.34,3.107,.529))
    R=Euler((-.19,-.139,-.144)).to_matrix()
    b.box(p,(1.96,.764,.064),'Desk',R)
    for s in (-1,1):
        for u in (-1,1):
            b.bar(p+R@V((s*.736,u*.284,-.036)),p+V((s*1.142-.12,u*.32,-.517)),.046,.037,'Nickel')
        b.bar(p+V((s*1.142-.12,-.32,-.517)),p+V((s*1.142-.12,.32,-.517)),.054,.035,'Steel')
    b.box(p+R@V((.0,-.181,.058)),(1.15,.19,.043),'Pitch',R)
    for i in range(5):
        b.box(p+R@V((U(-.82,.06),U(-.26,.15),.057+i*.004)),(.285,.177,.006),'Ivory',R@Matrix.Rotation(U(-.7,.7),3,'Z'))
    z=V((bays[1][0]+.54,3.399,.814))
    b.box(z-Z*.258,(1.78,.54,.09),'Desk')
    b.box(z-Z*.552,(1.58,.421,.501),'Rosewood')
    table_lamp(b,z,.98)
    b.finish()
    lamp(col,(3,),'Tipped shade • low filament',z+V((-.15,-.267,.015)),None,6.79,(1.,.43,.172),.137,'POINT')
    # The near side of the partition, desk and gear never passes the action line.
    y=clamp(v.origin.y+2.52,-4.56,-2.947)
    x=clamp(v.at(.206,.51,1,y).x,-3.7,-.845)
    b=Batch(col,'West • metal security partition',(3,),.003)
    for q in (0.,-.73,-1.46):
        b.box((x+q,y,1.497),(.064,.088,3.01),'Rails')
        b.box((x+q,y-.048,1.499),(.016,.013,2.89),'Steel')
    for k in range(49):
        p=.281+k*.049
        ang=.212+.11*sin(k*.25)
        b.box((x-.735,y+.032,p),(1.435,.052,.022),'Wirescreen',(ang,0.,0.))
    for k in range(21):
        u=x-.062-k*.067
        b.rod((u,y+.048,.248),(u,y+.048,2.642),.0024,'Wire',5)
    b.bar((x-1.3,y-.05,.053),(x-.131,y-.05,1.974),.031,.029,'Bronze')
    for k in range(7):
        t=U(.28,.9)
        a=V((x-.086-k*.078,y-.061,.743+.097*k))
        b.rod(a,a+V((-.59,.015,t*.4)),.0034,'Steel',6)
    b.box((x-1.06,y-.32,.277),(2.03,.693,.554),'Pitch')
    b.box((x-1.06,y-.327,.583),(2.084,.681,.054),'Desk')
    k=clamp(v.at(.048,.597,1,y-.391).x,x-1.38,x-.176)
    h=clamp(v.at(.05,.597,1,y-.391).z,.657,.959)
    b.rod((k,y-.401,.594),(k,y-.401,h-.028),.014,'Bronze',9)
    b.round((k,y-.401,h),.027,'Tube',20,10)
    b.finish()
    lamp(col,(3,),'West • desk bulb',(k,y-.493,h+.006),None,3.48,(1.,.498,.143),.069,'POINT')
    x=clamp(v.at(.812,.62,1,y).x,.574,3.454)
    top=clamp(v.at(.81,.627,1,y-.12).z,.694,1.082)
    b=Batch(col,'East • operators console and tilted displays',(3,),.004)
    b.box((x+.72,y-.23,top*.46),(1.435,.712,top*.92),'Pitch')
    b.box((x+.72,y-.23,top-.048),(1.54,.822,.097),'Desk')
    b.box((x+.724,y-.627,top-.131),(1.52,.032,.024),'Nickel')
    for j in range(3):
        b.box((x+.73,y-.607,top-.229-.179*j),(1.401,.046,.158),'Rosewood')
    monitor(b,(x+.457,y-.10,top+.406),(.034,.151,-.743))
    monitor(b,(x+.834,y-.17,top+.524),(.068,-.21,-.983),1.177)
    b.box((x+.328,y-.422,top+.023),(.49,.211,.043),'Rails',(.0,.0,.16))
    for j in range(17):
        for h0 in range(4):
            b.box((x+.114+j*.022,y-.497+h0*.034+.003*j,top+.045),(.019,.025,.011),'Slates')
    for q in range(4):
        b.line([(x+.54,y-.49,top+.035),(x+.071,y-.283,top+.05),(x-.071,y-.419,top-.111),
                (x-.055,y-.356+.047*q,top*.51),(x+.067,y-.36,.129)],.004,'Wire',6)
    b.finish()
    return [round(x,3),round(y,3),round(top,3)]


def reverse(col,v):
    # Things visible from high above the performer: the snapped foot of a reclining
    # console, a blown power rack at camera right, document folders and cable runs.
    b=Batch(col,'South • abandoned control racks',REVERSE,.003)
    for i in range(-4,5):
        x=i*1.216
        h=U(1.14,2.213)
        b.box((x,-11.418,h*.5),(1.207,.97,h),'Pitch')
        b.box((x,-10.941,h*.5),(1.174,.053,h-.053),'Desk')
        for j in range(11):
            b.box((x,-10.895,h-.083-j*.104),(.901,.064,.081),'Ebon')
            b.box((x-.402,-10.851,h-.079-j*.104),(.026,.041,.066),'Steel')
            for k in range(3):
                b.box((x+.31+k*.034,-10.845,h-.077-j*.104),(.017,.006,.008),'Rails')
    a=v.floor(.103,.263)
    a.y=max(a.y,-9.71)
    q=V((a.x,a.y,.479))
    b.box(q,(1.342,1.213,.159),'Pitch',(.811,.157,.095))
    b.box(q+V((.13,.348,-.228)),(1.202,.633,.236),'Felt',(.121,.074,.067))
    for sign in (-1,1):
        r=V((a.x+.515*sign,a.y+.653,.03))
        b.rod(r,r+V((.025,-.902,.886)),.033,'Steel')
        b.rod(r,r+V((.019,-1.531,.047)),.024,'Nickel')
        b.bar(r+V((.0,-.073,-.01)),r+V((0.,-.723,.751)),.028,.043,'Rails')
    b.bar(q+V((-.571,.43,-.257)),q+V((.546,.43,-.331)),.037,.029,'Steel')
    # Powder-coated power distributor with front side removed.
    a=v.floor(.906,.688);a.y=min(a.y,-2.59)
    b.box(a+V((0.,0.,.281)),(.831,.627,.561),'Pitch',(.011,.028,-.29))
    b.box(a+V((0.,0.,.573)),(.854,.648,.049),'Ebon',(0.,0.,-.29))
    for i in range(23):
        b.box(a+V((-.257+i*.021,.107,.598)),(.007,.171,.008),'Rails',(0.,0.,-.19))
    for j in range(3):
        b.box(a+V((-.221+.187*j,.326,.311)),(.081,.054,.067),'Steel')
        b.box(a+V((-.221+.187*j,.358,.311)),(.065,.033,.058),'Wire')
    p=v.floor(.994,.491)
    p.x=clamp(p.x,-5.048,-2.438)
    p.y=min(p.y,-3.43)
    b.box(p+V((-.267,.0,.712)),(.654,.653,1.427),'Desk')
    b.box(p+V((.06,0.,1.075)),(.131,.371,.407),'Bronze')
    b.box(p+V((.057,.166,1.075)),(.102,.087,.338),'Tube')
    for j in range(6):
        b.box(p+V((.058,.209,.939+j*.052)),(.111,.027,.005),'Bronze')
    b.finish()
    lamp(col,REVERSE,'Rack • low tungsten',p+V((.22,.291,1.03)),None,17.1,(1.,.397,.106),.163,'POINT')
    b=Batch(col,'South • power leads and dropped connections',REVERSE)
    for chain,r in (([(-.07,.703),(.045,.64),(.128,.578),(.171,.491),(.208,.359),(.21,.207),(.231,.085)],.025),
                    ([(.089,.34),(.148,.312),(.189,.296),(.224,.234),(.245,.138)],.011),
                    ([(.404,.281),(.526,.34),(.642,.417),(.731,.479),(.723,.569),(.88,.692)],.012),
                    ([(.925,1.02),(.812,.871),(.772,.787),(.719,.746),(.693,.701),(.708,.59),(.769,.538)],.016)):
        path=[]
        for u,h in chain:
            pt=v.floor(u,h);pt.z=r+.001;path.append(pt)
        b.line(path,r,'Wire',9)
    for i,(u,h,rx,ry) in enumerate(((.714,.727,.492,.748),(.856,.826,.491,.418),
                                   (.77,.504,.356,.551),(.759,.864,.319,.616))):
        a=v.floor(u,h)
        path=[]
        for j in range(81):
            t=j*.129
            path.append(a+V((rx*cos(t)+.082*sin(t*1.836),ry*sin(t)*(.6+t/20),.014+.003*sin(t)+.004*i)))
        b.line(path,.0105,'Wire',6)
    for i in range(13):
        p=v.floor(U(.782,.93),U(.11,.234))
        p.z=.043
        b.box(p,(U(.053,.24),U(.117,.277),.088),C(['Lime','Rubble','Ivory']),(.13,.32,U(-.82,.72)))
    for i in range(7):
        p=v.floor(.709+U(-.015,.013),.943+U(-.021,.014))
        b.box((p.x,p.y,.004+i*.0032),(.257,.299,.003),C(['Ivory','Canvas','Slates']),(0.,0.,U(-.83,-.46)))
    b.finish()
    # At f272 the near corner of a crumpled table is visible in the high reverse left.
    b=Batch(col,'Reverse • sprung access cover',(4,),.003)
    a=v.floor(.127,.551)
    a.y=min(a.y,-2.831)
    b.box(a+V((0.,0.,.22)),(1.314,1.19,.127),'Slates',(.22,.13,.44))
    b.bar(a+V((.68,.279,.04)),a+V((-.613,.826,.251)),.054,.023,'Nickel')
    b.finish()




def socket(scene,col):
    """A machined head follows Hand.R. Its nozzle seats at the first point of
    the moving filament bundle. A belt of articulated links rides the forearm."""
    rig=next((q for q in scene.objects if q.type=='ARMATURE' and 'spider' in norm(q.name)
              and 'Hand.R' in q.pose.bones),None)
    silk=next((q for q in scene.objects if q.type=='CURVE' and
               q.data.name.startswith('Silk') and 'fibre' in q.data.name and
               len(q.data.splines)==1 and len(q.data.splines[0].points)==14),None)
    if rig is None or silk is None:
        return {'omitted':'Wrist or animated fibre not found.'}
    def seat(f):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        hand=rig.pose.bones['Hand.R']
        frame=rig.matrix_world@hand.matrix
        wrist=frame.translation
        front=(rig.matrix_world@hand.tail-wrist).normalized()
        outlet=silk.matrix_world@V(silk.data.splines[0].points[0].co[:3])
        radial=outlet-wrist
        up=(radial-front*radial.dot(front)).normalized()
        right=up.cross(front).normalized()
        axes=Matrix((front,right,front.cross(right))).transposed()
        pose=axes.to_4x4();pose.translation=outlet
        # Blender bone parenting uses the bone tail as the origin.
        bind=frame@Matrix.Translation(V((0.,hand.bone.length,0.)))
        return bind.inverted_safe()@pose,radial.length
    frames=[(f,*seat(f)) for f in range(446,456)]
    if any(not .019<r<.107 for f,p,r in frames):
        return {'omitted':'Unregistered release; original cartridge retained.',
                'distances':[round(r,5) for f,p,r in frames]}
    mat('Bristol','b7ccd3',.231,.735,'536069',(64.,221.,373.))
    mat('Firing pins','262e33',.235,.725,'111115',(61.,73.,211.))
    mat('Bridle','411823',.461,.122,'180f10',(337.,382.,411.))
    mat('Pearl','bbd6de',.293,.433,em=.194,lamp_col='b6edff')
    unit=bpy.data.objects.new(label('S06 • R • cartridge mount'),None)
    col.objects.link(unit)
    unit.empty_display_type='CIRCLE';unit.empty_display_size=.023
    unit.parent=rig;unit.parent_type='BONE';unit.parent_bone='Hand.R'
    unit.rotation_mode='QUATERNION'
    prev=None
    for f,p,r in frames:
        t,q,s=p.decompose()
        if prev is not None and q.dot(prev)<0:q.negate()
        unit.location=t;unit.rotation_quaternion=q;unit.scale=s
        for path in ('location','rotation_quaternion','scale'):
            unit.keyframe_insert(data_path=path,frame=f)
        prev=q
    for c in unit.animation_data.action.fcurves:
        for pt in c.keyframe_points:pt.interpolation='LINEAR'
    b=Batch(col,'Right • twelve-part web spinner',(6,),.00031)
    def box(x,y,z,a,d,h,m):
        b.box(V((x,y,z))*.001,V((a,d,h))*.001,m)
    def pin(p,q,r,m,n=12):
        b.rod(V(p)*.001,V(q)*.001,.001*r,m,n)
    box(-15.,0.,-9.4,55.,37.,12.9,'Firing pins')
    box(-16.,0.,-5.4,50.,35.,8.7,'Bristol')
    box(-14.,0.,-1.8,46.,31.3,5.1,'Firing pins')
    box(-21.,0.,.1,25.,27.8,3.,'Bristol')
    box(-21.,0.,1.9,13.2,16.9,1.32,'Steel')
    box(-21.,0.,2.745,9.,13.6,.711,'Oxide')
    for j in range(5):
        box(-24.+1.48*j,0.,3.36,.87,9.,.457,'Bristol')
    # Trunnions, exposed screws and spring rails.
    for sign in (-1,1):
        box(-14.,sign*14.7,.13,41.1,3.22,3.16,'Bristol')
        box(-12.,sign*18.,-5.1,36.3,1.91,4.39,'Bronze')
        pin((-36.,sign*10.44,-.1),(4.,sign*10.44,-.1),1.717,'Nickel')
        for x in (-32.,-11.,2.):
            y=sign*14.
            pin((x,y,1.54),(x,y,2.7),1.43,'Steel')
            pin((x,y,2.712),(x,y,2.811),.795,'Pitch',6)
        for k in range(7):
            box(-31.+4.96*k,sign*18.43,-5.16,1.53,2.72,6.84,'Firing pins')
    for a,c,r,m in ((-14.,-6.,4.93,'Oxide'),(-8.1,-3.,4.21,'Nickel'),
                    (-4.1,-.412,3.86,'Bristol'),(-.456,.214,2.84,'Ebon'),
                    (.198,.28,1.62,'Pearl')):
        pin((a,0.,0.),(c,0.,0.),r,m,24)
    for j in range(4):pin((-8.+1.29*j,0.,0.),(-7.51+1.29*j,0.,0.),4.44,'Bronze',18)
    plate=b.finish();plate.parent=unit
    # The split strap lies below the bezel and follows the radial contour all the way
    # around the sleeve. Leave the backs of the links embedded inside the cloth.
    b=Batch(col,'Right • articulated wrist bridle',(6,),.000263)
    for j in range(29):
        a=(j+.5)*2.*pi/29
        r=Euler((-a,0.,0.)).to_matrix()
        center=V((-.016,0.,-.041))
        point=center+r@V((0.,0.,.0356))
        b.box(point,(.0273,.00881,.0055),'Bridle',r)
        for sign in (-1,1):
            b.box(point+r@V((sign*.0113,0.,.00217)),(.0036,.00832,.00333),'Firing pins',r)
            b.box(point+r@V((sign*.0109,0.,.00395)),(.00131,.0067,.00053),'Nickel',r)
        if j<6 or j>22:
            b.box(point+r@V((0.,0.,.00222)),(.014,.00664,.0021),'Oxide',r)
    belt=b.finish();belt.parent=unit
    key=lamp(col,(6,),'Spinner • sky glint',(-.018,-.086,.134),(-.024,0.,0.),
             .065,(.614,.794,1.),(.022,.047))
    key.parent=unit
    for f,w in ((411,.0),(440,.0),(445,.016),(448,.071),(451,.12),(454,.082),(455,.091)):
        key.data.energy=w;key.data.keyframe_insert(data_path='energy',frame=f)
    return {'seat':unit.name,'parent':rig.name,'fibre':silk.name,'release_frames':len(frames),
            'clearance_mm':[round(r*1000.,4) for f,p,r in frames]}


def clerestory(col,front,reverse,ceiling):
    """Shallow north gallery. Angled louver blades keep the west-facing reverse
    in shade even though these two luminous windows remain in place during the pan."""
    wall=1.437
    def edge(x):
        return front.at(x,.386,1,wall).x
    left=edge(-.114)
    a=edge(.286)
    b=max(edge(.51),reverse.at(.917,.517,1,wall).x)
    right=edge(1.054)
    upper=ceiling-.142
    top=clamp(front.at(.685,.187,1,wall).z,3.1,upper-.116)
    frame=Batch(col,'High gallery • pair of light wells',(6,),.003)
    blinds=Batch(col,'Divided casements • dark direction fins',(6,))
    wood=Batch(col,'High gallery • waxed mullions',(6,),.001)
    mat('Day well','d3ecf1',.42,.02,'bbcbd9',(1.2,2.1,1.69),em=3.123)
    mat('Diffuser','9faeb1',.536,.024,'b7c8c9',(1.2,7.,127.),em=.535)
    mat('Brass return','b3bab5',.41,.326,em=.138)
    for l,r,h,angle in [(left,a,upper,True),(b,right,top,False)]:
        w=r-l
        low=.876
        span=h-low
        x=.5*(l+r);z=low+.5*span
        frame.box((x,wall+.226,z),(w,.029,span),'Day well')
        frame.box((x,wall+.21,low*.5),(w+.092,.539,low+.003),'Vault')
        frame.box((x,wall+.175,(ceiling+h)*.5),(w+.118,.412,ceiling-h+.013),'Vault')
        frame.box((x,wall-.031,h+.022),(w+.147,.196,.121),'Rosewood')
        frame.box((x,wall-.127,h+.055),(w+.191,.078,.034),'Steel')
        for xx in (l,r):
            frame.box((xx,wall+.016,z),(.118,.334,span+.064),'Vault')
            frame.box((xx,wall-.157,z),(.062,.047,span+.062),'Rails')
            frame.box((xx,wall-.197,z),(.028,.043,span+.164),'Nickel')
        n=max(8,int(w/.078))
        for j in range(n):
            mx=l+w*(j+.5)/n
            # Deep vertical fins, each supported in the upper and lower tracks.
            theta=-atan2(mx-front.origin.x,wall-front.origin.y) if angle else .249
            R=Euler((0.,0.,theta)).to_matrix()
            blinds.box((mx,wall+.011,z),(.008,.167,span-.027),'Rails' if angle else 'Diffuser',R)
            blinds.box((mx,wall+.121,z),(.014,.024,span),'Diffuser')
        for j in range(1,6):
            zz=low+j*span/6.
            wood.box((x,wall-.071,zz),(w,.074,.025),'Brass return')
            wood.box((x,wall-.106,zz-.014),(w,.013,.011),'Rails')
        for j in range(1,4):
            wood.box((l+w*j*.25,wall+.122,z),(.026,.029,span),'Brass return')
    for l,r in [(left-.486,left),(a,b),(right,right+1.382)]:
        frame.box(((l+r)*.5,wall+.138,ceiling*.5),(r-l+.013,.464,ceiling+.021),'Vault')
        frame.box(((l+r)*.5,wall-.124,ceiling-.119),(r-l+.013,.062,.097),'Rails')
    frame.finish();blinds.finish();wood.finish()
    for i,(l,r) in enumerate(((left,a),(b,right))):
        q=V(((l+r)*.5,wall-.194,3.26))
        obj=lamp(col,(6,),'North • high clerestory '+str(i),q,
                 (.12,-.641,2.583),119.,(.674,.843,.969),(min(r-l,1.77),1.756))
        for f,w in ((411,122.),(428,164.),(433,154.),(439,47.4),(447,7.2),(455,6.8)):
            obj.data.energy=w*(1. if i==0 else .681)
            obj.data.keyframe_insert(data_path='energy',frame=f)
    return [round(x,4) for x in (left,a,b,right,top,upper)]


def release(col,v):
    # The reverse lens is under the gantry. Fit the hanging projector to *one* world
    # point, then leave that fixture and its cone fixed while the camera passes it.
    ray=v.ray(.342,.488)
    d=clamp((4.015-v.origin.z)/max(.069,ray.z),2.86,5.19)
    p=v.origin+ray*d
    h=clamp(p.z+.368,3.988,5.021)
    p.z=min(p.z,h-.225)
    # Dark ceiling coffers, closely spaced secondary ribs and chimney-wall reveal.
    b=Batch(col,'Web shot • soffit and service rail',(6,),.003)
    b.box((0.,-2.741,h+.106),(18.36,16.29,.213),'Vault')
    for x in (-6.,-2.,2.,6.):
        for y in (-7.38,-4.1,-.82,2.46):
            crown(b,x,y,h,3.858,3.16)
    for x in (-8.,-4.,0.,4.,8.):
        b.box((x,-2.42,h-.067),(.136,16.3,.16),'Rosewood')
    b.box((p.x,p.y,h-.062),(2.062,.149,.091),'Rails')
    b.box((p.x,p.y,h-.117),(1.918,.064,.034),'Nickel')
    for x in (-7.341,7.341):
        b.box((x,-3.652,h*.5),(.26,16.716,h+.026),'Vault')
        for j in range(4):
            b.box((x-.18*(1 if x>0 else -1),-3.68,h-.157-.093*j),(.153,16.31,.086),
                  'Render' if j in (1,2) else 'Rosewood')
    b.finish()
    wall=4.532
    d1=v.ray(.889,.614)
    if d1.y>.192:
        xx=v.at(.897,.62,1,wall).x
        top=v.at(.952,.553,1,wall).z
    else:
        xx=2.4
        top=h-.37
    x0=clamp(xx,-6.43,5.08)
    x1=x0+1.812
    top=clamp(top,2.899,h-.192)
    b=Batch(col,'Web shot • return wall',(6,),.004)
    frame=Batch(col,'Web shot • side sash',(6,))
    screen=Batch(col,'Web shot • far linen',(6,))
    for l,r in [(-7.64,x0),(x1,7.64)]:
        b.box(((l+r)*.5,wall+.055,h*.5),(r-l,.421,h+.062),'Vault')
        for j in range(3):
            b.box(((l+r)*.5,wall-.174,h-.106-.17*j),(r-l,.192,.078),
                  'Render' if j==1 else 'Rosewood')
    bay(b,frame,screen,x0,x1,wall,.822,top,0)
    b.finish();frame.finish();screen.finish()
    beam=(v.origin-p+V((.147,-.061,.094))).normalized()
    side=beam.cross(Z).normalized()
    back=p-beam*.197
    fixture=Batch(col,'Booth • slotted gimbal and fluted projector',(6,),.002)
    fixture.rod(back,back+Z*(h-back.z-.032),.028,'Rails',12)
    z=V((0.,0.,h-back.z-.082))
    fixture.box(back+z,(.263,.198,.102),'Pitch')
    for sign in (-1.,1.):
        off=side*.101*sign
        fixture.bar(back+off,back+off+z,.028,.018,'Rails')
        fixture.rod(back+off,back+off*1.168,.023,'Nickel',14)
    for a,b0,r,m in ((-.334,-.192,.113,'Rails'),(-.196,-.145,.084,'Bronze'),
                     (-.148,-.071,.073,'Pitch'),(-.071,-.019,.063,'Steel'),
                     (-.021,-.005,.055,'Condenser'),(-.006,.006,.041,'Cold spark')):
        fixture.rod(p+beam*a,p+beam*b0,r,m,24)
    for i in range(5):
        base=p+beam*(-.141+.012*i)
        fixture.rod(base,base+beam*.004,.077,'Nickel',24)
    fixture.round(p+beam*.006,.023,'Cold spark',20,10)
    fixture.finish()
    lamp(col,(6,),'Projector • cool edge',p+beam*.104,p+beam*d,161.,
         (.537,.826,1.),.044,'SPOT',25.)
    lamp(col,(6,),'Projector • cool bounce',p+beam*.213,None,15.1,(.311,.618,.87),.172,'POINT')
    lamp(col,(6,),'Projector • upper vault',p+beam*.412-Z*.185,p+Z*.61,14.3,
         (.383,.591,.729),(.93,.63))
    volume('Booth • cyan dust','81c8dd',.386,.019,fall=2.04)
    volume('Booth • silver aureole','d8f6ef',3.713,.031,fall=2.864)
    volume('Booth • conic spill','abebfb',.569,.016,True,1.94)
    mist(col,(6,),'Booth • cyan dust',p+beam*.731-Z*.043,(1.74,1.462,1.36))
    mist(col,(6,),'Booth • silver aureole',p+beam*.283,(.746,.672,.617))
    mist(col,(6,),'Booth • conic spill',p+beam*.038,.478,beam*min(d*.734,3.34))
    # Daylight through the *side* pocket lights only the silhouette and gloved hand.
    lamp(col,(6,),'North • side window',((x0+x1)*.5,wall-.464,top-.832),
         (-.297,.41,2.29),278.,(.618,.804,.97),(1.42,2.19))
    lamp(col,(6,),'Web shot • warm edge',(-2.07,-2.79,3.218),
         (-.234,.16,2.278),29.8,(.937,.573,.348),(1.72,.64))
    head=v.origin+v.ray(.593,.297)*1.109
    key=head+v.R@V((.867,.407,.547))
    lamp(col,(6,),'Web shot • right cheek',key,head,35.8,(.677,.848,1.),.131,'SPOT',52.)
    lamp(col,(6,),'Web shot • clavicle edge',head+v.R@V((.828,.222,-.179)),head-Z*.081,8.21,(.881,.764,.71),(.347,.822))
    volume('Booth • forearm spill','72badb',.448,.022,fall=2.39)
    mist(col,(6,),'Booth • forearm spill',p+beam*(.619*d)-Z*.118,(1.19,.826,.72))
    volume('Booth • blue bloom','87c6df',.783,.024,fall=2.396)
    mist(col,(6,),'Booth • blue bloom',v.origin+v.ray(.376,.517)*.749,(.427,.332,.317))
    return {'fixture':[round(v,3) for v in p],'window':[round(x0,3),round(x1,3),round(top,3)],
            'ceiling':round(h,3),'beam_length':round(min(d*.734,3.34),3)}


def action(col,v):
    # An upholstered footstool beyond the actor lane. The practical follows the cove.
    p=v.at(.091,.964,1,2.897)
    p.x=clamp(p.x,-3.61,3.8)
    p.z=clamp(p.z,.692,1.294)
    b=Batch(col,'Slam • window-side silk practical',(5,),.003)
    base=p.z-.485
    b.box((p.x,3.117,base*.5),(1.886,.883,base),'Desk')
    b.box((p.x,3.098,base-.019),(1.926,.917,.041),'Rosewood')
    table_lamp(b,p)
    for k in range(3):
        b.box((p.x+.54,3.037,base+.032+.059*k),(.333,.247,.054),
              C(('Rails','Ivory','Slates')),(0.,0.,U(-.38,.22)))
    b.finish()
    lamp(col,(5,),'Near shade • tungsten',p+V((-.228,-.246,.027)),None,13.8,
         (1.,.496,.225),.152,'POINT')
    return [round(q,3) for q in p]


def illumination(col,view):
    # Strongest source changes by angle, not by scaling the subject albedo. Dark
    # center on the reverse, side-edged hero, cool split on the backlit wide shot.
    a=view.floor(.145,.62)
    b=view.floor(.798,.58)
    lamp(col,(2,),'Reverse • cheek and chest',(.241,.891,1.917),(-.644,-.836,1.351),20.83,(.936,.837,.749),(1.038,1.483))
    lamp(col,(2,),'Reverse • sleeve strip',(-1.561,.238,1.147),(-.722,-.791,1.378),4.29,(.712,.878,1.),(.173,.861))
    lamp(col,(2,),'Reverse • displaced chair',(.567,-5.016,1.612),(1.23,-6.141,.444),38.6,(.677,.762,.844),(.714,.993))
    lamp(col,REVERSE,'South • tungsten floor pool',(a.x+.39,a.y+.346,2.87),a,
         175.,(1.,.483,.187),.328,'SPOT',92.)
    lamp(col,REVERSE,'South • equipment glow',(b.x-.094,b.y+.842,2.079),b,
         37.1,(.832,.734,.532),(.97,.663))
    lamp(col,REVERSE,'South • cabinet rim',(-3.114,-1.846,1.968),(-.58,-.872,1.313),
         27.1,(1.,.313,.095),(.724,1.391))
    lamp(col,REVERSE,'South • shadow fill',(.179,1.278,3.312),(-.68,-.978,1.343),
         12.6,(.443,.691,.804),1.624)
    lamp(col,(4,),'South • fallen lamp',(-3.412,-2.373,.761),(-2.173,-2.1,.043),
         52.3,(1.,.463,.183),.69)
    # The broad windows throw their book light across the cast; no frontal softbox.
    lamp(col,(3,),'North • opal glass',(.771,3.821,2.771),(.017,-.551,1.48),
         514.,(.691,.867,.967),(4.719,3.124))
    lamp(col,(3,),'North • window strip',(3.022,2.337,3.311),(.177,.348,1.674),
         292.,(.484,.772,1.),(.832,2.412))
    lamp(col,(3,),'North • low return',(2.147,-2.385,2.21),(.12,.351,1.468),
         38.1,(.672,.824,.883),(2.137,1.746))
    lamp(col,(3,),'West • warm bounce',(-2.807,-.779,1.777),(-.053,.241,1.343),
         12.4,(1.,.478,.194),1.484)
    lamp(col,(5,),'Cove • broad daylight',(-.847,3.767,2.42),(.112,-.331,1.496),
         381.,(.707,.878,1.),(4.196,3.117))
    lamp(col,(5,),'Cove • blue strip',(-1.238,2.716,2.537),(.233,.011,1.676),
         127.,(.633,.811,1.),(.883,2.72))
    lamp(col,(5,),'East • carbon return',(3.948,-2.783,2.187),(.104,.109,1.45),
         43.4,(1.,.483,.205),(1.387,2.16))
    lamp(col,(5,),'Slam • overhead fill',(-1.519,-1.683,4.33),(.116,.11,1.511),
         28.1,(.657,.836,.913),2.184)
    volume('North • diffuse sky air','6198b8',.021,.0041,fall=2.12)
    mist(col,LONG,'North • diffuse sky air',(.89,3.316,2.483),(5.132,1.804,2.74))




def spall(col):
    # Chips bank up at the edges. Keep the performer path clear of heavy objects.
    b=Batch(col,'Terrazzo • slate flakes and chipped plaster',(2,3,4,5))
    for j in range(1684):
        x=C((-1,1))*U(.541,6.28)
        y=U(-10.71,4.131)
        if -2.42<y<2.57 and abs(x)<2.73 and rng.random()<.897:
            continue
        rad=U(.004,.022) if abs(x)<2.47 else U(.008,.074)
        h=rad*U(.153,.716)
        count=rng.randint(4,7)
        base=[V((x+rad*U(.42,1.26)*cos(2*pi*i/count),
                 y+rad*U(.42,1.31)*sin(2*pi*i/count),.001)) for i in range(count)]
        shape=[v+V((rad*.087,-rad*.128,U(.56,1.21)*h)) for v in base]
        start=b.push(base+shape)
        dye=C(['Rubble','Rubble','Glint','Render','Pitch','Saddle','Oxide'])
        b.poly([start+i+count for i in range(count)],dye)
        b.poly([start+i for i in reversed(range(count))],dye)
        for k in range(count):
            u=start+k
            w=start+(k+1)%count
            b.poly((u,w,w+count,u+count),dye)
    b.finish()
    debris=Batch(col,'Gallery • collapsed brick nosing',(3,),.003)
    for j in range(213):
        x,y=U(-3.914,3.941),U(-1.882,3.647)
        if abs(x)<1.541 and y<1.243:
            continue
        w=U(.071,.253)
        h=w*U(.156,.476)
        debris.box((x,y,h*.417),(w,U(.04,.12),h),C(['Saddle','Render','Rails','Pitch','Rubble','Desk']),(U(-.237,.253),U(-.365,.254),U(-pi,pi)))
    for j in range(12):
        a=V((U(-2.611,2.654),U(1.671,3.511),.031))
        debris.bar(a,a+V((U(-.68,.67),U(-.19,.354),U(-.03,.067))),.08,.044,'Rosewood')
    debris.finish()
    b=Batch(col,'Breakage • unseated shelf brackets',LONG)
    for j in range(19):
        x=U(-4.73,4.63)
        y=U(2.64,4.019)
        a=V((x,y,.011))
        d=V((U(.04,.28),U(-.12,.11),.014))
        b.bar(a,a+d,.029,.018,'Rails')
        b.bar(a+d,a+d+Z*U(.012,.094),.025,.014,'Nickel')
    b.finish()


def old_parts(scene):
    old=[]
    # The original floor, blocks, five panes and fixed scenery were baked into one mesh.
    # Preserve the editable mesh and old lights in the stage, not in a hidden library.
    for o in scene.objects:
        names=[norm(o.name)]
        if o.data:
            names.append(norm(o.data.name))
        if o.type in {'MESH','CURVE'}:
            if any(('audience' in n and 'etched marble' in n) or
                   n.startswith(('conduit / ','grit / iron ore','grit / quartz')) for n in names):
                old.append(o)
        elif o.type=='LIGHT' and any(n.startswith(('cove / brass','north / book','porcelain / return',
                                              'west / mirror','amber / floor')) for n in names):
            old.append(o)
    return old


def park(objects):
    for o in objects:
        o['_a2_initial_visibility']=[int(o.hide_render),int(o.hide_viewport)]
        if o.type=='LIGHT':
            # Make the dormant luminaires ineligible for hero light-group assignment.
            # Preserve watts and color so that the primary assembly can be reinstated.
            o['_a2_initial_power']=float(o.data.energy)
            if o.data.users>1:
                o.data=o.data.copy()
            o.data.energy=0.
        o.hide_render=True
        o.hide_viewport=True


def restore(scene):
    """Disable this dressing and restore the original room, retaining both for comparison."""
    col=scene.collection.children.get(scene.get('_a2_atrium',''))
    if not col:
        return False
    col.hide_render=True
    col.hide_viewport=True
    for o in scene.objects:
        if '_a2_initial_visibility' not in o:
            continue
        o.hide_render,o.hide_viewport=[bool(q) for q in o['_a2_initial_visibility']]
        if '_a2_initial_power' in o:
            o.data.energy=o['_a2_initial_power']
    return True


def apply(scene,ctx):
    rep={'module':VERSION,'take':str(ctx.get('take')),'warnings':[]}
    if ctx.get('take')!='FirstStrike':
        return dict(rep,skip='This dressing is specific to FirstStrike')
    if scene.get('_a2_atrium'):
        return dict(rep,skip='Already constructed',collection=scene.get('_a2_atrium'))
    if int(ctx.get('start',132))!=132 or int(ctx.get('end',455))!=455:
        return dict(rep,skip='Not the original five-shot timeline')
    retired=old_parts(scene)
    main=[o for o in retired if o.type=='MESH' and
          ('audience' in norm(o.name) or 'audience' in norm(o.data.name))]
    if not main:
        rep['warnings'].append('Original Audience / etched marble batch not found. Room left intact.')
        rep['orchestra_meshes']=[o.name for o in scene.objects if o.type=='MESH' and
                                any('orchestra' in norm(c.name) for c in o.users_collection)][:23]
        return rep
    frame=scene.frame_current
    sub=scene.frame_subframe
    root=None
    try:
        shots={f:Survey(scene,f) for f in (156,239,272,286,429,454)}
        rep['survey']={str(f):x.mark() for f,x in shots.items()}
        rng.seed(2371)
        root=make_collection(scene,TITLE)
        fixed=make_collection(scene,'A1  /  Architecture',root)
        gallery=make_collection(scene,'A2  /  Window gallery • 03 and 05',root)
        rear=make_collection(scene,'A3  /  Reverse • 02 and 04',root)
        unit=make_collection(scene,'A4  /  Lighting and atmosphere',root)
        booth=make_collection(scene,'A5  /  Projector and ceiling • 06',root)
        library()
        shell(fixed)
        openings=north(gallery,shots[239])
        rep['north_bays_xxzz']=[[round(a,3) for a in p] for p in openings]
        rep['east_wall']=[round(a,3) for a in east(gallery,shots[286])]
        rep['desk_position']=standoff(gallery,shots[239],openings)
        reverse(rear,shots[156])
        spall(fixed)
        rep['near_lamp']=action(gallery,shots[286])
        rep['release']=release(booth,shots[454])
        illumination(unit,shots[156])
        rep['clerestory']=clerestory(booth,shots[429],shots[454],rep['release']['ceiling'])
        rep['web_head']=socket(scene,booth)
        rep['light_count']=sum(o.type=='LIGHT' for o in root.all_objects)
        rep['mesh_count']=sum(o.type=='MESH' for o in root.all_objects)
        rep['vertices']=sum(len(o.data.vertices) for o in root.all_objects if o.type=='MESH')
        rep['materials']=len(MAT)
        rep['parked']=[o.name for o in retired]
        rep['collection']=root.name
        rep['ranges']={str(i):list(period) for i,period in CUTS.items()}
        if any(n.type in {'TEX_IMAGE','TEX_ENVIRONMENT'} for m in MAT.values() for n in m.node_tree.nodes):
            raise RuntimeError('External raster in the replacement set')
        # Wrist / flash power and transform now keyed by blocking.
        park(retired)
        scene['_a2_atrium']=root.name
        root['Purpose']='Replacement architecture and keyed wrist hardware.'
        print('[atrium]',rep,flush=True)
        return rep
    except Exception:
        if root:
            root.hide_render=True
            root.hide_viewport=True
        raise
    finally:
        scene.frame_set(frame,subframe=sub)
        bpy.context.view_layer.update()
