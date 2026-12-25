"""cc_pressure | shots 63 and 65: one broad modelled hand and forearm, broken pale slab, flat glove. Shot 64: bent rebar tangle.
All built geometry: smooth union of tapered capsules -> level set mesh, placed through the shot camera."""
import bpy,math,random,numpy as np
from mathutils import Vector,Matrix,Quaternion,noise
from mathutils.bvhtree import BVHTree
from keyring import curves,appearance
from lab import SHOTS
W,HH=1584.,663.
class Cam:
    def __init__(self,s):
        c=s.camera;self.m=c.matrix_world.normalized().copy();d=c.data
        self.k=d.sensor_width/d.lens;self.sx,self.sy=d.shift_x,d.shift_y
    def loc(self,px,py,d):return np.array(((px/W-.5+self.sx)*self.k*d,((.5-py/HH)*HH/W+self.sy)*self.k*d,-d))
    def world(self,px,py,d):return self.m@Vector(self.loc(px,py,d))
    def r(self,px,d):return px*self.k*d/W
def paint(s,o,a,b):appearance(o,a,b)
def holdhide(s,obs,a,b):
    """hide obs in a..b, keep every value outside"""
    val={}
    for f in (a-1,b+1):
        s.frame_set(f)
        for o in obs:val[o.name,f]=(o.hide_render,o.hide_viewport)
    for o in obs:
        for i,p in enumerate(('hide_render','hide_viewport')):
            for fc in curves(o,p):
                for k in reversed([k for k in fc.keyframe_points if a<=k.co.x<=b]):fc.keyframe_points.remove(k)
            for f,v in ((a-1,val[o.name,a-1][i]),(a,True),(b,True),(b+1,val[o.name,b+1][i])):
                setattr(o,p,v);o.keyframe_insert(p,frame=f,group='Call sheet')
            for fc in curves(o,p):
                for k in fc.keyframe_points:k.interpolation='CONSTANT'
def material(name,build):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;build(nt,nt.nodes['Principled BSDF']);return m
def N(nt,t,**kw):
    n=nt.nodes.new(t)
    for k,v in kw.items():
        if k[0]=='_':n.inputs[k[1:].replace('_',' ')].default_value=v
        else:setattr(n,k,v)
    return n
def ramp(nt,src,stops):
    r=N(nt,'ShaderNodeValToRGB');e=r.color_ramp.elements
    while len(e)<len(stops):e.new(.5)
    for q,(p,c) in zip(e,stops):q.position=p;q.color=(*c,1) if len(c)==3 else (c[0],)*3+(1,)
    nt.links.new(src,r.inputs[0]);return r.outputs[0]
def mult(nt,a,b,f=1.,mode='MULTIPLY'):
    m=N(nt,'ShaderNodeMix',data_type='RGBA',blend_type=mode);m.inputs[0].default_value=f
    nt.links.new(a,m.inputs[6]);nt.links.new(b,m.inputs[7]);return m.outputs[2]
