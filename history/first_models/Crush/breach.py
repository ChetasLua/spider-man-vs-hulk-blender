"""Contact paths and burst filaments. Every luminous object is native, keyable geometry."""
from cue import *
from tendon import PATH,RADIUS
import forge as g
# The close camera follows four separate catch points on the phalanges and the three pistons.
CLOSE=[
 [(373,76,.566),(432,46,.461),(497,19,.418),(558,14,.412),(612,62,.441)],
 [(557,137,.435),(581,175,.428),(607,203,.435),(598,253,.476),(572,291,.541)],
 [(418,104,.49),(443,139,.463),(432,188,.439),(477,211,.422),(494,249,.413)],
 [(425,253,.476),(414,291,.43),(476,316,.398),(531,329,.377)],
 [(410,79,.45),(367,41,.426),(281,12,.398),(222,44,.407),(189,86,.449)],
 [(289,208,.422),(325,182,.389),(354,217,.4),(379,257,.447),(394,296,.463)],
 [(294,255,.444),(271,289,.415),(222,279,.403),(201,329,.45),(248,368,.473)],
 [(21,46,.595),(57,80,.513),(111,87,.453),(145,137,.442),(167,173,.446)],
 [(168,234,.447),(94,211,.456),(58,184,.478),(16,205,.513),(-12,268,.571)],
 [(34,225,.52),(61,279,.461),(33,313,.427),(68,363,.432),(108,396,.454)],
 [(172,334,.45),(146,395,.43),(190,448,.417),(269,451,.419),(297,416,.479)],
 [(267,324,.522),(311,267,.447),(354,246,.44),(401,218,.448),(444,177,.462)]]
WIDE=[
 [(-90,-4,-.045),(-87,-75,-.028),(-46,-110,-.03),(6,-111,-.081),(42,-77,-.074)],
 [(2,-98,-.09),(18,-131,-.074),(68,-124,-.032),(82,-91,-.044),(94,-56,-.035)],
 [(20,-95,-.041),(49,-67,-.083),(40,-22,-.097),(13,4,-.108),(-22,13,-.096)],
 [(55,-66,-.044),(88,-67,-.057),(113,-46,-.034),(92,-22,-.052),(58,-12,-.104)],
 [(-76,-39,-.041),(-103,-31,-.08),(-111,24,-.062),(-78,62,-.052),(-59,82,.016)],
 [(-78,35,-.083),(-55,103,-.034),(-13,116,-.06),(2,83,-.091),(33,76,-.025)],
 [(47,67,-.043),(65,44,-.082),(95,48,-.062),(90,77,-.042),(65,91,.025)],
 [(87,26,.001),(108,6,-.024),(86,-16,-.092),(46,-16,-.11),(32,5,-.09)],
 [(-104,-12,.001),(-145,6.,-.027),(-151,55,.008),(-125,87,.017),(-81,93,.035)],
 [(-43,-31,-.123),(-44,-63,-.092),(-12,-78,-.108),(11,-61,-.081),(27,-44,-.092)],
 [(-56,48,-.081),(-42,26,-.109),(-54,3,-.107),(-63,-23,-.088)],
 [(2,58,-.061),(22,56,-.092),(62,21,-.111),(86,11,-.047),(104,-7,.014)]]
def emitter(name,tint,power):
    ma=bpy.data.materials.new(name);ma.use_nodes=True;ma.diffuse_color=(*tint,1.)
    nodes=ma.node_tree.nodes;nodes.clear()
    e=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial')
    e.inputs['Color'].default_value=(*tint,1.);e.inputs['Strength'].default_value=power
    out.location=(296,0);ma.node_tree.links.new(e.outputs['Emission'],out.inputs[0])
    if hasattr(ma.cycles,'emission_sampling'):ma.cycles.emission_sampling='NONE'
    return ma
