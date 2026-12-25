"""Residual multiview silhouette solve.
The operation is applied as tiny 3D limb corrections (never a screen mask).
It preserves the recovered volume and leaves every pre-existing depth coordinate untouched."""
from solve import *
from matter import get
from surface import unit,ease
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as smooth
from pathlib import Path
import sys,json
def extract(frame,scale=25):
 im=cv2.imread('study/capture_%d_%d.png'%(frame,scale),cv2.IMREAD_UNCHANGED)
 h,w=im.shape[:2]
 k=w/960.
 alpha=im[...,3].astype('float32')/255.
 raw=max(cv2.findContours((alpha>.5).astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)[:,0]+.5
 xyz=smooth(raw,1.45*k,axis=0,mode='wrap')
 delta=np.roll(xyz,-2,axis=0)-np.roll(xyz,2,axis=0)
 normals=unit(np.stack([-delta[:,1],delta[:,0]],axis=-1))
 d=np.arange(-2.2,3.6,.11)*k
 q=xyz[:,None,:]+d[None,:,None]*normals[:,None,:]
 field=cv2.remap(cv2.GaussianBlur(alpha,(0,0),.86*k),np.asarray(q-.5,'float32'),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
 # Inverse distance weighted subpixel alpha=.5 crossing
 w=np.exp(-np.square((field-.5)/.115))
 adjustment=np.sum(w*d,axis=1)/np.maximum(.03,np.sum(w,axis=1))
 curve=(xyz+adjustment[:,None]*normals)/k-[270.,70.]
 sel=(curve[:,1]>2)&(curve[:,1]<397.95)
 return curve[sel],normals[sel]
def corr(frame,scale):
 actual,n=extract(frame,scale)
 ref=get(frame)
 ref=ref[(ref[:,1]>.2)&(ref[:,1]<399.7)]
 dist,ii=cKDTree(ref).query(actual,k=7)
 dv=ref[ii]-actual[:,None,:]
 w=np.exp(-.5*(np.square(dist)-dist[:,:1]**2)/1.6**2)
 am=np.sum((dv*n[:,None,:]).sum(-1)*w,axis=1)/np.maximum(1e-6,w.sum(1))
 am=np.clip(am,-7.8,7.8)
 # Use local support rather than blurring across shot-gate cuts.
 kd=cKDTree(actual)
 h,idx=kd.query(actual,k=19)
 edge=np.exp(-.5*(h/3.)**2)
 amt=(am[idx]*edge).sum(1)/np.maximum(.01,edge.sum(1))
 return actual, (amt[:,None]*n), np.round(np.percentile(np.abs(am),[50,90,99]),3)
def evaluate(pos,centers,offsets):
 k=cKDTree(centers)
 dist,idx=k.query(pos,workers=2)
 valid=dist<32
 index=np.nonzero(valid)[0]
 d,j=k.query(pos[index],k=11,workers=2)
 wt=np.exp(-.5*(d*d-d[:,:1]**2)/2.65**2)
 delta=(wt[...,None]*offsets[j]).sum(1)/np.maximum(.001,wt.sum(1,keepdims=True))
 field=np.zeros_like(pos)
 spread=12.+np.minimum(5,np.linalg.norm(delta,axis=-1,keepdims=True))
 field[index]=delta*np.exp(-.5*(d[:,:1]/spread)**2)*ease((32.-d[:,:1])/5.)
 return field
def run(data,scale=25,gain=.96):
 index=json.loads(str(data['index']))
 ids=['v%d'%n for n in range(len(index))]
 base=[np.broadcast_to(data[k],(26,*data[k].shape[-2:])) for k in ids]
 turns=data['matrices'];pose=data['poses'];f=float(data['focal'])
 corrections=[np.zeros_like(a) for a in base]
 for i,frame in enumerate(FRAMES):
  centers,offs,stats=corr(frame,scale)
  print(frame,'outline residuals 50/90/99',stats,flush=True)
  s=pose[i,2]
  blocks=[]
  for j,entry in enumerate(index):
   if entry[1]=='Torso':blocks.append(base[j][i])
   else:blocks.append(base[j][i]@turns[i].T)
  xyz=np.concatenate(blocks,axis=0)
  xy=[210,200]+(s*xyz[:,:2]+pose[i,:2]-[210,200])/(1.+s*xyz[:,2:]/f)
  delta=evaluate(xy,centers,offs)
  dv=np.hstack([delta*(1.+s*xyz[:,2:]/f)/s,np.zeros((len(delta),1))])*gain
  counts=[len(b) for b in blocks]
  for j,arr in enumerate(np.split(dv,np.cumsum(counts)[:-1])):
   corrections[j][i]=arr if index[j][1]=='Torso' else arr@turns[i]
 for j,k in enumerate(ids):
  metric=smooth(corrections[j],.39,axis=0,mode='nearest')
  metric[np.linalg.norm(metric,axis=-1)<.015]=0.
  data[k]=base[j]+metric
  key='focus%d'%j
  if key in data:data[key]+=metric[10]
 return data
if __name__=='__main__':
 cache={k:v for k,v in np.load('construction.npz').items()}
 scale=int(sys.argv[1]) if len(sys.argv)>1 else 25
 gain=float(sys.argv[2]) if len(sys.argv)>2 else .96
 cache=run(cache,scale,gain)
 np.savez_compressed('construction.npz',**cache)

