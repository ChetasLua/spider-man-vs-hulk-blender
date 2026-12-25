"""Registered translucent ocular surfaces and independently layered irises."""
from surface import *
from scipy.interpolate import CubicSpline,PchipInterpolator
import cv2
cv2.setNumThreads(2)
OUTER=np.array([
 [237,206],[232.5,196],[224,184],[212,172],[197,159],[182,150],[164,142],
 [144,135],[130,124],[120,110],[117,105],[114,116],[112,133],[112,155],[114,177],
 [119,196],[126,213],[135,226],[146,235],[159,239],[175,241],[191,240],
 [208,234],[222,224],[233,214]],float)
INNER=np.array([
 [221,208],[217,202],[210,195],[202,187],[191,179],[182,172],[171,166],[157,160],
 [143,156],[136,155],[132,155],[131.5,159],[131.5,165],[132,174],[134,184],
 [137,194],[141,204],[147,211],[154,216],[162,220],[172,223],[183,224],[196,223],
 [207,220],[216,214]],float)
def periodic(keys,count=4):
 t=np.arange(len(keys)+1)
 xx=np.concatenate([keys,keys[:1]],axis=0)
 return CubicSpline(t,xx,axis=0,bc_type='periodic')(np.arange(len(keys)*count)/count)
def unproject(loft,xy,pose,f,h,guess=None):
 xy=np.asarray(xy,dtype=float)
 if guess is not None:u,y=guess[:,0].copy(),guess[:,1].copy()
 else:
  x0=((xy[:,0]-210)*.92-(pose[0]-210))/pose[2]-24
  y=((xy[:,1]-200)*.92-(pose[1]-200))/pose[2]-10
  u=np.arcsin(np.clip(x0/np.maximum(1,loft.width(y)),-.94,.94))
 for i in range(7):
  def proj(u,y):return project(loft.offset(u,y,h),pose,f)
  pred=proj(u,y)
  du=(proj(u+0.0001,y)-pred)/.01
  dy=(proj(u,y+.01)-pred)/.01
  J=np.stack([du,dy],axis=-1)
  err=np.linalg.solve(np.swapaxes(J,1,2)@J+.0001*np.eye(2),(np.swapaxes(J,1,2)@(xy-pred)[...,None])).reshape(-1,2)
  u+=np.clip(err[:,0],-19,19)*.01
  y+=np.clip(err[:,1],-21,21)
 return np.stack([u,y],axis=-1)
class Eyes:
 def __init__(self,loft,tr,f,count=4):
  self.loft=loft
  self.count=count
  self.pose=tr[10]
  self.out=periodic(unproject(loft,OUTER,self.pose,f,.7),count)
  self.iris=periodic(unproject(loft,INNER,self.pose,f,3.3),count)
  self.center=self.iris.mean(axis=0)*.75+.25*unproject(loft,[[166,193]],self.pose,f,6.)[0]
  self.ring=np.arange(len(self.out))/count
 def eval(self,uv,h,side):
  return self.loft.offset(-side*uv[...,0],uv[...,1],h)
 def uv(self,t):
  return self.out+(self.iris-self.out)*np.asarray(t)[...,None,None]
 def solid(self,u,h,side):return self.eval(self.uv(u),np.asarray(h)[...,None],side)
 def lens(self,t,side):
  t=np.asarray(t)[...,None,None]
  uv=self.center+t*(self.iris-self.center)
  return self.eval(uv,3.14+3.92*(1.-t[...,0]**2),side)
 def lines(self):
  return [[self.solid(t,h,s) for t,h in [(0.,.7),(.45,3.5),(.72,3.9),(1.,3.3)]] for s in [-1,1]]
if __name__=='__main__':
 loft,tr,lm,f=read()
 eyes=Eyes(loft,tr,f)
 visualize(loft,tr,lm,f,sheets=eyes.lines(),file='study/optics.jpg')
 print('UV contours and metric distances')
 uvw=np.hstack([eyes.out[::4],eyes.iris[::4]])
 print(np.c_[uvw,np.linalg.norm((eyes.out-eyes.iris)*[100,1],axis=1)[::4]].round(3))
 print('corneal environment',eyes.center)

