"""Dorsal pressure shapes: true 3D finger lofts, independent cuticles, keratin and creases.
Stations are knuckle, proximal bend, distal bend, fingertip in the guide cameras.
The carrier and both shots use the same topology. Shape-key sampling is deterministic.
"""
from cue import *
import forge as g

# Shot A: centres in the 2778 view, depth in metres. Shot B: offsets from the moving contact.
A_POSE=np.array([
 [[325,-185,.652],[522,-121,.577],[569,19,.489],[543,101,.45],[501,194,.427]],
 [[110,-171,.643],[169,-94,.547],[261,33,.45],[307,151,.415],[343,241,.422]],
 [[-53,-23,.649],[18,29,.553],[103,118,.466],[172,209,.436],[223,294,.448]],
 [[-163,83,.677],[-94,196,.591],[32,310,.522],[151,384,.477],[267,441,.472]],
 [[-122,158,.689],[-88,295,.64],[91,423,.612],[284,473,.597],[383,448,.565]]],float)
B_REACH=np.array([
 [[-17,-68,.081],[48,-78,.006],[81,-55,-.067],[100,-26,-.097],[92,6,-.083]],
 [[-41,-49,.085],[6,-64,-.021],[31,-39,-.105],[46,-2,-.131],[60,34,-.114]],
 [[-73,-25,.092],[-31,-27,-.024],[-13,-4,-.105],[4,21,-.121],[35,54,-.091]],
 [[-102,5,.119],[-79,4,.011],[-59,32,-.074],[-36,51,-.077],[-12,69,-.04]],
 [[-97,48,.141],[-54,70,.108],[-8,76,.083],[42,68,.058],[67,57,.026]]])
B_OPEN=np.array([
 [[-18,-52,.093],[1,-100,.034],[29,-137,-.018],[69,-152,-.043],[116,-153,-.043]],
 [[-36,-19,.065],[-19,-64,.015],[16,-92,-.07],[79,-102,-.103],[134,-109,-.082]],
 [[-65,1,.037],[-37,-26,-.024],[12,-46,-.092],[59,-44,-.132],[108,-46,-.112]],
 [[-78,29,.055],[-48,13,-.03],[-4,11,-.076],[32,13,-.071],[72,19,-.05]],
 [[-80,51,.101],[-49,98,.04],[-15,120,-.009],[34,114,-.039],[81,94,-.037]]])
B_FIST=np.array([
 [[-71,-54,.14],[-54,-66,.031],[-47,-76,-.043],[-9,-89,-.073],[31,-102,-.042]],
 [[-73,-18,.109],[-57,-13,.018],[-43,-28,-.087],[14,-52,-.105],[69,-69,-.059]],
 [[-70,20,.117],[-53,35,.032],[-40,22,-.072],[18,-2,-.102],[88,-11,-.043]],
 [[-65,63,.149],[-45,76,.065],[-25,71,-.036],[14,61,-.078],[76,42,-.022]],
 [[-64,-18,.179],[-26,-50,.14],[16,-43,.11],[51,-17,.074],[66,16,.042]]])
