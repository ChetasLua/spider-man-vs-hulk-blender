"""Neutral symmetry sculpt: tapered cranial loft, facial ridges and compressed ear region.
Working basis: X right, Y inferior, Z posterior; dimensions in calibration units (0.73 mm)."""
import numpy as np
from scipy.interpolate import CubicSpline
from landmarks import *
from pathlib import Path
# Y, transverse radius, anterior extent, posterior extent, arc broadness
SECTIONS=np.asarray([
 [-156.0,  0.0,  0.0,  0.0, 0.00],
 [-153.0, 21.0, -30., 32., 0.00],
 [-145.0, 41.5, -53., 58., 0.00],
 [-126.0, 66.5, -81., 89.,-.025],
 [-101.0, 86.0,-101.,111.,-.045],
 [ -73.0, 98.0,-112.,127.,-.13],
 [ -46.0,104.5,-115.,136.,-.20],
 [ -20.0,106.5,-115.,139.,-.21],
 [   3.0,105.0,-117.,137.,-.16],
 [  32.0,100.0,-121.,126.,-.14],
 [  55.0, 95.0,-120.,107.,-.20],
 [  79.0, 88.0,-119., 75.,-.25],
 [ 105.0, 75.0,-118., 20.,-.21],
 [ 125.0, 60.0,-114.,-19.,-.16],
 [ 141.0, 46.0,-105.,-45.,-.03],
 [ 151.0, 32.0,-96., -61., 0.0],
 [ 156.0, 22.0,-88., -68., 0.0],
 [ 160.0,  0.0,-78., -78., 0.0],
])
def unit(x):
 return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def ga(x):return np.exp(-np.square(x))
def ease(t):
 t=np.clip(t,0.,1.)
 return t*t*(3-2*t)
class Loft:
 def __init__(self,sec=SECTIONS):
  self.sec=sec
  y,x,f,b,k=sec.T
  self.h=(y[-1]-y[0])/2
  self.c=(y[-1]+y[0])/2
  alpha=self.v(y)
  self.sections=CubicSpline(alpha,np.stack([x,(b+f)*.5,(b-f)*.5,k],axis=1),bc_type='natural')
 def v(self,y): return np.arcsin(np.clip((y-self.c)/self.h,-1.,1.))
 def y(self,v): return self.c+self.h*np.sin(v)
 def width(self,y):return self.sections(self.v(y))[...,0]
 def fromxy(self,x,y,h=0):return self.offset(np.arcsin(np.clip(x/np.maximum(self.width(y),1e-4),-1.,1.)),y,h)
 def raw(self,u,y):
  u,y=np.broadcast_arrays(u,y)
  w,mid,dep,k=np.moveaxis(self.sections(self.v(y)),-1,0)
  a=np.cos(u)
  s=np.sin(u)
  x=w*s
  z=mid-dep*a*(1+k*s**2*ease(a/.6))
  # Anatomical form through a tensioned, seamless fabric.
  # brow rise, orbital relief, cheekplanes & mid-face wedge
  q=np.sqrt(x*x+.5)
  smooth_front=ease(a/.46)*ease((y+156)/24)*ease((160-y)/18)
  z+=smooth_front*(
      -3.8*ga((q-34)/36)*ga((y+57+.11*q)/20)
      +4.3*ga((q-55)/31)*ga((y+31)/23)
      -4.4*ga((q-58)/29)*ga((y-15+.17*q)/22)
      -6.9*ga(x/24)*ga((y+15)/56)
      -7.5*ga(x/25)*ga((y-18)/32)
      -1.8*ga((q-17)/13)*ga((y-29)/17)
      +.5*ga(x/16)*ga((y-45)/12)
      -6.*ga(x/36)*ga((y-59)/21)
      -5.2*ga(x/39)*ga((y-107)/26)
      +2.0*ga((q-55)/13)*ga((y-56)/29)
  )
  # temple and restrained ears, compressed by cowl
  x+=s*(1.5*ga((a+.07)/.24)*ga((y+9)/29)-1.35*ga((a-.3)/.25)*ga((y+56)/20))
  return np.stack([x,y,z],axis=-1)
 def normal(self,u,y):
  u,y=np.broadcast_arrays(u,np.clip(y,self.c-self.h+.003,self.c+self.h-.003))
  tangent_u=self.raw(u+.0003,y)-self.raw(u-.0003,y)
  tangent_y=self.raw(u,y+.002)-self.raw(u,y-.002)
  return unit(np.cross(tangent_y,tangent_u))
 def offset(self,u,y,h=0):
  xyz=self.raw(u,y)
  if np.isscalar(h) and h==0:return xyz
  return xyz+np.asarray(h)[...,None]*self.normal(u,y)
 def grid(self,count=128,rows=80):
  u=np.linspace(-np.pi,np.pi,count,endpoint=False)
  y=self.y(np.linspace(-np.pi/2,np.pi/2,rows+1))
  return self.raw(u[None,:],y[:,None])
def read():
 data=np.load('study/fitted.npz' if Path('study/fitted.npz').exists() else 'study/flow.npz')
 sec=data['sec'].copy() if 'sec' in data else SECTIONS.copy()
 if 'sec' in data:
  sec[:,2]-=8*ease((sec[:,0]-91.)/48)
  sec[:,3]-=8*ease((sec[:,0]-113.)/27)
  sec[-1,3]=sec[-1,2]
  sec[-4:-1,1]*=[1.035,1.065,1.08]
 return Loft(sec),data['tr'],data['lm'],float(data['f'])
def compare(loft,lm):
 for k,(x,y,z) in zip(NAMES,lm):
  h=loft.fromxy(x,y)[2]
  print('%s x%4.1f y%4.1f w%4.1f   Z%5.1f vs skin%5.1f  gap%+4.1f'%(k,x,y,float(loft.width(y)),z,h,h-z))
def visualize(loft,tr,lm,f,keylist=[1959,1964,1969,1973,1979,1984],file='study/loft.jpg',sheets=None):
 import cv2
 from matter import get
 frames=[]
 for idx in keylist:
  i=idx-1959
  im=cv2.resize(cv2.imread('study/ref_%d.png'%idx)[:,920:2880],(490,400),interpolation=cv2.INTER_AREA)
  im=(255*(im.astype('float32')/255.)**.68).astype('uint8')
  g=loft.grid(96,72)
  pts=project(g.reshape(-1,3),tr[i],f)+[40,0]
  screen=pts.reshape(*g.shape[:2],2)
  cv2.polylines(im,[np.rint(line).astype('int32') for line in screen[5:-1:5]],True,(75,44,24),1,cv2.LINE_AA)
  cv2.polylines(im,[cv2.convexHull(np.rint(pts).astype('int32'))],True,(30,241,92),1,cv2.LINE_AA)
  cv2.polylines(im,[np.rint(get(idx)+[40,0]).astype('int32')],True,(60,42,251),1,cv2.LINE_AA)
  for p in project(mirror(lm),tr[i],f):
   cv2.circle(im,tuple(np.rint(p+[40,0]).astype(int)),1,(0,250,245),-1,cv2.LINE_AA)
  if sheets:
   for obj in sheets:
    for curve in obj:
     path=project(curve,tr[i],f)+[40,0]
     cv2.polylines(im,[np.rint(path).astype('int32')],False,(241,182,77),1,cv2.LINE_AA)
  frames.append(im)
 cv2.imwrite(file,np.vstack([np.hstack(frames[n:n+2]) for n in range(0,len(frames),2)]))
if __name__=='__main__':
 loft,tr,lm,f=read()
 compare(loft,lm)
 visualize(loft,tr,lm,f)

