"""Assemble polygonal subassemblies and measured deformations, independent from Blender runtime."""
from solve import *
from optics import Eyes
from surface import *
from webbing import webbings
from torso import body,suit_trim
from scipy.ndimage import gaussian_filter1d as smooth
import json
class Package:
 def __init__(self):
  self.info=[]; self.store={}
 def add(self,label,parent,material,vertices,faces,uv=None,focus=None,sub=1,solid=0.,jaw=False,matfaces=None,caps=False):
  obj=len(self.info)
  a=np.asarray(vertices)
  a=a.reshape((a.shape[0],-1,3)) if a.ndim==3 and a.shape[0]==26 else a.reshape((1,-1,3))
  assert np.isfinite(a).all(),label
  if uv is not None:uv=uv.reshape(-1,2)
  f=np.array(faces,dtype=np.int32)
  self.store['v%d'%obj]=a.astype('float32')
  self.store['f%d'%obj]=f
  if uv is not None:self.store['uv%d'%obj]=uv.astype('float32')
  if focus is not None:self.store['focus%d'%obj]=focus.astype('float32').reshape(-1,3)
  if matfaces is not None:self.store['mat%d'%obj]=np.array(matfaces,dtype=np.int8).reshape(-1)
  self.info.append([label,parent,material,sub,solid,jaw,caps])
 def join(self,label,parent,material,rows,dynamic=False,**kwargs):
  count=0;vertices=[];faces=[]
  for obj in rows:
   r,c=obj.shape[-3:-1]
   face=grid(r,c)
   vertices.append(obj.reshape(-1,r*c,3))
   # tube cross-section ordering is tested against the swept volume
   p=vertices[-1][0]
   a,b,d=p[face[0][0]],p[face[0][1]],p[face[0][-1]]
   if np.dot(np.cross(b-a,d-a),a-p[:c].mean(axis=0))<0:face=face[:,::-1]
   faces.append(face+count)
   count+=r*c
  v=np.concatenate(vertices,axis=1)
  self.add(label,parent,material,v,np.vstack(faces),**kwargs)
 def save(self,filename,tr,f):
  self.store['index']=np.asarray(json.dumps(self.info,ensure_ascii=False))
  self.store['poses']=tr
  self.store['matrices']=matrix(tr)
  self.store['focal']=np.asarray(f)
  from caps import apply_caps
  apply_caps(self.store)
  np.savez(filename,**self.store)
  for i,x in enumerate(self.info): print(x[0], self.store['v%d'%i].shape,'faces',len(self.store['f%d'%i]))
