"""Independent digital chains in the coronal wrist frame; metric tip/capsule probes."""
from stage import *
NAMES=('Index','Middle','Ring','Little','Thumb')
RADII=np.array([.024,.0248,.0236,.0204,.0317])
def frame_u(distal,dorsal,s):
    d=norm(distal);u=norm(dorsal-d*(d@dorsal))
    if np.linalg.norm(u)<.5:u=norm(np.cross(d,V(.81,.051,.42)))
    return mat3(u,s*np.cross(d,u),d)
def mix(A,B,t):
    if t<=0:return A
    if t>=1:return B
    q=Rotation.from_matrix(B@A.T).as_rotvec()
    return Rotation.from_rotvec(t*q).as_matrix()@A
def ik(root,end,a,b,pole):
    v=end-root;r=np.linalg.norm(v);axis=v/max(r,1.e-12)
    r=np.clip(r,abs(a-b)+.0002,a+b-.0004);wrist=root+r*axis
    x=(a*a-b*b+r*r)/(2*r);radius=np.sqrt(max(0.,a*a-x*x))
    n=pole-root;n=n-axis*(axis@n)
    if np.linalg.norm(n)<.0001:n=np.cross(axis,V(.12,.92,.41))
    return root+x*axis+norm(n)*radius,wrist
def fingerkey(s,j,b):return NAMES[j]+'.0'+str(b+1)+sfx(s)
def fingers(grip=.4,spread=1.7):
    g=np.array([.94,.97,1.,1.,.93])*grip
    a=[]
    for k in range(4):
        f=g[k]**.92
        a.extend([67*f,82*f,53*f,(1.5-k)*spread])
    a.extend([33+g[4]*16,54+g[4]*17,60+g[4]*22,43-37*g[4],20-31*g[4],12-33*g[4]])
    return np.array(a)
class Digits:
    def __init__(self,sk,s):
        self.sk=sk;self.s=s;self.key='Hand'+sfx(s)
        self.sc=HS if sk.h else SS
        self.rest=sk.axes[self.key];self.origin=sk.origin[self.key]
        self.bases=[];self.steps=[];self.up=[]
        for j in range(5):
            name=fingerkey(s,j,0);self.bases.append((sk.origin[name]-self.origin)@self.rest)
            self.steps.append([(sk.tail[k]-sk.origin[k])@self.rest for k in (fingerkey(s,j,b) for b in range(3))])
        self.bases=np.array(self.bases);self.steps=np.array(self.steps)
        self.size=sk.hand_scale*self.sc
        self.basis=[]
        for q in self.steps[4]:self.basis.append(frame_u(q,X,1))
        self.basis=np.array(self.basis)
    def local(self,w):
        # For the thumb the last six parameters describe the three local bone
        # directions, first palmar flexion and then opposition toward the index.
        w=np.asarray(w)
        a=w[:16].reshape(4,4);b=np.cumsum(a[:,:3],axis=1)
        lat=np.repeat(a[:,3,None],3,axis=1)
        r=np.r_[b,w[None,16:19]];s=np.r_[lat,w[None,19:22]]
        c=np.cos(np.radians(r));d=np.sin(np.radians(r));i=np.cos(np.radians(s));j=np.sin(np.radians(s))
        M=np.stack([c,d*j,-d*i,0*c,i,j,d,-c*j,c*i],axis=-1).reshape(5,3,3,3)
        M[4]=M[4]@self.basis.transpose(0,2,1)
        step=np.einsum('ijmn,ijn->ijm',M,self.steps)
        path=self.bases[:,None,:]+np.concatenate([np.zeros((5,1,3)),np.cumsum(step,axis=1)],axis=1)
        return M,path
    def pose(self,t,origin,orient,w):
        t[self.key]=move(orient@self.rest.T,self.origin,origin/self.sc)
        M,path=self.local(w);world=origin+path@orient.T*self.sc
        for j in range(5):
            for b in range(3):
                k=fingerkey(self.s,j,b)
                t[k]=move(orient@M[j,b]@self.rest.T,self.sk.origin[k],world[j,b]/self.sc)
        return world
    def probes(self,p,A,w):
        M,v=self.local(w);pos=p+v@A.T*self.sc
        t=np.linspace(0.,1.,4)
        line=(1.-t[:,None])*pos[:,:-1,None,:]+t[:,None]*pos[:,1:,None,:]
        radius=self.size*RADII[:,None,None]*(1.-.045*(t+np.arange(3)[:,None]))
        return pos,line,radius
HD=Digits(H,1);HR=Digits(H,-1);SL=Digits(S,1);SR=Digits(S,-1)
def loaded(sk,part):
    a=np.load(OUT/(sk.hero+'.npz'));parts=json.loads(str(a['manifest']))
    i=next(i for i,b in enumerate(parts) if b['name']==part)
    name=str(i)+'_'
    return a[name+'vertices'],a[name+'weights'].astype('f')/128,parts[i]['groups']
class Skin:
    def __init__(self,sk,name,skip=1):
        v,w,self.groups=loaded(sk,name)
        self.v=np.column_stack([v[::skip],np.ones(len(v[::skip]))])
        self.w=w[::skip];self.scale=HS if sk.h else SS
    def points(self,t):
        g=np.stack([t[k][:3] for k in self.groups])
        return np.einsum('ij,jkl,il->ik',self.w,g,self.v,optimize=True)*self.scale
def armature(t,sk,scale,s,shoulder,wrist,pole,orient,controls):
    a=sfx(s);b='UpperArm'+a;d='Forearm'+a
    upper=sk.upper*scale;lower=sk.lower*scale
    off=wrist-shoulder;glide=max(np.linalg.norm(off)-upper-lower+.0008,0.)
    if glide:
        shoulder=shoulder+norm(off)*glide
        t['Clavicle'+a]=move(t['Chest'][:3,:3],sk.origin[b],shoulder/scale)
    elbow,w=ik(shoulder,wrist,upper,lower,pole)
    long=norm(elbow-shoulder);short=norm(w-elbow);flex=norm(short-long*(long@short));u=s*norm(np.cross(flex,long))
    upper=mat3(u,flex,long);fore=mat3(u,s*np.cross(short,u),short)
    if orient is None:orient=fore
    v=norm(orient[:,0]-short*(short@orient[:,0]));angle=np.arctan2(short@np.cross(u,v),u@v)
    fore=rotate(short,56.*np.sin(angle))@fore
    t[b]=move(upper@sk.axes[b].T,sk.origin[b],shoulder/scale)
    t[d]=move(fore@sk.axes[d].T,sk.origin[d],elbow/scale)
    digit=(HD if s>0 else HR) if sk.h else (SL if s>0 else SR)
    path=digit.pose(t,w,orient,controls)
    return dict(glide=glide,bend=np.degrees(np.arccos(np.clip(orient[:,2]@short,-1.,1.))),elbow=elbow,tip=path)