def filaments(p,r,steps=4):
    # Stable world-space tubes: front normals stay perpendicular to the local tangent.
    tangent=vunit(np.gradient(p,axis=1))
    axis=vunit(np.cross(tangent,[.014,.997,.073]))
    y=np.cross(tangent,axis)
    ang=np.linspace(0,2*math.pi,steps,endpoint=False)[None,None,:,None]
    return p[:,:,None,:]+r[:,:,None,None]*(axis[:,:,None,:]*np.cos(ang)+y[:,:,None,:]*np.sin(ang))
def mesh_sequence(where,name,frames,states,mat,shutter=False):
    k,n,s=states[0].shape[:3];polys=[]
    loop=rings(n,s,caps=False)
    for j in range(k):polys.extend(tuple(idx+j*n*s for idx in face) for face in loop)
    ob=mesh(where,name,states[0],polys,mat)
    ob.visible_shadow=False
    ob.visible_diffuse=False;ob.visible_glossy=True
    if not shutter:ob.cycles.use_motion_blur=False
    samples(ob,frames,states)
    if frames[0]>ALL[0]:hide_outside(ob,frames[0],frames[-1])
    return ob
def jagged(anchors,run,length,n,rng):
    # Fractal Brownian bridge, with end points preserved at the contact pairs.
    u=np.linspace(0,1,n)
    v=np.stack([spline(row,u) for row in anchors])
    z=rng.normal(0.,1.,v.shape)
    j=np.cumsum(z,axis=1)-u[None,:,None]*np.sum(z,axis=1)[:,None,:]
    return v+(run*j+length*z)*np.maximum(0,np.sin(math.pi*u))[None,:,None]**.53
def contact(f):
    chart=C[f];rng=np.random.default_rng(476+f)
    p=[]
    if chart.A:
        w=soft((2772-f)/8.)
        for j,row in enumerate(CLOSE):
            knots=[]
            for x,y,d in row:
                if j in [0,1,2,4,7]:y+=w*(-18.-min(130,y))*.87
                if j in [3,5,6,8,9,10,11]:y+=w*[0,0,0,83,0,149,170,0,120,111,96,154][j]
                v=chart.close(x,y,d);knots.append(v)
            p.append(knots)
    else:
        o,s=chart.hand[-2:]
        for j,row in enumerate(WIDE):
            knots=[]
            for x,y,d in row:
                x+=o*math.sin(j*.56)*33.+(1.-s)*9.
                y+=o*math.cos((j+1)*.7)*24.
                d+=.009*(1.-s)-.011*s
                knots.append(chart.wide(x,y,d))
            p.append(knots)
    n=55
    rr=1. if chart.A else 2.73
    paths=jagged(p,rr*.001085,rr*.000659,n,rng)
    u=np.linspace(0,1,n)
    scale=np.empty((len(paths),n))
    for j in range(len(paths)):
        strength=(math.sin(.63*f+2.69*j)+.57*math.cos(.82*f+.981*j)+1.52)/3.09
        width=(.25+.75*strength) if strength>.28 else .006
        if chart.A and f<2768:
            width*=(.081 if j in (0,4) and 2755<f<2761 else (1.32 if j in (0,7,8,9) else .41))
        if chart.A and f>=2768:width*=.726
        if f>=2795:width*=1.22
        scale[j]=rr*(.000471 if chart.A else .000317)*width*rng.uniform(.733,1.19,n)*(.86+.144*np.sin(u*math.pi))
    a=filaments(paths,scale,4)
    branches=[];widths=[]
    for j in range(len(paths)):
        for k in [0,1]:
            m=int(rng.integers(4,n-4))
            root=paths[j,m]
            tip=root+rr*rng.uniform(-.0164,.0171,3)
            branches.append([root,.687*root+.313*tip+rr*rng.uniform(-.0043,.0043,3),tip])
            widths.append(np.linspace(scale[j,m]*.668,.000011,14))
    b=filaments(jagged(branches,.00083*rr,.00075*rr,14,rng),np.asarray(widths),3)
    return a,b