def skin(nt,b):
    L=nt.links;tc=N(nt,'ShaderNodeTexCoord').outputs['Object']
    big=N(nt,'ShaderNodeTexNoise',_Scale=9.,_Detail=6.,_Roughness=.62);L.new(tc,big.inputs[0])
    base=ramp(nt,big.outputs[0],[(.3,(.017,.022,.010)),(.5,(.033,.041,.018)),(.72,(.056,.063,.029))])
    dirt=N(nt,'ShaderNodeTexNoise',_Scale=74.,_Detail=8.,_Roughness=.74);L.new(tc,dirt.inputs[0])
    c=mult(nt,base,ramp(nt,dirt.outputs[0],[(.32,(.38,)),(.5,(.9,)),(.62,(1.25,)),(.76,(2.0,))]))
    warp=N(nt,'ShaderNodeTexNoise',_Scale=31.,_Detail=3.);L.new(tc,warp.inputs[0])
    va=N(nt,'ShaderNodeVectorMath',operation='SCALE');va.inputs['Scale'].default_value=.021;L.new(warp.outputs[1],va.inputs[0])
    vb=N(nt,'ShaderNodeVectorMath',operation='ADD');L.new(tc,vb.inputs[0]);L.new(va.outputs[0],vb.inputs[1])
    cell=N(nt,'ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE',_Scale=330.);L.new(vb.outputs[0],cell.inputs[0])
    cr=ramp(nt,cell.outputs[0],[(0.,(0.,)),(.11,(.72,)),(.3,(1.,))])
    fold=N(nt,'ShaderNodeAttribute',attribute_name='fold').outputs['Fac']
    c=mult(nt,c,cr,.24);c=mult(nt,c,fold)
    fine=N(nt,'ShaderNodeTexNoise',_Scale=390.,_Detail=4.,_Roughness=.6);L.new(tc,fine.inputs[0])
    b1=N(nt,'ShaderNodeBump',_Strength=.5,_Distance=.0012);L.new(cr,b1.inputs['Height'])
    b2=N(nt,'ShaderNodeBump',_Strength=.7,_Distance=.0011);L.new(fine.outputs[0],b2.inputs['Height']);L.new(b1.outputs[0],b2.inputs['Normal'])
    b3=N(nt,'ShaderNodeBump',_Strength=.6,_Distance=.0022);L.new(dirt.outputs[0],b3.inputs['Height']);L.new(b2.outputs[0],b3.inputs['Normal'])
    L.new(c,b.inputs['Base Color']);L.new(b3.outputs[0],b.inputs['Normal'])
    L.new(ramp(nt,dirt.outputs[0],[(.3,(.72,)),(.7,(.5,))]),b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value=.36
    b.inputs['Subsurface Weight'].default_value=.06;b.inputs['Subsurface Radius'].default_value=(.006,.008,.003);b.inputs['Subsurface Scale'].default_value=1.
def stone(nt,b):
    L=nt.links;tc=N(nt,'ShaderNodeTexCoord').outputs['Object']
    n1=N(nt,'ShaderNodeTexNoise',_Scale=5.3,_Detail=9.,_Roughness=.66);L.new(tc,n1.inputs[0])
    n2=N(nt,'ShaderNodeTexNoise',_Scale=61.,_Detail=9.,_Roughness=.72);L.new(tc,n2.inputs[0])
    tan=ramp(nt,n1.outputs[0],[(.33,(.13,.14,.13)),(.45,(.24,.215,.165)),(.58,(.34,.275,.195)),(.72,(.20,.215,.205))])
    c=mult(nt,tan,ramp(nt,n2.outputs[0],[(.32,(.7,)),(.5,(.97,)),(.7,(1.2,))]))
    vo=N(nt,'ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE',_Scale=4.6);wn=N(nt,'ShaderNodeVectorMath',operation='SCALE');wn.inputs['Scale'].default_value=.22
    L.new(n1.outputs[1],wn.inputs[0]);wa=N(nt,'ShaderNodeVectorMath',operation='ADD');L.new(tc,wa.inputs[0]);L.new(wn.outputs[0],wa.inputs[1]);L.new(wa.outputs[0],vo.inputs[0])
    c=mult(nt,c,ramp(nt,vo.outputs[0],[(0.,(.25,)),(.012,(.8,)),(.03,(1.,))]),.75)
    grey=ramp(nt,n2.outputs[0],[(.3,(.06,.066,.066)),(.5,(.14,.143,.134)),(.7,(.24,.24,.22))])
    e=N(nt,'ShaderNodeAttribute',attribute_name='broken')
    m=N(nt,'ShaderNodeMix',data_type='RGBA');L.new(e.outputs['Fac'],m.inputs[0]);L.new(c,m.inputs[6]);L.new(grey,m.inputs[7])
    b1=N(nt,'ShaderNodeBump',_Strength=.5,_Distance=.0013);L.new(n2.outputs[0],b1.inputs['Height'])
    dk=N(nt,'ShaderNodeAttribute',attribute_name='soot').outputs['Fac'];iv=ramp(nt,dk,[(0.,(1.,)),(1.,(.06,))])
    L.new(mult(nt,m.outputs[2],iv),b.inputs['Base Color']);L.new(b1.outputs[0],b.inputs['Normal']);b.inputs['Roughness'].default_value=.88;b.inputs['Specular IOR Level'].default_value=.25
def plain(col,rough,spec=.4,metal=0.):
    def f(nt,b):
        b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=spec;b.inputs['Metallic'].default_value=metal
    return f
def capsules(cam,parts,box,vox=.0042):
    """parts: (x0,y0,d0,r0, x1,y1,d1,r1, blend) in reference pixels; depths in metres"""
    x0,x1,y0,y1,d0,d1=box;a=cam.loc(x0,y1,1.5);b=cam.loc(x1,y0,1.5)
    lo=np.array((a[0],a[1],-d1));hi=np.array((b[0],b[1],-d0));n=np.ceil((hi-lo)/vox).astype(int)
    g=[(lo[i]+vox*np.arange(n[i])).astype(np.float32) for i in range(3)]
    X,Y,Z=g[0][:,None,None],g[1][None,:,None],g[2][None,None,:];F=None
    for (ax,ay,ad,ar,bx,by,bd,br,k) in parts:
        A=cam.loc(ax,ay,ad);B=cam.loc(bx,by,bd);ra=cam.r(ar,ad);rb=cam.r(br,bd);v=B-A;q=float(v@v)+1e-9
        t=np.clip(((X-A[0])*v[0]+(Y-A[1])*v[1]+(Z-A[2])*v[2])/q,0,1)
        D=np.sqrt((X-A[0]-t*v[0])**2+(Y-A[1]-t*v[1])**2+(Z-A[2]-t*v[2])**2)-(ra+(rb-ra)*t)
        if F is None:F=D
        else:
            h=np.clip(.5+.5*(F-D)/k,0,1);F=F*(1-h)+D*h-k*h*(1-h)
    for ax in range(3):
        i=[slice(None)]*3
        for e in (0,-1):i[ax]=e;F[tuple(i)]=np.maximum(F[tuple(i)],vox)
    import openvdb
    grid=openvdb.FloatGrid();grid.copyFromArray(np.clip(F,-4*vox,4*vox).astype(np.float32));V,Q=grid.convertToQuads(0.)
    return lo+V*vox,Q
def mesh(s,col,name,V,Q,mat,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in q) for q in Q]);me.validate();me.update()
    if smooth:me.shade_smooth()
    me.materials.append(mat);o=bpy.data.objects.new(name,me);col.objects.link(o);return o
