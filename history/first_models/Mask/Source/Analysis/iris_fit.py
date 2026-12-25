"""Measure and solve both apertures independently; constrained boundary on the molded shield."""
from solve import *
from optics import *
from scipy.ndimage import gaussian_filter1d as smooth
def apertures(eyes,tr,f):
 vals=[]
 verify=[]
 for i,pose in enumerate(tr):
  im=cv2.imread("study/ref_%d.png"%(1959+i))
  t=np.linspace(.19,1.34,154)
  frame=[]
  for side in [-1,1]:
   # Fit rays in curved lens space, not in flat image space.
   u=eyes.center+(eyes.iris[None]-eyes.center)*t[:,None,None]
   pts=eyes.eval(u,3.25,side)
   xy=project(pts.reshape(-1,3),pose,f).reshape(*u.shape)
   n=eyes.loft.normal(-side*u[...,0],u[...,1])
   normals=n@matrix(pose).T
   vp=pts@matrix(pose).T+np.r_[pose[:2]-[210,200],f]/pose[2]
   cos=-(normals*unit(vp)).sum(-1)
   pix=cv2.remap(im,((xy+[270,0])*4.-.5).astype(np.float32),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype('float32')
   Y=.5*pix[...,1]+.5*pix[...,2]
   gray=smooth(smooth(Y,1.,axis=0),.65,axis=1,mode='wrap')
   contrast=gray[:24].mean(0)-np.minimum(gray[-10:].mean(0),np.percentile(gray[76:],15,axis=0))
   grad=np.maximum(0,-np.gradient(gray,axis=0))
   weight=grad**1.5*np.exp(-.5*((t[:,None]-.95)/.22)**2)
   weight[t<.45]=0
   ix=np.argmax(weight,axis=0)
   local=weight*np.exp(-.5*((t[:,None]-t[ix][None,:])/.038)**2)
   extent=(t[:,None]*local).sum(0)/np.maximum(1e-5,local.sum(0))
   conf=np.clip((contrast-8)/28,.0,1.)*np.clip(weight.max(0)/3.,0.,1.)*np.clip((cos[103]-.03)/.23,.0,1.)
   conf*=np.where((extent>.47)&(extent<1.19),1.,.06)
   frame.append(np.stack([extent,conf]))
  vals.append(frame)
 vals=np.asarray(vals)
 extent,conf=vals[:,:,0],vals[:,:,1]
 # Coupled smoothness; far side shutter borrows measured compression where visibility is poor.
 N=extent.shape[-1]
 fitted=[]
 for side in (0,1):
  dd=np.eye(N)-2*np.roll(np.eye(N),1,axis=1)+np.roll(np.eye(N),2,axis=1)
  d=np.eye(N)-np.roll(np.eye(N),1,axis=1)
  prior=1.9*d.T@d+7*dd.T@dd+.055*np.eye(N)
  result=[]
  for i in range(len(tr)):
   w=conf[i,side]**1.4
   v=conf[i,1-side]**1.6*(1.-w)*.18
   measured=extent[i,side]
   z=np.linalg.solve(prior+np.diag(w+v),w*measured+v*extent[i,1-side]+.055)
   result.append(z)
  fitted.append(result)
 factors=smooth(np.asarray(fitted),.62,axis=1,mode='nearest')
 factors=np.clip(factors,.53,1.08)
 # Preserve a shell clearance as the eyelid sweeps inwards
 adjusted=eyes.center+(eyes.iris-eyes.center)*factors[...,None]
 return adjusted
def show(eyes,tr,f,k):
 out=[]
 for idx in [1959,1963,1964,1967,1969,1972,1975,1978,1981,1984]:
  i=idx-1959
  im=cv2.imread('study/ref_%s.png'%idx)
  im=cv2.resize(im,(1440,600),interpolation=cv2.INTER_AREA)
  im=(255*(im.astype('float32')/255.)**.68).astype('uint8')
  curves=[]
  for side,uv in zip([-1,1],k[:,i]):
   for xyz,col in [(eyes.eval(uv,3.25,side),(64,219,231)),(eyes.solid(0,.7,side),(93,201,75))]:
    path=1.5*(project(xyz,tr[i],f)+[270.,0.])
    cv2.polylines(im,[np.rint(path).astype('int32')],True,col,1,cv2.LINE_AA)
    curves.append(path)
  center=np.rint(np.vstack(curves).mean(axis=0)).astype(int)
  x,y=center;out.append(im[y-116:y+116,x-250:x+250])
 cv2.imwrite('study/iris.jpg',np.vstack([np.hstack(out[j:j+2]) for j in range(0,len(out),2)]))
if __name__=='__main__':
 loft,tr,lm,f=read()
 eyes=Eyes(loft,tr,f)
 iris=apertures(eyes,tr,f)
 show(eyes,tr,f,iris)
 np.save("study/aperture.npy",iris)