def radial(f):
    q=C[f];rng=np.random.default_rng(f+88)
    reach,level=interp([(2795,.149,.1),(2796,.278,.49),(2797,.815,1.),(2798,1.2,1.),(2800,1.3,1.),(2802,1.21,.913),(2805,1.14,.762)],f)
    p=[]
    for j in range(21):
        angle=j*2*math.pi/21.+.17*math.sin(2*j+f*.087)
        target=V((math.cos(angle)*rng.uniform(453.,689.),math.sin(angle)*rng.uniform(369.,568.),rng.uniform(-.312,.489)))
        start=V((rng.uniform(-30,32),rng.uniform(-47,46),rng.uniform(-.093,-.035)))
        line=[]
        for t in [0.,.122,.3,.49,.68,.831,1.]:
            pos=start+target*(reach*t)
            pos.x+=math.sin(t*10.+j)*24.*t;pos.y+=math.cos(t*9.4+j)*25.*t
            line.append(q.wide(*pos))
        p.append(line)
    n=86;xy=jagged(p,.00424,.00388,n,rng)
    weight=rng.uniform(.00011,.00129,(len(xy),1))*level*(1.-.44*np.linspace(0.,1.,n))
    weight*=rng.uniform(.626,1.23,(len(xy),n))
    return filaments(xy,weight,4)
def sparks(f):
    c=C[f];rng=np.random.default_rng(2794)
    out=[];radii=[]
    # Birth frame, count, hot point, lifetime, radial velocity.
    batches=[(2745,6,[355,8,.568],9,29),(2759,13,[393,139,.46],6,49),
        (2762,14,[488,184,.411],6,41),(2771,16,[667,336,.481],6,44),
        (2783,18,[58,-12,-.044],6,25),(2792,14,[-49,-112,.017],6,23),
        (2795,41,[-38,-76,-.022],6,37),(2797,43,[67,43,-.033],6,41),
        (2799,183,[8,9,-.086],8,76),(2801,117,[-42,42,-.039],7,67)]
    for born,n,where,life,speed in batches:
        for j in range(n):
            age=f-born-rng.uniform(.0,2.89)
            end=life*rng.uniform(.75,1.06)
            direction=rng.uniform(-math.pi,math.pi)
            if born==2745:direction=rng.uniform(-1.16,-.7)
            if born==2792:direction=rng.uniform(-2.49,-1.16)
            dx,dy=speed*rng.uniform(.47,1.03)*np.array([math.cos(direction),math.sin(direction)])
            dz=rng.uniform(-.034,.026)
            width=rng.uniform(.000233,.00079)
            width*=.82 if c.A else 1.53
            extent=rng.uniform(.113,.547)
            if (born<2779)!=c.A or age<0 or age>end:
                p=c.p(480,270,.92);out.append([p,p+X*.000014,p+X*.000027]);radii.append([1e-7]*3);continue
            a=[]
            for t in [age-extent,age-.45*extent,age]:
                x=where[0]+dx*t;y=where[1]+dy*t+t*t*.862;d=where[2]+dz*t
                a.append(c.close(x,y,d) if c.A else c.wide(x,y,d))
            width*=max(.01,1.-(age/end)**2)
            out.append(a);radii.append([width*.216,width,width*.436])
    return filaments(np.asarray(out),np.asarray(radii),4)
def effects(scene):
    c=col(scene,'05   /   Arc corona   •   four keyed meshes')
    hot=emitter('Corona  |  hot core',(.052,1.,.819),27.18)
    light=emitter('Corona  |  filigree',(.034,.961,.83),22.7)
    salt=emitter('Corona  |  spall',(1.,.389,.111),61.5)
    arcs=[contact(f) for f in ALL]
    mesh_sequence(c,'Ionisation   |   twelve principal contacts',ALL,[v[0] for v in arcs],hot)
    mesh_sequence(c,'Ionisation   |   twenty-four tributaries',ALL,[v[1] for v in arcs],light)
    mesh_sequence(c,'Ionisation   |   radial breakdown',list(range(2795,2806)),[radial(f) for f in range(2795,2806)],hot)
    mesh_sequence(c,'Spall   |   tungsten sparks',ALL,[sparks(f) for f in ALL],salt)
    print('FX',len(c.objects),'geometric caches',flush=True)

