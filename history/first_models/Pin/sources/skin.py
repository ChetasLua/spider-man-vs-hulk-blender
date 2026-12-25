"""Fast world-space probes for volume preserving skin, S62–65. No render inputs."""
from stage import *
def product(a,b):
    u=a[...,:3];v=b[...,:3]
    q=a[...,3:]*v+b[...,3:]*u+np.cross(u,v)
    s=a[...,3:]*b[...,3:]-np.sum(u*v,axis=-1,keepdims=True)
    return np.concatenate([q,s],axis=-1)
def skin_matrix(q,t):
    Q=Rotation.from_matrix(q).as_quat()
    T=np.column_stack([t,np.zeros(len(q))])
    return Q,product(T,Q)*.5
def localize(mats,vertices,weights,sc,major):
    Q,D=skin_matrix(mats[:,:3,:3],mats[:,:3,3])
    sw=np.sign(Q@Q.T)[major]*weights
    q=np.einsum('vi,ij->vj',sw,Q,optimize=True);d=np.einsum('vi,ij->vj',sw,D,optimize=True)
    norm=np.linalg.norm(q,axis=1,keepdims=True)
    q/=norm;d/=norm
    tr=product(d,q*[-1,-1,-1,1])[:,:3]*2.
    rotor=Rotation.from_quat(q)
    return (rotor.apply(vertices)+tr)*sc
class Part:
    def __init__(self,sk,name,selector=None,step=1):
        self.sk=sk;self.sc=HS if sk.h else SS
        data=np.load(OUT/(sk.hero+'.npz'));manifest=json.loads(str(data['manifest']))
        j=next(i for i,a in enumerate(manifest) if a['name']==name);idx=f'{j}_'
        self.v=data[idx+'vertices'].astype(float);self.w=data[idx+'weights'].astype(float)/128
        self.g=manifest[j]['groups'];self.f=data[idx+'faces']
        if selector:
            good=np.ones(len(self.v),bool)
            if isinstance(selector,list):good=self.w[:,[self.g.index(n) for n in selector]].sum(1)>.1
            else:good=selector(self.v)
            self.v=self.v[good];self.w=self.w[good]
        self.v=self.v[::step];self.w=self.w[::step];self.label=name;self.dominant=self.w.argmax(1)
    def world(self,t):
        if len(self.g)==1:return app(t[self.g[0]],self.v)*self.sc
        return localize(np.stack([t[n] for n in self.g]),self.v,self.w,self.sc,self.dominant)
def motion():
    m=np.load(ART/'motions.npy');return lambda f,j:{n:v for n,v in zip((H if j else S).bones,m[int(j),f-F0])}
def scan(fList):
    parts=[
      Part(S,'Seamless athletic form',step=5),
      Part(S,'Glove.L',step=6),Part(S,'Glove.R',step=6),
      Part(S,'Mask • form',step=4),
      Part(H,'Anatomy • sculpted musculature',step=5),
      Part(H,'Sculpted hand.L',step=6),Part(H,'Sculpted hand.R',step=6)]
    run=motion()
    for f in fList:
        out=[]
        for part in parts:
            v=part.world(run(f,part.sk.h))
            local=slab(v);good=(v[:,0]>=-.68)&(v[:,0]<=1.1)&(v[:,1]>=-.55)&(v[:,1]<=.64)
            h=np.where(good,local[:,2],100)
            out.append(int(round(h.min()*1000)) if h.min()<.095 else '-')
            if part is parts[0]:hero=(v,h)
            if part is parts[4]:giant=(v,h)
        print(f,'plane min',*out,'worst S',hero[0][hero[1].argmin()].round(3),
            'floor',(round(hero[0][:,2].min()*1000),round(giant[0][:,2].min()*1000)),flush=True)
if __name__=='__main__':scan([2919,2920,2921,2923,2925,2926,2927,2928,2930,2933,2942,2947,2954,2958,2977,3004,3025,3041,3074,3131])
