"""Three-dimensional tailored suit, mandibles, eye surrounds and individually raised piping."""
from anatomy import *
P=Pack(Skeleton('Spider-Man'))
def mask():
    m=Field([-.122,-.188,1.506],[.122,.091,1.817],.00245)
    m.loft([(1.528,.009,.016,-.091),(1.534,.037,.048,-.084),(1.546,.054,.067,-.073),
           (1.572,.069,.088,-.061),(1.605,.078,.102,-.052),(1.644,.094,.11,-.045),
           (1.704,.099,.112,-.039),(1.748,.084,.099,-.038),(1.772,.060,.070,-.039),
           (1.785,.032,.042,-.040),(1.790,.003,.005,-.043)],.008,p=2.19)
    m.ell((0,-.144,1.637),(.021,.021,.04),.010)
    m.ell((0,-.137,1.585),(.038,.021,.030),.009)
    m.ell((0,-.129,1.553),(.036,.020,.020),.010)
    P.emit('Mask • form','red',m.mesh(),'Head')
    # Longitudinal seams radiate from between the lenses around the skull.
    def shell(rho,a):
        rho,a=np.broadcast_arrays(rho,a)
        d=unit(np.stack([np.sin(rho)*np.cos(a),-1.12*np.cos(rho),1.29*np.sin(rho)*np.sin(a)],axis=1))
        return m.cast(np.broadcast_to(V(0,-.045,1.669),d.shape),d,.035,.19,.00065)
    pipes=[];n=12
    for j in range(n):
        alpha=j*2*np.pi/n;t=np.linspace(.125,np.pi-.117,105)
        pipes.append(tube(shell(t,alpha),.00118,6))
    for idx,t in enumerate([.134,.492,.897,1.34,1.78,2.20,2.627,3.019]):
        aa=np.linspace(0,2*np.pi,180,endpoint=False)
        radius=t-([0,.049,.056,.037,.039,.041,.028,0][idx])*np.sin(aa*n*.5)**2
        pipes.append(tube(shell(radius,aa),.0011,6,closed=True))
    P.emit('Mask • radial seam relief','web',join(pipes),'Head')
    # Curved double gaskets flare toward the temples. The undersides close back into the mask.
    boundary=spl([[.010,1.670],[.017,1.658],[.037,1.644],[.056,1.641],[.071,1.651],
                  [.083,1.674],[.087,1.704],[.086,1.728],[.080,1.722],[.064,1.712],
                  [.043,1.703],[.024,1.689]],88,True)
    center=np.array([.049,1.676])
    black=[];ivory=[];trim=[]
    def curve(s,mag,depth):
        q=center+(boundary-center)*mag
        seed=np.column_stack([s*q[:,0],np.full(len(q),-.046),q[:,1]])
        p=m.cast(seed,-Y,.001,.17,0.)
        # Follow the oval surface normal; edge separation keeps relief clean in profile.
        axis=unit((p-V(0,-.041,1.660))*V(1.18,1.,.87))
        return p+axis*depth
    for s in (-1,1):
        layers=[(.982,-.0015),(1.,.0016),(.997,.0040),(.96,.0052),(.830,.0064),(.752,.0062),(.665,.0047),(.665,.0002)]
        black.append(strip(np.stack([curve(s,r,d) for r,d in layers]),True,flip=s<0))
        layers=[(.727,.0027),(.726,.0052),(.686,.0059)]+[(r,.006+.0017*(1-r*r)) for r in np.linspace(.675,.003,18)]
        ivory.append(strip(np.stack([curve(s,r,d) for r,d in layers]),False,True,flip=s<0))
        trim.append(tube(curve(s,.908,.00585),.00066,5,True))
    P.emit('Eyes • deep rolled bezel','rim',join(black),'Head')
    P.emit('Eyes • inner stepped trim','emblem',join(trim),'Head')
    P.emit('Eyes • curved diffusion shell','lens',join(ivory),'Head')
def ringsurf(g,z,ang,lift=.0005,limit=.24):
    z,ang=np.broadcast_arrays(z,ang)
    centers=np.stack([z*0,np.interp(z,[.87,1.4,1.50,1.549],[.004,.003,.001,-.011]),z],axis=1)
    rays=np.stack([np.sin(ang),-np.cos(ang),ang*0],axis=1)
    return g.cast(centers,rays,.002,limit,lift,27)
