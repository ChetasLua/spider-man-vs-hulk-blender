"""Right pressure hand, live near-arc, tungsten spall, practical lights and the final gate."""
from stage import *
import tendon,breach
from types import SimpleNamespace
# Projected proximal, first and second knuckles, phalanx and contact for each digit.
BONES=[
 [(-216,-129,.033),(-128,-178,.007),(19,-139,-.012),(66,-77,-.019),(73,3,-.002)],
 [(-208,-93,.00),(-104,-106,-.022),(65,-36,-.029),(93,45,-.013),(90,132,.021)],
 [(-209,-36,-.018),(-111,-27,-.055),(39,81,-.042),(84,163,-.031),(84,216,.021)],
 [(-226,27,-.021),(-125,88,-.035),(-27,152,-.058),(12,218,-.049),(52,265,-.007)],
 [(-236,43,.089),(-152,168,.096),(-91,216,.084),(24,202,.078),(91,191,.063)]]
def pressure(sc):
    c=col(sc,'05   /   Pressure hand • pull')
    frames=list(range(2702,2747,2))
    frames=sorted(set(frames)|{2705,2707,2709,2711,2713,2715,2717,2719,2721,2723,2725,2727,2729})
    tendon.palette()
    for f in frames:
        view=VIEW[f]
        # Local chart slots for the shared loft functions, only while building this scene.
        tendon.C[f]=SimpleNamespace(A=True,eye=view.eye)
        pose=interp([(2702,.11),(2707,.31),(2710,.01),(2715,.429),(2719,.89),(2724,1.),(2734,.831),(2746,.563)],f)[0]
        
        fingers=[]
        for j,row in enumerate(BONES):
            lane=[]
            for i,(x,y,d) in enumerate(row):
                q=i/4.
                p=view.knuckle(x-q*11.*pose,y+q*(12.-9*j)*pose,d+.017*q*pose)
                if i>=3:
                    contact=view.wrist+view.bearing@V(((.117,.097,.061,.014,.062)[j],(-.015,-.021,-.039,-.044,.051)[j],(.081,.059,.038,.009,-.08)[j]))
                    p=p.lerp(contact,.661*max(0,(i-2)/2.))
                lane.append(p)
            fingers.append(lane)
        tendon.PATH[f]=np.asarray(fingers)
    for j,name in enumerate(tendon.DIGITS):
        shapes=[tendon.digital(f,j) for f in frames]
        for k,label,mat in [(0,'Pressure',tendon.SKIN),(1,'Nail',tendon.NAIL)]:
            points=[s[k] for s in shapes];a,b=points[0].shape[:2]
            obj=mesh(c,label+' | '+name,points[0],rings(a,b,caps=k==0,closed=k==0),mat)
            tendon.attr(obj,points[0]);samples(obj,frames,points)
            if k==1:
                solid=obj.modifiers.new('Keratin • 0.81 mm','SOLIDIFY');solid.thickness=.00081
    for j,name in enumerate(['Hand | palm','Hand | forearm']):
        pts=[]
        for f in frames:
            q=VIEW[f]
            if not j:
                path=[q.knuckle(x,y,d) for x,y,d in [(-427,-79,.024),(-289,-71,.014),(-187,-61,.022),(-99,-11,.041),(-61,84,.06)]]
                rr=[.049,.085,.083,.069,.013];tt=[.07,.108,.127,.099,.039]
            else:
                path=[q.knuckle(x,y,d) for x,y,d in [(-1292,-425,-.043),(-936,-249,-.021),(-633,-124,.016),(-362,-75,.024),(-303,-61,.026)]]
                rr=[.147,.124,.108,.083,.073];tt=[.141,.136,.114,.094,.067]
            pts.append(tendon.limb(path,rr,tt,-(q.rot@Y),48,32,1.12))
        o=mesh(c,name,pts[0],rings(48,32),tendon.SKIN);tendon.attr(o,pts[0]);samples(o,frames,pts)
    print('HAND',len(c.objects),'parts',len(frames),'poses',flush=True)
# Outer perimeter of the visible plasma. A single exposure surges halfway through the pull.
CUES=[(2702,64,437,1.,.847),(2704,62,386,1.07,.891),(2706,189,318,1.139,1.185),
    (2708,244,302,1.17,1.17),(2709,383,331,1.16,.978),(2711,211,358,1.159,.896),
    (2713,197,397,1.038,.797),(2715,147,348,.996,.744),(2716,158,301,.976,.787),
    (2718,176,247,1.016,1.191),(2719,267,266,1.093,1.393),(2720,282,279,1.168,1.36),
    (2722,299,328,1.28,1.58),(2723,315,344,1.235,1.43),(2725,295,272,1.192,1.241),
    (2726,201,198,1.116,1.18),(2728,223,237,1.113,1.07),(2731,217,334,1.12,.977),
    (2734,145,293,1.107,.936),(2737,136,329,1.076,.82),(2739,94,327,1.039,.681),
    (2740,72,258,.944,.641),(2742,57,181,.839,.593),(2744,16,114,.762,.343),(2746,-193,88,.688,.017)]
