"""Generate native skinned inserts in the *undeformed* mesh via Blender BVHs.
All coordinates are measured along the attached actors' own skin triangles.
No textures, external models, projection or screen data enter this pass.
"""
from pathlib import Path
import sys,math,json
ART=Path(__file__).resolve().parent;SIB=ART.parents[1]/'Standoff'
sys.path.insert(0,str(SIB/'sources'))
from rig_spec import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S=Skeleton('Spider-Man');H=Skeleton('Hulk')
cache=np.load(ART/'tailor.npz')
rng=np.random.default_rng(621365)
DUMP={};PARTS=[]
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)
def sampled(q,p,s):return np.asarray(q)+np.asarray(p)*np.asarray(s)
def taper(n,a,b):return np.linspace(a,b,n)
def phase(n):return np.arange(n)*np.pi*2./n
class Surface:
    def __init__(self,sk,name):
        self.sk=sk;src=np.load(SIB/'scratch'/(sk.hero+'.npz'))
        manifest=json.loads(str(src['manifest']))
        idx=next(i for i,v in enumerate(manifest) if v['name']==name)
        self.g=manifest[idx]['groups']
        if name+'/vertices' in cache:
            self.v=cache[name+'/vertices'];self.w=cache[name+'/weights'].astype('f8')/256.
        else:
            self.v=src[f'{idx}_vertices'];self.w=src[f'{idx}_weights'].astype('f8')/128.
        f=src[f'{idx}_faces'];quad=f[:,2]!=f[:,3]
        self.f=np.vstack([f[:,:3],f[quad][:,[0,2,3]]]).astype('i')
        self.bvh=BVHTree.FromPolygons(self.v.tolist(),self.f.tolist(),all_triangles=True)
        normals=np.zeros_like(self.v)
        a,b,c=(self.v[self.f[:,i]] for i in range(3));w=np.cross(b-a,c-a)
        for k in range(3):np.add.at(normals,self.f[:,k],w)
        self.n=unit(normals)
    def rays(self,p,d,limit=1.1):
        orig,direc=np.broadcast_arrays(p,d);direc=unit(direc)
        points=[];normals=[];ids=[]
        for v,u in zip(orig,direc):
            q,n,i,h=self.bvh.ray_cast(Vector(v),Vector(u),limit)
            if i is None:
                q,n,i,h=self.bvh.find_nearest(Vector(v))
                if i is None:raise ValueError('uncovered surface')
            ids.append(i);points.append(tuple(q));normals.append(tuple(n))
        points=np.array(points);tri=self.f[ids]
        v=self.v[tri].astype(float)
        e1=v[:,1]-v[:,0];e2=v[:,2]-v[:,0];r=points-v[:,0]
        C=np.cross(e1,e2)
        def dot(x,y):return np.einsum('ij,ij->i',x,y)
        den=np.maximum(dot(C,C),1.e-22)
        u=dot(C,np.cross(r,e2))/den;t=dot(C,np.cross(e1,r))/den
        wt=np.maximum(np.stack([1-u-t,u,t],axis=1),0);wt/=wt.sum(1)[:,None]
        W=np.einsum('ik,ikj->ij',wt,self.w[tri])
        N=unit(np.einsum('ik,ikj->ij',wt,self.n[tri]))
        N=np.where((dot(N,direc)<0)[:,None],-N,N)
        return points,N,W
