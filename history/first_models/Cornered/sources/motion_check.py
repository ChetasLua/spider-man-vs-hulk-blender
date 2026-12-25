"""Inspect transforms, angular continuity and wrist residuals before baking the armatures."""
import numpy as np,json
from pathlib import Path
base=Path(__file__).resolve().parent
a=np.load(base/'performance.npz');m=json.load(open(base/'performance.json'));f=a['frames']
for actor in [0,1]:
 r=a['actor'+str(actor)][:,:,:3,:3];diff=r[1:]@r[:-1].transpose(0,1,3,2)
 dd=np.degrees(np.arccos(np.clip((np.trace(diff,axis1=2,axis2=3)-1)*.5,-1,1)))
 dd[np.diff(f)>1]=0
 print('Per-frame rotation maxima',m['cast'][actor]['name'])
 for j,name in enumerate(m['bones'][actor]):
  if np.max(dd[:,j])>55 and not any(t in name for t in ['Thumb','Index','Little','Ring','Middle']):print(name,[(int(f[k+1]),round(dd[k,j])) for k in np.where(dd[:,j]>55)[0]])

