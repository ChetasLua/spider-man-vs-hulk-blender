"""Measured camera motion and the independent residual grip and optical performances."""
from view import *
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d as filt,median_filter

def spline(values,keys):
 t=np.asarray(keys,float);return PchipInterpolator(t[:,0],t[:,1:],extrapolate=True)(values)
def fill(x):
 good=np.isfinite(x)
 return np.interp(np.arange(len(x)),np.where(good)[0],x[good])
def build():
 data=np.load(SRC/'measures.npz')
 g=data['grip'];fs=np.array(list(frames(69)))
 near=np.column_stack([fill(g[:,k]) for k in (1,2)])
 crown=np.column_stack([fill(g[:,k]) for k in (5,6)])
 diff=near-near[0]
 crown-=crown[0].copy()
 q=np.clip((g[:,0]-3390)/14,0,1)[:,None]
 pressure=(1.-q)*diff+q*crown
 pressure[52:,0]=.78*pressure[52:,0]+.22*crown[52:,0]
 pressure[:,1]=np.clip(pressure[:,1],-21.,22.)
 pressure=filt(pressure,.47,axis=0)
 pressure[0]=0.
 change=spline(fs,[(3348,0,1),(3358,.012,1.0),(3369,-.024,.996),(3380,-.035,.997),(3391,-.039,.978),(3400,-.041,.966),(3412,-.054,.963),(3429,-.055,.965),(3453,-.055,.965)])
 pivot=np.array([211.59,568.13])
 offsets=[];initial=np.linalg.inv(motion(3348))
 for i,f in enumerate(frames(69)):
  theta,scale=change[i]
  p=pressure[min(i,len(pressure)-1)]
  offsets.append(around(pivot,sim(scale,theta,p))@initial)
 # Brow and nose in the reflection, after removing the camera's trajectory.
 # The last two controls are pitch and the slow tension release.
 reflected=spline(fs,[
  [3348,614,145,1.,-.024,0.,.28],[3390,614,145,1.,-.024,0.,.28],
  [3405,617,135,1.009,-.047,1.7,.37],[3412,606,135.5,1.008,-.046,1.8,.34],
  [3417,595,132.9,1.003,-.053,1.3,.19],[3423,596,131.,1.,-.049,.8,.15],
  [3429,594,136.,1.,-.044,.7,.24],[3435,594,145.5,1.,-.028,2.35,.59],
  [3439,591.5,150.,1.,-.018,3.4,.72],[3444,582.3,158.8,.985,-.005,6.1,.93],
  [3449,576.,160.5,.976,.012,7.6,.87],[3453,575.,160.5,.976,.014,7.6,.88]])
 # The near lens flexes independently of the camera. Keep the first six spatial modes.
 a=data['iris'];a=filt(filt(a,.62,axis=1,mode='wrap'),.46,axis=0)
 b=a-a[3217-3188]
 t,s,u=np.linalg.svd(b.reshape(len(b),-1),full_matrices=False)
 components=(u[:6]*s[:6,None]).reshape(-1,100,2)
 weights=t[:,:6]
 print('Six optical modes explain %.5f %% of contour variance.'%(100*np.sum(s[:6]**2)/np.sum(s*s)))
 glint=data['eye']
 glint=filt(median_filter(glint,size=(3,1)),.58,axis=0)
 np.savez(SRC/'movement.npz',c67=tracks(67),c69=tracks(69),grip=np.array(offsets),return_pose=reflected,glint=glint,flex=components,weight=weights)
if __name__=='__main__':build()
