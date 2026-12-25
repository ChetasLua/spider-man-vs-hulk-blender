"""Geometric, subframe-safe contact and tension effects baked to editable keys.
No simulator, external cache, movie, background or dependency-graph handler.
"""
from pathlib import Path
import sys, math
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Standoff'/'sources'))
from rig_spec import Skeleton, V, X, Y, Z, app, norm, rotate
F0=2667;N=35;F=F0+np.arange(N);FPS=24000/1001
def emit(name,color,power):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
    n=m.node_tree;n.nodes.clear()
    light=n.nodes.new('ShaderNodeEmission');light.inputs['Color'].default_value=(*color,1)
    light.inputs['Strength'].default_value=power
    out=n.nodes.new('ShaderNodeOutputMaterial');out.location=(210,0)
    n.links.new(light.outputs[0],out.inputs[0]);return m
def silk():
    m=bpy.data.materials.new('Tension   /   Argent spun fiber');m.use_nodes=True
    m.diffuse_color=(.72,.83,.85,1)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(.60,.66,.68,1)
    p.inputs['Roughness'].default_value=.31
    p.inputs['Metallic'].default_value=.14
    p.inputs['Emission Color'].default_value=(.41,.49,.54,1)
    p.inputs['Emission Strength'].default_value=.19
    p.inputs['Coat Weight'].default_value=.24
    return m
def owner(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def obj(name,data,c):
    o=bpy.data.objects.new(name,data);c.objects.link(o);return o
def linearize(action):
    if action is None:return
    for fc in action.fcurves:
        for p in fc.keyframe_points:p.interpolation='LINEAR'
class Sweep:
    def __init__(self,c,name,materials):
        self.name=name;self.c=c;self.v=[];self.f=[];self.ix=[];self.materials=materials;self.count=0
    def add(self,points,faces,material=0):
        assert points.shape[0]==N
        self.v.append(points.reshape(N,-1,3))
        self.f.extend([tuple(self.count+i for i in face) for face in faces])
        self.ix.extend([material]*len(faces));self.count+=self.v[-1].shape[1]
    def tube(self,path,radius,sides=5,index=0):
        # Project a stable axis into each local normal plane; maintain the
        # frame correspondence so that subframe evaluation is deterministic.
        d=np.gradient(path,axis=1)
        def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-15)
        d=unit(d);u=unit(np.cross(d,Y));v=np.cross(d,u)
        a=np.arange(sides)[None,None,:,None]*(2*math.pi/sides)
        pos=path[:,:,None,:]+(u[:,:,None,:]*np.cos(a)+v[:,:,None,:]*np.sin(a))*np.broadcast_to(radius,d.shape[:2])[...,None,None]
        faces=[]
        for i in range(path.shape[1]-1):
            for j in range(sides):
                n=i*sides+j;k=i*sides+(j+1)%sides;faces.append([n,k,k+sides,n+sides])
        self.add(pos,faces,index)
    def finish(self):
        points=np.concatenate(self.v,axis=1).astype('f')
        m=bpy.data.meshes.new(self.name)
        m.from_pydata(points[0].tolist(),[],self.f);m.update()
        for mat in self.materials:m.materials.append(mat)
        m.polygons.foreach_set('material_index',np.array(self.ix,'i'))
        m.polygons.foreach_set('use_smooth',np.ones(len(self.f),bool));m.update()
        o=obj(self.name,m,self.c)
        o.shape_key_add(name='At rest / 2667',from_mix=False)
        for i in range(1,N):
            b=o.shape_key_add(name='Beat  /  '+str(F0+i),from_mix=False)
            b.data.foreach_set('co',points[i].ravel())
            for offset,value in [(-1,0),(0,1),(1,0)]:
                b.value=value;b.keyframe_insert('value',frame=F0+i+offset,group='Advance')
        k=m.shape_keys;k.name=self.name+'   /   Geometry'
        k.animation_data.action.name=self.name+'   /   Timing';linearize(k.animation_data.action)
        print('EFFECT',self.name,len(m.vertices),len(m.polygons),flush=True);return o