def hand(s,col,cam,name,parts,box,creases,mat):
    P,Q=capsules(cam,parts,box);M=np.array(cam.m)
    o=mesh(s,col,name,P@M[:3,:3].T+M[:3,3],Q,mat);me=o.data;n=len(me.vertices)
    # outward winding check, then real relief: tendons, veins, folds over the joint
    nor=np.zeros(n*3,np.float32);me.vertices.foreach_get('normal',nor);nor=nor.reshape(-1,3)
    zc=(nor@M[:3,2]);front=P[:,2]>np.median(P[:,2])
    if zc[front].mean()<0:me.flip_normals();nor=-nor
    w=np.zeros(n*3,np.float32);me.vertices.foreach_get('co',w);w=w.reshape(-1,3)
    # one Catmull step gives the finer folds something to stand on
    amp=np.zeros(n)
    for i,v in enumerate(w):
        q=Vector(v);amp[i]=.0030*noise.fractal(q*11.,1.,2.,2)+.0007*noise.fractal(q*47.,.9,2.,3)
    for (x,y,d,dx,dy,rad,step,a) in creases:
        C=cam.loc(x,y,d);ang=np.array((dx,-dy,0.));ang/=np.linalg.norm(ang)
        q=P-C;dist=np.linalg.norm(q,axis=1);R=cam.r(rad,d);u=q@ang
        wob=np.array([noise.noise(Vector(v)*38.) for v in w])
        amp+=a*np.exp(-(dist/R)**2*1.6)*(np.abs(np.sin(u/step*math.pi+wob*1.9))**.6-.7)
    w=w+nor*amp[:,None];me.vertices.foreach_set('co',w.astype(np.float32).ravel());me.update()
    m=o.modifiers.new('Skin','SUBSURF');m.levels=1;m.render_levels=1
    return o,P,w,nor
def follow(s,o,rig,bone,a,b,hero):
    s.frame_set(hero);z=rig.matrix_world@rig.pose.bones[bone].head
    for f in range(a,b+1):
        s.frame_set(f);o.location=(rig.matrix_world@rig.pose.bones[bone].head)-z;o.keyframe_insert('location',frame=f)
    for i in range(3):
        for fc in curves(o,'location'):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
