"""Multi-view silhouette ICP and dynamic registration. No flattened sprites."""
from solve import *
from surface import *
from matter import get
JAW={
1964:[(121,285),(143,320),(167,336),(190,345),(216,349),(239,347),(259,335),(272,314)],
1966:[(109,275),(138,317),(160,335),(184,346),(209,354),(232,353),(252,344),(266,326)],
1969:[(109,280),(125,308),(146,335),(165,355),(187,372),(207,383),(230,388),(252,383),(271,371),(281,352)],
1971:[(110,275),(132,314),(155,345),(178,367),(199,380),(223,386),(245,385),(265,377),(282,359)],
}
data=np.load('study/flow.npz')
tr0,lm0,f=data['tr'],data['lm'],float(data['f'])
pts,weights=data['xy'],data['w']
def supports(i):
 p=get(i)
 y_max=min(304.,tr0[i-1959,1]+90,262 if i>=1982 else 320.)
 p=p[p[:,1]<y_max]
 if i in JAW:p=np.vstack([p,np.array(JAW[i])])
 theta=np.arange(-180.,179.9,6) if i in JAW else np.arange(-204.,25,6)
 a=np.deg2rad(theta)
 d=np.array([np.cos(a),np.sin(a)]).T
 scores=p@d.T
 m=np.argmax(scores,axis=0)
 pp=p[m]
 r=np.max(scores,axis=0)
 usable=(pp[:,1]>1.5)&((pp[:,1]<y_max-1.5)|(i in JAW))
 confidence=usable.astype(float)
 confidence[pp[:,1]>y_max-1.5]*=1.5
 confidence[(pp[:,0]>tr0[i-1959,0])&(pp[:,1]>108)&(pp[:,1]<185)]*=.68
 # physical basecloth usually terminates just inside the piping
 return d,r-.42,confidence
supports_all=[supports(i) for i in FRAMES]
base=SECTIONS.copy()
base[:,0]-=14*ease((base[:,0]-68)/92)
base[:,1]=base[:,1]*[1.,1.12,1.11,1.092,1.074,1.05,1.025,1.01,1.,1.,.996,.99,.98,.97,1.,1.,1.,1.]
base[:,0]-=5*ease((-base[:,0]-86)/70)
def build(a):
 sec=base.copy();w,s,u,v=a[:7],a[7:13],a[13:17],a[17:19]
 y=sec[:,0]
 sec[:,1]*=1+CubicSpline([-161,-110,-60,-12,38,92,146],w,bc_type='natural')(y)*.01
 sec[:,3]+=CubicSpline([-161,-90,-20,45,100,146],s,bc_type='natural')(y)*ease((146-y)/55)
 sec[:,2]+=CubicSpline([-161,-45,65,146],u,bc_type='natural')(y)
 sec[:,0]+=v[0]*ease((-y-80)/81)+v[1]*ease((y-65)/81)
 sec[0,2]=sec[0,3]
 sec[-1,3]=sec[-1,2]
 return Loft(sec)
def assign(loft,tr,verbose=False):
 cloud=loft.grid(112,78)
 screen=project(cloud.reshape(-1,3),tr,f)
 batches=[]
 err=[]
 for i,(directions,r,wt) in enumerate(supports_all):
  p=screen[i].astype('float32')
  ch=cv2.convexHull(p,returnPoints=False).ravel()
  ij=(p[ch]@directions.T)
  k=ch[np.argmax(ij,axis=0)]
  residual=np.max(ij,axis=0)-r
  w=wt/np.sqrt(1+(residual/3)**2)**.5
  sel=w>.01
  batches.append((directions[sel],r[sel],w[sel],cloud.reshape(-1,3)[k[sel]],k[sel]))
  err.extend(residual[sel].tolist())
 if verbose:print('measured outline abs median/p90',np.round(np.percentile(np.abs(err),[50,90]),2),flush=True)
 return batches
def refine_pose(loft,tr,batches,lm):
 out=[]
 for i,(d,r,w,p,index) in enumerate(batches):
  def fn(t):
   a=project(p,t,f)
   est=project(mirror(lm),t,f)
   return np.r_[((a*d).sum(axis=1)-r)*w*.91,((est-pts[i])*weights[i,:,None]**.65*1.35).ravel(),(t-tr0[i])/[3.,3.,.022,1.5,1.5,1.5]]
  out.append(least_squares(fn,tr[i],loss='soft_l1',f_scale=1.4,x_scale='jac',max_nfev=10).x)
 return np.asarray(out)
def refine_shape(a,tr,batches):
 idx=np.concatenate([np.full(len(d[0]),i) for i,d in enumerate(batches)])
 dirs,target,wt,_,index=[np.concatenate([d[i] for d in batches]) for i in range(5)]
 ids,back=np.unique(index,return_inverse=True)
 U=np.linspace(-np.pi,np.pi,112,endpoint=False)[ids%112]
 V=np.linspace(-np.pi*.5,np.pi*.5,79)[ids//112]
 R=matrix(tr)[idx]
 scale=tr[idx,2,None]
 orig=tr[idx,:2]-[210,200]
 def fn(v):
  obj=build(v)
  pts=obj.raw(U,obj.y(V))[back]
  rel=np.einsum('nij,nj->ni',R,pts)
  proj=[210.,200.]+(rel[:,:2]*scale+orig)/(1+rel[:,2:]*scale/f)
  res=((proj*dirs).sum(axis=1)-target)*wt
  prior=v/[3]*1.5
  warp=np.r_[np.diff(v[:7],2)*1.05,np.diff(v[7:13],2)*.4,np.diff(v[13:17],2)*.55]
  anchors=np.array([lm0[j] for j,n in enumerate(NAMES) if n in 'ABCDFGHIK'])
  delta=obj.fromxy(anchors[:,0],anchors[:,1])[:,2]-anchors[:,2]-1.6
  return np.r_[res,prior,warp*1.5,delta*1.7,(v-a)*.65]
 return least_squares(fn,a,loss='soft_l1',x_scale='jac',f_scale=2.4,max_nfev=12).x
if __name__=='__main__':
 a=np.zeros(19); tr=tr0.copy();lm=lm0.copy()
 for step in range(8):
  obj=build(a)
  batches=assign(obj,tr,True)
  a=refine_shape(a,tr,batches)
  obj=build(a)
  tr=refine_pose(obj,tr,assign(obj,tr),lm)
 print(obj.sec.round(2));print('Pose deltas (xy,scale,angles)',np.round((tr-tr0)[::4],3))
 compare(obj,lm)
 visualize(obj,tr,lm,f,file='study/fitted.jpg')
 np.savez('study/fitted.npz',sec=obj.sec,tr=tr,lm=lm,f=f,a=a)

