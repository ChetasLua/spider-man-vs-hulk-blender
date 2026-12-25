"""Dimensional receiving performer. Muscular back, ears, cranial dome, locks and restraint."""
from stage import *
def gaussian(x):return np.exp(-np.minimum(80.,np.square(x)))
def soft01(x):v=np.clip(x,.0,1.);return v*v*(3.-2*v)
def width(y):
    return .465-.136*gaussian((y+.443)/.216)-.31*soft01((y-.069)/.112)+.024*gaussian((y-.012)/.116)
def relief(x,y):
    u=np.abs(x);side=np.sign(x)
    z=.0127*gaussian((u-.074-.17*y)/.047)*gaussian((y-.05)/.248)
    # Descending fibres of the trapezius and infraspinatus.
    z+=.0196*gaussian((u-.138+.34*y)/.043)*gaussian((y+.022)/.158)
    z-=.0086*gaussian((u-.11+.39*y)/.017)*gaussian((y+.023)/.187)
    z+=.0116*gaussian((u-.204)/.071)*gaussian((y+.049-.18*x)/.175)
    z+=.0421*gaussian((u-.339)/.13)*gaussian((y-.024+.039*side)/.139)
    z-=.0267*gaussian((u-.244)/.031)*gaussian((y-.047)/.128)
    z+=.0039*gaussian(x/.0082)*np.sin(168*y+.72)*soft01((-y-.012)/.047)
    z+=.018*gaussian((y-.168)/.082)*gaussian((x-.016)/.094)
    z-=.0489*gaussian((y+.347)/.144)
    z+=.0013*np.sin(71.*x+15*y)*np.sin(85.*y+18.*x)+.00087*np.sin(161.*x+191.*y)*np.sin(133.*y)
    return z
LEVEL=float(relief(.0,.0))
def height(x,y):
    d=np.maximum(width(y),.001)
    a=np.sqrt(np.clip(1.-np.square(x/d),.0,1.))
    return -.163+(relief(x,y)-LEVEL+.163)*a
def surf(x,y):return float(height(float(x),float(y)))
def normal(x,y):
    e=.002
    return unit(((surf(x-e,y)-surf(x+e,y))/(2*e),(surf(x,y-e)-surf(x,y+e))/(2*e),1.))
def packed(name):
    pic=bpy.data.images.load(str(ROOT/'reference'/name),check_existing=True)
    pic.pack();pic.filepath='//reference/'+name
    return pic
def tissue():
    skin=mat('Hulk | Striated skin',(.091,.116,.063),.0,.416,1.142,.000271,1231.,.032)
    t=skin.node_tree;n=t.nodes;w=t.links.new
    def N(k,x,y):
        p=n.new('ShaderNode'+k);p.location=(x,y);return p
    tc=next(q for q in n if q.type=='TEX_COORD')
    base=n.get('Principled BSDF')
    pos=N('VectorMath',-2264,-701);pos.operation='MULTIPLY';pos.inputs[1].default_value=(5.972,5.104,4.77)
    w(tc.outputs['Object'],pos.inputs[0])
    grain=N('TexImage',-1932,-693);grain.image=packed('Follicles.png');grain.image.colorspace_settings.name='Non-Color'
    grain.extension='REPEAT';grain.projection='BOX';grain.projection_blend=.713
    w(pos.outputs[0],grain.inputs[0])
    contrast=N('MapRange',-1681,-711)
    contrast.inputs[1].default_value=.041;contrast.inputs[2].default_value=.951
    contrast.inputs[3].default_value=.223;contrast.inputs[4].default_value=2.153
    w(grain.outputs[0],contrast.inputs[0])
    color=N('MixRGB',-655,497);color.blend_type='MULTIPLY';color.inputs[0].default_value=.891
    w(base.inputs['Base Color'].links[0].from_socket,color.inputs[1]);w(contrast.outputs[0],color.inputs[2]);w(color.outputs[0],base.inputs['Base Color'])
    b=N('Bump',-301,-496);b.inputs['Distance'].default_value=.000296;b.inputs['Strength'].default_value=.51
    w(base.inputs['Normal'].links[0].from_socket,b.inputs['Normal']);w(grain.outputs['Color'],b.inputs['Height']);w(b.outputs[0],base.inputs['Normal'])
    return skin