def inside(px,py,poly):
    """signed distance in pixels, + inside"""
    P=np.array(poly,float);d=np.full(px.shape,1e9);ins=np.zeros(px.shape,bool)
    for i in range(len(P)):
        a,b=P[i-1],P[i];v=b-a;t=np.clip(((px-a[0])*v[0]+(py-a[1])*v[1])/(v@v),0,1)
        d=np.minimum(d,np.hypot(px-a[0]-t*v[0],py-a[1]-t*v[1]))
        c=((a[1]>py)!=(b[1]>py));ins^=c&(px<(b[0]-a[0])*(py-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
    return np.where(ins,d,-d)
def slab(s,col,cam,name,poly,depth,mat,band=85.,step=4.,relief=.0013,drop=.3,broken=0.,seed=0.):
    poly=np.array(poly,float);x0,y0=poly.min(0)-band*1.6;x1,y1=poly.max(0)+band*1.6
    gx,gy=np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step));sh=gx.shape
    jit=np.array([noise.fractal(Vector((x*.012+seed,y*.012,seed)),.7,2.,4)*26+noise.noise(Vector((x*.06,y*.06,seed)))*9 for x,y in zip(gx.ravel(),gy.ravel())]).reshape(sh)
    d=inside(gx,gy,poly)+jit
    lump=np.array([noise.fractal(Vector((x*.035+seed,y*.035,3.+seed)),.6,2.,5) for x,y in zip(gx.ravel(),gy.ravel())]).reshape(sh)
    soft=np.array([noise.fractal(Vector((x*.004,y*.004,seed)),1.,2.,3) for x,y in zip(gx.ravel(),gy.ravel())]).reshape(sh)
    out=np.clip(-d/band,0,1.6);h=-.05*np.clip(out,0,1)**.8-drop*np.clip(out-.72,0,1)**1.3
    h+=lump*(relief+.016*np.clip(out*3,0,1))+soft*relief*1.6
    dep=(depth(gx,gy) if callable(depth) else depth)-h
    V=np.stack([np.stack(cam.loc(x,y,1.)) for x,y in ((0,0),(W,HH))])
    ux=(V[1,0]-V[0,0])/W;uy=(V[1,1]-V[0,1])/HH
    P=np.stack(((V[0,0]+ux*gx)*dep,(V[0,1]+uy*gy)*dep,-dep),-1).reshape(-1,3);M=np.array(cam.m);P=P@M[:3,:3].T+M[:3,3]
    keep=(out<1.55);r,c=sh;idx=np.arange(r*c).reshape(sh)
    ok=keep[:-1,:-1]&keep[1:,:-1]&keep[:-1,1:]&keep[1:,1:]
    Q=np.stack((idx[1:,:-1],idx[1:,1:],idx[:-1,1:],idx[:-1,:-1]),-1)[ok]
    o=mesh(s,col,name,P,Q,mat);at=o.data.attributes.new('broken','FLOAT','POINT')
    X,Y=gx-1205.,gy-440.;U=X*.8+Y*.6;Vv=-X*.6+Y*.8
    if len(o.data.vertices)==r*c:o.data.attributes.new('soot','FLOAT','POINT').data.foreach_set('value',np.exp(-((U/190.)**2+(Vv/150.)**2)**1.4).astype(np.float32).ravel());at=o.data.attributes['broken']
    if len(o.data.vertices)==r*c:at.data.foreach_set('value',np.clip(out*5+broken,0,1).astype(np.float32).ravel())
    return o
def string(s,col,name,pts,rad,mat,cyclic=False):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=2;cu.materials.append(mat)
    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,q in zip(sp.points,pts):p.co=(*q,1)
    o=bpy.data.objects.new(name,cu);col.objects.link(o);return o
def hairs(s,col,name,w,nor,pick,comb,mat,count,length,rng):
    idx=np.flatnonzero(pick);sel=rng.choice(idx,count);K=5
    hc=bpy.data.hair_curves.new(name);hc.add_curves([K]*count)
    L=length*rng.uniform(.45,1.25,count)[:,None];c=np.array(comb)+rng.normal(0,.35,(count,3));t=np.linspace(0,1,K)
    pts=np.stack([w[sel]+nor[sel]*(L*(.62*u-.16*u*u))+c*L*(.35*u+.5*u*u) for u in t],1)
    hc.position_data.foreach_set('vector',pts.astype(np.float32).ravel())
    ra=hc.attributes.get('radius') or hc.attributes.new('radius','FLOAT','POINT')
    ra.data.foreach_set('value',np.tile(.00026*(1-.8*t),count).astype(np.float32))
    hc.materials.append(mat);o=bpy.data.objects.new(name,hc);col.objects.link(o);return o
def lamp(s,col,cam,name,p,t,size,power,color,a,b,spread=120.):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.color=color;l.shape='RECTANGLE';l.size=size;l.size_y=size*.6;l.spread=math.radians(spread)
    o=bpy.data.objects.new(name,l);col.objects.link(o);P=cam.world(*p);T=cam.world(*t);o.location=P;o.rotation_euler=(T-P).to_track_quat('-Z','Y').to_euler();appearance(o,a,b);return o
