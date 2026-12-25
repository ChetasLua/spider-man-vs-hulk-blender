"""Robust symmetric landmark bundle and head kinematic solve."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='2'
import numpy as np,cv2
from landmarks import *
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator as PCH
cv2.setNumThreads(2)

def fit(pts=BASE,weights=WEIGHT,poses=S,start=LM0,F0=1400):
 def unpack(x):
  F=1000*np.exp(x[0])
  tr=x[1:1+poses.size].reshape(poses.shape)
  lm=LM0.copy()
  lm[USED]=x[1+poses.size:]
  return tr,lm,F
 sigma=np.broadcast_to([5.,8.,13.],LM0.shape).copy()
 sigma[np.array([NAMES.index(k) for k in ['X','Y','Z','M']]),:]*=[1.4,1.4,1.65]
 def fn(x):
  tr,lm,f=unpack(x)
  prior=((lm-LM0)/sigma)[USED]
  pose_prior=(tr-poses)/[10,12,.08,8,8,6]
  diff=project(mirror(lm),tr,f)-pts
  obs=(diff*weights[...,None]**.65)
  extra=np.zeros(0)
  if len(poses)>5:
   extra=(np.diff(tr,2,axis=0)/[3.,3.,.04,1.6,1.6,1.6]).ravel()
   pose_prior*=.45
  return np.concatenate([obs.ravel(),prior*1.6,pose_prior.ravel()*.9,extra,[(x[0]-.23)*2]])
 init=np.r_[np.log(F0/1000),poses.ravel(),start[USED]]
 res=least_squares(fn,init,loss='soft_l1',f_scale=1.6,x_scale='jac',max_nfev=60)
 tr,lm,f=unpack(res.x)
 r=project(mirror(lm),tr,f)-pts
 print(res.message,'#evals',res.nfev,'F=%.2f'%f,'f(mm)=%.2f'%(f*36/960),'median %.2f, P90 %.2f, all mean %.2f'%(*np.percentile(np.linalg.norm(r,axis=-1)[weights>.5],[50,90]),np.mean(np.linalg.norm(r,axis=-1)[weights>.5])))
 return tr,lm,f
def assess(tr,lm,f,pts=BASE,weights=WEIGHT):
 reproj=project(mirror(lm),tr,f)
 print('poses:\n',np.round(tr,3))
 print('landmark XYZ and deviations & median error')
 for i in range(N):
  d=np.linalg.norm(reproj-pts,axis=-1)
  w=weights[:,IDS==i]
  print(NAMES[i],np.round(lm[i],2),np.round(lm[i]-LM0[i],1),np.round(np.percentile(d[:,IDS==i][w>.4],[50,95]),1))
 print('worst errors')
 r=reproj-pts
 for i in range(len(tr)):
  ok=weights[i]>.5
  sel=ok&(np.linalg.norm(r[i],axis=1)>4)
  if sel.sum(): print(i,', '.join(k+' '+str(tuple(a.tolist())) for k,a in zip(np.array(ALL)[sel],np.round(r[i,sel]).astype(int))))
def check(tr,lm,f,pts=BASE,weights=WEIGHT):
 idxs=KEYS if len(tr)==len(KEYS) else FRAMES
 frames=[]
 for i,idx in enumerate(idxs):
  if len(idxs)>5 and idx not in [1961,1965,1971,1976,1982]:continue
  im=cv2.imread('study/ref_%s.png'%idx)
  im=cv2.resize(im[:,1080:2720],(410,400),interpolation=cv2.INTER_AREA)
  im=(255*(im.astype('float32')/255.)**.60).astype('uint8')
  for j,p in enumerate(project(mirror(lm),tr[i],f)):
   cv2.circle(im,tuple(np.rint(p).astype(int)),2,(50,240,35),1,cv2.LINE_AA)
   if weights[i,j]>.4:cv2.drawMarker(im,tuple(np.rint(pts[i,j]).astype(int)),(54,35,240),cv2.MARKER_CROSS,7,1,cv2.LINE_AA)
  frames.append(im)
 frames.append(0*frames[0])
 cv2.imwrite('study/still_solve.jpg',np.vstack([np.hstack(frames[:3]),np.hstack(frames[3:])]))
if __name__=='__main__':
 S[0,1]=218
 tr,lm,f=fit()
 assess(tr,lm,f)
 check(tr,lm,f)
 np.savez('study/bundle.npz',tr=tr,lm=lm,f=f)