def arc(f):
    q=VIEW[f];x,y,s,k=interp(CUES,f)
    rng=np.random.default_rng(f+901)
    curves=[]
    for i in range(9):
        a0=math.sin(f*.73+i*.664)*.68-i*.793
        amp=rng.uniform(.774,1.084)
        Xs=x-177.*s-11*i
        if 2715<=f<=2718:Xs-=21
        d=q.hand[2]+.073+rng.uniform(-.084,.141)
        knots=[]
        for j in range(8):
            z=a0+(.466+.052*(i%3))*j
            u=Xs+(172.+31.*math.cos(i+f*.45))*math.cos(z)*amp*s+37.*math.sin(j*2.33+f*.5)
            v=y+185.*math.sin(z)*amp*s+35.*math.cos(j*3.01+f*.881)
            knots.append(q.p(u,v,d-.032*math.cos(z)))
        curves.append(knots)
    n=64
    p=breach.jagged(curves,.00303,.00161,n,rng)
    weights=np.ones((len(p),n))
    for j,row in enumerate(weights):
        amp=(math.sin(f*.791+j*2.71)+1.)*.5
        row[:]=(.000577 if j<2 else .000269)*(.001 if amp<.57 and j else (.51+.49*amp))*rng.uniform(.674,1.288,n)*k**.691
    primary=breach.filaments(p,weights)
    sprigs=[];widths=[]
    for j,row in enumerate(p):
        for l in range(3):
            idx=rng.integers(7,n-8)
            diff=rng.uniform(-.062,.056,3)
            sprigs.append([row[idx],row[idx]+diff*.6,row[idx]+diff])
            widths.append(np.linspace(weights[j,idx]*.571,.000009,17))
    branch=breach.filaments(breach.jagged(sprigs,.0019,.00112,17,rng),np.asarray(widths))
    sparks=[];s_width=[];rng=np.random.default_rng(331)
    for born,cnt,x,y in [(2704,9,211,302),(2707,8,202,316),(2710,29,167,352),(2711,61,165,377),
       (2713,27,201,398),(2718,12,135,211),(2723,14,163,283),(2743,12,50,467)]:
        for i in range(cnt):
            age=f-born-rng.uniform(.0,1.89);end=rng.uniform(2.04,4.78)
            d=rng.uniform(.53,.853)
            v=V((rng.uniform(-41.,29.),rng.uniform(-63.,14.),rng.uniform(-.023,.018)))
            rad=rng.uniform(.00026,.000729)
            if 0<=age<=end:
                path=[q.p(x+v.x*t,y+v.y*t+1.57*t*t,d+v.z*t) for t in (age-.329,age-.107,age)]
                radii=[rad*.158,rad,rad*.457]
            else:
                p=q.p(-180,488,.751);path=[p,p+X*.00001,p+X*.00002];radii=[1.e-8]*3
            sparks.append(path);s_width.append(radii)
    return primary,branch,breach.filaments(np.asarray(sparks),np.asarray(s_width))
def lights(sc):
    c=col(sc,'07   /   Air • spill and corona')
    g.world(sc,(.032,.057,.081),.393)
    g.area('Sky | Upper key',c,(-.38,.534,.667),(.0,1.17,.016),5.38,.596,(.91,.94,1.),.394)
    g.area('Sky | Contour',c,(-.814,1.77,.517),(-.05,1.16,.009),9.16,.797,(.441,.726,.824),.742)
    g.area('Sky | Window return',c,(.759,1.431,.439),(.091,1.187,.0),2.31,.661,(.479,.646,.941))
    g.area('Sky | Ambient gap',c,(.236,1.679,.887),(.0,2.18,.0),8.816,1.04,(.527,.732,.885))
    for j in range(3):
        light=g.point('Pulse | '+['Glove','Cowl','From sparks'][j],c,O,.0,[.078,.133,.052][j],[(.082,.971,.844),(.149,.784,1.),(1.,.437,.143)][j])
        for f in T:
            q=VIEW[f];x,y,s,k=interp(CUES,f)
            if j==0:
                p=q.p(x-91,y-36,q.hand[2]-.088)
                n=2.47*k**1.63
            elif j==1:
                p=q.p(x-31,y-8,q.d-.309)
                n=.731*k**1.53
            else:
                p=q.p(217,268,q.d-.338)
                n=interp([(2702,.0),(2705,.018),(2708,1.76),(2709,2.26),(2711,.895),(2712,2.67),(2713,1.98),(2715,.061),(2719,.0),(2741,.0),(2744,1.908),(2746,.377)],f)[0]
            key(light,f,p)
            light.data.energy=n;light.data.keyframe_insert(data_path='energy',frame=f)
    glare(c)
    cache=[arc(f) for f in T]
    for j,n,t,s in [(0,'Principal channels',(.062,1.,.822),12.38),(1,'Secondary channels',(.054,.981,.867),8.46),(2,'Spark fans',(1.,.441,.167),17.34)]:
        ma=breach.emitter('Lamp | '+n,t,s)
        breach.mesh_sequence(c,'Induction | '+n,list(T),[a[j] for a in cache],ma)
    print('FX',len(cache),'states',flush=True)
