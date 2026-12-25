"""Physical contact audit, independent of camera projection.
Surface depth is an estimate on the rest-weighted mesh; not a finite element solver.
Metrics are kept separate from the native Blender replay verification.
"""
from tailor import *
def tracks(m):
    tri=m.f[:,:3]
    def sample(geo):
        u=np.zeros_like(geo)
        x,y,z=(geo[tri[:,k]] for k in range(3));n=np.cross(y-x,z-x)
        for i in range(3):np.add.at(u,tri[:,i],n)
        u=wind(u)
        if np.sum((geo-geo.mean(0))*u)<0:u*=-1.
        tree=cKDTree(geo)
        def closest(test):
            d,i=tree.query(test)
            h=np.sum((test-geo[i])*u[i],axis=1)
            return d,h
        return closest
    return sample
def slice_part(p,step):
    p.v=p.v[::step];p.w=p.w[::step];p.dominant=p.dominant[::step];return p
def scan(frames):
    TR=motion();hand=patched(H,1);fist=slice_part(patched(H,-1),13);gloves=[slice_part(patched(S,s),11) for s in (-1,1)]
    m=Part(S,'Mask • form');arm=Part(S,'Seamless athletic form',step=13)
    hero=Part(S,'Seamless athletic form');face=tracks(m)(m.v*SS);fore=tracks(hand);suit=tracks(hero)
    index=hand.w[:,[i for i,k in enumerate(hand.g) if k.startswith('Index')]].sum(1)>.32
    thumb=hand.w[:,[i for i,k in enumerate(hand.g) if k.startswith('Thumb')]].sum(1)>.32
    p={};unseen=[]
    for f in frames:
        s=TR(f,0);h=TR(f,1);G=hand.world(h)
        world=arm.world(s)
        mask=(G[::4]-s['Head'][:3,3]*SS)@s['Head'][:3,:3]
        d,height=face(mask)
        out={}
        for label,ids in [('index',index[::4]),('thumb',thumb[::4]),('hand',np.ones_like(height,dtype=bool))]:
            ok=ids&(d<.056)
            out[label]=[d[ids].min(),height[ok].min() if ok.any() else .1]
        if f>=2944:
            green=fore(G)
            for tag,glove in zip(('red.R','red.L'),gloves):
                x=glove.world(s);dv,dh=green(x);ok=dv<.038
                out[tag]=[dv.min(),dh[ok].min() if ok.any() else .1]
        if f<2956 or f in [2977,2994,3009,3025,3048,3060,3074,3100,3131]:
            near=suit(hero.world(s))
            for tag,x in [('fist against torso',fist.world(h)),('palm against torso',G[::15]),('red.L against suit',gloves[1].world(s)),('red.R against suit',gloves[0].world(s))]:
                d,y=near(x);ok=d<.064
                out[tag]=[d.min(),y[ok].min() if ok.any() else .1]
        plane=slab(world);window=(world[:,0]>=-.68)&(world[:,0]<=1.10)&(world[:,1]>=-.55)&(world[:,1]<=.64)
        out['slab']=[world[:,2].min(),plane[window,2].min()]
        p[f]={k:np.round(np.asarray(v)*1e3,3).tolist() for k,v in out.items()}
        if f%20==0:print(f,flush=True)
    return p
def summary(p):
    frames=sorted(p.keys())
    names=set().union(*[list(x) for x in p.values()])
    for n in sorted(names):
        fs=[f for f in frames if n in p[f] and (f>=2948 or 'against' in n or n=='slab')]
        if not fs:continue
        x=np.array([p[f][n] for f in fs])
        print(n,'nearest(max)',round(x[:,0].max(),1),'at',fs[x[:,0].argmax()],'deepest',round(x[:,1].min(),1),'at',fs[x[:,1].argmin()],'median',np.median(x[:,1]).round(1))
if __name__=='__main__':
    seq=[2919,2921,2923,2926,2927,2929,2933,2944,2947,2954,2958,2977,2987,2994,3009,3025,3048,3056,3060,3074,3100,3131]
    p=scan(list(range(F0,F1+1)) if '--full' in sys.argv else seq)
    summary(p)
    (CACHE/'contact.json').write_text(json.dumps(p,indent=1))
