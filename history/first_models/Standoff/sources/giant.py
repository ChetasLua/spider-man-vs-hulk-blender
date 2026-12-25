"""Anatomy, imperfect trouser shell, sewn details and facial sculpt."""
from anatomy import *
P=Pack(Skeleton('Hulk'))
rng=np.random.default_rng(40514)
def trousers(g):
    sk=P.sk
    sl=g.area(V(0,0,1.052),V(.577,.385,.67));offset=np.array([a.start for a in sl])
    c=Field(g.o+offset*g.step,g.o+(offset+np.array([2,2,2]))*g.step,g.step)
    c.d=g.d[sl].copy();c.shape=np.array(c.d.shape);c.axes=[axis[part] for axis,part in zip(g.axes,sl)]
    x,y,z=[c.axes[0][:,None,None],c.axes[1][None,:,None],c.axes[2][None,None,:]]
    ax=abs(x);ang=np.arctan2(y,ax-(.183+.122*(1.325-z)))
    cutoff=1.526+.031*(ax/.31)**2+.018*y-.013*np.exp(-(x/.11)**2)
    wav=(.012*np.sin(5*ang+12*z)+.018*np.sin(9*ang-18*z)+.011*np.cos(27*ang))
    ripples=z+.033*np.sin(4*ang+6*z)+.031*np.cos(2*ang+14*z)
    tuck=.0105*np.cos(56*ripples+.11*np.sin(19*ang))+.0032*np.sin(96*ripples+ang)
    # Creases cluster just below the waistband and near both bent knees.
    folds=np.exp(-((z-1.325)/.145)**2)+.87*np.exp(-((z-.78)/.143)**2)
    d=.021+.0025*np.cos(61*x+15*y+23*z)+tuck*folds+.0049*np.maximum(0,np.cos(18*ang+9*z))
    # Normalize the cloth offset where the skin field changes steepness at muscle joins.
    slope=np.sqrt(sum(g1*g1 for g1 in np.gradient(c.d,c.step)))
    c.d-=np.maximum(.014,d)*(.64+.36*ramp(z,1.56,1.465))*np.clip(slope,.66,1.10)
    c.loft([(1.08,.102,.114,.004),(1.119,.25,.171,.0),(1.193,.345,.207,.02),
         (1.282,.351,.229,.036),(1.39,.314,.19,.008),(1.47,.281,.178,-.001)],k=.044,p=2.62)
    hem=.627+.054*np.sin(3*ang+.034*z)+.033*np.cos(8*ang)+.029*np.sin(15*ang+73*x)+.015*np.sin(45*ang+82*z)+wav
    # A torn front seam, holes in both legs and a slit on the outer left thigh.
    rip=.011*np.sin(72*z+18*x)+.006*np.cos(146*z-8*x)+.006*np.sin(182*z+42*x)
    opening=np.maximum(0,.089*np.sqrt(np.maximum(0,1-((z-.791)/.26)**2)))+rip
    center=-.273+.15*(z-.78)+.015*np.sin(22*z)
    main=np.minimum.reduce(np.broadcast_arrays(opening-abs(x-center),1.061-z,-.069-y))
    small=np.minimum.reduce(np.broadcast_arrays(.026+rip-np.abs(x+.305-.35*(z-1.055)),1.178-z,z-1.033,-.115-y))
    left=np.minimum.reduce(np.broadcast_arrays(.036+rip-np.abs(x-.309+.04*np.sin(17*z)),.929-z,z-.52,-.073-y))
    outer=np.minimum.reduce(np.broadcast_arrays(.040+.01*np.sin(47*z)+rip-np.abs(y+.018),1.115-z,z-.873,x-.34))
    c.d[:]=np.maximum(c.d,np.maximum(np.maximum(main,small),np.maximum(left,outer)))
    c.d[:]=np.maximum(c.d,np.maximum(z-cutoff,hem-z))
    # Thin color variations at the hems are geometric flaps, not alpha maps.
    from scipy.ndimage import gaussian_filter
    c.d=gaussian_filter(np.clip(c.d,-.048,.048),.61)
    v,f=c.mesh(2)
    P.emit('Torn corduroy • continuous shell','cloth',(v,f),sub=1)
    def waist(a,off,extra=.002):
        a,off=np.broadcast_arrays(a,off);t=np.sin(a)
        levels=1.526+.031*t*t-.013*np.exp(-((.31*t)/.11)**2)+off
        centers=np.stack([a*0,a*0,levels],axis=1)
        rays=np.stack([t,-np.cos(a),a*0],axis=1)
        return g.cast(centers,rays,.04,.45,.017+extra)
    a=np.linspace(0,2*np.pi,174,endpoint=False)
    ring=np.stack([waist(a,t,r) for t,r in [(-.069,.0005),(-.067,.006),(-.060,.010),(-.008,.010),(-.001,.007),(.002,.0005)]])
    P.emit('Waistband • double fold','cloth',strip(ring,False,False),solid=.006)
    thread=[];strips=[]
    for t in (-.056,-.010):thread.append(tube(waist(a,t,.011),.0019,6,closed=True))
    for aa in [.56,-.56,1.44,-1.44,2.43,-2.43,np.pi]:
        bands=[]
        for z0 in [-.084,-.079,-.017,.002,.006]:
            phi=np.linspace(aa-.057,aa+.057,10)
            bands.append(waist(phi,z0,.015))
        strips.append(strip(np.stack(bands),False,False))
    for s in (-1,1):
        t=np.linspace(0,1,52);z=1.423-.53*t
        side=V(1,0,0)*s
        p=np.stack([z*0+s*.225,.006+.019*np.sin(t*2.2),z],axis=1)
        surf=c.cast(p,side,.012,.32,.002)
        good=np.linalg.norm(np.diff(surf,axis=0),axis=1)<.048
        for run in np.split(np.arange(len(t)),np.flatnonzero(~good)+1):
            if len(run)>2:strips.append(tube(surf[run],.0044,6))
    for dx in [0,.009]:
        p=spl([[.014+dx,0,1.46],[.013+dx,0,1.397],[.012+dx,0,1.29],[-.017+dx,0,1.245]],39)
        thread.append(tube(c.cast(p,-Y,.068,.35,.004),.0019,6))
    P.emit('Belt loops and side welts','seam',join(strips),solid=.003)
    P.emit('Fly and topstitching','thread',join(thread))
    p=waist(np.array([.01]),-.03,.011)[0]
    P.emit('Oxidized waist stud','copper',oval(p,[.014,.006,.014],n=19,m=9))
    # Loose selvedge bridges; each end follows the leg rig.
    fibers=[]
    for j in range(58):
        sign=rng.choice([-1,1]);zz=rng.uniform(.70,1.017 if sign<0 else .868)
        x0=(-.273+.15*(zz-.78)+.015*np.sin(22*zz)) if sign<0 else (.309-.04*np.sin(17*zz))
        wide=.089*np.sqrt(max(0,1-((zz-.791)/.26)**2)) if sign<0 else .036
        edge=rng.choice([-1,1])
        vv=np.linspace(0,1,10);L=rng.uniform(.011,.043);dd=wide-vv*L
        p=np.stack([x0+dd*edge,np.zeros_like(vv),zz-vv**2*rng.uniform(.008,.04)],axis=1)
        vv2=g.cast(p,-Y,.001,.42,.027)
        if np.max(np.abs(np.diff(vv2[:,1])))<.025:fibers.append(tube(vv2,np.linspace(.00185,.00037,len(vv)),5))
    P.emit('Frayed tears • threads','thread',join(fibers))
