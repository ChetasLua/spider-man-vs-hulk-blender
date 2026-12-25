"""Silhouette extraction. Optional common disparity channel is an initialization only."""
from solve import *
from scipy.ndimage import gaussian_filter1d as smooth
from pathlib import Path
def approx(i,im):
 other=Path(__file__).resolve().parents[4]/'work'/'disparity'/('%d.npy'%i)
 if other.exists():
  d=np.load(other).astype('float32')
  rough=cv2.resize((d>.48).astype('uint8')*255,(960,402),interpolation=cv2.INTER_LINEAR)[1:-1]
  rough=(rough>126).astype('uint8')*255
 else:
  im=cv2.resize(im,(960,400),interpolation=cv2.INTER_AREA)
  b,g,r=im.astype(np.float32).transpose(2,0,1)
  rough=(((r>g+4)&(r>b-3))|((g<70)&(r+31>=g))).astype(np.uint8)*255
  rough=cv2.morphologyEx(rough,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
  rough=cv2.morphologyEx(rough,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
 contours=cv2.findContours(rough,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
 return max(contours,key=cv2.contourArea)[:,0].astype('float32')+.5
def remap(image,pts,border=cv2.BORDER_REPLICATE):
 return cv2.remap(image,(pts-.5).astype(np.float32),None,cv2.INTER_LINEAR,borderMode=border)
def detect(i,im):
 raw=approx(i,im)
 # meter contour in units of proxy px. Orientation-independent normals.
 sm=smooth(raw,2,axis=0,mode='wrap')
 vec=np.roll(sm,-3,axis=0)-np.roll(sm,3,axis=0)
 norm=np.stack([vec[:,1],-vec[:,0]],axis=-1)/np.maximum(.02,np.linalg.norm(vec,axis=1)[:,None])
 # OpenCV contour order: transport into fore by probing red confidence
 inside=sm+norm*5
 pix=remap(im,inside[:,None,:]*4)[:,0].astype(float)
 if np.median(pix[:,2]-pix[:,1])<0:norm*=-1
 # sample over robust interior+exterior; detect local largest coherent color transition
 dist=np.arange(-10,10.1,.25)
 q=sm[:,None,:]+dist[None,:,None]*norm[:,None,:]
 rgb=remap(im,q*4).astype('float32')
 rgb=smooth(smooth(rgb,1.9,axis=0,mode='wrap'),1.5,axis=1)
 col=rgb[:,-4:].mean(axis=1)-rgb[:,:4].mean(axis=1)
 col=col/np.maximum(5,np.linalg.norm(col,axis=1,keepdims=True))
 grad=np.gradient(rgb,axis=1)
 mag=(grad*col[:,None,:]).sum(-1)
 edge=np.linalg.norm(grad,axis=-1)*.45+np.maximum(mag,0)*.55
 base=rgb[:,:9].mean(axis=1,keepdims=True)
 contrast=np.linalg.norm(rgb-base,axis=-1)
 growing=np.gradient(np.minimum(contrast,105),axis=1)
 edge=(.10*edge+.90*np.maximum(growing,0))
 already=np.roll(contrast,9,axis=1);already[:,:9]=0
 like=edge**1.40*np.exp(-.5*((dist+.6)/2.8)**2-.5*(already/27.)**2)
 peak=np.argmax(like,axis=1)
 sel=like*np.exp(-.5*((dist[None,:]-dist[peak,None])/1.7)**2)
 offset=(sel*dist[None,:]).sum(1)/np.maximum(.005,sel.sum(1))
 fixed=((raw[:,1]<1)|(raw[:,1]>399)|(raw[:,0]<2)|(raw[:,0]>958))
 offset[fixed]=0
 # cases where the color transition is almost absent use the coarser matte rather than a cloud edge
 offset=np.clip(offset,-3.,3.)
 offset*=np.minimum(1.,np.max(like,axis=1)/1.5)
 offset*=np.exp(-np.maximum(np.abs(offset)-2.1,0)**2)
 result=sm+norm*offset[:,None]
 result=smooth(result,1.6,axis=0,mode='wrap')
 # A broad sky-colored reflection can inflate a coarse matte beside the far optic.
 ys=np.arange(82.,258.)
 xs=np.array([np.max(result[np.abs(result[:,1]-y)<1.6,0],initial=520) for y in ys])
 xq=np.arange(12,-17,-.25)
 probe=remap(im,np.stack([xs[:,None]+xq[None],np.broadcast_to(ys[:,None],(len(ys),len(xq)))],axis=-1)*4).astype(float)
 probe=smooth(probe,1.,axis=0)
 grad=np.gradient(np.linalg.norm(probe-probe[:,:9].mean(1,keepdims=True),axis=-1),axis=1)
 first=np.argmax(grad>4.,axis=1)
 extra=np.maximum(0.,-xq[first]+.58)
 extra[extra>13]=0
 from scipy.ndimage import median_filter
 extra=smooth(median_filter(extra,7),2)
 extra=np.where(extra>1.25,extra,0.)
 dy=np.interp(result[:,1],ys,extra,left=0,right=0)
 result[:,0]-=np.where(result[:,0]>535,dy,0)
 result[raw[:,1]<1,1]=0
 result[raw[:,1]>399,1]=400
 return result-[270,0],norm,raw-[270,0]
def get(i):
 a=np.load('study/contour_%s.npz'%i)
 return a['points']
def mark(canvas,pts,color):
 coords=np.round((pts+[270.,0])*canvas.shape[1]/960).astype('int32')
 cv2.polylines(canvas,[coords],True,color,1,cv2.LINE_AA)
if __name__=='__main__':
 snaps=[]
 for i in FRAMES:
  im=cv2.imread('study/ref_%s.png'%i)
  result,norm,raw=detect(i,im)
  np.savez('study/contour_%s.npz'%i,points=result,norm=norm,raw=raw)
  if i in [1959,1964,1969,1976,1979,1984]:
   small=cv2.resize(im,(960,400),interpolation=cv2.INTER_AREA)
   mark(small,result,(14,230,90))
   snaps.append(small[:,210:770])
 cv2.imwrite("study/contours.jpg",np.vstack([np.hstack(snaps[i:i+2]) for i in range(0,len(snaps),2)]))