def strands(c,timing,poses):
    h=Skeleton('Hulk');meta=timing['actors'][1];M=poses[1]
    def anchor(name,point):
        i=meta['bones'].index(name)
        if '.' in name:point=h.at(name,point)
        return np.stack([app(m,point) for m in M[:,i]])*meta['scale']
    rng=np.random.default_rng(960581)
    a=Sweep(c,'Silk   /   Straining tethers',[silk()])
    # Tangled paired leads attach across the dorsal shoulder and right flank,
    # with two separate anchors on the girdle. The set edge stays at floor level.
    links=[
      ((-4.62,-1.12,-.014),'Chest',(-.274,.207,2.190),.0034,.018),
      ((-4.51,-1.30,-.017),'Chest',(-.322,.189,2.159),.0028,.034),
      ((-4.87,-1.50,-.008),'Chest',(-.179,.260,2.014),.0024,.041),
      ((-4.75,-.94,-.008),'Chest',(-.302,.170,1.972),.0027,.017),
      ((-4.56,-.48,-.012),'Chest',(-.125,.244,2.248),.0015,.036),
      ((-3.36,-.47,-.014),'Spine',(-.270,.092,1.617),.0029,.021),
      ((-3.38,-.48,-.015),'Spine',(-.214,.163,1.486),.0016,.033),
      ((-4.81,-1.86,-.014),'Pelvis',(-.245,-.111,1.417),.0033,.020),
      ((-4.60,-1.88,-.012),'Pelvis',(-.308,.046,1.353),.0021,.025)]
    def curve(start,end,loosen,length,phase):
        t=np.linspace(0,1,length)[None,:,None];p=t*end[:,None,:]+(1-t)*start[:,None,:]
        env=4*t*(1.-t);time=(F-2676)[:,None,None]
        wobble=np.exp(-np.maximum(time,0)/4.4)*np.where(time<0,.14,1.)
        p+=env*(-loosen*Z+.012*wobble*np.sin(time*.92+t*6.2+phase)*Z+.008*wobble*np.cos(time*.81+t*7+phase)*Y)
        return p
    for i,(src,k,back,r,sag) in enumerate(links):
        end=anchor(k,back);start=np.tile(src,(N,1));p=curve(start,end,sag,45,i*.31)
        t=np.linspace(0,1,45)[None,:]
        width=r*(.84+.13*np.sin(t*47+i)+.24*rng.random(45)+.44*np.exp(-((t-.965)/.041)**2))
        a.tube(p,width)
        # Irregular radial adhesive fillets at the grounded end of each line.
        seed=np.array(src);seed[2]=.002
        lip=p[:,0]+(p[:,1]-p[:,0])*(.025-p[:,0,2])[:,None]/(p[:,1,2]-p[:,0,2])[:,None]
        for j in range(5):
            angle=(j*.2+i*.138)*2*np.pi
            spoke=V(np.cos(angle),np.sin(angle),0)
            u0=np.linspace(0.,1.,6)[None,:,None]
            radial=seed+spoke*(.043+.036*abs(np.sin(i+j*17.3)))
            rod=lip[:,None,:]*(1.-u0)+u0*radial
            rod[:,:,2]=.0018+.0232*(1.-u0[...,0])**2.75
            a.tube(rod,r*(1.48-u0[0,:,0]),sides=4)
        if i in (0,2,5,7):
            # Silvery separated fibrils and irregular thick adhesive nodes.
            u=t[...,None];q=p+np.sin(u*np.pi)*(.0047*np.cos(u*19)*Y+.0061*np.sin(u*18)*Z)
            a.tube(q,.00115,sides=4)
            for j in rng.integers(2,41,7):
                a.tube(p[:,j:j+3],np.array([.83,1.73,.63])*r,sides=5)
        if i in (0,1,2,5,7):
            for n in (-1,1):
                tie=anchor(k,np.array(back)+V(.031*n,-.016,.066*n))
                a.tube(curve(p[:,-5],tie,.006,8,.3*n),r*.60,sides=4)
    o=a.finish();o['Strain']='Nine primaries; rebound is pinned at the floor, scapula, lumbar spine and right girdle.'