def vascular(g):
    sk=P.sk;parts=[]
    def vein(seq,radius,how='cast'):
        p=spl(seq,50)
        q=g.cast(np.stack([p[:,0],p[:,1]*0,p[:,2]],axis=1),-Y,.01,.42,-.0018) if how=='cast' else g.snap(p,-.0022,8)
        w=np.linspace(0,np.pi,len(q));r=radius*(np.sin(w)**.57+.037)
        if np.max(np.abs(np.diff(q,axis=0)))<.025:parts.append(tube(q,r,6))
    for s in (-1,1):
        a=sfx(s)
        def at(key,*args):return sk.at(key+a,args)
        for phase in (.21,.89,-.58):
            pts=[]
            for t in np.linspace(.035,.398,10):
                ang=phase+.2*np.sin(t*9+s*2)+rng.uniform(-.04,.04)
                length=.160-.070*ramp(t,.19,.44)
                pts.append(at('Forearm',length*np.cos(ang),length*np.sin(ang),t))
            vein(pts,.0048 if phase==.21 else .0034,'snap')
        for phase in (.64,1.14):
            pts=[]
            for t in np.linspace(.032,.511,12):
                ang=phase+.19*np.cos(t*14+1.)+.3*t+rng.uniform(-.032,.032)
                length=.19-.055*ramp(t,.35,.55)
                pts.append(at('UpperArm',length*np.cos(ang),length*np.sin(ang),t))
            vein(pts,.0053,'snap')
        vein([[s*x,0,z] for x,z in [(.403,2.196),(.372,2.148),(.35,2.13),(.342,2.128),(.329,2.1),(.288,2.079),(.276,2.055),(.26,2.031)]],.0046)
        vein([[s*x,0,z] for x,z in [(.332,2.105),(.315,2.113),(.302,2.122),(.291,2.119),(.262,2.139)]],.0036)
        vein([[s*x,0,z] for x,z in [(.216,1.54),(.238,1.599),(.249,1.61),(.283,1.653)]],.0032)
        vein([[s*x,0,z] for x,z in [(.136,2.362),(.142,2.321),(.13,2.299),(.12,2.281),(.079,2.253)]],.0045)
    P.emit('Veins • deltoid and radial relief','vein',join(parts))
def feet(g):
    nails=[];parts=[]
    for s in (-1,1):
        ankle=P.sk.origin['Foot'+sfx(s)]
        for i in range(5):
            xx=-.084+i*.045
            p=ankle+V(s*xx,-.336+i*.014,-.087)
            p=g.cast(np.array([p]),Z,.001,.070,.0004)[0]
            nails.append(oval(p,[.0182-i*.0018,.0241-i*.0022,.0048],R(0,8,0),n=16,m=9,p=.73))
    P.emit('Toenails • polished high points','nail',join(nails))
def physique():
    g=body(P.sk);v,f=g.mesh(3);P.emit('Anatomy • sculpted musculature','skin',(v,f))
    vascular(g);trousers(g);feet(g)
    for side in (-1,1):hand(P,side)
if __name__=='__main__':
    from fury import face
    physique();face(P);P.save()
