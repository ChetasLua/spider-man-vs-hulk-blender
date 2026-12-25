"""Fit a small, smooth light cue sheet to measured color and temporary Cycles light groups."""
import cv2,sys,numpy as np,json,ast
from scipy.optimize import minimize
from pathlib import Path
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent;TMP=ROOT/'scratch/energy'
cv2.setNumThreads(1)
frames=[1959,1964,1969,1975,1980,1984]
# Read only the literal list of luminaires; bpy is not needed by this offline stage.
lights=ast.literal_eval((SRC/'physical_lights.py').read_text().split('LIGHTS=',1)[1].split('def install')[0].strip())
def lin(x):return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x):return np.where(x<.0031308,12.92*x,1.055*np.maximum(.0031308,x)**(1./2.4)-.055)
def blur(v,s=2.1):return cv2.GaussianBlur(v,(0,0),s)
def build():
 data=[]
 c=cv2.VideoCapture(str(ROOT.parent.parent/'work/analysis_960.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
 for f in frames:
  flux=np.load(TMP/('flux%d.npz'%f))['im'].astype('float32');g,h,w,ch=flux.shape
  c.set(cv2.CAP_PROP_POS_FRAMES,f-1);ok,obs=c.read();assert ok
  obs=cv2.resize(obs[69:471,:,::-1],(w,h),interpolation=cv2.INTER_AREA).astype('float32')/255.
  mask=cv2.imread(str(ROOT/('Review/Actor/%d.png'%f)),cv2.IMREAD_UNCHANGED)[276:1884,:,3]
  mask=cv2.resize(mask,(w,h),interpolation=cv2.INTER_AREA)
  good=cv2.erode((mask>126).astype('uint8'),np.ones((11,11),'uint8'))>0
  y,x=np.mgrid[:h,:w]
  good&=(y%2==0)&(x%2==0)
  dark=blur(flux[0]-np.sum(flux[1:],axis=0))[good]
  target=blur(obs)[good]
  A=np.stack([blur(q)[good] for q in flux[1:]],axis=-1)
  mask_eye=(target[:,1]>target[:,0])&(target[:,1]>.141)
  wgt=np.tile([1.264,1.,.951],(len(A),1));wgt[mask_eye]*=1.421
  data.append([p.astype('float64') for p in [A.reshape(-1,g-1),dark.ravel(),target.ravel(),wgt.ravel()]])
 c.release();return data
def solve(data):
 def loss(z,show=False):
  powers=z.reshape(len(data),-1)
  result=0.;grad=np.zeros_like(powers)
  for i,(A,dark,target,weight) in enumerate(data):
   value=A@powers[i]+dark
   comp=srgb(value)
   dif=comp-target
   # Robust display-space loss limits influence from the few residual occlusion errors.
   v=np.sqrt(.041**2+dif*dif)
   result+=np.sum(weight*v)
   derivative=weight*dif/v*np.where(value<.0031308,12.92,(1.055/2.4)*np.maximum(.0031308,value)**(1./2.4-1.))
   grad[i]=A.T@derivative
   if show:print(frames[i],'mean absolute channel residual',np.mean(abs(dif))*255.,'mean',comp.mean()*255,target.mean()*255)
  step=powers[1:]-powers[:-1]
  result+=5.61*np.sum(step*step)+1.07*np.sum(powers*powers)
  grad[1:]+=11.22*step;grad[:-1]-=11.22*step;grad+=2.14*powers
  return result,grad.ravel()
 z=np.full(len(data)*len(lights),.171)
 out=minimize(loss,z,jac=True,method='L-BFGS-B',bounds=[(.0,3.75)]*len(z),options=dict(maxiter=130,ftol=1.e-10))
 print(out.message);loss(out.x,True)
 values=out.x.reshape(len(data),-1)
 cues={'frames':frames}
 for j,l in enumerate(lights):
  print(l[0],np.round(values[:,j],3))
  cues[l[0]]=np.round(values[:,j],5).tolist()
 (SRC/'flux.json').write_text(json.dumps(cues,indent=2,ensure_ascii=False))
if __name__=='__main__':solve(build())