def sparks(c,gx):
    rng=np.random.default_rng(177601)
    center=np.array([r['contact'] for r in gx])
    colors=[emit('Flash   /   Core',(1.,.725,.27),28.),emit('Flash   /   Honey',(1.,.38,.094),19.),
            emit('Flash   /   Cooling copper',(1.,.25,.046),7.2),emit('Flash   /   Hot metal',(1.,.83,.56),43.)]
    s=Sweep(c,'Crown   /   Radial sparks',colors)
    faces=[(0,3,2,1),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]+[(j+4,(j+1)%4+4,8) for j in range(4)]
    def point(t):
        j=int(t-F0);u=t-F0-j
        return (1.-u)*center[j]+u*center[j+1]
    for k in range(284):
        # First spray has a broad downward jet; a few late low-energy flecks
        # continue spitting from the trapped assembly while the body swings.
        if k<125:
            birth=float(np.clip(rng.normal(2678.6,.94),2676.54,2680.65));bearing=rng.normal(-.85,.33)
            speed=rng.uniform(3.1,8.45);life=rng.uniform(3.4,8.1)
        elif k<189:
            birth=rng.uniform(2676.48,2681.49);bearing=rng.uniform(-np.pi,np.pi)
            speed=rng.uniform(2.0,6.7);life=rng.uniform(4.5,11.8)
        elif k<204:
            birth=rng.uniform(2680.1,2692.45);bearing=rng.uniform(-1.8,1.8)
            speed=rng.uniform(1.7,5.3);life=rng.uniform(4.3,8.6)
        else:
            birth=rng.uniform(2680.41,2686.55)
            bearing=rng.normal(-.21,.84) if k%6!=0 else rng.uniform(-np.pi,np.pi)
            speed=rng.uniform(3.2,6.9);life=rng.uniform(5.8,11.6)
        if k%17==0:life+=4.7
        d=norm(V(math.cos(bearing),rng.normal(-.13,.52),math.sin(bearing)))
        vel=d*speed;start=point(birth)+d*.083+V(0,-.058,0)+rng.normal(0,.023,3)
        drag=rng.uniform(1.9,4.0);time=(F-birth);dt=np.maximum(time,0.)[:,None]/FPS
        v=vel*np.exp(-drag*dt)-9.81*Z*dt; p=start+vel*(1.-np.exp(-drag*dt))/drag-4.905*Z*dt*dt
        unit=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-8)
        axis=unit(v);u=unit(np.cross(axis,Y));w=np.cross(axis,u)
        vis=np.clip(time*2.1,0,1)*np.clip((life-time)/1.28,0,1)*np.clip((p[:,2]-.018)*20,0,1)
        fade=(.00001+vis*np.exp(-dt[:,0]*2.21))[:,None]
        radius=fade*rng.uniform(.00131,.00335);length=fade*(np.linalg.norm(v,axis=1,keepdims=True)*rng.uniform(.0055,.0188)+.012)
        if k>=204:radius*=.89;length*=1.10
        radius*=.62;length*=.72
        verts=[]
        for scale,advance in [(.12,-.68),(1.,.26)]:
            for right in (u,w,-u,-w):verts.append(p+advance*length*axis+radius*right*scale)
        verts.append(p+.42*length*axis)
        s.add(np.stack(verts,axis=1),faces,int(rng.choice(4,p=[.34,.28,.28,.10])))
    o=s.finish();o['Timing']='284 filaments, first shower at 2677, gravity and drag in meters per second.'