DIGITS=['Index','Middle','Ring','Little','Thumb']
RADIUS=[.0304,.0339,.0316,.0274,.0406]
GRADE=[-4.,5.,7.,6.,-17.]
TIMES=[2747,2749,2751,2753,2755,2757,2759,2761,2763,2765,2767,2768,2769,2770,2771,2772,2774,2776,2778,*range(2779,2806)]
def palette():
    global SKIN,NAIL,CUT,MOON,CREST,BLOOD
    SKIN=g.material('Pressure | dermis',(.069,.116,.098),.016,.571,1.235,.000692,1442.,.031)
    NAIL=g.material('Pressure | nail body',(.149,.19,.169),.011,.444,.607,.000127,2290.,.246)
    CUT=g.material('Pressure | capsule fold',(.033,.071,.057),.013,.532,.821,.000219,1101.)
    MOON=g.material('Pressure | nail edge',(.228,.263,.206),.032,.486,.724,.000134,1880.)
    CREST=g.material('Pressure | pale rim',(.123,.171,.106),.02,.519,.702,.000301,1840.)
    BLOOD=g.material('Pressure | visible vein',(.058,.122,.109),.014,.499,.604,.000146,743.)
    for ma in [SKIN,NAIL,CUT,MOON,CREST,BLOOD]:
        nodes=ma.node_tree.nodes;bs=nodes.get('Principled BSDF');lk=ma.node_tree.links.new
        # Texture motion must travel with the vertices rather than swim in world space.
        t=next(n for n in nodes if n.type=='TEX_COORD')
        ch=nodes.new('ShaderNodeAttribute');ch.attribute_name='Rest';ch.location=(-1240,-117)
        for n in nodes:
            if n.type=='TEX_NOISE':lk(ch.outputs['Vector'],n.inputs['Vector'])
        bs.inputs['Specular IOR Level'].default_value=.279 if ma==SKIN else .346
        if ma==NAIL:
            stretch=nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
            stretch.location=(-875,-475);stretch.inputs[1].default_value=(1.94,1.8,.18)
            lk(ch.outputs['Vector'],stretch.inputs[0])
            raw=next(n for n in nodes if n.type=='TEX_NOISE' and n.inputs['Scale'].default_value>1000)
            lk(stretch.outputs[0],raw.inputs[0])
def attr(o,rest):
    layer=o.data.attributes.new('Rest','FLOAT_VECTOR','POINT')
    layer.data.foreach_set('vector',np.asarray(rest,dtype='f').ravel())
def paths(f):
    c=C[f];q=[]
    if c.A:
        k=soft((f-2747)/31.)
        for j,row in enumerate(A_POSE):
            lane=[]
            for i,(x,y,d) in enumerate(row):
                press=math.sin(i*math.pi/4.)
                x+=(1.-k)*[8.,-24.,-23.,-17.,-8.][j]*(.41+.59*press)
                press=soft((2772.-f)/7.99)
                target=[53.,23.,31.,168.,269.][i]+[0.,7.,113.,213.,245.][j]
                y+=(target-y)*press
                d+=(1.-k)*(.024*(2-i)+.0014*j)+press*.091*(1.-i/4.)
                lane.append(c.close(x,y,d))
            q.append(lane)
    else:
        _,_,_,_,_,o,b=c.hand
        pose=B_REACH*(1.-o-b)+B_OPEN*o+B_FIST*b
        press=soft((f-2792)/5.)
        for j,row in enumerate(pose):
            lane=[]
            for i,(x,y,d) in enumerate(row):
                strength=(i/4.)**2*press
                x-=strength*[4,10,11,7,4][j]
                y+=strength*[12,10,-3,-8,-1][j]
                d+=strength*[.009,.014,.013,.011,.008][j]
                lane.append(c.wide(x,y,d))
            q.append(lane)
    return np.asarray(q)
PATH={f:paths(f) for f in ALL}
def wrist(f):
    c=C[f]
    if c.A:return c.close(-313,168,.787)
    _,_,_,_,_,o,b=c.hand
    return c.wide(-128.+b*31.+o*25.,46.+20.*b,.209-.051*b+.044*o)
def talus(f):
    c=C[f]
    if c.A:
        ph=soft((2772.-f)/8.)
        return np.asarray([wrist(f),c.close(-145,87+ph*44,.713),c.close(34,-17+ph*165,.683+ph*.038),c.close(240,-111+ph*265,.649+ph*.064),c.close(439,-172+ph*272,.632+ph*.074)])
    _,_,_,_,_,o,b=c.hand
    return np.asarray([wrist(f),c.wide(-99.+b*8.,39.+b*3.,.153),c.wide(-67.,12.,.104),
        c.wide(-26.-29.*b,-13.-9.*o,.079),c.wide(26.-69.*b,-40.-21.*o,.061)])
