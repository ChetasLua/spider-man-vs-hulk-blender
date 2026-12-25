"""Hulk head: closed sculpt with scowl planes, articulated mouth line and swept locks."""
from sculpt import *
rng=np.random.default_rng(9316)
def cranium():
    m=Field([-.222,-.362,2.335],[.222,.142,2.872],.00250)
    m.loft([(2.365,.021,.036,-.204),(2.371,.064,.064,-.202),(2.385,.101,.091,-.179),
        (2.404,.131,.13,-.136),(2.438,.152,.149,-.116),(2.481,.155,.165,-.098),
        (2.540,.156,.174,-.088),(2.589,.156,.168,-.084),(2.647,.153,.169,-.083),
        (2.708,.147,.168,-.081),(2.765,.133,.15,-.077),(2.802,.104,.116,-.079),
        (2.821,.058,.07,-.079),(2.826,.007,.008,-.078)],.012,p=2.50)
    m.ell((0,-.212,2.400),(.090,.066,.040),.019,p=2.71)
    m.ell((0,-.227,2.485),(.095,.058,.048),.018,p=2.33)
    for s in (-1,1):
        m.basis(O,np.diag([s,1,1]))
        # Soft square jaw, angular cheekbones, cheek pads and snarling nasolabial fold.
        m.ell((.114,-.120,2.457),(.051,.083,.066),.026,R(-8,0,13),p=2.3)
        m.ell((.108,-.203,2.542),(.056,.044,.061),.014,R(31,6,-26),p=2.26)
        m.ell((.087,-.217,2.494),(.037,.047,.074),.016,R(26,-10,36))
        m.ell((.062,-.242,2.501),(.035,.033,.05),.012,R(32,0,30))
        m.ell((.044,-.265,2.485),(.027,.018,.028),.009)
        m.ell((.012,-.269,2.500),(.010,.011,.029),.008,R(0,-3,5))
        m.ell((.105,-.192,2.445),(.032,.051,.052),.024,R(32,-5,23))
        m.ell((.058,-.238,2.404),(.041,.035,.026),.013)
        # The orbit is a real depression, overhung by the knitted brow.
        m.ell((.069,-.248,2.589),(.053,.028,.031),.007,R(16,1,-6),subtract=True)
        m.ell((.083,-.223,2.626),(.079,.045,.045),.014,R(19,3,-8),p=2.05)
        m.ell((.045,-.251,2.630),(.048,.037,.047),.012,R(8,-8,-17))
        m.ell((.019,-.257,2.651),(.019,.020,.044),.011,R(4,-8,-10))
        m.ell((.071,-.231,2.568),(.048,.030,.018),.009,R(18,0,-8))
        m.ell((.047,-.239,2.549),(.044,.030,.020),.012,R(13,0,-12))
        # Folded protruding ears with a real recessed concha.
        m.ell((.160,-.068,2.563),(.030,.036,.059),.013,R(-4,-13,-11))
        m.ell((.155,-.081,2.531),(.023,.024,.028),.010)
        m.ell((.181,-.092,2.571),(.020,.023,.041),.005,R(-15,-14,-8),subtract=True)
        m.cap((.177,-.084,2.555),(.181,-.078,2.595),.0054,.0062,.004)
    m.basis()
    m.ell((0,-.251,2.578),(.032,.032,.072),.013,R(0,-21),p=2.35)
    m.ell((0,-.290,2.548),(.037,.034,.029),.013,p=2.23)
    for s in (-1,1):
        m.ell((s*.029,-.274,2.540),(.023,.026,.019),.009)
        m.ell((s*.026,-.297,2.529),(.0115,.014,.0085),.0045,R(0,18,-s*20),subtract=True)
    # Scored areas are part of the geometry, not a color overlay or projected plate.
    def crease(seq,r,span=None):
        path=spl([[a,b] for a,b in seq],len(seq)*3)
        v=front(m,path,r*.24)
        profile=(.08+.92*np.sin(np.linspace(0,np.pi,len(v)))**.62)*r
        for j in range(1,len(v)):m.cap(v[j-1],v[j],profile[j-1],profile[j],r*.55,True)
    for s in (-1,1):
        crease([(s*x,z) for x,z in [(.042,2.534),(.059,2.526),(.079,2.503),(.086,2.484),(.089,2.461),(.095,2.45)]],.0051)
        crease([(s*x,z) for x,z in [(.015,2.664),(.022,2.673),(.049,2.69),(.058,2.708)]],.0033)
        crease([(s*x,z) for x,z in [(.029,2.567),(.041,2.56),(.075,2.552),(.089,2.559)]],.0022)
        crease([(s*x,z) for x,z in [(.097,2.590),(.111,2.590),(.130,2.597)]],.0023)
        crease([(s*x,z) for x,z in [(.101,2.579),(.117,2.572),(.139,2.569)]],.0021)
        crease([(s*x,z) for x,z in [(.035,2.430),(.063,2.435),(.08,2.448)]],.0026)
    crease([(-.082,2.693),(-.031,2.685),(0,2.687),(.039,2.683),(.081,2.695)],.0028)
    crease([(-.068,2.704),(-.020,2.699),(.038,2.701),(.079,2.711)],.0024)
    crease([(0,2.616),(-.001,2.646),(0,2.661),(.001,2.683)],.0036)
    return m