def lamps(c,gx):
    def lamp(name,color,size,times,energies,offset):
        l=bpy.data.lights.new(name,'POINT');l.color=color;l.shadow_soft_size=size
        o=obj(name,l,c)
        for row in gx:
            f=row['frame'];p=np.asarray(row['contact']);M=np.asarray(row['matrix'])
            o.location=p+M@offset;o.keyframe_insert('location',frame=f)
        for f,e in zip(times,energies):l.energy=e;l.keyframe_insert('energy',frame=f,group='Discharge')
        for x in [l,o]:x.animation_data.action.name=name+'   /   Response';linearize(x.animation_data.action)
    lamp('Crown   /   Ion spill',(.054,.89,1.),.109,
         [2667,2673,2675,2676,2677,2679,2681,2685,2687,2693,2701],
         [9.,10.,21.,30.,18.,11.,9.,14.,15.,14.,12.],V(-.078,.157,.042))
    lamp('Crown   /   Fused contacts',(1.,.309,.081),.121,
         [2667,2676,2677,2678,2680,2681,2682,2684,2687,2691,2701],
         [0,0,11.2,24.2,21.,14.,8.4,3.6,.29,.0,.0],V(-.018,.142,-.041))
def ion(c,gx):
    # Dielectric tracers between the crown and the proximal power rails.
    # All points are defined in the moving carriage frame, never the view.
    center=np.array([r['contact'] for r in gx]);axes=np.array([r['matrix'] for r in gx])
    pulse=np.interp(F,[2667,2673,2675,2676,2678,2680,2683,2687,2692,2696,2701],
                     [.72,.86,1.1,1.7,.67,.40,.70,1.,.94,.84,.90])
    rng=np.random.default_rng(2687013)
    m=[emit('Crown   /   Cyan hot lead',(.082,.96,1.),37.),emit('Crown   /   Ion veil',(.015,.86,1.),10.4),
        emit('Crown   /   Arc core',(.45,.97,1.),48.)]
    sweeps=Sweep(c,'Crown   /   Dielectric flashover',m)
    def framed(v):
        return center[:,None,:]+np.einsum('fij,fkj->fki',axes,v)
    for rail,(x,y,z,x1,y1,z1) in enumerate([(-.214,.059,.056,-.026,.086,.037),
                                     (-.206,.06,-.047,-.016,.083,-.017),
                                     (-.204,-.062,.062,-.021,-.084,.038)]):
        # Small breaks at the pistons. No floating screen-space light cards.
        for a,b in [(0.,.15),(.20,.30),(.4,.61),(.68,.77),(.82,.98)]:
            t=np.linspace(a,b,4)[None,:,None]
            tpos=V(x,y,z)*(1-t)+V(x1,y1,z1)*t
            sweeps.tube(framed(np.repeat(tpos,N,axis=0)),.0048*pulse[:,None],6,0)
    anchors=[((-.218,.065,.035),(-.015,.073,.032)),((-.192,.039,-.058),(-.062,.065,-.046)),
             ((-.156,.026,.072),(-.004,.052,.058)),((-.183,-.042,.043),(-.042,-.078,.02)),
             ((-.069,.086,.002),(.030,.060,-.035)),((-.142,.042,-.041),(.027,.07,-.022))]
    for j,(a,b) in enumerate(anchors):
        v=np.linspace(0,1,19)[None,:,None]
        radius=(.0034 if j==0 else .00218)*pulse[:,None]*rng.uniform(.81,1.23,(N,1))
        side=1 if a[1]>0 else -1
        offset=V(.0,.048*side,.015*np.sign(a[2]))
        p=(1.-v)*a+v*b+np.sin(v*np.pi)*(rng.normal(0,.010,(N,19,3))+offset)
        sweeps.tube(framed(p),radius,5,2 if j==0 else 1)
        for branch in [6,12]:
            start=p[:,branch:branch+1]
            k=np.linspace(0,1,6)[None,:,None]
            delta=V(.023,.002,.040*(1 if branch==6 else -1))
            q=start+k*(rng.normal(0,.011,(N,6,3))+delta)
            sweeps.tube(framed(q),radius*.60*(1.-k[0,:,0]*.85),4,1)
    sweeps.finish()
def build(shot,timing,poses):
    silk=owner('04   /   Tethers',shot);burst=owner('05   /   Contact FX',shot)
    strands(silk,timing,poses)
    sparks(burst,timing['gx'])
    ion(burst,timing['gx'])
    lamps(burst,timing['gx'])