def arm_parameters(v):
    sk=P.sk;u=v.copy();u[:,0]=np.abs(u[:,0])
    bu='UpperArm.L';bf='Forearm.L'
    high=(u-sk.origin[bu])@sk.axes[bu];low=(u-sk.origin[bf])@sk.axes[bf]
    loc=np.where((low[:,2]>0)[:,None],low,high);t=np.where(low[:,2]>0,low[:,2]+sk.upper,high[:,2])
    return t,loc[:,0],loc[:,1]
def classify(v):
    # Continuous signed distances to the panel borders. The shader interpolates these
    # values over the actual skinned body, rather than a camera-facing decal.
    x,y,z=v.T;u=np.abs(x);theta=np.abs(np.arctan2(u,-y+.004))
    low=.941+.045*np.sin(theta)**2+.026*(theta>2.28)*(1-np.sin(theta))
    belt=.064+low
    limit=np.interp(z,[.93,1.017,1.105,1.201,1.242,1.30,1.41,1.465],[.58,.635,.645,.72,.88,1.195,1.54,2.57])
    front=np.maximum((limit-theta)*.135,z-1.458+.023*np.minimum(1,u/.178))
    core=np.minimum(z-low,np.maximum(front,belt-z))
    t,a,b=arm_parameters(v)
    sleeve=np.maximum.reduce([.077-t,a-.022-.009*np.cos(t*11),t-.382+.026*b/.056])
    join=ramp(u,.156,.239)*ramp(z,1.025,1.24)
    join=np.maximum(join,ramp(u,.248,.295))
    join=np.maximum(join,ramp(t,.006,.081)*ramp(u,.187,.241))
    join*=np.maximum(ramp(z,1.006,1.133),ramp(u,.249,.282))
    signed=core*(1-join)+sleeve*join
    # Boot opening slopes down on the inside.
    boot=.353+.021*np.tanh((u-.162)/.032)-z
    return np.maximum(signed,boot)
def seamcurves(v,f,level,tag,relief=.00075):
    """Physical thread paths from zero contours on a deformed rest-topology chart.
    Shared edge IDs stitch neighboring triangles. This follows the trapezius and
    both sides of the deltoid, where cylindrical ray projection loses the surface.
    """
    tris=np.concatenate((f[:,[0,1,2]],f[:,[0,2,3]]))
    verts=v[tris]
    loop_normals=np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0])
    normals=np.zeros_like(v)
    for i in range(3):np.add.at(normals,tris[:,i],loop_normals)
    normals=unit(normals)
    vals=level[tris];positive=vals>=0
    ok=np.any(positive,axis=1)&~np.all(positive,axis=1)
    t=tris[ok];b=positive[ok]
    edges=np.stack([t,np.roll(t,-1,axis=1)],axis=2)[b!=np.roll(b,-1,axis=1)]
    n=len(v);a,b=np.sort(edges,axis=1).T
    uid,flat=np.unique(a.astype(np.int64)*n+b,return_inverse=True)
    a,b=uid//n,uid%n;u=level[a]/(level[a]-level[b])
    p=v[a]+(v[b]-v[a])*u[:,None]
    no=unit(normals[a]+(normals[b]-normals[a])*u[:,None])
    p+=no*relief
    valid=(tag[a]+(tag[b]-tag[a])*u)>=0
    graph=[[] for j in range(len(uid))]
    for a0,b0 in flat.reshape(-1,2):
        if valid[a0] and valid[b0]:graph[a0].append(b0);graph[b0].append(a0)
    seen=np.zeros(len(uid),bool)
    for i in sorted(range(len(uid)),key=lambda j:len(graph[j])):
        if seen[i] or not graph[i]:continue
        cur=i;chain=[];closed=False
        while True:
            seen[cur]=True;chain.append(cur);nx=[k for k in graph[cur] if not seen[k]]
            if not nx:
                closed=bool(len(chain)>2 and i in graph[cur]);break
            cur=nx[0]
        if len(chain)<4:continue
        q=p[chain];perimeter=np.linalg.norm(np.diff(q,axis=0),axis=1).sum()
        if perimeter<.015:continue
        # Arc length resampling avoids a corkscrew at tiny triangle slivers.
        if closed:q=np.vstack([q,q[0]])
        t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        tt=np.linspace(0,t[-1],max(6,int(t[-1]/.0034)),endpoint=not closed)
        q=np.column_stack([np.interp(tt,t,d) for d in q.T])
        smooth=q*.5+np.roll(q,-1,axis=0)*.25+np.roll(q,1,axis=0)*.25
        if not closed:smooth[[0,-1]]=q[[0,-1]]
        yield smooth,closed