def front(m,xy,dist=.0):
    p=np.asarray(xy);base=np.column_stack([p[:,0],p[:,0]*0-.127,p[:,1]])
    out=m.cast(base,-Y,.003,.24,0.,43)
    out[:,1]-=dist;return out
def face(pack):
    m=cranium();v,f=m.mesh(2)
    x,y,z=v.T
    def patch(cx,cz,rx,rz):
        return np.exp(-((np.abs(x)-cx)/rx)**2-((z-cz)/rz)**2)*ramp(y,-.16,-.25)
    tone=.97-.76*patch(.070,2.593,.048,.022)-.37*patch(.089,2.565,.050,.017)-.32*patch(.02,2.519,.04,.012)
    tone-=.49*patch(0,2.461,.083,.044)+.26*patch(.094,2.432,.07,.046)+.16*patch(0,2.403,.091,.045)
    tone-=.38*patch(.016,2.654,.012,.025)+.34*patch(.08,2.503,.012,.03)
    tone-=.48*np.exp(-((y+.083)/.03)**2-((z-2.568)/.029)**2)*ramp(abs(x),.148,.174)
    pack.emit('Face • knitted brow and heavy jaw','face',(v,f),'Head',np.clip(tone,0,1))
    orbit(pack,m);mouth(pack,m);hair(pack,m);stubble(pack,m)
def orbit(pack,m):
    whites=[];folds=[];lids=[];shade=[];brows=[];ring=[];irises=[];pupils=[]
    # Small, shaded whites; a thin corneal cap and a sharp brow throw real shadows.
    loop=spl([[.032,2.585],[.049,2.582],[.070,2.581],[.090,2.586],[.103,2.595],
               [.092,2.600],[.078,2.603],[.062,2.601],[.043,2.594]],72,True)
    center=np.array([.068,2.592]);r=loop-center
    for s in (-1,1):
        def eye_point(pts):
            k=pts[:,0];z=pts[:,1]
            y=-.267+.33*(k-.069)+.009*((k-.067)/.036)**2+.004*((z-2.592)/.014)**2
            return np.stack([k*s,y,z],axis=1)
        def bridge(mag,prof):
            pts=center+r*mag
            q=eye_point(pts)
            origin=front(m,pts*[s,1])
            return q*(1-prof)+origin*prof
        whites.append(strip(np.stack([eye_point(center+r*t) for t in np.linspace(1.04,.004,19)]),flip=s<0))
        # Skin annulus bridges the eye opening back to the orbit.
        rows=[]
        for mag,pr,relief in [(1.,.0,.0003),(1.07,.03,.0015),(1.15,.10,.0025),(1.25,.34,.0027),
                              (1.34,.59,.0023),(1.46,.87,.0014),(1.51,.97,.0001),(1.56,1.,-.002)]:
            u=bridge(mag,pr);u[:,1]-=relief
            rows.append(u)
        lids.append(strip(np.stack(rows),False,False,flip=s>0))
        shade.append(tube(bridge(1.,.0),.0017,6,True))
        # Iris is a shallow curved patch, not a floating eyeball.
        ax=.0685-s*.0036;z0=2.5915
        for group,radius,eps in [(ring,.0104,.0004),(irises,.0091,.0007),(pupils,.0048,.0011)]:
            x,z=circles(34);layers=[]
            for a in np.linspace(1,.004,8):
                p=eye_point(np.stack([ax+x*radius*a,z0+z*radius*a],axis=1));p[:,1]-=eps+.0003*(1-a*a)
                layers.append(p)
            group.append(strip(np.stack(layers),flip=s<0))
        # Layered eyebrow hair and eyelid crease.
        brow=spl([[s*.017,2.607],[s*.041,2.614],[s*.064,2.624],[s*.094,2.630],[s*.119,2.628],[s*.131,2.62]],47)
        feath=[]
        for j in range(93):
            t=rng.uniform(.06,.95)
            start=brow[int(t*46)]
            tip=brow[min(46,int((t+.16)*46))]
            bend=rng.uniform(-.004,.004)
            q=np.linspace(0,1,7)
            seq=start+(tip-start)*q[:,None]
            seq[:,1]+=rng.normal(0,.003)+bend*q+.003*np.sin(q*np.pi)
            feath.append(seq)
        points=front(m,np.concatenate(feath),.0007).reshape(-1,7,3)
        for p in points:brows.append(tube(p,np.linspace(.00125,.00025,7),5))
        for seq,d in [([(.027,2.666),(.035,2.675),(.05,2.683)],.0012),
                      ([(.037,2.533),(.063,2.518),(.08,2.491),(.09,2.465)],.0014)]:
            q=front(m,spl(np.array(seq)*[s,1],24),.0001)
            folds.append(tube(q,d*(np.sin(np.linspace(0,np.pi,24))+.02),5))
        folds.append(oval((s*.0245,-.291,2.529),(.009,.005,.006),R(0,18,-s*20),16,8))
    for nm,mat,seq in [('Eyes • sclera','white',whites),('Eyes • limbal rings','lash',ring),('Eyes • irises','iris',irises),
                       ('Eyes • pupils','pupil',pupils),('Eyes • lower lid','skin',lids),('Eyes • lash lines','lash',shade),
                       ('Brow • bristles','hair',brows),('Face • recess detail','fold',folds)]:
        pack.emit(nm,mat,join(seq),'Head',solid=.0016 if mat=='skin' else 0.)
