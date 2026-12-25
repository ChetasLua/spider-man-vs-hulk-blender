"""Metric rest skeleton for S01. Local front is -Y; left is +X. No 2D character cards."""
import os
for k in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
from pathlib import Path
import math
import numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'scratch';WORK=ROOT.parent.parent/'work'
V=lambda *v:np.array(v,dtype=float)
X=V(1,0,0);Y=V(0,1,0);Z=V(0,0,1);O=V(0,0,0)
def norm(v):return v/max(np.linalg.norm(v),1e-10)
def rotate(axis,deg):
    x,y,z=norm(np.asarray(axis,dtype=float));t=np.deg2rad(deg);c,s=np.cos(t),np.sin(t);d=1-c
    return np.array([[c+d*x*x,d*x*y-s*z,d*x*z+s*y],[d*y*x+s*z,c+d*y*y,d*y*z-s*x],[d*z*x-s*y,d*z*y+s*x,c+d*z*z]])
def R(yaw=0,pitch=0,roll=0):
    a,b,c=np.deg2rad([yaw,pitch,roll])
    sa,sb,sc=np.sin([a,b,c]);ca,cb,cc=np.cos([a,b,c])
    return np.array([[ca*cc,ca*sc*sb-sa*cb,ca*sc*cb+sa*sb],
                     [sa*cc,sa*sc*sb+ca*cb,sa*sc*cb-ca*sb],[-sc,cc*sb,cc*cb]])
def mat3(*cols):return np.stack(cols,axis=1)
def move(rot,pt,q):
    t=np.eye(4);t[:3,:3]=rot;t[:3,3]=np.asarray(q)-rot@np.asarray(pt);return t
def app(M,v):return np.asarray(v)@M[:3,:3].T+M[:3,3]
def sfx(s):return '.L' if s==1 else '.R'
def frame(a,b,side,front=-Y):
    d=norm(b-a);u=norm(np.cross(front,d))*side;f=side*np.cross(d,u)
    return mat3(u,f,d)
def local(A,uvw):return A[0]+np.asarray(uvw)@A[1].T
class Skeleton:
    def __init__(self,hero):
        self.hero=hero; h=self.h=(hero=='Hulk')
        self.bones={};self.origin={};self.tail={};self.axes={}
        self.pel=V(0,0,1.325 if h else .916)
        self.spine=V(0,0,1.42 if h else .995);self.chest=V(0,0,1.782 if h else 1.21)
        self.neck=V(0,-.035 if h else -.009,2.283 if h else 1.482)
        self.head=V(0,-.083 if h else -.029,2.436 if h else 1.566)
        self.top=V(0,-.087 if h else -.043,2.847 if h else 1.790)
        self.shoulder=V(.456,-.02,2.226) if h else V(.197,0,1.443)
        self.hip=V(.191,0,1.325) if h else V(.102,0,.916)
        self.upper=.55 if h else .305;self.lower=.447 if h else .265
        self.thigh=.647 if h else .455;self.calf=.615 if h else .423
        self.ankle=.127 if h else .076;self.palm=.2185 if h else .089;self.hand_scale=1.115 if h else .469
        self.add('Pelvis',None,self.pel,self.spine)
        self.add('Spine','Pelvis',self.spine,self.chest)
        self.add('Chest','Spine',self.chest,self.neck)
        self.add('Neck','Chest',self.neck,self.head)
        self.add('Head','Neck',self.head,self.top)
        for s in (-1,1):
            a=sfx(s);sh=self.shoulder*[s,1,1]
            def vec(deg):
                t=np.deg2rad(deg);return V(s*np.sin(t),0,-np.cos(t))
            elbow=sh+self.upper*vec(49 if h else 47)
            wrist=elbow+self.lower*vec(40 if h else 36)
            self.add('Clavicle'+a,'Chest',self.neck-V(0,0,.08 if h else .055),sh)
            self.add('UpperArm'+a,'Clavicle'+a,sh,elbow,s)
            self.add('Forearm'+a,'UpperArm'+a,elbow,wrist,s)
            self.add('Hand'+a,'Forearm'+a,wrist,wrist+self.palm*vec(40 if h else 36),s)
            space=(.0602 if h else .0216);size=self.hand_scale
            for j,name in enumerate(('Index','Middle','Ring','Little')):
                dist=[.197,.208,.204,.181][j]*size
                offset=(1.5-j)*space
                base=local((wrist,self.axes['Hand'+a]),(0,offset,dist))
                parent='Hand'+a
                for b,l in enumerate((.080,.060,.046)):
                    num=f'{name}.{b+1:02}'+a
                    delta=local((O,self.axes['Hand'+a]),(-l*.065,(1.5-j)*l*.058,l))
                    tip=base+delta*size*[.98,1.06,.99,.79][j]
                    self.add(num,parent,base,tip,s);base=tip;parent=num
            base=local((wrist,self.axes['Hand'+a]),(-.021*size,.068*size,.070*size))
            last='Hand'+a
            for b,delta in enumerate([(-.035,.065,.041),(-.008,.038,.043),(0,.029,.047)]):
                num=f'Thumb.{b+1:02}'+a
                tip=base+self.axes['Hand'+a]@V(*delta)*size
                self.add(num,last,base,tip,s);base=tip;last=num
            hip=self.hip*[s,1,1]
            knee=hip+norm(V(.123*s,-.048,-1))*self.thigh
            ankle=knee+norm(V(.068*s,.052,-1))*self.calf
            self.add('Thigh'+a,'Pelvis',hip,knee,s)
            self.add('Shin'+a,'Thigh'+a,knee,ankle,s)
            self.add('Foot'+a,'Shin'+a,ankle,ankle+V(0,-.315,-.096)*(.61 if not h else 1))
    def add(self,name,parent,p,q,s=None):
        self.bones[name]=(parent,p,q);self.origin[name]=p;self.tail[name]=q
        self.axes[name]=frame(p,q,s) if s else np.eye(3)
    def at(self,key,uvw):return local((self.origin[key],self.axes[key]),uvw)
    def dist(self,key):return np.linalg.norm(self.tail[key]-self.origin[key])
    def info(self):
        return [dict(name=k,parent=v[0],start=v[1].tolist(),end=v[2].tolist()) for k,v in self.bones.items()]