def panels(g,v,f):
    sk=P.sk;pipe=[];edging=[]
    x,y,z=v.T;u=abs(x);sig=np.where(x<0,-1.,1.)
    signed=classify(v)
    t,a,b=arm_parameters(v)
    blend=np.maximum(ramp(u,.136,.283)*ramp(z,1.023,1.251),ramp(u,.248,.325))
    angle=np.arctan2(u,-y+.003)
    torso=angle+.042*np.sin(angle*2)*np.exp(-((z-1.379)/.124)**2)
    # A virtual rounded shoulder under the fabric bridges the clavicle hollow;
    # the warp lines spread naturally instead of turning back into the armpit.
    nominal=np.maximum(.022,.129-1.06*np.maximum(0,z-1.413))
    polar=np.arctan2(u,nominal)
    polar=np.where(y>.003,np.pi-polar,polar)
    bridge=.85*ramp(z,1.349,1.43)*ramp(z,1.552,1.501)*ramp(abs(y-.003),.006,.035)
    torso=torso*(1-bridge)+polar*bridge
    arm=np.pi/2-(.282+.218*ramp(t,.08,.203))*np.arctan2(b,a)
    meridian=(1-blend)*torso+blend*arm
    seam=sig*np.sin(10*meridian)
    wave=np.sin(angle)**2
    neck=ramp(z,1.492,1.558)
    belt=ramp(z,1.13,.98)
    t0=z-(.034+.010*belt)*wave*(1-neck)-.054*ramp(u,.128,.276)-.023*belt*ramp(angle,2.03,3.142)
    t1=1.413-.879*t+.004*np.sin(10*t)
    h=(1-blend)*t0+blend*t1-.0059*seam**2
    band=np.interp(h,[.782,.89,.941,.995,1.053,1.113,1.178,1.241,1.305,1.369,1.428,1.469,1.501,1.526,1.548,1.57,1.63],np.arange(17))
    across=np.sin(np.pi*band)
    leg=sk.origin['Shin.L'];B=sk.axes['Shin.L']
    k=v.copy();k[:,0]=u;local=(k-leg)@B
    boot=np.arctan2(local[:,0],local[:,1])
    marker=np.sin(5*boot)
    shin=(local[:,2]-.0035*(marker**2))/.0415
    for iso,allow,rad in [(seam,np.minimum(signed+.0017,z-.868),.00113),
                       (across,np.minimum(signed+.0016,z-.86),.00107),
                       (marker,np.minimum(signed,z-.064),.00104),
                       (np.sin(np.pi*shin),np.minimum(signed,z-.049),.00103),
                       (signed,np.ones(len(z)),.00149)]:
        if iso is marker:allow=np.minimum(allow,.43-z)
        elif rad==.00103:allow=np.minimum(allow,.433-z)
        for pts,closed in seamcurves(v,f,iso,allow,.00082):
            (edging if iso is signed else pipe).append(tube(pts,rad,6,closed=closed))
    for s in (-1,1):
        k='Foot'+sfx(s);a=sk.origin[k]
        for xo in [-.040,-.02,0,.02,.040]:
            vv=np.linspace(.029,.208,56)
            base=a+np.stack([s*(vv*0+xo),-vv,np.full(len(vv),-.052)],axis=1)
            p=g.cast(base,Z,.001,.147,.0008);p=p[(np.abs(g.sample(p))<.0022)&(p[:,2]<.073)]
            if len(p)>2:pipe.append(tube(p,.00105,5))
        for yi in [.072,.105,.138,.171,.202]:
            xo=np.linspace(-.066,.066,56)
            base=a+np.stack([s*xo,-yi+.004*np.cos(xo*150),xo*0-.053],axis=1)
            p=g.cast(base,Z,.001,.125,.00085);p=p[np.abs(g.sample(p))<.0023]
            if len(p)>2:pipe.append(tube(p,.00096,5))
    P.emit('Suit • raised radial web','web',join(pipe))
    P.emit('Suit • fitted panel welts','rim',join(edging))