K=.05
FORM={63:([(-420,520,1.56,330,180,560,1.55,322,K),(180,560,1.55,322,470,600,1.50,262,.07),
  (520,560,1.54,215,820,395,1.53,172,.06),(790,600,1.53,186,880,430,1.53,118,.06),
  (470,420,1.485,98,700,265,1.45,84,.045),(700,265,1.45,84,925,130,1.45,76,.05),
  (500,350,1.53,62,800,143,1.50,60,.018),(480,345,1.55,52,722,166,1.53,46,.012),(480,350,1.57,42,676,172,1.56,30,.02),
  (930,140,1.45,76,1002,70,1.45,58,.03),(1002,70,1.45,58,1082,84,1.47,50,.02),(935,200,1.48,78,1072,100,1.48,42,.04),(915,300,1.51,92,975,170,1.49,52,.04)],
  (-240,1260,-60,900,1.12,1.95),[(985,75,1.45,1,-.5,95,.0085,.0016),(800,250,1.44,1,-.3,170,.013,.0011),(930,150,1.42,1,-.6,120,.011,.0013)]),
 65:([(-460,680,1.46,325,60,680,1.45,330,K),(60,680,1.45,330,330,580,1.44,262,.07),
  (-320,490,1.31,110,170,425,1.33,92,.05),(170,425,1.33,92,300,425,1.39,90,.05),
  (150,540,1.37,120,430,500,1.41,120,.06),
  (330,560,1.46,235,590,330,1.44,150,.06),(480,620,1.46,212,630,470,1.45,122,.07),
  (270,430,1.405,98,500,275,1.385,84,.045),(500,275,1.385,84,700,120,1.385,84,.05),
  (250,360,1.45,75,520,215,1.43,56,.018),
  (690,130,1.385,86,762,72,1.385,68,.03),(762,72,1.385,68,885,62,1.385,60,.025),(885,62,1.385,60,957,80,1.40,46,.025),(640,300,1.43,112,760,140,1.41,82,.05)],
  (-240,1160,-80,900,1.05,1.85),[(745,75,1.385,1,-.15,110,.0085,.0018),(650,190,1.36,1,-.7,150,.011,.0016),(420,320,1.35,1,-.6,200,.012,.0010)])}
