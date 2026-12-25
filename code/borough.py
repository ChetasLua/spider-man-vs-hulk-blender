"""North River / location build, metres. No cards or raster assets.
Facade glazing is a position-domain shader on real, stepped blocks. A miniature park,
traffic and broken water occupy the streets actually under the downward camera.
"""
import bpy, math, numpy as np
from mathutils import Vector
from random import Random
from math import sin,cos,pi
L='R3  /  North River  /  '
def shader(name,category):
    m=bpy.data.materials.new(L+name);m.use_nodes=True;tree=m.node_tree;tree.nodes.clear()
    def connect(pin,x):
        if isinstance(x,bpy.types.NodeSocket):tree.links.new(x,pin)
        else:pin.default_value=x
    def n(t,x,y,*a,**kw):
        q=tree.nodes.new('ShaderNode'+t);q.location=(x,y)
        for k,w in kw.items():setattr(q,k,w)
        for p,v in zip(q.inputs,a):
            if v!=None:connect(p,v)
        return q
    def math(op,x,y,*v):return n('Math',x,y,*v,operation=op).outputs[0]
    def mix(x,y,w,b,t,blend='MIX'):return n('MixRGB',x,y,w,b,t,blend_type=blend).outputs[0]
    def flat(x,y,r,a,b,c,d):
        q=n('MapRange',x,y);q.clamp=True
        for p,w in zip(q.inputs,[r,a,b,c,d]):connect(p,w)
        return q.outputs[0]
    P=n('NewGeometry',-2670,570);pos=P.outputs['Position']
    rgb=n('Attribute',-1600,350,attribute_name='Facade tint').outputs['Color']
    spec=.17;metal=0.;rough=.57
    if category=='tower':
        X,Y,Z=n('SeparateXYZ',-2460,780,pos).outputs
        N=n('SeparateXYZ',-2460,470,P.outputs['True Normal'])
        # Planar floors. Offset across a corner by the complete width of the building.
        U=math('ADD',-2240,990,X,Y)
        U=math('MULTIPLY',-2090,990,U,.752)
        V=math('MULTIPLY',-2090,807,Z,.386)
        choice=math('LESS_THAN',-1870,1132,math('FRACT',-1870,978,U),.626)
        band=math('LESS_THAN',-1690,838,math('FRACT',-1870,808,V),.588)
        wall=math('LESS_THAN',-1880,591,math('ABSOLUTE',-2110,595,N.outputs[2]),.5)
        win=math('MULTIPLY',-1250,880,math('MULTIPLY',-1480,960,choice,band),wall)
        # Place a few warm occupied spaces and dark vacant bays on the grid.
        cell=n('CombineXYZ',-1470,1310,math('FLOOR',-1695,1420,U),math('FLOOR',-1695,1230,V),4.7).outputs[0]
        rand=n('TexWhiteNoise',-1280,1300,cell).outputs[0]
        glass=mix(-962,1177,flat(-1110,1293,rand,.34,.97,0,.84),(.018,.034,.055,1),(.33,.409,.456,1))
        glass=mix(-697,1164,math('GREATER_THAN',-910,1420,rand,.98),glass,(.67,.59,.43,1))
        rgb=mix(-453,817,win,rgb,glass)
        rough=flat(-474,503,win,0,1,.67,.226)
        metal=math('MULTIPLY',-444,317,win,.26)
        spec=.38
    if category in ('tree','street','river'):
        noise=n('TexNoise',-1440,51);connect(noise.inputs[0],pos);noise.inputs['Scale'].default_value={'tree':1.46,'street':.94,'river':.38}[category];noise.inputs['Detail'].default_value=4.3
        noise.inputs['Roughness'].default_value=.645
        intensity=flat(-1121,325,noise.outputs[0],.228,.752,.24,1.18)
        rgb=mix(-873,150,1,rgb,intensity,'MULTIPLY')
        if category=='river':rough=.862;spec=.05
    if category in ('tree','river','street'):
        rgb=mix(-612,161,1.,rgb,(.497,.489,.532,1.) if category!='river' else (.295,.369,.45,1.),'MULTIPLY')
        if category=='tree':spec=.043;rough=.942
    lamp=n('BsdfPrincipled',-74,612)
    for k,val in [('Base Color',rgb),('Roughness',rough),('Specular IOR Level',spec),('Metallic',metal)]:connect(lamp.inputs[k],val)
    # Modest ambient/sky bounce for the scale miniature, preserving sun direction.
    connect(lamp.inputs['Emission Color'],rgb)
    lamp.inputs['Emission Strength'].default_value={'tower':.43,'street':.21,'tree':.16,'river':.128,'sign':1.25}.get(category,.28)
    path=n('LightPath',-404,-209)
    q=path.outputs['Ray Length']
    fac=flat(-172,-247,q,25.,1680.,.987,.241)
    f=math('SUBTRACT',203,-334,1.,math('MULTIPLY',32,-150,fac,fac))
    mist=mix(226,-490,flat(35,-530,q,240.,2440.,0.,1.),(.043,.068,.093,1),(.217,.335,.443,1))
    b=n('Emission',470,-195,mist,.90)
    m2=n('MixShader',744,540,f,lamp.outputs[0],b.outputs[0])
    n('OutputMaterial',987,553,m2.outputs[0])
    return m