class Part:
    def __init__(self,surf,tag,material):
        self.v=[];self.w=[];self.f=[];self.src=surf;self.tag=tag;self.mat=material;self.n=0
    def patch(self,v,w,faces):
        self.v.append(np.asarray(v));self.w.append(np.asarray(w));self.f.append(np.asarray(faces)+self.n);self.n+=len(v)
    def tube(self,q,n,w,r,closed=False,stretch=.76,k=6,lift=.0):
        q=np.asarray(q);r=np.broadcast_to(np.asarray(r).reshape(-1),(len(q),))
        q=q+n*np.broadcast_to(np.atleast_1d(lift),(len(q),))[:,None]
        d=np.roll(q,-1,axis=0)-np.roll(q,1,axis=0)
        if not closed:d[0]=q[1]-q[0];d[-1]=q[-1]-q[-2]
        s=unit(np.cross(n,d));a=unit(np.cross(d,s))
        theta=phase(k)
        loop=np.cos(theta)[None,:,None]*s[:,None,:]+stretch*np.sin(theta)[None,:,None]*a[:,None,:]
        v=q[:,None,:]+r[:,None,None]*loop
        sizes=len(q);nm=k*sizes
        i=np.arange(nm if closed else nm-k)
        j=(i//k)*k+(i+1)%k
        f=np.stack([i,j,(j+k)%nm,(i+k)%nm],axis=1)
        if self.mat=='web':
            valid=np.linalg.norm(q[(i//k+1)%len(q)]-q[i//k],axis=1)<.0076
            f=f[valid]
        self.patch(v.reshape(-1,3),np.repeat(w,k,axis=0),f)
    def emit(self):
        v=np.vstack(self.v);w=np.vstack(self.w);f=np.vstack(self.f)
        i=len(PARTS);ids=np.flatnonzero(w.max(0)>.001)
        w=w[:,ids];w=np.maximum(w,0.);w[w<.001]=0.;w/=w.sum(1)[:,None]
        c=np.rint(w*256).astype('i');c[np.arange(len(c)),c.argmax(1)]+=256-c.sum(1)
        assert c.min()>=0 and np.isfinite(v).all()
        PARTS.append(dict(name=self.tag,material=self.mat,actor=int(self.src.sk.h),groups=[self.src.g[k] for k in ids]))
        DUMP[f'{i}/v']=v.astype('f');DUMP[f'{i}/w']=c.astype('u2');DUMP[f'{i}/f']=f.astype('i')
        print('SKIN',self.tag,len(v),len(f),flush=True)
class Side:
    def __init__(self,sk,s):
        self.sk=sk;self.s=s;self.a=sfx(s);h='Hand'+self.a
        self.orig=sk.origin[h];self.B=sk.axes[h];self.size=sk.hand_scale
        self.skin=Surface(sk,('Sculpted hand' if sk.h else 'Glove')+self.a)
    def local(self,p,d):return self.skin.rays(self.orig+np.einsum('...j,ij->...i',self.size*p,self.B),np.einsum('...j,ij->...i',d,self.B),.216)
    def ray(self,j,t,angle):
        t,angle=np.broadcast_arrays(t,angle);n=['Index','Middle','Ring','Little','Thumb'][j]
        bones=[n+'.0'+str(k+1)+self.a for k in range(3)]
        dist=np.array([self.sk.dist(b) for b in bones])
        u=np.r_[0.,np.cumsum(dist)]/dist.sum()
        pts=np.array([self.sk.origin[b] for b in bones]+[self.sk.tail[bones[-1]]])
        center=np.stack([np.interp(t,u,pts[:,k]) for k in range(3)],axis=1)
        axis=norm(pts[-1]-pts[0]);x=self.B[:,0]
        x=norm(x-axis*(axis@x));y=self.s*norm(np.cross(axis,x))
        direction=np.cos(angle)[:,None]*x+np.sin(angle)[:,None]*y
        return self.skin.rays(center,direction,.084)
def web(s):
    h=Side(S,s);part=Part(h.skin,'S  /  Knitted web • gloves'+h.a,'web')
    # Continue cuff warp into the dorsal metacarpals. Sparse inset diamonds
    # preserve the finger seams without skeletonizing the small hand.
    for j,ring in enumerate([-.013,.044,.105,.168]):
        angle=phase(74)
        p=np.stack([0*angle,0*angle,ring-.0055*np.sin(5*angle)**2],axis=1)
        d=np.stack([np.cos(angle),np.sin(angle),0*angle],axis=1)
        q,n,w=h.local(p,d)
        part.tube(q,n,w,.00085 if j>0 else .00105,True,.64,6,.00044)
    for j in range(10):
        ang=2*math.pi*j/10;z=np.linspace(-.013,.178,34)
        d=np.repeat(V(math.cos(ang),math.sin(ang),0.)[None,:],len(z),axis=0)
        p=np.stack([0*z,0*z,z],axis=1)
        q,n,w=h.local(p,d);part.tube(q,n,w,.00079,False,.69,6,.00031)
    for j in range(5):
        frac=[.274,.557,.820] if j<4 else [.467,.702,.870]
        for t in frac:
            angle=phase(36)
            q,n,w=h.ray(j,t-.015*np.sin(angle*2.)**2,angle)
            part.tube(q,n,w,.000696,True,.68,6,.00038)
        for a in (-.06,math.pi):
            t=np.linspace(.039 if j<4 else .369,.911,37)
            q,n,w=h.ray(j,t,a+.13*(t-.28))
            part.tube(q,n,w,.00061*(.84+np.sin(np.pi*t)*.16),False,.69,6,.00030)
    part.emit()
def giant(s):
    h=Side(H,s)
    nail=Part(h.skin,'H  /  Pressure • nail beds'+h.a,'nail')
    furrow=Part(h.skin,'H  /  Pressure • articular folds'+h.a,'fold')
    ridge=Part(h.skin,'H  /  Pressure • fold banks'+h.a,'bank')
    for j in range(5):
        # Closed keratin plates, wrapped to the opposite sides of the rounded
        # distal phalanx. The edge sinks in rather than floating above the tip.
        rows=[(1.,-.00062),(.989,.00024),(.939,.00093),(.76,.00120),(.47,.00147),(.15,.00172),(.001,.00178)]
        angle=phase(42);v=[];wt=[]
        for frac,lift in rows:
            x=np.cos(angle);y=np.sin(angle)
            # slightly straighter free edge, crescent cuticle
            t=(.873 if j<4 else .875)+.107*frac*np.sign(y)*abs(y)**.79
            ang=.727*frac*np.sign(x)*abs(x)**.81*(1+.13*y)
            q,n,w=h.ray(j,t,ang)
            v.extend(q+n*lift);wt.extend(w)
        i=np.arange((len(rows)-1)*len(angle));b=(i//len(angle))*len(angle)+(i+1)%len(angle)
        faces=np.stack([i,b,b+len(angle),i+len(angle)],axis=1)
        if s>0:faces=faces[:,::-1]
        nail.patch(v,wt,faces)
        for k,t0 in enumerate(([.336,.389,.438,.635,.687] if j<4 else [.52,.632,.711])):
            m=20;u=np.linspace(-1.,1.,m)
            a=u*(1.28-.2*(k%2))+.06*np.sin(5*u+1.4*j)+.08*(k-2)
            t=t0+.009*np.sin(3*u+j*.24)+.014*u**2
            pulse=np.power(np.maximum(.0001,1.-u*u),.49)
            q,n,w=h.ray(j,t,a)
            furrow.tube(q,n,w,.00086*pulse,False,.55,5,.00001)
            q,n,w=h.ray(j,t+.0099,a)
            ridge.tube(q,n,w,.00125*pulse,False,.45,6,.00014)
    nail.emit();furrow.emit();ridge.emit()
def tether():
    skin=Surface(H,'Anatomy • sculpted musculature')
    silks=Part(skin,'H  /  Slipping silk • compression turns','silk')
    # Tension arcs cross behind the actor too. Parallel filaments vary in height
    # and thickness. The twist and stretch come from the same FK influences.
    for j,(z,amp,phi,r) in enumerate([(1.523,.042,.117,.00134),(1.591,.053,-.414,.00196),(1.672,.086,-.29,.0024),
                      (1.695,.081,-.22,.00104),(1.763,.047,.54,.00154),(1.779,.046,.47,.00089),(1.86,.069,-.93,.00139),
                      (2.06,.156,-.25,.00171),(2.082,.161,-.24,.00096)]):
        a=phase(225);h=z+amp*np.cos(a-phi)+.009*np.sin(4*a+j*1.6)+.0036*np.cos(7*a-j*.46)
        o=np.stack([a*0,a*0,h],axis=1);direction=np.stack([np.cos(a),np.sin(a),0*a],axis=1)
        q,n,w=skin.rays(o,direction)
        silks.tube(q,n,w,r*(.92+.15*np.sin(a*9.+j)),True,.91,6,.0018)
    for side in (-1,1):
        b='Forearm'+sfx(side);B=H.axes[b];root=H.origin[b]
        rings=[(.125,.026,.079,.00231),(.155,.033,.47,.00094),(.321,.023,-.154,.00085)] if side>0 else [(.118,.026,.145,.00193),(.13,.025,.467,.001),(.243,.017,.97,.00167)]
        for j,(z,amp,phi,r) in enumerate(rings):
            a=phase(117);h=z+amp*np.cos(a-phi)+.003*np.sin(4*a+j*1.69)
            q,n,w=skin.rays(root+h[:,None]*B[:,2],np.cos(a)[:,None]*B[:,0]+np.sin(a)[:,None]*B[:,1])
            silks.tube(q,n,w,r*(.65+.095*np.cos(a*7.-j)),True,.92,6,.0014)
    silks.emit()
def down():
    # Sparse short shafts lean toward the wrist. Every root keeps the weights of
    # its underlying triangle. No image cards and no simulation dependency.
    sources=[(Surface(H,'Anatomy • sculpted musculature'),a) for a in ('.L','.R')]
    for src,a in sources:
        Z=H.axes['Forearm'+a][:,2];o=H.origin['Forearm'+a];L=H.lower
        pa=Part(src,'H  /  Fine hair • forearm'+a,'hair')
        count=2100 if a=='.L' else 820
        t=rng.uniform(.16,.927,count);angles=rng.uniform(-2.2,2.37,count)
        direction=np.cos(angles)[:,None]*H.axes['Forearm'+a][:,0]+np.sin(angles)[:,None]*H.axes['Forearm'+a][:,1]
        q,n,w=src.rays(o+(t*L)[:,None]*Z,direction)
        shafts(pa,q,n,w,Z,.0109,.000176);pa.emit()
    h=Side(H,1)
    pa=Part(h.skin,'H  /  Fine hair • back of hand','hair')
    count=985
    t=rng.uniform(.001,.174,count);s=rng.uniform(-.079,.07,count)
    q,n,w=h.local(np.stack([t*0,s,t],axis=1),X)
    shafts(pa,q,n,w,h.B[:,2],.00685,.000139);pa.emit()
def shafts(pa,q,n,w,z,length,diam):
    count=len(q);b=unit(np.cross(n,z));d=unit(np.cross(b,n))
    phi=rng.normal(.12,.63,count);u=d*np.cos(phi)[:,None]+b*np.sin(phi)[:,None]
    t=np.linspace(0,1,5);size=rng.uniform(.41,1.47,count)[:,None,None]*length
    rise=rng.uniform(.086,.37,count)[:,None,None]
    eta=rng.normal(0,.084,count)[:,None,None]
    curve=q[:,None,:]-.00014*n[:,None,:]+size*(u[:,None,:]*t[None,:,None]+n[:,None,:]*(.082*np.sin(np.pi*t)[None,:,None]+rise*t[None,:,None])+b[:,None,:]*eta*np.sin(t[None,:,None]*5.))
    axis=unit(np.gradient(curve,axis=1));r=unit(np.cross(n[:,None,:],axis));s=unit(np.cross(axis,r))
    a=phase(3);circle=np.cos(a)[None,None,:,None]*r[:,:,None,:]+np.sin(a)[None,None,:,None]*s[:,:,None,:]
    radii=diam*(1.05-.97*t)[None,:,None,None]*rng.uniform(.61,1.20,count)[:,None,None,None]
    v=curve[:,:,None,:]+radii*circle
    i=np.arange(12);j=(i//3)*3+(i+1)%3
    f=np.stack([i,j,j+3,i+3],axis=1)[None,:,:]+15*np.arange(count)[:,None,None]
    pa.patch(v.reshape(-1,3),np.repeat(w,15,axis=0),f.reshape(-1,4))
def publish():
    for s in (-1,1):web(s);giant(s)
    tether();down()
    DUMP['manifest']=np.array(json.dumps(PARTS))
    np.savez_compressed(ART/'ornaments.npz',**DUMP)
if __name__=='__main__':publish()