def back(sc,c,times,skin):
    # A closed torso section. Only its scapulae and dorsal wall fill this POV lens.
    a=np.linspace(0,2*pi,324,endpoint=False);h=np.linspace(-.456,.259,227)
    a,y=np.meshgrid(a,h)
    w=width(y);x=w*np.sin(a);co=np.cos(a)
    z=-.163+np.where(co>=0,(relief(x,y)-LEVEL+.163)*co,(.162+.048*np.sin(8*y))*co)
    v=np.stack((x,y,z),axis=-1)
    b=mesh(c,'Hulk | Shoulder girdle • receiving surface',v,rings(len(h),324),skin)
    b['Surface']='C7 registration is the origin. Model dimensions in m.'
    # Keep the contact itself stationary; animate lower ribs, traps and rhomboids.
    b.shape_key_add(name='Basis')
    breath=b.shape_key_add(name='Brace | Shoulder set')
    dv=v.copy()
    dv[...,2]+=.0123*gaussian((np.abs(x)-.239)/.112)*gaussian((y-.041)/.219)*np.maximum(co,0.)
    dv[...,1]+=.0096*gaussian((np.abs(x)-.326)/.136)
    breath.data.foreach_set('co',dv.astype('f').ravel())
    for f in times:
        breath.value=.45+.351*sin(.29*f)+.159*sin(.77*f)
        breath.keyframe_insert(data_path='value',frame=f)
    exposure=1939 if times==S39 else 2018
    q=VIEWS[exposure]
    # Bake a single sparse UV sample only into visible muscle, away from the gloved fingers.
    u=np.einsum('ij,kj->ki',np.asarray(q.rot.transposed()),v.reshape(-1,3)-np.asarray(q.eye))
    d=np.maximum(-u[:,2],.001)
    ix=480.+q.fx*u[:,0]/d;iy=270.-q.fx*u[:,1]/d
    uv=np.stack([(ix-135.)/695.,(465.-iy)/380.],axis=1)
    idx=np.empty(len(b.data.loops),dtype=np.int32);b.data.loops.foreach_get('vertex_index',idx)
    layer=b.data.uv_layers.new(name='Muscle | '+str(exposure),do_init=False);layer.data.foreach_set('uv',uv[idx].astype('f').ravel())
    local=skin.copy();local.name='Hulk | Back • fitted '+str(exposure);b.data.materials[0]=local
    t=local.node_tree;n=t.nodes;w=t.links.new
    bs=n.get('Principled BSDF')
    chart=n.new('ShaderNodeUVMap');chart.uv_map=layer.name;chart.location=(-1351,897)
    pic=n.new('ShaderNodeTexImage');pic.location=(-1162,933);pic.image=packed('Back%d.png'%exposure);pic.extension='CLIP'
    w(chart.outputs[0],pic.inputs[0])
    # Physical shading remains active. The sample tints albedo instead of replacing shadows.
    level=n.new('ShaderNodeMath');level.operation='MULTIPLY';level.inputs[1].default_value=.635;level.location=(-824,923)
    w(pic.outputs['Alpha'],level.inputs[0])
    boost=n.new('ShaderNodeVectorMath');boost.operation='SCALE';boost.inputs[3].default_value=1.629;boost.location=(-841,673);w(pic.outputs[0],boost.inputs[0])
    mix=n.new('ShaderNodeMixRGB');mix.location=(-368,747)
    w(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);w(boost.outputs[0],mix.inputs[2]);w(level.outputs[0],mix.inputs[0]);w(mix.outputs[0],bs.inputs['Base Color'])
    b['pigment']=.635;b.id_properties_ui('pigment').update(min=0.,max=1.,description='Blend fixed local albedo registration over physically lit pores')
    dr=level.inputs[1].driver_add('default_value').driver;dr.type='AVERAGE'
    var=dr.variables.new();var.type='SINGLE_PROP';var.targets[0].id=b;var.targets[0].data_path='["pigment"]'
    # Strands span the lower shoulder. Two edge strands and a finer twisted core.
    fiber=mat('Web | Fibrous binder',(.571,.593,.496),.046,.53,.423,.000063,1717.)
    pts=[];faces=[]
    for j in range(7):
        x=np.linspace(-.337,.336,118);y=-.126+.127*x+.0061*np.sin(16.*x+.1)+.0014*np.sin(j+153*x)
        z=height(x,y)+.003+.0011*np.cos(j+153*x)
        tube=sweep(np.stack([x,y,z],axis=1),.000571 if j==1 else .000289,5)
        faces.extend(tuple(p+len(pts) for p in face) for face in rings(len(x),5));pts.extend(tube.reshape(-1,3))
    mesh(c,'Silk | Fall restraint',pts,faces,fiber)
    return b