def glare(c):
    # Two camera-only halos: transparent emission, raised cosine falloff over a real spherical boundary.
    # The location and radius follow the actual gap between the carrier and the first knuckle.
    radii=(.033,.119)
    for j,rad in enumerate(radii):
        u=np.linspace(-math.pi*.5+.001,math.pi*.5-.001,33)[:,None]
        v=np.linspace(0,2*math.pi,56,endpoint=False)[None,:]
        xyz=rad*np.stack(np.broadcast_arrays(np.cos(v)*np.cos(u),np.sin(v)*np.cos(u),np.sin(u)),axis=-1)
        ma=bpy.data.materials.new('Atmosphere | '+str(j));ma.use_nodes=True
        t=ma.node_tree;t.nodes.clear();wire=t.links.new
        def node(kind,x,y):
            n=t.nodes.new('ShaderNode'+kind);n.location=(x,y);return n
        a=node('NewGeometry',-864,298)
        dot=node('VectorMath',-577,201);dot.operation='DOT_PRODUCT'
        wire(a.outputs['Normal'],dot.inputs[0]);wire(a.outputs['Incoming'],dot.inputs[1])
        falloff=node('Math',-303,221);falloff.operation='MAXIMUM';falloff.inputs[1].default_value=.0
        wire(dot.outputs['Value'],falloff.inputs[0])
        smooth=node('Math',-62,228);smooth.operation='POWER';smooth.inputs[1].default_value=4.6 if j else 3.2
        wire(falloff.outputs[0],smooth.inputs[0])
        gain=node('Math',181,232);gain.operation='MULTIPLY';wire(smooth.outputs[0],gain.inputs[0])
        emit=node('Emission',388,238);emit.inputs['Color'].default_value=(.039,1.,.889,1.) if not j else (.018,.681,.772,1.)
        wire(gain.outputs[0],emit.inputs[1])
        air=node('BsdfTransparent',392,487);combo=node('AddShader',668,341);out=node('OutputMaterial',898,340)
        wire(air.outputs[0],combo.inputs[0]);wire(emit.outputs[0],combo.inputs[1]);wire(combo.outputs[0],out.inputs[0])
        if hasattr(ma.cycles,'emission_sampling'):ma.cycles.emission_sampling='NONE'
        ob=mesh(c,'Air | Ion scatter '+str(j),xyz,rings(33,56),ma)
        ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_glossy=False;ob.visible_transmission=False
        for f in T:
            q=VIEW[f];x,y,s,k=interp(CUES,f)
            if 2714<=f<=2718:k=max(k,.731)
            if j:x-=34.
            dest=q.p(x-83.,y+7.,.351 if not j else .441)
            key(ob,f,dest,None,s)
            gain.inputs[1].default_value=(.278 if not j else .232)*k**1.74
            gain.inputs[1].keyframe_insert(data_path='default_value',frame=f)
def composite(sc):
    sc.use_nodes=True;t=sc.node_tree;nodes=t.nodes;nodes.clear();new=t.links.new
    raw=nodes.new('CompositorNodeRLayers');raw.scene=sc;raw.location=(-934,267)
    src=raw.outputs['Image']
    for i,(size,gain,threshold) in enumerate(((.571,1.162,1.064),(.914,1.304,1.76))):
        gl=nodes.new('CompositorNodeGlare');gl.location=(-677+i*244,267)
        gl.glare_type='FOG_GLOW';gl.quality='HIGH' if not i else 'MEDIUM'
        gl.inputs['Strength'].default_value=gain;gl.inputs['Threshold'].default_value=threshold
        gl.inputs['Smoothness'].default_value=.29;gl.inputs['Size'].default_value=size
        new(src,gl.inputs[0]);src=gl.outputs[0]
    gate=nodes.new('CompositorNodeSetAlpha');gate.location=(-137,265);gate.mode='APPLY'
    new(src,gate.inputs['Image']);new(raw.outputs['Alpha'],gate.inputs['Alpha'])
    dest=nodes.new('CompositorNodeComposite');dest.location=(112,265);new(gate.outputs[0],dest.inputs[0])
def setup(sc):
    pressure(sc);lights(sc);composite(sc)
