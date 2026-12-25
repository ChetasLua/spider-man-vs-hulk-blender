"""Small local implicit sculpt and constructive mesh library for the two armature skins."""
from rig_spec import *
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
import json,time,gc
def unit(d,axis=-1):return d/np.maximum(1e-10,np.linalg.norm(d,axis=axis,keepdims=True))
def ease(t):
    t=np.clip(t,0.,1.);return t*t*(3-2*t)
def ramp(x,a,b):return ease((x-a)/(b-a))
def softmin(a,b,k):
    if k<1e-8:return np.minimum(a,b)
    d=np.maximum(0,k-np.abs(a-b))
    return np.minimum(a,b)-d*d*(.25/k)
def signed_power(x,p):return np.sign(x)*np.abs(x)**p
def spl(points,count,closed=False):
    p=np.asarray(points,float)
    if closed:p=np.concatenate([p,p[0:1]])
    t=np.cumsum(np.r_[0,np.sqrt(np.linalg.norm(np.diff(p,axis=0),axis=-1)+1e-8)])
    return CubicSpline(t,p,axis=0,bc_type='periodic' if closed else 'natural')(np.linspace(0,t[-1],count,endpoint=not closed))
def affine(v,root,B):return np.asarray(v)@np.asarray(B).T+root
def circles(n):
    t=np.arange(n)*2*np.pi/n;return np.cos(t),np.sin(t)
def topology(n,m,closed=False,flip=False):
    rows=np.arange(n*m).reshape(n,m)
    if closed:rows=np.vstack([rows,rows[0]])
    x=rows[:-1].ravel();y=np.roll(rows[:-1],-1,1).ravel();z=rows[1:].ravel();w=np.roll(rows[1:],-1,1).ravel()
    f=np.stack([x,y,w,z],axis=1).astype(np.int32)
    return f[:,::-1] if flip else f
def cap_faces(n,m):
    a=np.arange(m-2,dtype=np.int32)
    start=np.stack([np.zeros_like(a),a+2,a+1,a+1],axis=1)
    b=start[:,[0,2,1,1]]+(n-1)*m
    return np.concatenate([start,b])
def strip(rings,closed=False,caps=True,flip=False):
    n,m,_=rings.shape
    f=topology(n,m,closed)
    if caps and not closed:f=np.concatenate([f,cap_faces(n,m)])
    if flip:
        tri=f[:,2]==f[:,3];f[~tri]=f[~tri,::-1];f[tri]=f[tri][:,[0,2,1,1]]
    return rings.reshape(-1,3),f
def tube(points,radii=.005,sides=7,closed=False,guide=None,flatten=1.):
    p=np.asarray(points,float);n=len(p)
    tangent=unit(np.roll(p,-1,0)-np.roll(p,1,0))
    if not closed:
        tangent[0]=norm(p[1]-p[0]);tangent[-1]=norm(p[-1]-p[-2])
    if guide is None:
        d0=tangent.mean(0)
        guide=np.eye(3)[np.argmin(np.abs(d0))]
    a=unit(np.cross(tangent,guide))
    bad=np.linalg.norm(a,axis=1)<.1
    if np.any(bad):a[bad]=unit(np.cross(tangent[bad],V(.214,.64,1)))
    dot=np.sum(a[1:]*a[:-1],axis=1);sign=np.cumprod(np.r_[1,np.where(dot<0,-1,1)])
    a*=sign[:,None]
    b=np.cross(tangent,a)
    c,s=circles(sides);r=np.broadcast_to(radii,(n,))
    return strip(p[:,None,:]+(a[:,None]*c[:,None]+b[:,None]*(s[:,None]*flatten))*r[:,None,None],closed=closed)
def oval(center,radii,B=np.eye(3),n=24,m=12,p=1.):
    theta=np.linspace(-np.pi/2+.0009,np.pi/2-.0009,m)
    x,y=circles(n);h=np.cos(theta)[:,None]
    v=np.stack([h*x,h*y,np.broadcast_to(np.sin(theta)[:,None],(m,n))],axis=-1)
    return strip(affine(signed_power(v,p)*radii,center,B),flip=np.linalg.det(B)<0)
def join(parts):
    V=[];F=[];start=0
    for v,f in parts:
        V.append(v);F.append(f+start);start+=len(v)
    return np.concatenate(V),np.concatenate(F)