def mouth(pack,m):
    # Tense jaw: lips part just enough to show individual upper and lower teeth.
    def height(x):return 2.459-.0125*(x/.081)**2+.001*np.sin(x*95)
    def gap(x):return .0118*np.maximum(0,1-(x/.081)**2)**.73+.0009
    a,b=circles(118)
    def path(t=1):
        x=.081*a*t
        z=height(x)+b*(.012*np.sqrt(1-t*t*.056)+.001)*t
        p=front(m,np.stack([x,z],axis=1),.002)
        return p
    mouth_geo=strip(np.stack([path(t) for t in np.linspace(1,.002,15)]))
    pack.emit('Mouth • recessed grimace','mouth',mouth_geo,'Head')
    upper=[];lower=[];teeth=[]
    for s in (-1,1):
        x=np.linspace(-.084,.084,101)
        z=height(x)+s*gap(x);z+=.0011*np.sin(np.abs(x)*165)*(1. if s>0 else .55)
        p=front(m,np.stack([x,z],axis=1),.004)
        w=(.0058 if s>0 else .0074)*(.16+.84*np.sin(np.linspace(0,np.pi,len(x)))**.62)
        (upper if s>0 else lower).append(tube(p,w,10,guide=Y,flatten=.94))
    pack.emit('Mouth • sculpted lips','lip',join(upper+lower),'Head')
    for j in range(-4,4):
        x=.0155*(j+.50);w=gap(x)
        for side in (-1,1):
            y=height(x)+side*w*.52
            q=front(m,np.array([[x,y]]),.0028)[0]
            teeth.append(oval(q,[.00681,.00296,w*(.53 if side==1 else .37)],R(x*386,0,2.2*j),20,10,.58))
    pack.emit('Mouth • individual teeth','tooth',join(teeth),'Head')
