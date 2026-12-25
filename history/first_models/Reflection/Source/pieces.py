"""Native geometry primitives for curved gloves, anatomy, optical layers and debris."""
from stage import *
from math import pi,cos,sin
def spline(values,count=4):
 a=np.asarray(values,dtype=float);b=np.concatenate([a[:1],a,a[-1:]],axis=0)
 parts=[]
 for i in range(1,len(a)):
  for t in np.arange(count)/count:
   p0,p1,p2,p3=b[i-1:i+3]
   q=.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)
   parts.append(q)
 return np.array(parts+[a[-1]])
def unit(a):
 a=np.asarray(a,dtype=float)
 return a/np.maximum(1e-9,np.linalg.norm(a,axis=-1,keepdims=True))
class Part:
 def __init__(self,st,collection,parent,title,mat):
  self.st=st;self.col=collection;self.parent=parent;self.title=title;self.mat=mat
  self.v=[];self.f=[];self.m=[]
 def face(self,v,m):self.f.append(list(v));self.m.append(m)
 def polygon(self,verts,m,reverse=False):
  n=len(self.v);self.v.extend(verts);a=list(range(n,n+len(verts)))
  self.face(a[::-1] if reverse else a,m)
 def prism(self,pts,delta,front,side=None):
  pts=np.asarray(pts);nv=len(pts);n=len(self.v)
  self.v.extend(pts);self.v.extend(pts+delta)
  flipped=np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),delta)<0
  a=list(range(n,n+nv));b=list(range(n+nv,n+2*nv))
  self.face(a if flipped else a[::-1],front);self.face(b[::-1] if flipped else b,side or front)
  for i in range(nv):
   t=(i+1)%nv;q=[a[i],a[t],b[t],b[i]]
   self.face(q[::-1] if flipped else q,side or front)
 def box(self,p,dims,m,rotation=None):
  p=V(p);x,y,z=V(dims)*.5
  R=rotation or Matrix.Identity(3)
  row=[p+R@V(q) for q in ((-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z))]
  self.prism(np.array(row),np.array(R@V((0,0,2*z))),m)
 def beam(self,a,b,w,d,m,roll=0.):
  a,b=V(a),V(b);dir=b-a
  R=dir.to_track_quat('Z','Y').to_matrix()
  if roll:R=R@Matrix.Rotation(roll,3,'Z')
  self.box((a+b)*.5,(w,d,dir.length),m,R)
 def grid(self,points,m,*,wrap=True,caps=False,flip=False,outward=None):
  points=np.asarray(points);rows,cols=points.shape[:2];n=len(self.v)
  self.v.extend(points.reshape(-1,3))
  if outward is not None:
   j=min(rows//2,rows-2);i=cols//4
   p=points[j,i]
   N=np.cross(points[j,i+1]-p,points[j+1,i]-p)
   if isinstance(outward,str):test=p-points[j].mean(axis=0)
   else:test=np.asarray(outward)
   flip=np.dot(N,test)<0
  for j in range(rows-1):
   for k in range(cols-int(not wrap)):
    a=n+j*cols+k;b=n+j*cols+(k+1)%cols
    ids=[a,b,b+cols,a+cols];self.face(ids[::-1] if flip else ids,m(j,k) if callable(m) else m)
  if caps:
   start=list(range(n,n+cols));end=list(range(n+(rows-1)*cols,n+rows*cols))
   self.face(start if flip else start[::-1],m(0,0) if callable(m) else m)
   self.face(end[::-1] if flip else end,m(rows-2,0) if callable(m) else m)
 def tube(self,spine,r,m,n=9,smooth=1):
  pts=spline(spine,smooth) if smooth>1 else np.array(spine)
  radius=np.asarray(r if not np.isscalar(r) else [r]*len(pts))
  if len(radius)!=len(pts):radius=spline(radius,smooth)
  t=unit(np.gradient(pts,axis=0));normals=[]
  prev=np.cross(t[0],np.eye(3)[np.argmin(np.abs(t[0]))])
  for vec in t:
   prev=unit(prev-vec*np.dot(prev,vec));normals.append(prev)
  bi=np.cross(t,normals);theta=2*pi*np.arange(n)/n
  arr=pts[:,None,:]+radius[:,None,None]*(np.asarray(normals)[:,None,:]*np.cos(theta)[None,:,None]+bi[:,None,:]*np.sin(theta)[None,:,None])
  self.grid(arr,m,caps=True,outward='radial')
 def ball(self,center,r,m,steps=32,rings=24):
  r=np.broadcast_to(np.asarray(r),(3,))
  t=np.linspace(-pi/2,pi/2,rings+1)[1:-1,None];u=np.arange(steps)*2*pi/steps
  pts=np.stack(np.broadcast_arrays(np.cos(t)*np.cos(u),np.cos(t)*np.sin(u),np.sin(t)),axis=-1)*r+center
  self.grid(pts,m,caps=True,outward='radial')
 def build(self,sub=0,smooth=True,bevel=0.):
  keys=list(dict.fromkeys(self.m));idmap={k:i for i,k in enumerate(keys)}
  o=self.st.mesh(self.title,np.asarray(self.v),self.f,[self.mat[k] for k in keys],self.col,self.parent,smooth,[idmap[k] for k in self.m],sub=sub)
  if bevel:
   md=o.modifiers.new('Fine edge bevel','BEVEL');md.width=bevel*self.st.unit;md.segments=2
   md.limit_method='ANGLE';md.angle_limit=.613
  return o
def loft(guide,base,depth,width,subdiv=4,n=36,knuckle=False):
 g=spline(guide,subdiv);a=g[:,:2];b=g[:,2:]
 center=(a+b)*.5;axis=(b-a)*.5
 scale=np.linalg.norm(axis,axis=-1)/width
 t=np.linspace(0.,1.,len(g))[:,None];w=(np.arange(n)*2*pi/n)[None,:]
 xy=center[:,None,:]+axis[:,None,:]*np.cos(w)[:,:,None]
 relief=depth*(np.minimum(1.12,scale)**.58)[:,None]
 zr=base+relief*np.sin(w)
 if knuckle:
  def mark(u,d):return np.exp(-((t-u)/d)**2)
  ridges=mark(.53,.082)*7.-mark(.586,.008)*2.7-mark(.604,.008)*2.3+mark(.78,.083)*5.
  zr+=ridges*(.42+.58*np.sin(w)**2)*np.sin(w)
  zr+=.74*np.sin(11*w+16.8*t)*np.sin(w)**3*scale[:,None]
 return np.dstack((xy,zr))
def skin_feature(arr,t0,t1,frac,amplitude,phase=0.,N=26,delta=.0):
 q=[]
 for k in range(N):
  ratio=k/(N-1)
  t=(t0+(t1-t0)*ratio)*(len(arr)-1)
  j=min(int(t),len(arr)-2)
  w=(frac+amplitude*math.sin(ratio*8.7+phase))*arr.shape[1]
  i=int(w)%arr.shape[1];u=w-int(w)
  p=(1-u)*arr[j:j+2,i]+u*arr[j:j+2,(i+1)%arr.shape[1]]
  q.append(p[0]+(p[1]-p[0])*(t-j)+[0.,0.,delta])
 return np.array(q)