class Blocks:
    def __init__(self,col,mats):
        self.col=col;self.mats=mats;self.rows=[];self.objects=[];self.total=0
    def box(self,x,y,z,w,d,h,col,kind=0):
        self.rows.append((x,y,z,w,d,h,*col,kind))
    def cube(self,c,w,col,k):self.box(*c,*w,col,k)
    def finish(self,name):
        if not self.rows:return
        data=np.asarray(self.rows,dtype='f');self.rows=[]
        points=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],dtype='f')
        xyz=data[:,None,:3]+data[:,None,3:6]*points[None,:,:]*.5
        cells=np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],dtype='i')
        faces=cells[None,:,:]+np.arange(len(data),dtype='i')[:,None,None]*8
        self.install(name,xyz,faces,data[:,6:9],data[:,9].astype('i'),False)
    def install(self,name,xyz,faces,rgb,idx,smooth):
        npol=faces.shape[1];nv=xyz.shape[1];nx=faces.shape[-1]
        w=bpy.data.meshes.new(L+name);w.vertices.add(xyz.size//3)
        w.vertices.foreach_set('co',np.asarray(xyz,dtype='f').ravel())
        w.loops.add(faces.size);w.loops.foreach_set('vertex_index',np.asarray(faces,dtype='i').ravel())
        w.polygons.add(faces.size//nx);w.polygons.foreach_set('loop_start',np.arange(0,faces.size,nx,dtype='i'))
        for m in self.mats:w.materials.append(m)
        w.polygons.foreach_set('material_index',np.asarray(idx,dtype='i').repeat(npol))
        if smooth:w.polygons.foreach_set('use_smooth',np.ones(faces.size//nx,'?'))
        a=w.color_attributes.new('Facade tint','BYTE_COLOR','POINT')
        values=np.column_stack((rgb,np.ones(len(rgb)))).clip(.0001,1.).astype('f')
        a.data.foreach_set('color',np.repeat(values,nv,axis=0).ravel())
        w.update(calc_edges=True)
        o=bpy.data.objects.new(L+name,w);self.col.objects.link(o);o.visible_diffuse=False;o.visible_transmission=True
        o.visible_volume_scatter=False;self.total+=len(xyz);self.objects.append(o)
        return o
def park(b,rng,g):
    # The water is continuous. Leave a sinuous band clear for a lake; ground is
    # built from strips rather than a single unmodulated sheet. The far tree
    # line and repeating road bends remain parallax-correct at every shutter.
    u=rng.uniform
    b.box(0,-183,g+.44,354,320,.45,(.014,.042,.063),3)
    for i in range(-87,88):
        x=i*2
        ax=.30*cos(i*.075)
        yc=-69-22*cos(i*.063)-8*sin(i*.13)
        h=4.5+7.*(sin(i*.079+.3)+1.21)
        if i>64 or i<-62:h*=.188
        length=max(1.,-yc-h-27)
        b.box(x,-27-length*.5,g+.605,2.05,length,.23,(.023,.041,.024),2)
        b.box(x,(-321+yc-h)*.5,g+.605,2.05,(321+yc-h),.23,(.032,.052,.028),2)
        if i%2==0:
            for k in (0,1):
                b.box(x+u(-.35,.35),yc+u(-.95,.95)*h,g+.682,u(.34,1.62),u(.023,.116),.018,(.115,.169,.205),3)
    # Short avenues punctuated by lit storefronts, moving-vehicle scale cues.
    for y in (-24.8,-19.9):
        for i in range(-90,91):
            b.box(i*1.62,y,g+.155,.60,.069,.024,(.622,.618,.531),1)
    for i in range(265):
        y=rng.choice([-26.13,-25.13,-23.85,-22.36,-21.03,-19.42,-18.0]);x=u(-148.,148.)
        c=rng.choice([(.46,.012,.004),(.511,.287,.012),(.91,.861,.831),(.039,.04,.038),(.032,.048,.052),(.024,.091,.157)])
        b.box(x,y,g+.506,1.34,.73,.69,c,1);b.box(x+.072,y,g+.926,.77,.61,.24,c,1)
        b.box(x+(-.613 if y>-22.4 else .613),y,g+.755,.125,.67,.035,(.87,.32,.112) if u(0,1)<.4 else (.33,.541,.738),4)
    for x in range(-142,149,26):
        for j in range(6):
            b.box(x+j*.427,-22.21,g+.159,.213,9.21,.035,(.36,.341,.305),1)
    b.finish('Fifth Avenue • crosswalks and water')
    # Each grove has a common chromatic pedigree but physically irregular edges.
    gen=np.random.default_rng(917);K=11260
    x=gen.uniform(-171,171,K);y=gen.uniform(-249,-27.85,K);i=x*.5
    lake=-69-22*np.cos(i*.063)-8*np.sin(i*.13)
    h=4.5+7.*(np.sin(i*.079+.3)+1.21);h[np.abs(i)>63]*=.18
    keep=(abs(y-lake)>h-.9)&(abs((x+21*np.sin(y*.037))%77-38)>1.73)
    x=x[keep];y=y[keep];z=g+gen.uniform(3.19,7.27,len(x))+.601*np.sin(y*.15)
    cent=np.column_stack((x,y,z))
    gold=(.41*np.sin(x*.047+.31)+.33*np.sin(y*.13)+.205*np.sin(y*.148+x*.164)+gen.normal(.018,.242,len(x)))
    palette=np.array([(.009,.035,.029),(.016,.032,.021),(.038,.054,.018),(.056,.062,.023),(.098,.067,.022),(.188,.121,.02),(.199,.04,.014),(.147,.022,.011)])
    family=palette[np.clip(np.floor(3.31+3.6*gold),0,7).astype('i')]
    a=(1+5**.5)/2
    P=np.array([(-1,a,0),(1,a,0),(-1,-a,0),(1,-a,0),(0,-1,a),(0,1,a),(0,-1,-a),(0,1,-a),(a,0,-1),(a,0,1),(-a,0,-1),(-a,0,1)])/(1+a*a)**.5
    T=np.array([[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]])
    for k in range(2):
        cent2=cent+gen.normal(0,1.162,cent.shape)
        rad=gen.uniform(1.2 if not k else .68,3.17 if not k else 2.172,(len(x),1,1))
        if k:cent2[:,2]+=1.534
        points=cent2[:,None,:]+rad*P[None,:,:]*gen.uniform(.51,1.362,(len(x),12,1))*[1.,.94,.711]
        faces=T[None,:,:]+np.arange(len(x))[:,None,None]*12
        b.install('Reservoir grove • layer %d'%k,points,faces,family*gen.uniform(.67,1.31,(len(x),1)),np.full(len(x),2),True)

def apply(scene,ctx):
    t=ctx['take']
    if t not in {'Breakout','Inversion','Lattice','Arrival'}:return {}
    col=bpy.data.collections.new('12    /    North River • October  /  street to horizon');scene.collection.children.link(col)
    hidden=[]
    for o in list(scene.objects):
        if o.type=='CAMERA':
            o.data.clip_end=max(5400.,o.data.clip_end);continue
        if o.type!='MESH':continue
        if o.name.startswith(('Lower Manhattan   /','Metropolis   /   parapets','October   /   crowns','Park    /    paths','West   /   roof   /','South   /   roof   /','South   /   0','Boulevard   /   yellow cabs','Knot   /   railed roofs')):
            if o.animation_data and o.animation_data.action:
                for f in o.animation_data.action.fcurves:
                    if f.data_path=='hide_render':f.mute=True
            o.hide_render=True;o.hide_set(True);hidden.append(o.name)
    if t=='Arrival' and not hidden:
        bpy.data.collections.remove(col);return {}
    mats=[shader(g,g) for g in ['tower','street','tree','river','sign']]
    b=Blocks(col,mats);g=-181.8;R=Random(21801);u=R.uniform;pick=R.choice
    b.box(0,-82,g-1.49,9580,9800,2.86,(.08,.091,.107),1)
    b.box(0,-21,g+.04,355,22,.218,(.067,.076,.078),1)
    b.box(0,-1740,g+.05,8580,367,.32,(.058,.091,.114),3)
    b.box(-1840,-122,g+.041,180,8320,.315,(.049,.095,.138),3)
    # Main roads and large river crossings.
    for x in (-1070,-570,71,880):
        b.box(x,-1730,g+16,8.,440,4,(.153,.163,.16),1)
        for y in range(-1930,-1528,49):b.box(x,y,g+8,5.4,4.5,16,(.132,.16,.163),1)
        for y in (-1860,-1590):
            for j in (-1,1):b.box(x+3.872*j,y,g+24.,1.15,6,48,(.285,.29,.283),1)
    b.finish('Hudson crossings • distant river')
    if t in ('Inversion','Breakout'):park(b,R,g)
    else:b.box(0,-176,g+.55,344,310,.72,(.017,.061,.032),2)
    palette=[(.246,.236,.217),(.382,.348,.293),(.194,.143,.089),(.166,.124,.106),(.303,.256,.19),(.315,.308,.295),(.17,.186,.19),(.106,.143,.157),(.079,.088,.112),(.113,.157,.198),(.055,.067,.073),(.274,.293,.287),(.303,.252,.184)]
    roof=[(.067,.079,.088),(.099,.128,.139),(.251,.243,.228),(.318,.301,.291),(.179,.184,.178)]
    def tower(x,y,w,d,h,level):
        tint=pick(palette);z=g+h
        if abs(y)<78 and abs(x)<172:tint=tuple(v*.625 for v in tint)
        b.box(x,y,g+.5*h,w,d,h,tint)
        if level==0:return
        if level>1:
            for _ in range(R.randint(0 if h<105 else 1,3)):
                lip=u(1.89,6.472) if h<110 else u(3.27,14.4)
                b.box(x,y,z,w+.37,d+.37,.30,pick(roof),1)
                w*=u(.642,.924);d*=u(.712,.936)
                b.box(x,y,z+.5*lip,w,d,lip,tint);z+=lip
        # A lighter band below a plane of dark bitumen, not a white roof everywhere.
        b.box(x,y,z,w+.19,d+.21,.78,pick(roof),1)
        b.box(x,y,z+.40,w-.42,d-.42,.108,pick(roof),1)
        if level<=1:return
        if h>120 and u(0,1)<.45:
            a=u(5,27)
            b.box(x,y,z+.5*a,.23,.24,a,(.183,.177,.166),1)
            b.box(x,y,z+a,.29,.29,.39,(.82,.028,.012),4)
        if level>2:
            for i in (-1,1):
                b.box(x+w*.48*i,y,z+.595,.104,d,.37,pick(roof),1)
                b.box(x,y+d*.48*i,z+.595,w,.119,.37,pick(roof),1)
                if w>5 and u(0,1)<.31:
                    b.box(x+w*.469*i,y,z-.54*h,.26,.147*d,max(.2,h*.83),tint,1)
        for j in range(R.randint(1,4) if level==2 else R.randint(4,12)):
            p=u(-.391,.391)*w+x;q=u(-.337,.337)*d+y
            a=u(.42,.2*w+.29);c=u(.56,.237*d+.66);v=u(.68,3.42 if j==0 else 1.9)
            b.box(p,q,z+.46+.5*v,a,c,v,pick(roof),1)
            if j==0 and level>2:b.box(p,q,z+.46+v,a*.84,c*.41,.13,(.038,.044,.052),1)
    # Two full frontages along the avenue viewed from above. Leave a clear canyon under the hero tower.
    for i in range(-17,18):
        for j in (0,1,2,3,4,5,6):
            x=i*9.94+u(-.405,.405);y=-10.+j*11.19+u(-.61,.61)
            h=u(37,96)
            if abs(x)<22 and y<23:h*=.68
            tower(x,y,u(6.82,9.31),u(7.14,10.55),h,3)
    b.finish('The avenue • roofs and easements')
    # City derives its depth from distance, not a flat skyline. Reserve a few broad
    # natural light pools by mixing stone and glass clusters within each neighbourhood.
    for i in range(-24,25):
        for j in range(-33,7):
            x=i*23.86+u(-.6,.6)-7;y=j*22.39+u(-1.,1.)
            if abs(x)<172 and -315<y<74:continue
            if R.random()<.188:continue
            rad=math.hypot(x,y)
            base=21+31*abs(cos(y*.012-.7)*sin(x*.015))
            h=min(131,base+R.expovariate(.030))
            if rad>276 and R.random()<.039:h=u(115,156)
            else:h*=.706
            if y>-239 and abs(x)>155:h*=.538
            tower(x,y,u(10.7,21.),u(10.34,19.9),h,2 if rad<540 else 1)
    b.finish('West Side • canyons and setbacks')
    for j in range(-40,15):
        for i in range(-40,30):
            x=i*39.86+u(-3.8,3.8);y=j*37.1+u(-3.4,3.4)
            if (-585<x<586 and -751<y<157) or R.random()<.09:continue
            h=u(23,63)+R.expovariate(.027)
            h=min(151.,h);h*=.461 if y<-985 or abs(x)>1076 else .555
            tower(x,y,u(21,35),u(22.3,32.9),h,1 if abs(x)+abs(y)<1174 else 0)
    for i in range(4240):
        x=u(-3700,3200);y=u(-3890,427)
        if (abs(y+1740)<226 or abs(x+1840)<118) or (-1630<x<1168 and y>-1940):continue
        tower(x,y,u(21,64),u(18,46),u(8,33),0)
    b.finish('Across the water • Long Island')
    # Existing coloured contacts stay on the exact moving gauntlet; the stored
    # charge is withheld until activation in the dive.
    if t=='Inversion':
        for o in list(bpy.data.objects):
            if o.name.startswith(('50 | Emitter','GX • corona')):
                ad=o.animation_data
                if ad and ad.action:
                    for f in ad.action.fcurves:
                        if f.data_path=='hide_render':f.mute=True
                o.hide_render=True;o.visible_camera=False
        for m in bpy.data.materials:
            if not m.use_nodes or not m.name.startswith(('GX 12','GX 13','GX 14','GX 15')):continue
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED' and not n.inputs['Emission Strength'].is_linked:
                    n.inputs['Emission Strength'].default_value*=.081 if m.name.startswith(('GX 13','GX 12')) else .009
        for o in scene.objects:
            if o.type=='LIGHT' and any(x in o.name.lower() for x in ['ionized','coil','gauntlet','plasma','gx ']):
                o.data.energy*=.16
    return {'new objects':len(b.objects),'details':b.total,'retired':hidden}