def frame(p,n):
    tangent=vunit(np.gradient(p,axis=0))
    a=np.empty_like(tangent);e=tangent[-1]
    n=n-n.dot(e)*e
    if np.linalg.norm(n)<.019:
        n=np.cross(e,np.array([.911,.276,.517]))
    a[-1]=vunit(n)
    for j in range(len(tangent)-2,-1,-1):
        v=a[j+1]-np.dot(tangent[j],a[j+1])*tangent[j]
        a[j]=v/max(1.e-7,np.linalg.norm(v))
    return a,np.cross(tangent,a),tangent
def g1(x):return np.exp(-np.minimum(37.,x*x))
def radcurve(u):
    keys=[0,.055,.145,.242,.325,.385,.439,.493,.56,.607,.659,.717,.765,.845,.893,.935,.973,.992,.999,1.]
    vals=[.754,.931,1.025,1.061,1.003,.954,.989,1.036,.981,.894,.918,.917,.866,.862,.819,.715,.483,.274,.117,.038]
    # Monotone cubic interpolation without ringing.
    b=np.asarray(keys);v=np.asarray(vals);i=np.clip(np.searchsorted(b,u)-1,0,len(b)-2)
    slopes=np.gradient(v,b);slopes[1:-1]=np.where(np.diff(v)[1:]*np.diff(v)[:-1]<=0,0,slopes[1:-1])
    t=(u-b[i])/(b[i+1]-b[i]);s=1-t
    return (1+2*t)*s*s*v[i]+t*t*(1+2*s)*v[i+1]+(b[i+1]-b[i])*(t*s*s*slopes[i]-s*t*t*slopes[i+1])
def digital(f,j):
    chart=C[f];p=PATH[f][j]
    us=np.unique(np.r_[np.linspace(0,1,79),np.linspace(.375,.56,23),np.linspace(.644,.773,17),np.linspace(.952,1.,7)])
    center=spline(p,us)
    ray=np.array(chart.eye)-center[-1]
    # The nail beds face the lens in the close reverse, then roll away as the fist turns.
    curl=0. if chart.A else chart.hand[-1]
    n,b,t=frame(center,vunit(ray))
    ang=deg(GRADE[j]+curl*[-107.,-116.,-126.,-117.,-149.][j])
    n,b=n*math.cos(ang)+b*math.sin(ang),b*math.cos(ang)-n*math.sin(ang)
    size=RADIUS[j]*(.996 if chart.A else 1.071)
    def surf(u,a,raise_mm=0.):
        u,a=np.broadcast_arrays(u,a)
        def at(field):
            t=np.searchsorted(us,u,side='right')-1
            t=np.clip(t,0,len(us)-2)
            d=((u-us[t])/(us[t+1]-us[t]))[...,None]
            return field[t]*(1-d)+field[t+1]*d
        ri=radcurve(u)
        front=np.maximum(0.,np.cos(a))
        ri*=1.+.032*np.cos(2.*a+4.*u)+.021*np.cos(3.*a-8.2*u+j)
        # Flex creases wrap a real cross-section; the fingertip retains a rounded pad.
        for k,m in enumerate([.448,.47,.496,.665,.704,.721]):
            wave=.012*np.cos(a*2.+k)+.003*np.sin(a*6.2+k)
            wave*=.7+math.cos(k*.6)*.24
            t=u-m-wave
            ri-=front*(.021*g1(t/.008)-.013*g1((t-.012)/.013))
        s=ri*size
        dorsal=np.cos(a)*s*(1.-.053*front**2*g1((u-.851)/.12))
        lateral=np.sin(a)*s*(1.006+.081*g1((u-.862)/.14))
        normal=at(n)*np.cos(a)[...,None]+at(b)*np.sin(a)[...,None]
        point=at(center)+at(n)*dorsal[...,None]+at(b)*lateral[...,None]
        return point+normal*np.asarray(raise_mm)[...,None]*.001
    angles=np.linspace(0,2*math.pi,47,endpoint=False)
    finger=surf(us[:,None],angles[None,:])
    w=np.linspace(-1,1,29)[None,:];t=np.linspace(0,1,27)[:,None]
    # Rounded, subtly asymmetric keratin patch. Rim and moon occupy actual faces.
    base=.757+.036*w*w+.007*w
    end=.954-.027*w*w+.004*w
    u=base*(1.-t)+end*t
    a=w*(.554+.047*np.sin(math.pi*t)-.059*t+.019*np.sin(4*t+.6*j))
    grooves=np.sin(38*w+j)*.039+np.sin(83*w)*.032+np.sin(114*w-.67)*.024
    nail=surf(u,a,.48+.725*(1.-w*w)+.228*np.sin(t*math.pi)+grooves)
    # Raised fold, dark inset edge and small proximal wrinkles are independent from the plate.
    strips=[]
    for k,offset in enumerate((-.019,-.011,-.006,.0)):
        x=np.linspace(-1.052,1.052,31)[None,:]
        p=.757+.036*x*x+.007*x+offset
        strips.append(surf(p,x*.63,[.089,.561,.675,.096][k])[0])
    for off in [.451,.495,.667,.702,.719]:
        for w0,rise in [(-.005,-.041),(-.001,.085),(.002,.071),(.006,-.011)]:
            x=np.linspace(-1.13,1.13,31)[None,:];p=off+w0+.006*np.sin(x*3.7+j*.5)+.006*x*x
            strips.append(surf(p,x,rise)[0])
    return finger,nail,np.asarray(strips)