def stubble(pack,m):
    # Short, tapered, individual beard shafts. Distribution is restricted to
    # jaw, moustache and upper sideburn regions in the rest surface.
    count=12500
    x=rng.uniform(-.154,.154,count);z=rng.uniform(2.369,2.58,count);u=abs(x)
    h=2.459-.0125*(x/.081)**2+.001*np.sin(x*95)
    jaw=(z<h-.024)&(z>2.372+np.maximum(0,u-.09)*.59)
    moustache=(z>h+.021)&(z<2.516-.23*u)&(u<.082)&(u>.006)
    whisker=(u>.077)&(z<2.426+.51*(u-.046))&(z>2.38)
    sideburn=(u>.128)&(z<2.535)&(z>2.403)
    ok=(jaw|moustache|whisker|sideburn)&(rng.random(count)<.74)
    p=front(m,np.stack([x[ok],z[ok]],axis=1))
    p=p[(np.abs(m.sample(p))<.0007)&(p[:,1]<-.142)]
    dirs=np.eye(3)*.0019
    no=unit(np.stack([m.sample(p+d)-m.sample(p-d) for d in dirs],axis=1))
    n=len(p);wind=unit(no+rng.normal(0,.36,(n,3))+np.array([0,0,-.58]))
    dist=rng.uniform(.0010,.0049,n);rad=rng.uniform(.00024,.00055,n)
    a=unit(np.cross(wind,X));b=np.cross(wind,a)
    ux,uy=circles(3)
    ring=(a[:,None]*ux[:,None]+b[:,None]*uy[:,None])*rad[:,None,None]
    vv=np.stack([p[:,None]-.0003*no[:,None]+ring,(p+wind*dist[:,None])[:,None]+ring*.09],axis=1)
    _,template=strip(vv[0])
    ff=template[None]+np.arange(n)[:,None,None]*6
    pack.emit('Stubble • jaw and sideburns','hair',(vv.reshape(-1,3),ff.reshape(-1,4)),'Head')
def hair(pack,m):
    # Ellipsoidal hair bed, receding temples and layered, tapered comma-shaped locks.
    center=V(0,-.075,2.684)
    def surface(a,t):
        a,t=np.broadcast_arrays(a,t)
        ca=np.cos(a)
        fade=ramp(ca,.34,.98)
        top=2.568+.150*fade+.054*ca-.043*fade*ca+.009*np.cos(a*5)+.006*np.sin(a*9)
        phi=np.arccos(np.clip((top-center[2])/.171,-.94,.991))*t
        p=np.stack([np.sin(a)*np.sin(phi),-np.cos(a)*np.sin(phi),np.cos(phi)],axis=-1)
        q=signed_power(p,.903)
        return center+q*V(.167,.184,.162),unit(p/V(.167,.184,.162))
    a=np.linspace(0,np.pi*2,144,endpoint=False);layers=[]
    for t in np.linspace(.003,1,33):layers.append(surface(a,t)[0])
    layers.append(center+(layers[-1]-center)*.82)
    layers.append(center+(layers[-1]-center)*.37)
    pack.emit('Hair • sculpted bed','hair',strip(np.stack(layers),flip=True),'Head')
    clumps=[];greys=[];strands=[]
    for i in range(790):
        az=rng.random()*2*np.pi
        t=np.sqrt(rng.uniform(.001,1.))
        origin,n=surface(az,t)
        curl=rng.uniform(.85,1.3);frontside=np.cos(az)>.63
        direct=unit(V(.91,.65,-.27)+V(*rng.normal(0,.31,3)))
        if t>.68 and not frontside:direct=unit(V(.15,.34,-.77)+V(*rng.normal(0,.2,3)))
        tangent=norm(direct-n*(direct@n));other=norm(np.cross(n,tangent))
        a0=rng.uniform(-.55,.63);tangent=norm(tangent+other*a0)
        sc=(.83+min(1.,np.cos(az))*.11)*rng.uniform(.75,1.22)
        L=rng.uniform(.046,.086)*sc
        if t>.87 and frontside:
            tangent=norm(-.55*tangent+.63*other-.21*X);L*=.91
        u=np.linspace(0,1,9);h=rng.uniform(.009,.027)*sc
        amp=rng.uniform(-.015,.015)
        points=origin+np.outer(u*L,tangent)+np.outer(-.006+h*np.sin(u*2.83)+.003*u,n)+np.outer(amp*np.sin(u*4.47),other)
        width=np.interp(u,[0,.22,.62,.89,1],[.0055,.0097,.0071,.0027,.00015])*sc
        gray=(abs(np.sin(az))>.60 and t>.68 and rng.random()<.17) or rng.random()<.023
        (greys if gray else clumps).append(tube(points,width,6,guide=n,flatten=.79))
        if i%10:
            for j in (-3,-1,1,3):
                q=points+(j*.33*other[None]+.9*n[None])*width[:,None];q+=np.outer(u**3,rng.uniform(-.008,.011)*other+rng.uniform(-.006,.011)*n)
                strands.append(tube(q,np.linspace(.00112,.000081,len(q)),4))
    for nm,mat,geo in [('Hair • curls','hair',clumps),('Hair • temple ash','streak',greys),('Hair • flyaways','hair',strands)]:
        pack.emit(nm,mat,join(geo),'Head')