def occiput(sc,c,times,skin):
    center=V((.0,.226,-.014))
    ctrl=ob(c,'HEAD | Nuchal swing')
    for f in times:
        tx(ctrl,f,center+V((.0081*sin(f*.427),.0051*cos(f*.271),.0037*sin(f*.312))),R(5.71*sin(f*.152),4.69*sin(f*.188),6.211*cos(f*.312)))
    linear(ctrl)
    hair=mat('Hulk | Ash dark locks',(.007,.009,.013),.043,.539,.93,.000247,2134.)
    coal=mat('Hulk | Root cover',(.004,.009,.012),.01,.688,1.08,.000374,1871.)
    light=mat('Hulk | Silvered tips',(.031,.043,.059),.061,.581,.71,.000146,1047.)
    # Anatomical dome from the nape to the crown.
    def shell(a,p,pad=0.):
        sine=np.sin(p)
        u=np.sin(a)*sine
        v=-np.cos(p)
        w=np.cos(a)*sine
        return np.stack([(0.138+pad)*u,(.139+pad)*v,(.126+pad)*w+.01+.018*v],axis=-1)
    a,p=np.meshgrid(np.linspace(0.,2*pi,136,endpoint=False),np.linspace(.023,pi-.023,81))
    mesh(c,'Hulk | Occiput',shell(a,p),rings(81,136,True),skin,ctrl)
    a,t=np.meshgrid(np.linspace(0.,2*pi,141,endpoint=False),np.linspace(0.,1.,66))
    pmin=.321+.364*(1.-np.cos(a))+.133*np.sin(a*4.4)
    p=pmin+t*(pi-.03-pmin)
    mesh(c,'Groom | Root volume',shell(a,p,.009+.0013*np.cos(a*19+p*4.)),rings(66,141,True),coal,ctrl)
    for s in [-1,1]:
        a,u=np.meshgrid(np.linspace(0.,2*pi,52,endpoint=False),np.linspace(.02,pi-.02,36))
        r=.0198+.0064*np.sin(2.61*u)
        v=np.stack([s*(.137+r*np.sin(u)*np.sin(a)),.0361*np.cos(u)-.031,.0461*np.sin(u)*np.cos(a)-.013],axis=-1)
        mesh(c,'Hulk | Auricle '+('R' if s>0 else 'L'),v,rings(36,52,flip=s<0),skin,ctrl)
    rng=np.random.default_rng(78819)
    # Sweep tapered, clumped locks over the back of the head. 75% of the groom favours the camera.
    for name,count,thick,material in [('Locks',431,.0061,hair),('Veils',447,.00149,hair),('Frost',99,.000583,light)]:
        n,m=count,9
        t=np.linspace(.0,1.,m)[None,:]
        a0=rng.uniform(-1.827,1.827,(n,1))
        tip=.297+.302*(1.-np.cos(a0))+.112*np.sin(a0*4.171)+rng.uniform(-.136,.124,(n,1))
        target=tip+1.217*rng.uniform(0.,1.,(n,1))**1.573
        p=target+rng.uniform(.346,.641,(n,1))*(1.-t)
        a=a0+.146*t*np.sin(p*4.91+1.4)+.038*np.sin(t*9.71+a0*11.33)
        pad=.0091+.0147*np.sin(t*2.536)+.0045*np.cos(t*8.+a0*7.91)+.0009*np.sin(t*19.4+a0)
        if name=='Frost':pad+=.005
        paths=shell(a,p,pad)
        paths[...,1]-=.0156*t**2;paths[...,2]+=.007*t
        radius=rng.uniform(.67,1.389,(n,1))*thick*(1.-t**1.631*.987)
        # Local frame carried by discrete tangents.
        def norm(x):return x/np.maximum(1e-9,np.linalg.norm(x,axis=-1,keepdims=True))
        d=norm(np.gradient(paths,axis=1));side=norm(np.cross(d,np.asarray([0.,0.,1.])))
        up=np.cross(d,side)
        arc=np.arange(5)*2*pi/5
        vs=paths[:,:,None]+radius[...,None,None]*(np.cos(arc)[None,None,:,None]*side[:,:,None]+.667*np.sin(arc)[None,None,:,None]*up[:,:,None])
        pattern=rings(m,5);faces=[tuple(k+m*5*i for k in p) for i in range(n) for p in pattern]
        mesh(c,'Groom | '+name,vs,faces,material,ctrl)