def smooth(v,f,iterations=2,gain=.49):
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]])
    a=coo_matrix((np.ones(len(e),'f'),(e[:,0],e[:,1])),shape=(len(v),len(v))).tocsr()
    a=a+a.T;counts=np.maximum(1,np.array(a.sum(axis=1)))
    for _ in range(iterations):v=v*(1-gain)+(a@v)*(gain/counts)
    return v
class Field:
    def __init__(self,lo,hi,step):
        self.o=np.asarray(lo,'f');self.step=step
        self.shape=(np.ceil((np.array(hi)-self.o)/step).astype(int)+1)
        self.d=np.full(self.shape,.7,np.float32)
        self.axes=[self.o[j]+step*np.arange(self.shape[j],dtype='f') for j in range(3)]
        self.P=O;self.B=np.eye(3)
    def basis(self,origin=O,mat=None):
        self.P=np.array(origin);self.B=np.eye(3) if mat is None else np.asarray(mat)
        return self
    def area(self,c,r):
        lo=np.maximum(0,np.floor((c-r-self.o)/self.step).astype(int))
        hi=np.minimum(self.shape,np.ceil((c+r-self.o)/self.step).astype(int)+1)
        return tuple(slice(i,j) for i,j in zip(lo,hi))
    def grid(self,sl,c=O):
        return tuple((axis[part]-np.float32(c[i])).reshape([1]*i+[-1]+[1]*(2-i)) for i,(axis,part) in enumerate(zip(self.axes,sl)))
    def apply(self,sl,d,k,subtract=False):
        orig=self.d[sl]
        if subtract:orig[:]=-softmin(-orig,d,k)
        else:orig[:]=softmin(orig,d,k)
    def ell(self,c,r,k=0.,B=None,p=2.,subtract=False):
        c=self.P+self.B@np.array(c)
        B=self.B if B is None else self.B@B
        r=np.asarray(r,np.float32);m=min(r)
        lim=(np.abs(B)@r)+(k+2*self.step)*1.22
        sl=self.area(c,lim);x,y,z=self.grid(sl,c)
        if any(a.size==0 for a in (x,y,z)):return
        bm=(B/r).astype(np.float32)
        t=[bm[0,j]*x+bm[1,j]*y+bm[2,j]*z for j in range(3)]
        if p==2:dist=(np.sqrt(t[0]**2+t[1]**2+t[2]**2)-1)*m
        else:dist=((np.abs(t[0])**p+np.abs(t[1])**p+np.abs(t[2])**p)**(1/p)-1)*m
        self.apply(sl,dist,k,subtract)
    def cap(self,start,end,ra,rb=None,k=.01,subtract=False):
        rb=ra if rb is None else rb
        start=self.P+self.B@np.asarray(start);end=self.P+self.B@np.asarray(end)
        delta=(end-start).astype(np.float32)
        sl=self.area(.5*(start+end),.5*np.abs(delta)+max(ra,rb)+k+2*self.step)
        x,y,z=self.grid(sl,start);t=np.clip((delta[0]*x+delta[1]*y+delta[2]*z)/max(delta@delta,1e-12),0,1)
        dist=np.sqrt((x-delta[0]*t)**2+(y-delta[1]*t)**2+(z-delta[2]*t)**2)-(ra+(rb-ra)*t)
        self.apply(sl,dist,k,subtract)
    def loft(self,rows,k=.018,p=2.,subtract=False):
        # Rows: local z, X and Y semiaxes, center Y (optional center X).
        rows=np.asarray(rows,dtype=float)
        low,high=rows[[0,-1],0];c=self.P+self.B[:,2]*((low+high)*.5)
        xx=np.max(np.abs(rows[:,4])) if rows.shape[1]>4 else 0
        radii=np.array([np.max(rows[:,1])+xx,np.max(rows[:,2])+np.max(abs(rows[:,3])),(high-low)*.5])
        sl=self.area(c,np.abs(self.B)@radii+k*1.2+3*self.step)
        xyz=self.grid(sl,self.P);B=self.B.astype('f')
        x,y,z=[sum(B[i,j]*xyz[i] for i in range(3) if abs(B[i,j])>1e-7) for j in range(3)]
        # Lookup table keeps arbitrary-axis lofts inexpensive.
        samples=np.linspace(low,high,1024)
        curve=PchipInterpolator(rows[:,0],rows[:,1:],axis=0)(samples).astype('f')
        t=np.clip(((z-low)*(1023/(high-low))).astype(int),0,1023)
        vals=curve[t]
        rx=np.maximum(.0001,vals[...,0]);ry=np.maximum(.0001,vals[...,1]);yo=vals[...,2]
        xo=vals[...,3] if rows.shape[1]>4 else 0.
        dist=((np.abs((x-xo)/rx)**p+np.abs((y-yo)/ry)**p)**(1/p)-1)*np.minimum(rx,ry)
        self.apply(sl,np.maximum(dist,np.maximum(low-z,z-high)),k,subtract)
    def clarify(self):
        """Remove sub-voxel ambiguities prior to surface nets; keep the largest solid.
        The scalar field remains untouched except at crossings ambiguous in the grid.
        """
        from scipy import ndimage
        inside=self.d<0
        # Backtracking monotonically adds the least costly empty corner on an
        # alternating grid face. This gives each dual edge exactly two faces.
        for iteration in range(18):
            changed=0
            for i in range(3):
                a,b=np.eye(3,dtype=np.int32)[[(i+1)%3,(i+2)%3]]
                shifted=[]
                for offset in (a*0,a,b,a+b):
                    shifted.append(inside[tuple(slice(x,None if not (m-x) else -1) for x,m in zip(offset,a+b))])
                c0,c1,c2,c3=shifted
                ii=np.argwhere((c0!=c1)&(c1==c2)&(c0==c3))
                if not len(ii):continue
                mask=inside[tuple(ii.T)][:,None]
                left=ii+np.where(mask,a,0)
                right=ii+np.where(mask,b,a+b)
                cost=self.d[tuple(left.T)]-self.d[tuple(right.T)]
                ii=np.where(cost[:,None]<=0,left,right)
                inside[tuple(ii.T)]=True;changed+=len(ii)
            if not changed:break
        # Discard isolated motes from thread-sized notches and hollow cells.
        ids,count=ndimage.label(inside)
        if count>1:
            sizes=np.bincount(ids.ravel());sizes[0]=0;inside=ids==sizes.argmax()
        del ids
        inside=ndimage.binary_fill_holes(inside)
        self.d[inside & (self.d>=0)]=-self.step*.13
        self.d[~inside & (self.d<0)]=self.step*.13
        return inside
    def mesh(self,sm=2):
        # Surface-nets dual quads: one vertex per sign-changing cell.
        g=self.d;inside=self.clarify();off=(np.array(g.shape)-1)
        assert not any(any(np.any(np.take(inside,q,axis=axis)) for q in (0,-1)) for axis in range(3)),'Volume clipped'
        m=inside[:-1,:-1,:-1];variation=np.zeros_like(m)
        for i in range(1,8):
            dx,dy,dz=(i%2,(i//2)%2,i//4)
            variation|=m!=inside[dx:dx+off[0],dy:dy+off[1],dz:dz+off[2]]
        ix=np.column_stack(np.nonzero(variation)).astype(np.int32);index=np.full(m.shape,-1,np.int32);index[tuple(ix.T)]=np.arange(len(ix))
        del variation
        vertices=np.zeros_like(ix,dtype='f');counts=np.zeros(len(ix),np.float32);faces=[];E=np.eye(3,dtype=np.int32)
        for j in range(3):
            a,b,c=E[j],E[(j+1)%3],E[(j+2)%3]
            for start in [a*0,b,c,b+c]:
                x0=g[tuple((ix+start).T)];x1=g[tuple((ix+start+a).T)]
                ok=(x0<0)!=(x1<0)
                t=x0[ok]/(x0[ok]-x1[ok])
                vertices[ok]+=start.astype('f')+t[:,None]*a.astype('f')
                counts[ok]+=1.
                if np.sum(start)==0:
                    q=ix[ok]
                    f=np.stack([index[tuple(v.T)] for v in (q,q-b,q-b-c,q-c)],axis=1)
                    flip=x0[ok]>0
                    f[flip]=f[flip,::-1]
                    faces.append(f)
        f=np.concatenate(faces);assert f.min()>=0
        vertices=self.o+self.step*(ix.astype('f')+vertices/counts[:,None])
        del index
        # An alternating cube diagonal can have two disconnected one-rings
        # touching at a single dual vertex. Give each ring its own vertex.
        offsets=np.array([[j%2,(j//2)%2,j//4] for j in range(8)],'i')
        bits=np.column_stack([inside[tuple((ix+q).T)] for q in offsets])
        ambiguous=np.flatnonzero(np.isin(bits.sum(1),[2,6])&np.all(bits[:,:4]==bits[:,::-1][:,:4],axis=1))
        if len(ambiguous):
            extra=[]
            for idx in ambiguous:
                wedges=np.argwhere(f==idx)
                pairs=[set([f[k,(a+1)%4],f[k,(a-1)%4]]) for k,a in wedges]
                included=set([0]);ring=pairs[0].copy()
                for _ in range(len(pairs)):
                    for j,pair in enumerate(pairs):
                        if pair&ring:ring|=pair;included.add(j)
                if len(included)==len(pairs):continue
                for j,(k,a) in enumerate(wedges):
                    if j not in included:f[k,a]=len(vertices)+len(extra)
                extra.append(vertices[idx])
            if extra:vertices=np.vstack([vertices,extra])
        if sm:vertices=smooth(vertices,f,sm)
        return vertices,f
    def sample(self,xyz):return map_coordinates(self.d,((np.asarray(xyz)-self.o)/self.step).T,order=1,mode='constant',cval=.25,prefilter=False)
    def snap(self,pts,eps=.0,count=7):
        p=np.array(pts,float).copy();h=self.step*.65;dirs=np.eye(3)*h
        for _ in range(count):
            d=self.sample(p)-eps
            n=unit(np.stack([self.sample(p+v)-self.sample(p-v) for v in dirs],axis=1))
            p-=n*d[:,None]
        return p
    def cast(self,base,axis,inner,outer,eps=0.,n=24):
        # From an interior point toward the exterior: first root, not the far arm.
        p=np.array(base,float);axis=np.broadcast_to(axis,p.shape)
        lo=np.broadcast_to(inner,len(p)).copy().astype(float);hi=np.broadcast_to(outer,len(p)).copy().astype(float)
        steps=np.linspace(.0,1.,n,endpoint=True)
        pts=p[:,None,:]+axis[:,None,:]*(lo[:,None,None]+(hi-lo)[:,None,None]*steps[None,:,None])
        m=self.sample(pts.reshape(-1,3)).reshape(len(p),n)>eps
        k=np.minimum(n-1,np.where(np.any(m,axis=1),np.argmax(m,axis=1),n-1))
        aa=lo+(hi-lo)*np.maximum(0,k-1)/(n-1);bb=lo+(hi-lo)*k/(n-1)
        for _ in range(10):
            mid=(aa+bb)*.5;sel=self.sample(p+mid[:,None]*axis)<eps
            aa[sel]=mid[sel];bb[~sel]=mid[~sel]
        return p+((aa+bb)*.5)[:,None]*axis
def blend(W):
    total=sum(np.asarray(v,float) for v in W.values());return {k:np.asarray(v)/np.maximum(total,1e-9) for k,v in W.items()}
def body_weights(sk,v):
    h=sk.h
    ax=np.abs(v[:,0]);z=v[:,2];side=np.sign(v[:,0])
    basis=v.copy();basis[:,0]=ax
    def along(b):return (basis-sk.origin[b+'.L'])@sk.axes[b+'.L'][:,2]
    t_arm=along('UpperArm')
    cut=.445 if h else .19
    # Partition the arm radially, then project along the bone through the joint.
    soft=.107 if h else .052
    arm=ramp(ax,cut-soft,cut+soft)*ramp(t_arm,-soft*1.4,soft*1.4)*ramp(z,1.43 if h else 1.002,1.595 if h else 1.145)
    arm=np.maximum(arm,ramp(ax,.58 if h else .29,.69 if h else .34))
    elbow=ramp(along('Forearm'),-.122 if h else -.067,.125 if h else .067)
    hand=ramp(along('Hand'),-.07 if h else -.031,.065 if h else .04)
    leg=ramp(z,sk.hip[2]+(.102 if h else .064),sk.hip[2]-(.136 if h else .085))*(1-arm)
    leg*=ramp(ax,.01,.14 if h else .062)+(1-ramp(ax,.01,.14 if h else .062))*ramp(z,sk.hip[2],sk.hip[2]-(.195 if h else .10))
    knee=ramp(along('Shin'),-.143 if h else -.075,.132 if h else .085)
    ankle=ramp((basis-sk.origin['Foot.L'])@sk.axes['Shin.L'][:,2],-.10 if h else -.066,.048 if h else .036)
    trunk=1-leg-arm
    pelvis=1-ramp(z,sk.spine[2]-(.09 if h else .057),sk.spine[2]+(.14 if h else .08))
    upper=ramp(z,sk.chest[2]-(.18 if h else .10),sk.chest[2]+(.17 if h else .13))
    neck=ramp(z,sk.neck[2]-(.04 if h else .023),sk.neck[2]+(.117 if h else .051))*ramp(ax,.34 if h else .134,.138 if h else .068)
    cranium=ramp(z,sk.head[2]-(.04 if h else .023),sk.head[2]+(.066 if h else .015))
    W={'Pelvis':trunk*pelvis,'Spine':trunk*(1-pelvis)*(1-upper),'Chest':trunk*(1-pelvis)*upper*(1-neck),
       'Neck':trunk*(1-pelvis)*upper*neck*(1-cranium),'Head':trunk*(1-pelvis)*upper*neck*cranium}
    for sig in (-1,1):
        a=sfx(sig);a0=arm*(side==sig);l0=leg*(side==sig)
        W['UpperArm'+a]=a0*(1-elbow)
        W['Forearm'+a]=a0*elbow*(1-hand)
        W['Hand'+a]=a0*elbow*hand
        W['Thigh'+a]=l0*(1-knee);W['Shin'+a]=l0*knee*(1-ankle);W['Foot'+a]=l0*knee*ankle
    return blend(W)
def hand_weights(sk,s,v):
    a=sfx(s);sc=sk.hand_scale;key='Hand'+a
    local=(v-sk.origin[key])@sk.axes[key]/sc
    z=local[:,2];wrist=ramp(z,-.066,.056)
    W={'Forearm'+a:1-wrist}
    candidates=[]
    for j,name in enumerate(('Index','Middle','Ring','Little','Thumb')):
        base=sk.origin[f'{name}.01'+a];tip=sk.tail[f'{name}.03'+a];direction=norm(tip-base);dist=np.linalg.norm(tip-base)
        t=((v-base)@direction);rad=np.linalg.norm(v-(base+np.clip(t,0,dist)[:,None]*direction),axis=1)
        # Thumb receives influence only on the thumb side of the palm.
        candidates.append((rad,t))
    ids=np.argmin(np.stack([d for d,t in candidates]),axis=0);fin=np.zeros(len(v))
    for j,name in enumerate(('Index','Middle','Ring','Little','Thumb')):
        d,t=candidates[j];u=t/sc
        g=ramp(u,-.042,.027)*(ids==j)*wrist
        if j==4:g*=ramp(local[:,1],.054,.129)
        limits=np.cumsum([sk.dist(f'{name}.{b+1:02}'+a) for b in range(3)])/sc
        b1=ramp(u,limits[0]-.022,limits[0]+.022);b2=ramp(u,limits[1]-.021,limits[1]+.020)
        W[f'{name}.01'+a]=g*(1-b1);W[f'{name}.02'+a]=g*b1*(1-b2);W[f'{name}.03'+a]=g*b2;fin+=g
    W[key]=wrist-fin
    return blend(W)
class Pack:
    def __init__(self,sk):
        self.sk=sk;self.data={};self.desc=[];self.size=0;self.refs={}
    def emit(self,name,material,geo,weights=None,tone=None,sub=0,solid=0.,smooth=True):
        v,f=geo;v=np.asarray(v,'f');f=np.asarray(f,np.int32)
        if not np.all(np.isfinite(v)) or f.min()<0 or f.max()>=len(v):raise RuntimeError(name)
        if weights is None:weights=body_weights(self.sk,v)
        if callable(weights):weights=weights(v)
        if isinstance(weights,str):weights={weights:np.ones(len(v))}
        j=len(self.desc);k=f'{j}_'
        self.data[k+'vertices']=v;self.data[k+'faces']=f
        active={nm:np.asarray(w,'f') for nm,w in weights.items() if np.any(np.asarray(w)>.0025)}
        mat=np.stack(list(active.values()),axis=1)
        mat[np.abs(mat)<.0025]=0.;denom=mat.sum(1)
        assert np.min(denom)>.85,(name,denom.min())
        ticks=np.rint(mat*128/denom[:,None]).astype(np.int16)
        ticks[np.arange(len(v)),np.argmax(ticks,axis=1)]+=128-ticks.sum(1)
        assert ticks.min()>=0 and ticks.max()<=128
        self.data[k+'weights']=ticks.astype('uint8')
        if tone is not None:self.data[k+'tone']=np.asarray(tone,'f')
        self.desc.append(dict(name=name,material=material,sub=sub,solid=solid,smooth=smooth,groups=list(active)))
        self.size+=len(v)
        print(name,len(v),'verts',len(f),'faces',flush=True)
    def save(self):
        path=OUT/(self.sk.hero+'.npz')
        self.data['manifest']=np.array(json.dumps(self.desc))
        np.savez(path,**self.data)
        print(path,self.size,round(path.stat().st_size/1e6,1),'MB')