def emblem(g,rear=False):
    num=1.12 if rear else 1.
    n=Y if rear else -Y;z0=1.335 if rear else 1.333
    def push(xz,extra=.002):
        base=np.column_stack([xz[:,0]*num,np.zeros(len(xz)),z0+xz[:,1]*num])
        return g.cast(base,n,.005,.183,extra)
    parts=[]
    c=push(np.array([[0,-.013],[0,.004]]))
    parts.append(oval(c[0],V(.0125,.0050,.021)*num,n=24,m=15,p=.88))
    parts.append(oval(c[1],V(.0117,.0054,.0089)*num,n=22,m=12,p=.84))
    legs=[
        [[.006,.001],[.027,.012],[.053,.023],[.064,.032],[.065,.054],[.053,.075],[.046,.082]],
        [[.009,.002],[.024,.011],[.037,.019],[.039,.031],[.037,.050],[.031,.059]],
        [[.005,-.002],[.022,-.008],[.037,-.018],[.038,-.036],[.030,-.058],[.023,-.069]],
        [[.006,-.004],[.033,-.012],[.058,-.026],[.064,-.038],[.055,-.068],[.043,-.083]]]
    if rear:
        legs=[[[.008,.006],[.036,.02],[.061,.047],[.067,.08],[.055,.100]],
              [[.008,.005],[.028,.019],[.038,.053],[.032,.073]],
              [[.007,-.003],[.024,-.018],[.037,-.049],[.030,-.081]],
              [[.008,-.002],[.046,-.022],[.065,-.049],[.062,-.087],[.052,-.103]]]
    for side in (-1,1):
        for i,line in enumerate(legs):
            path=spl(np.array(line)*[side,1],48)
            width=np.interp(np.linspace(0,1,48),[0,.30,.57,.85,1.],[.0031,.0038,.0049,.0027,.00017])*num*(1.34 if rear else 1)
            parts.append(tube(push(path,.0024),width,9,guide=n,flatten=.62))
    P.emit('Crest • '+('back' if rear else 'chest'),'crest' if rear else 'emblem',join(parts))
def gauntlets():
    sk=P.sk;metals=[];pads=[]
    for s in (-1,1):
        b='Forearm'+sfx(s);B=sk.axes[b];o=sk.origin[b]
        for offset in (-.014,.014):
            center=o+B@V(-.033,offset,.213)
            metals.append(oval(center,(.011,.0095,.042),B,n=16,m=14,p=.49))
            for z in (-.025,.016):pads.append(oval(center+B[:,2]*z,(.0119,.0108,.0039),B,n=16,m=9,p=.59))
        pads.append(oval(o+B@V(-.034,0,.215),(.009,.026,.045),B,n=16,m=14,p=.55))
        for t in (.161,.24):
            x,y=circles(53);rad=.047 if t<.18 else .035
            p=o+np.stack([x*rad,y*(rad+.002),t+0*x],axis=1)@B.T
            pads.append(tube(p,.0028,8,True))
        ankle=sk.origin['Foot'+sfx(s)]
        pads.append(oval(ankle+V(0,-.082,-.071),(.061,.152,.005),n=38,m=10,p=.81))
    P.emit('Web shooters • receiver','rim',join(pads))
    P.emit('Web shooters • cartridges','metal',join(metals))
if __name__=='__main__':
    g=body(P.sk);v,f=g.mesh(2)
    tone=np.clip(.5+classify(v)*28,0,1)
    P.emit('Seamless athletic form','suit',(v,f),tone=tone)
    panels(g,v,f);emblem(g);emblem(g,True);gauntlets()
    for s in (-1,1):hand(P,s)
    mask();P.save()