def grid(n,m):
 a=np.arange((n-1)*m)
 b=(a+1)%m+(a//m)*m
 return np.stack([a,a+m,b+m,b],axis=1)
def uv_measured(vertices,unit_u=3.6,unit_v=3.6):
 # effective arc-length coordinates in fabrication units, not a pinched generated map
 V=vertices.copy(); n,m=V.shape[:2]
 d1=np.linalg.norm(np.gradient(V,axis=1),axis=2)
 d2=np.linalg.norm(np.gradient(V,axis=0),axis=2)
 u=np.arange(m)[None,:]/m
 v=np.cumsum(d2.mean(axis=1));v=v-v[0]
 return np.stack(np.broadcast_arrays(u,v[:,None]/np.max(v)),axis=-1)
def build_eyes(pkg,eyes,tr,f):
 iris=np.load("study/aperture.npy")
 # radial smoothing removes tracking chatter while keeping the molded tip
 ratio=np.linalg.norm((iris-eyes.center)*[100,1],axis=-1)/np.linalg.norm((eyes.iris-eyes.center)*[100,1],axis=-1)
 ratio=smooth(ratio,1.2,axis=-1,mode='wrap')
 iris=eyes.center+ratio[...,None]*(eyes.iris-eyes.center)
 profile=np.asarray([
  [-.018,-.45],[0.,.68],[.017,1.72],[.039,2.21],[.062,2.45],
  [.206,2.94],[.257,3.06],[.271,3.00],[.284,2.79],[.298,2.5],[.309,2.48],
  [.322,3.25],[.334,3.36],[.48,3.71],[.515,3.79],[.534,3.75],[.546,3.15],
  [.555,2.90],[.566,2.90],[.572,3.74],[.59,3.95],[.729,4.17],[.751,4.17],
  [.766,4.13],[.778,3.72],[.79,3.28],[.797,3.26],[.806,4.11],[.825,4.35],
  [.937,4.60],[.97,4.52],[.991,4.24],[1.,3.75],[1.003,3.08],[1.007,2.32]
 ])
 t=profile[:,0];h=profile[:,1]
 matid=np.where(((t>.27)&(t<.31))|((t>.53)&(t<.57))|((t>.76)&(t<.80))|(t>.99),1,0)
 for index,side in enumerate([-1,1]):
  parent='Near' if side==-1 else 'Far'
  suffix='R' if side==-1 else 'L'
  uv=iris[index]
  # independent additional control target: a shutter narrowing, never an object scale
  extra=eyes.center+(uv[10]-eyes.center)*np.array([.95,.65])
  data=np.concatenate([uv,extra[None]],axis=0)
  n=len(eyes.iris)
  mode=np.clip((t-.12)/.88,0.,1.)**1.4
  # outer flange is stationary, inner nested shutters progressively pick up the aperture
  shell=eyes.out[None,None]+(eyes.iris-eyes.out)[None,None]*t[None,:,None,None]
  shells=shell+(data-eyes.iris)[:,None]*mode[None,:,None,None]
  surface=eyes.eval(shells,h[None,:,None],side)
  def orient(xyz,faces):
   p=xyz[10].reshape(-1,3)
   normals=np.cross(p[faces[:,1]]-p[faces[:,0]],p[faces[:,-1]]-p[faces[:,0]])
   return faces if (normals*np.array([side*.6,0,-1])).sum()>0 else faces[:,::-1]
  faces=orient(surface,grid(len(t),n))
  pkg.add("Aperture %s  /  nested vanes"%suffix,parent,['Bezel','Gasket'],surface[:26].reshape(26,-1,3),faces,sub=1,focus=surface[26],matfaces=np.repeat(matid[:-1],n),solid=.46)
  # A separately domed optic with its own surface coordinates / micro-hole mask
  radius=np.r_[1.034,1.015,.988,np.linspace(.947,.055,14),.024]
  lens=eyes.center+(data[:,None]-eyes.center)*radius[None,:,None,None]
  glass=eyes.eval(lens,3.09+3.76*(1.-radius[None,:,None]**2),side)
  faces=orient(glass,grid(len(radius),n))
  uvs=np.stack([lens[10,...,0]*.95,lens[10,...,1]*.009],axis=-1)
  pkg.add("Lens %s  /  convex mesh"%suffix,parent,'Mesh lens',glass[:26].reshape(26,-1,3),faces,uv=uvs,sub=1,focus=glass[26],caps=['end',n],solid=.55)
def make():
 loft,tr,lm,f=read()
 pkg=Package()
 g=loft.grid(132,84)[1:-1]
 pkg.add("Cowl  /  fitted shell",'Head','Suit',g.reshape(-1,3),grid(*g.shape[:2]),uv=uv_measured(g),jaw=True,caps=['both',132],sub=1)
 items=list(webbings(loft))
 pkg.join("Emboss  /  frontal motif",'Head','Web',[row for _,_,row in items[:21]],jaw=True,sub=1)
 pkg.join("Emboss  /  temporal return",'Head','Web',[row for _,_,row in items[21:]],jaw=True,sub=1)
 build_eyes(pkg,Eyes(loft,tr,f),tr,f)
 bodymesh=body(tr,f)
 pkg.add("Neck & deltoids  /  posed loft",'Torso','Torso',bodymesh.reshape(26,-1,3),grid(*bodymesh.shape[1:3]),uv=uv_measured(bodymesh[10]),caps=['both',bodymesh.shape[2]],sub=2)
 trim=suit_trim(bodymesh)
 pkg.join("Trapezius  /  inlaid courses",'Torso','Web',trim[:7],sub=1)
 pkg.join("Trapezius  /  inlaid warps",'Torso','Web',trim[7:],sub=1)
 pkg.save("construction.npz",tr,f)
if __name__=="__main__":make()