def apply(s,ctx):
    if ctx['take']!='Pressure' or s.get('cc_pressure'):return {}
    rng=np.random.default_rng(63);random.seed(63);ret={}
    col=bpy.data.collections.new('CC   /   Pressure');s.collection.children.link(col)
    MS=material('CC / hide of the hand',skin);MC=material('CC / broken plaster stone',stone)
    MU=material('CC / skin in shadow',plain((.010,.013,.008),.8,.15));MW=material('CC / spent web',plain((.42,.45,.43),.6));MH=material('CC / arm down',plain((.012,.013,.009),.55));MT=material('CC / raw timber',plain((.10,.07,.045),.85))
    hulk=s.objects['RIG • Hulk'];sp=s.objects['RIG • Spider-Man']
    kids=[o for o in s.objects if o.parent==hulk or (o.find_armature()==hulk)]
    dais=[o for o in s.objects if o.type=='MESH' and any(k in o.name for k in ('contact layer','chipped rim','granular bedding','trim scrap','cut glass','slab core')) and ('Dais' in o.name or 'Spall' in o.name)]
    # take the plane of the original contact layer
    a63,b63=SHOTS[62]['start'],SHOTS[62]['end'];a65,b65=SHOTS[64]['start'],SHOTS[64]['end']
    s.frame_set(2977);bpy.context.view_layer.update();cam=Cam(s)
    lay=next(o for o in dais if 'contact layer' in o.name);bv=BVHTree.FromObject(lay,bpy.context.evaluated_depsgraph_get());inv=lay.matrix_world.inverted()
    pts=[]
    o0=cam.m.translation
    for x in range(700,1560,70):
        for y in range(20,650,70):
            dr=(cam.world(x,y,1.)-o0);h=bv.ray_cast(inv@o0,(inv.to_3x3()@dr).normalized())
            if h[0] is not None:pts.append((x,y,-(cam.m.inverted()@(lay.matrix_world@h[0])).z))
    A=np.array(pts);co=np.linalg.lstsq(np.c_[A[:,0],A[:,1],np.ones(len(A))],1/A[:,2],rcond=None)[0]
    plane=lambda x,y,e=0.:1/(co[0]*x+co[1]*y+co[2])-e
    ret['plane']=[float(plane(700,300)),float(plane(1500,300)),len(A)]
    S=[slab(s,col,cam,'CC / slab',[(660,260),(675,135),(740,75),(830,20),(900,-60),(1190,-60),(1235,10),(1325,70),(1420,140),(1530,215),(1720,380),(1850,1050),(560,1050)],lambda x,y:plane(x,y,.006),MC),
       slab(s,col,cam,'CC / loose block',[(215,240),(262,128),(345,62),(432,16),(515,38),(572,72),(556,128),(600,170),(560,330),(300,330)],lambda x,y:plane(x,y,-.05)+(y-150)*.00012,MC,band=24.,relief=.0025,broken=.35,seed=7.),
       slab(s,col,cam,'CC / corner block',[(-260,-160),(205,-160),(222,-20),(212,46),(120,72),(10,122),(-260,190)],lambda x,y:plane(x,y,-.07),MC,band=26.,relief=.006,broken=1.,seed=13.)]
    # shards of dirty window glass on the slab
    GL=material('CC / dusty shard',lambda nt,b:(plain((.42,.47,.45),.22,.6)(nt,b),b.inputs.__getitem__('Alpha').__setattr__('default_value',.17)))
    for cx,cy,r,q in ((1345,215,34,.3),(1500,315,62,1.1),(1420,255,30,2.),(1545,430,44,.6)):
        poly=[cam.world(cx+r*math.cos(q+i*1.25+rng.uniform(-.3,.3))*rng.uniform(.7,1.2),cy+r*math.sin(q+i*1.25)*rng.uniform(.7,1.2),plane(cx,cy,.016)) for i in range(5)]
        n=cam.m.to_3x3()@Vector((0,0,.0035));o=mesh(s,col,'CC / shard',poly+[p-n for p in poly],[list(range(5))]+[[i,(i+1)%5,5+(i+1)%5,5+i] for i in range(5)],GL,False);S.append(o)
    p0,p1=cam.world(215,70,1.86),cam.world(560,-70,1.86)
    me=bpy.data.meshes.new('CC / timber');vv=[];ax=(p1-p0).normalized();si=ax.cross(cam.m.to_3x3()@Vector((0,0,1)));zz=cam.m.to_3x3()@Vector((0,0,1))
    for e in (0,1):
        for u in range(9):
            for t in (0,1):
                j=rng.uniform(-.018,.018);vv.append((p0 if e==0 else p1)+ax*j+si*(u/8-.5)*.062+zz*(t*.04+.003*math.sin(u*2.2)))
    F=[[i*2+1,i*2+3,18+i*2+3,18+i*2+1] for i in range(8)]+[[i*2,i*2+2,i*2+3,i*2+1] for i in range(8)]+[[0,1,19,18],[16,17,35,34]]
    S.append(mesh(s,col,'CC / timber',vv,F,MT,False))
    for o in S:
        for x in (o,):
            x.hide_render=True;x.hide_viewport=True
            for f,h in ((a63-1,True),(a63,False),(b63+1,True),(a65,False),(b65+1,True)):
                x.hide_render=x.hide_viewport=h;x.keyframe_insert('hide_render',frame=f);x.keyframe_insert('hide_viewport',frame=f)
            for p in ('hide_render','hide_viewport'):
                for fc in curves(x,p):
                    for k in fc.keyframe_points:k.interpolation='CONSTANT'
    for n,hero,a,b in ((63,2977,a63,b63),(65,3076,a65,b65)):
        s.frame_set(hero);bpy.context.view_layer.update();cam=Cam(s);parts,box,cre=FORM[n]
        o,P,w,nor=hand(s,col,cam,'CC / %d hand and forearm'%n,parts,box,cre,MS)
        px=(P[:,0]/-P[:,2]/cam.k+.5-cam.sx)*W;py=HH*.5-(P[:,1]/-P[:,2]/cam.k-cam.sy)*W
        M=np.array(cam.m);up=nor@M[:3,1];zc=nor@M[:3,2]
        left=(px<520) if n==63 else (px<330)
        e0,e1=(120,600) if n==63 else (-40,430);u=np.clip((px-e0)/(e1-e0),0,1);u=u*u*(3-2*u)
        o.data.attributes.new('fold','FLOAT','POINT').data.foreach_set('value',((.075 if n==63 else .26)*(1-u)+1.3*u).astype(np.float32))
        hr=hairs(s,col,'CC / %d arm hair'%n,w,nor,left&(up>.45)&(zc>-.45)&(zc<.32)&(px>-60),M[:3,0]*-.6+M[:3,1]*.25,MH,1700,.015 if n==63 else .019,rng)
        h2=hairs(s,col,'CC / %d short down'%n,w,nor,(zc>.1)&(px>-40),M[:3,0]*.7-M[:3,1]*.3,MH,2600,.0045,rng)
        ex=[o,hr,h2]
        if n==63:
            bv=BVHTree.FromPolygons([Vector(v) for v in w],[tuple(p.vertices) for p in o.data.polygons]);line=[]
            way=[(-30,150),(0,158),(38,180),(62,202),(84,240),(104,280),(131,340),(136,375),(150,415),(155,470),(152,520),(155,570),(138,620),(122,670),(118,720)]
            for i in range(len(way)-1):
                for t in (0,.25,.5,.75):
                    x=way[i][0]*(1-t)+way[i+1][0]*t+rng.uniform(-1.2,1.2);y=way[i][1]*(1-t)+way[i+1][1]*t
                    e=cam.m.translation;h=bv.ray_cast(e,(cam.world(x,y,1.)-e).normalized())
                    if h[0] is not None:line.append(h[0]+(e-h[0]).normalized()*.0022)
            ex.append(string(s,col,'CC / strand over the forearm',line,.0010,MW))
        for q in ex:follow(s,q,hulk,'Hand.L',a,b,hero);appearance(q,a,b)
        s.frame_set(hero)
        def link(l,obs):
            c=bpy.data.collections.new(l.name+' / receivers')
            for x in obs:c.objects.link(x)
            l.light_linking.receiver_collection=c
        flesh=[q for q in ex if q.type!='CURVE'];kit=[x for x in s.objects if x.parent==sp and x.type=='MESH']
        if n==63:
            l=lamp(s,col,cam,'CC 63 / open sky key',(520,-900,1.38),(800,260,1.46),.5,30.,(.93,1.,.90),a,b);link(l,flesh+[k for k in kit if any(w in k.name for w in ('Glove','gloves','Mask','Eyes'))])
            l=lamp(s,col,cam,'CC 63 / slab',(700,-850,1.0),(1330,250,1.8),.3,15.,(1.,.95,.85),a,b);link(l,S)
            l=lamp(s,col,cam,'CC 63 / loose block',(330,-420,1.1),(410,170,1.85),.3,3.2,(.9,.97,1.),a,b);link(l,S[1:3]+S[-1:])
        else:
            l=lamp(s,col,cam,'CC 65 / open sky key',(420,-900,1.29),(640,200,1.38),.45,22.,(.93,1.,.90),a,b);link(l,flesh+[k for k in kit if any(w in k.name for w in ('Glove','gloves','Mask','Eyes'))])
            l=lamp(s,col,cam,'CC 65 / slab',(600,-850,.95),(1300,250,1.72),.3,11.,(1.,.95,.85),a,b);link(l,S)
    # 64: bent bars and torn mesh over the wreck at right
    a64,b64=SHOTS[63]['start'],SHOTS[63]['end'];s.frame_set(3025);bpy.context.view_layer.update();cam=Cam(s)
    MI=material('CC / bent iron',plain((.035,.031,.027),.5,.5));MR=material('CC / rusted tie',plain((.085,.045,.024),.7))
    bars=[]
    def bend(p,k,seed):
        q=Vector((p[0]*.004+seed,p[1]*.004,p[2]*2.+seed));return (p[0]+k*noise.noise(q),p[1]+k*noise.noise(q+Vector((9,3,1))),p[2]+.16*noise.noise(q+Vector((2,8,5))))
    for i in range(10):      # torn mesh, wires running across
        bars.append(([bend((930+x*62+i*9,672-i*30-x*9-26*math.sin(x*.5),2.62+.03*i),58,1.3) for x in range(12)],.0032,MI))
    for i in range(12):
        bars.append(([bend((925+i*56,700-y*36-i*7,2.62+.035*y),58,1.3) for y in range(9)],.0032,MI))
    for i in range(22):      # loose bars that whip out of the pile
        x=rng.uniform(960,1560);y=rng.uniform(470,690);an=rng.uniform(-2.7,-.5);d=rng.uniform(2.45,3.1);ln=[];tw=rng.uniform(-.34,.34)
        for j in range(16):
            ln.append((x,y,d));x+=23*math.cos(an);y+=23*math.sin(an);an+=tw*.6+rng.normal(0,.11);d+=rng.normal(0,.012)
            if y<300:an+=.45
        bars.append((ln,rng.uniform(.0035,.0065),MR if i%4==0 else MI))
    for i,(ln,ra,mt) in enumerate(bars):
        o=string(s,col,'CC / 64 bar %02d'%i,[cam.world(*p) for p in ln],ra,mt);o.data.splines[0].type='NURBS';o.data.splines[0].use_endpoint_u=True;o.data.splines[0].order_u=4;o.data.resolution_u=4;appearance(o,a64,b64)
    # the earlier lamps become fill on these two shots only
    keep=[]
    for hero,a,b,f in ((2977,a63,b63,.24),(3076,a65,b65,.20)):
        s.frame_set(hero)
        live=[o for o in s.objects if o.type=='LIGHT' and not o.hide_render and not o.name.startswith('CC ')]
        vals=[]
        for g in (a-1,a,hero,b,b+1):
            s.frame_set(g);vals.append([o.data.energy for o in live])
        for i,o in enumerate(live):
            d=o.data
            for fc in curves(d,'energy'):
                for k in reversed([k for k in fc.keyframe_points if a<=k.co.x<=b]):fc.keyframe_points.remove(k)
            for g,v in ((a-1,vals[0][i]),(a-.5,vals[2][i]*f),(a,vals[2][i]*f),(b,vals[2][i]*f),(b+.5,vals[4][i])):d.energy=v;d.keyframe_insert('energy',frame=g)
            for fc in curves(d,'energy'):
                for k in fc.keyframe_points:
                    if a-1<=k.co.x<=b+.6:k.interpolation='CONSTANT'
        keep.append(len(live))
    ret['fill']=keep
    # flat glove on the back of the hand in 63, supporting arm stays at the jaw
    names=[b.name for b in sp.pose.bones];fing=[n for n in names if n.endswith('.R') and any(k in n for k in ('Index','Middle','Ring','Little','Thumb'))]
    armL=[n for n in names if n.endswith('.L') and any(k in n for k in ('Clav','Shoulder','Arm','arm','Hand','Index','Middle','Ring','Little','Thumb'))]
    s.frame_set(3076);open_={n:sp.pose.bones[n].rotation_quaternion.copy() for n in fing}
    s.frame_set(2977);jaw={n:sp.pose.bones[n].rotation_quaternion.copy() for n in armL};wrist={};fore={}
    s.frame_set(2977)
    for n in fing:
        q=sp.pose.bones[n].rotation_quaternion.copy();u=open_[n]
        if u.dot(q)<0:q.negate()
        open_[n]=u.slerp(q,.42)
    for f in range(a63,b63+1):
        s.frame_set(f);bpy.context.view_layer.update();pb=sp.pose.bones['Hand.R'];m=sp.matrix_world@pb.matrix;h=m.translation.copy()
        ax=s.camera.matrix_world.to_3x3()@Vector((0,0,1))
        m2=Matrix.Translation(h)@Matrix.Rotation(math.radians(-21),4,ax)@Matrix.Translation(-h)@m
        loc=sp.convert_space(pose_bone=pb,matrix=sp.matrix_world.inverted()@m2,from_space='POSE',to_space='LOCAL');wrist[f]=loc.to_quaternion()
        fb=sp.pose.bones['Forearm.R'];m=sp.matrix_world@fb.matrix;h=m.translation.copy();m2=Matrix.Translation(h)@Matrix.Rotation(math.radians(4),4,ax)@Matrix.Translation(-h)@m
        fore[f]=sp.convert_space(pose_bone=fb,matrix=sp.matrix_world.inverted()@m2,from_space='POSE',to_space='LOCAL').to_quaternion()
    def rot(n,seq):
        p='pose.bones["%s"].rotation_quaternion'%n
        for fc in curves(sp,p):
            for k in reversed([k for k in fc.keyframe_points if a63<=k.co.x<=b63]):fc.keyframe_points.remove(k)
        edge=[]
        for f in (a63-1,b63+1):s.frame_set(f);edge.append(sp.pose.bones[n].rotation_quaternion.copy())
        seq=[(a63-.51,edge[0]),(a63-.5,seq[0][1]),*seq,(b63+.5,seq[-1][1]),(b63+.51,edge[1])];last=None
        for f,q in seq:
            q=q.copy()
            if last and last.dot(q)<0:q.negate()
            last=q;sp.pose.bones[n].rotation_quaternion=q;sp.pose.bones[n].keyframe_insert('rotation_quaternion',frame=f)
        for fc in curves(sp,p):
            for k in fc.keyframe_points:
                if a63-1<k.co.x<b63+1:k.interpolation='LINEAR'
    s.frame_set(2977)
    for n in fing:rot(n,[(a63,open_[n]),(b63,open_[n])])
    late={}
    rot('Hand.R',sorted(wrist.items()));rot('Forearm.R',sorted(fore.items()))
    seq={n:[] for n in armL}
    for f in list(range(a63,2978)):
        s.frame_set(f)
        for n in armL:seq[n].append((f,sp.pose.bones[n].rotation_quaternion.copy()))
    for n in armL:rot(n,seq[n]+[(b63,jaw[n])])
    for a,b in ((a63,b63),(a65,b65)):holdhide(s,kids+dais,a,b)
    s['cc_pressure']='1';s.frame_set(ctx['start']);bpy.context.view_layer.update()
    ret['kids']=len(kids);print('AUDIT',ret,armL);return ret
