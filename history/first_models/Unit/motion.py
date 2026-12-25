"""Body blocking tools for the 49-joint Standoff cast. Coordinates are metric in set space.
Runs under standard Python with NumPy/SciPy. Rigid segment transforms are converted to FK in dress.py.
"""
from pathlib import Path
import sys,numpy as np
STUDIO=Path(__file__).resolve().parents[1];ROOT=STUDIO.parent
sys.path[:0]=[str(STUDIO/'Standoff/sources'),str(STUDIO/'Catch/sources')]
from rig_spec import *
ROOT=STUDIO.parent
from common import ik_joint,hand,localframe,blend
from scipy.interpolate import PchipInterpolator
from functools import lru_cache
S=Skeleton('Spider-Man');H=Skeleton('Hulk')
def at(t,k,point):return app(t[k],np.array(point))
def start(sk,t,k):return app(t[k],sk.origin[k])
def end(sk,t,k):return app(t[k],sk.tail[k])
def copy(t):return {n:v.copy() for n,v in t.items()}
def rotate_about(t,point,rotation=mat3(X,Y,Z),delta=O):
    M=move(rotation,point,point+delta)
    return {n:M@v for n,v in t.items()}
def sat(t):return np.clip(t,0.,1.)
def eased(f,a,b):
    t=sat((f-a)/(b-a));return t*t*(3.-2.*t)
def interp(v,w,t):return v*(1.-t)+w*t
@lru_cache(256)
def build_curve(rows):
    a=np.array(rows,'d')
    return PchipInterpolator(a[:,0],a[:,1:],axis=0)
def take(f,rows):
    if len(rows)==1:return np.asarray(rows[0][1:],float)
    return build_curve(tuple(tuple(s) for s in rows))(np.clip(f,rows[0][0],rows[-1][0]))
def align(source,target):
    source=norm(source);target=norm(target);axis=np.cross(source,target)
    rot=np.rad2deg(np.arctan2(np.linalg.norm(axis),source@target))
    if np.linalg.norm(axis)<1.e-8:
        if rot<.1:return np.eye(3)
        axis=np.cross(source,V(.89,-.146,.57))
    return rotate(axis,rot)
def place(sk,t,k,p,direction,base,twist=0.):
    a=sk.origin[k];d=sk.tail[k]-a
    q=align(base@d,direction)@base
    if abs(twist)>1.e-8:q=rotate(direction,twist)@q
    t[k]=move(q,a,p)
def torso(sk,pelvis,q,thorax=None,head=None):
    if thorax is None:thorax=q
    if head is None:head=thorax
    t={'Pelvis':move(q,sk.pel,np.asarray(pelvis))}
    def attach(k,rot):
        name,pt,_=sk.bones[k]
        t[k]=move(rot,pt,at(t,name,pt))
    attach('Spine',blend(q,thorax,.647));attach('Chest',thorax)
    attach('Neck',blend(thorax,head,.514));attach('Head',head)
    for q in ('Clavicle.R','Clavicle.L'):t[q]=t['Chest'].copy()
    return t
def spine(sk,pelvis,angles,bend=(0,0,0),gaze=(0,0,0)):
    q=R(*angles);ch=q@R(*bend)
    return torso(sk,pelvis,q,ch,ch@R(*gaze))
def hip(sk,t,side):return at(t,'Pelvis',sk.origin['Thigh'+sfx(side)])
def shoulder(sk,t,side):return at(t,'Chest',sk.origin['UpperArm'+sfx(side)])
def leg(sk,t,side,dest,pole,toe=None,footroll=0.):
    # Dest = ankle (not the sole); toe is a world-space forefoot direction.
    suf=sfx(side);p=hip(sk,t,side);B=t['Pelvis'][:3,:3]
    k,a=ik_joint(p,np.array(dest),sk.thigh,sk.calf,np.array(pole,dtype=float))
    place(sk,t,'Thigh'+suf,p,k-p,B);place(sk,t,'Shin'+suf,k,a-k,B)
    if toe is None:toe=t['Shin'+suf][:3,:3]@V(0,-1,-.41)
    place(sk,t,'Foot'+suf,a,np.array(toe),B,footroll)
    return a
def arm(sk,t,side,dest,pole,*,dorsal=None,distal=None,curls=.47,spread=5.,twist=0.,extend=0.,thumb=0.):
    # The extended point is useful for the palm pad and the GX shell. Wrist stops short by exactly 'extend'.
    s=sfx(side);sh=shoulder(sk,t,side);b=t['Chest'][:3,:3]
    j,w=ik_joint(sh,np.array(dest),sk.upper,sk.lower+extend,np.array(pole,dtype=float))
    axis=norm(w-j);w=j+axis*sk.lower
    place(sk,t,'UpperArm'+s,sh,j-sh,b);place(sk,t,'Forearm'+s,j,w-j,b)
    if dorsal is None:dorsal=t['Forearm'+s][:3,:3]@sk.axes['Forearm'+s][:,0]
    if distal is None:distal=axis
    orientation=rotate(distal,twist)@localframe(np.array(distal),np.asarray(dorsal),side)
    if np.isscalar(curls):curls=np.asarray([.93,1.,1.,.942,.817])*curls
    hand(sk,1.,t,side,w,orientation,curls,spread=spread,thumb=thumb)
    return w+orientation[:,2]*extend
def thrown(sk,t,trunk,poses,grip=.64,lead=None):
    for i,s in enumerate([-1,1]):
        anchor=hip(sk,t,s)
        upper,lower=np.asarray(poses[i+2]).reshape(2,3)
        knee=anchor+trunk@norm(upper)*sk.thigh;ankle=knee+trunk@norm(lower)*sk.calf
        leg(sk,t,s,ankle,knee)
        root=shoulder(sk,t,s)
        upper,lower=np.asarray(poses[i]).reshape(2,3)
        j=root+trunk@norm(upper)*sk.upper;w=j+trunk@norm(lower)*sk.lower
        arm(sk,t,s,w,j,curls=grip if lead is None or s==1 else lead)
    return t
def flatten(sk,t):
    assert set(t)==set(sk.bones)
    body=np.stack([t[k] for k in sk.bones])
    assert np.isfinite(body).all() and abs(np.linalg.det(body[:,:3,:3])-1.).max()<.00002
    for k,(p,a,b) in sk.bones.items():
        if p:assert np.linalg.norm(at(t,p,a)-at(t,k,a))<.00002,k
    return body.astype('f')
def view_matrix(az,tilt=0.,roll=0.):
    return rotate(Z,az)@rotate(X,tilt)@rotate(Y,roll)
def cam(aim_pt,xy,d,F,q):
    u,v=xy
    return np.asarray(aim_pt)-q@V((u-240.)*d/F,d,(100.5-v)*d/F),q
def project(point,camera,F):
    p,q=camera;v=(np.asarray(point)-p)@q
    return v[...,[0,2]]*np.array([F,-F])/v[...,1,None]+[240.,100.5]
def from_view(uv,d,camera,F):
    x,y=uv;p,q=camera
    return p+q@V((x-240.)*d/F,d,(100.5-y)*d/F)

