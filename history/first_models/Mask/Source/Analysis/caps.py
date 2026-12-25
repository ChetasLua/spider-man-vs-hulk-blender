"""Harmonic quad patch over circular or convex closed boundaries. Avoid explosive subdivision tables at high-valence poles."""
import numpy as np
from scipy.sparse import diags,eye,kron
from scipy.sparse.linalg import spsolve
from functools import lru_cache
@lru_cache(None)
def harmonic(n):
 m=n//4
 assert n%4==0
 grid=np.zeros((m+1,m+1),int)
 grid[0,:-1]=np.arange(m)
 grid[:-1,-1]=np.arange(m,2*m)
 grid[-1,:0:-1]=np.arange(2*m,3*m)
 grid[:0:-1,0]=np.arange(3*m,n)
 b=np.zeros(((m-1)**2,n),float)
 for j in range(1,m):
  b[j-1,grid[0,j]]+=1
  b[-m+j,grid[-1,j]]+=1
  b[(m-1)*(j-1),grid[j,0]]+=1
  b[(m-1)*j-1,grid[j,-1]]+=1
 lap=diags([-1.,2.,-1.],[-1,0,1],shape=(m-1,m-1))
 z=eye(m-1)
 D=(kron(lap,z)+kron(z,lap)).tocsc()
 weight=spsolve(D,b)
 assert np.max(np.abs(np.sum(weight,axis=1)-1))<1e-6
 return grid,weight
def close(vertices,faces,n,which):
 n=int(n);m=n//4
 nv=vertices.shape[-2]
 ring=np.arange(n) if which=='start' else np.arange(nv-n,nv)
 # choose the opposite direction from the existing boundary edge
 edges=np.stack([faces,np.roll(faces,-1,axis=1)],axis=-1).reshape(-1,2)
 if np.any((edges[:,0]==ring[0])&(edges[:,1]==ring[1])):ring=ring[::-1]
 idx,w=harmonic(n)
 ids=ring[idx]
 ids[1:-1,1:-1]=nv+np.arange((m-1)**2).reshape(m-1,m-1)
 flist=np.stack([ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]],axis=-1).reshape(-1,4)
 return flist,ring,w
def apply_caps(store):
 import json
 index=json.loads(str(store['index']))
 for j,item in enumerate(index):
  if not item[6]:continue
  which,n=item[6];count=0
  for side in (['end','start'] if which=='both' else ['end']):
   k='v%d'%j;r='f%d'%j
   cap,ring,weight=close(store[k],store[r],n,side)
   for name in [k,'uv%d'%j,'focus%d'%j]:
    if name not in store:continue
    array=store[name]
    inner=weight@array[...,ring,:]
    store[name]=np.concatenate([array,inner.astype(array.dtype)],axis=-2)
   store[r]=np.vstack([store[r],cap])
  item[6]=False
 store['index']=np.asarray(json.dumps(index,ensure_ascii=False))
if __name__=='__main__':
 d=dict(np.load('construction.npz'))
 apply_caps(d)
 np.savez('construction.npz',**d)