def build_digits(c):
    for j,name in enumerate(DIGITS):
        data=[digital(f,j) for f in TIMES]
        finger,nail,crease=map(list,zip(*data))
        u,v=finger[0].shape[:2]
        main=mesh(c,'Hand.R  |  '+name+' • pads',finger[0],rings(u,v),SKIN)
        attr(main,finger[TIMES.index(2778)])
        samples(main,TIMES,finger)
        main['Stations']='05   •   measured phalange centres, contact and nail tip'
        u,v=nail[0].shape[:2]
        plate=mesh(c,'Keratin  |  '+name,nail[0],rings(u,v,caps=False,closed=False),NAIL)
        attr(plate,nail[TIMES.index(2778)])
        plate.data.materials.append(MOON);plate.data.materials.append(CUT)
        for face in plate.data.polygons:
            j1,j2=divmod(face.index,v-1)
            if j1 in (u-3,u-2):face.material_index=1
            if j2 in (0,v-2) or j1<1:face.material_index=2
        solid=plate.modifiers.new('Keratin • 0.94 mm','SOLIDIFY');solid.thickness=.00094;solid.offset=-1.
        bv=plate.modifiers.new('Soft nail margins','BEVEL');bv.width=.00037;bv.segments=2;bv.limit_method='ANGLE'
        samples(plate,TIMES,nail)
        fs=[]
        for k in range(len(crease[0])//4):
            fs.extend([tuple(i+4*k*31 for i in q) for q in rings(4,31,caps=False,closed=False)])
        folds=mesh(c,'Hand.R  |  '+name+' • cuticle and flexion lines',crease[0],fs,CUT)
        attr(folds,crease[TIMES.index(2778)])
        samples(folds,TIMES,crease)
def limb(p,rr,cb,normal,u=54,v=40,detail=0):
    t=np.linspace(0.,1.,u)
    a=np.linspace(0.,2.*math.pi,v,endpoint=False)
    center=spline(p,t);n,b,tangent=frame(center,np.array(normal,dtype=float))
    ra=spline(rr,t);rb=spline(cb,t)
    u=t[:,None];a=a[None,:]
    m=1.+detail*(.034*np.sin(4*a+3*u)+.022*np.cos(6*a-2*u)+.017*np.cos(8*a+6*u))
    if detail>1.1:
        path=2.06+3.64*u+1.2*np.sin(4.7*u)
        channel=np.cos(a-path)
        m*=1.+.085*g1((u-.56)/.125)*g1((channel-.57)/.39)
        m*=1.-.039*g1((u-.663+.09*np.sin(a*1.5))/.025)*np.maximum(0.,np.sin(a))
        m*=1.+.071*g1((u-.246)/.131)*np.cos(3*a-3*u)
        m*=1.+.015*np.sin(13*a+2.17*np.cos(u*12))+.008*np.cos(19*a-u*24)
        m*=1.-.08*g1((u-.315+.038*np.sin(a*2.))/.021)
        m*=1.+.024*np.cos(u*75.-2.*np.sin(a*3.)+1.63*np.cos(a))*g1((u-.342)/.189)
        m*=1.-.026*g1((u-.60+.093*np.sin(a+u*11))/.021)
    return center[:,None,:]+n[:,None,:]*(np.cos(a)*m*ra[:,None])[...,None]+b[:,None,:]*(np.sin(a)*m*rb[:,None])[...,None]
def palm(f):
    c=C[f]
    rr=[.062,.087,.078,.061,.019];cb=[.076,.113,.123,.114,.024]
    if not c.A:rr=[.077,.086,.074,.052,.017];cb=[.085,.102,.132,.109,.032]
    return limb(talus(f),rr,cb,c.rot@(-Y),64,52,.77)
def contact_arm(f):
    c=C[f];base,rot=c.hulk()
    shoulder=base+rot@V((-.421,.157,-.257))
    w=wrist(f)
    if c.A:
        shoulder=base+c.rot@V((-.49,.297,-.431))
        e=c.close(-776,526,1.424)
    else:
        guide=interp([(2779,155,333,1.846),(2783,97,248,1.755),(2785,69,250,1.709),
            (2787,77,328,1.634),(2789,135,377,1.592),(2791,209,401,1.601),
            (2794,181,410,1.6),(2796,163,414,1.589),(2799,163,411,1.64),(2803,148,407,1.69),(2805,144,405,1.739)],f)
        e=c.p(*guide)
    delta=w-e
    row=[base+c.rot@V((-.238,.249,-.372 if c.A else -.265)),shoulder,shoulder.lerp(e,.44),shoulder.lerp(e,.74),e,e+delta*.28,e+delta*.68,w,w+unit(delta)*.047]
    return limb(row,[.131,.179,.179,.167,.146,.152,.115,.087,.063],
                    [.151,.184,.193,.168,.152,.166,.134,.098,.076],c.rot@Z,112,74,1.239)
def line(points,radius,n=6):
    q=np.asarray(points)
    u,a,t=frame(q,np.array([.402,.102,.798]))
    phase=np.linspace(0,math.pi*2,n,endpoint=False)[None,:,None]
    return q[:,None,:]+np.asarray(radius).reshape((-1,1,1))*(np.cos(phase)*u[:,None,:]+np.sin(phase)*a[:,None,:])
def build(c):
    palette()
    build_digits(c)
    for shape,name in [(palm,'Metacarpals • pressure pad'),(contact_arm,'Shoulder • active forearm')]:
        curves=[shape(f) for f in TIMES]
        u,v=curves[0].shape[:2]
        o=mesh(c,'Hand.R  |  '+name,curves[0],rings(u,v),SKIN)
        attr(o,curves[TIMES.index(2778)]);samples(o,TIMES,curves)
        if shape==contact_arm:
            for k in range(4):
                bundles=[]
                for f,vertices in zip(TIMES,curves):
                    j=np.arange(41+k,97-k)
                    lane=(np.round(13+6*k+2.7*np.sin(j*.19+k)+np.sin(j*.49+k))).astype(int)%v
                    tube=vertices[j,lane]
                    tube[1:-1]=.5*tube[1:-1]+.25*(tube[2:]+tube[:-2])
                    radius=(.0016+.0014*np.sin(j*.1)**2)*np.sin(np.linspace(0,math.pi,len(j)))**.5
                    bundles.append(line(tube,radius,6))
                o=mesh(c,'Brachial  |  vein '+str(k+1),bundles[0],rings(len(j),6),BLOOD)
                attr(o,bundles[TIMES.index(2778)]);samples(o,TIMES,bundles)
    print('TENDONS',len(c.all_objects),'parts',len(TIMES),'anatomical stations',flush=True)