def suite(sc,times):
    c=coll(sc,'01   /   Hulk • back and nape')
    dermis=tissue();actor=back(sc,c,times,dermis);occiput(sc,c,times,dermis)
    walls=coll(sc,'05   /   Tower • corner')
    outer=mat('Penthouse | Peened slate',(.094,.118,.128),.102,.625,1.276,.0018,186.)
    chalk=mat('Penthouse | Worn sill',(.337,.369,.349),.083,.626,.741,.00037,476.)
    cool=mat('Penthouse | Cast mullion',(.031,.047,.068),.551,.381,.466,.00016,813.)
    board(walls,'Return | floor',(.0,.12,-.682),(4.7,3.67,.242),outer)
    for j in range(7):
        board(walls,'Return | awning tile '+str(j),(-1.47+.478*j,.622,-.203),(.468,.075,1.231),outer,bev=.0071)
    for j in range(3):
        board(walls,'Return | sill '+str(j),(.0,.531,-.384+.081*j),(3.66,.087,.042),chalk if j==1 else cool,bev=.0024)
    for j in (-1,1):
        for t in range(5):
            board(walls,'Mullion | '+str(j)+' '+str(t),(j*(.415+.132*t),.571,-.216),(.019,.031,1.11),cool)
    light=coll(sc,'06   /   Open light')
    w=bpy.data.worlds.new('Atrium | Reflected blue');w.use_nodes=True;sc.world=w
    w.node_tree.nodes['Background'].inputs[0].default_value=(.153,.233,.266,1.)
    w.node_tree.nodes['Background'].inputs[1].default_value=.147
    lamp(light,'Key | skylight',(.486,.231,.511),(.031,0.,0.),6.913,.557,(.779,.896,.979),.414)
    lamp(light,'Wash | reflected plaster',(-.294,-.439,.414),(.0,.025,.0),1.216,.719,(.619,.733,.829),.578)
    lamp(light,'Kicker | tungsten',(.472,-.193,.149),(.0,.091,.0),.603,.23,(1.,.793,.562),.489)
    lamp(light,'Gate | inverted spill',(-.386,.386,.163),(.0,.16,.0),1.211,.371,(.574,.699,.863),.82)
    return actor

