"""Twist continuity on measured elbow branches with wrist-preserving rigid digital chains."""
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
def unit(v):return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def smooth(v,w):return gaussian_filter1d(v,w,axis=0,mode='nearest')
def skew(a,b):
 v=np.cross(a,b);theta=np.arctan2(np.linalg.norm(v),a@b)
 return Rotation.from_rotvec(unit(v)*theta).as_matrix()
def bracketing(lines,arms,sigma):
 # Torsion is measured around a parallel-transport frame; no gimbal pole or arbitrary roll reset.
 lateral=[];u=arms[0]-lines[0]*(arms[0]@lines[0]);u=unit(u)
 for j,d in enumerate(lines):
  if j:u=skew(lines[j-1],d)@u
  lateral.append(u)
 base=np.array(lateral);bi=np.cross(lines,base)
 a=np.unwrap(np.arctan2((arms*bi).sum(1),(arms*base).sum(1)))
 angle=smooth(a,sigma);return np.cos(angle)[:,None]*base+np.sin(angle)[:,None]*bi
def rotations(mats,sigma):
 old=Rotation.from_matrix(mats);diff=(old[1:]*old[:-1].inv()).as_rotvec()
 a=np.vstack([np.zeros(3),np.cumsum(diff,axis=0)])
 correction=smooth(a,sigma)-a
 return Rotation.from_rotvec(correction).as_matrix()@mats
def make(points,sk,s):
 code='.L' if s==1 else '.R'
 names=[k+code for k in ('UpperArm','Forearm','Hand')]
 u,f,h=names
 p=[np.stack([t[k][:3,3]+t[k][:3,:3]@sk.origin[k] for t in points]) for k in names]
 root,elbow,wrist=p
 n=unit(wrist-root);pole=unit(elbow-root-n*((elbow-root)*n).sum(1)[:,None])
 pole=bracketing(n,pole,1.22 if sk.h else .88)
 raw=wrist.copy()
 wrist=root+smooth(wrist-root,.447 if sk.h else .591)
 line=unit(wrist-root)
 length=np.clip(np.linalg.norm(wrist-root,axis=1),abs(sk.upper-sk.lower)+.0006,sk.upper+sk.lower-.0007)
 wrist=root+line*length[:,None]
 pole=unit(pole-line*(pole*line).sum(1)[:,None])
 x=(sk.upper**2-sk.lower**2+length**2)/(2*length)
 elbow=root+line*x[:,None]+pole*np.sqrt(np.maximum(0.,sk.upper**2-x*x))[:,None]
 # Smooth the grip orientation as a single rigid subsystem; neither phalange length nor curl changes.
 old=np.stack([t[h][:3,:3] for t in points])
 rot=rotations(old,.64 if sk.h else .766)
 changes=rot@old.transpose(0,2,1)
 keys=[h]+[k for k in sk.bones if k.endswith(code) and k.split('.')[0] in ('Index','Ring','Middle','Little','Thumb')]
 for i,t in enumerate(points):
  for k in keys:
   t[k][:3,:3]=changes[i]@t[k][:3,:3]
   t[k][:3,3]=changes[i]@(t[k][:3,3]-raw[i])+wrist[i]
 # Resample twist from the transported elbow normal rather than the noisy original plane.
 long=unit(elbow-root);short=unit(wrist-elbow)
 out=unit(s*np.cross(short,long))
 for axis,dir,k,pivot,weight in ((out,long,u,root,.0),(out,short,f,elbow,.61)):
  guide=axis.copy()
  if weight:
   up=rot@sk.axes[h][:,0]
   bind=unit(up-dir*(dir*up).sum(1)[:,None])
   torque=(dir*np.cross(axis,bind)).sum(1)
   angle=weight*np.sin(np.arctan2(torque,(axis*bind).sum(1)))
   guide=np.cos(angle)[:,None]*axis+np.sin(angle)[:,None]*np.cross(dir,axis)
  guide=bracketing(dir,guide,.63)
  basis=np.stack([guide,s*np.cross(dir,guide),dir],axis=2)@sk.axes[k].T
  for i,t in enumerate(points):
   t[k][:3,:3]=basis[i]
   t[k][:3,3]=pivot[i]-basis[i]@sk.origin[k]
def clean(results,actors,takes):
 for j,a,b,_ in takes:
  for i,actor in enumerate(actors):
   group=[results[f][i] for f in results if a<=f<=b]
   if len(group)<4:continue
   for s in [-1,1]:make(group,actor,s)

