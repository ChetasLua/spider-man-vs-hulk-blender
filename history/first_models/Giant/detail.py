"""Ocular geometry, pigment masks and fine lash grouping; no external files."""
import numpy as np
import sculpt as s
from sculpt import vec,g,ramp,sat
from groom import tubes

def sclera(p,i):
    x,y,d=p.transpose(2,0,1)
    cx,cy,cz,r=s.EYES[i]
    u=(x-cx)/r
    v=(y-cy)/r
    limbus=g((np.abs(u)-.74)/.254)
    q=.24*limbus+.135*ramp(np.abs(v),.145,.48)
    # narrow red-brown capillaries toward the canthi
    for j in range(4):
        branch=-.13+.112*j+.029*np.sin(7*u+2.2*j)+.027*np.cos(18*u+j)
        q+=limbus*.159*g((v-branch)/.011)
    pink=sat(q)
    return vec(1.-.49*pink,.996-.866*pink,.952-.825*pink)

def irides(p,w,i,ox,oy):
    x,y,d=p.transpose(2,0,1)
    cx,cy,cz,r=s.EYES[i]
    t=np.arctan2(y-cy-oy,x-cx-ox)
    a=w/w.max()
    # Radial fibrous stroma and irregular dark outer limbal edge.
    fibres=1+.19*np.sin(31*t+np.sin(6*t)+4.1*a)+.11*np.sin(51*t+.3*a)+.095*np.cos(22*t-3.7*a)
    limbal=.119+.91*ramp(a+.011*np.cos(34*t),.993,.821)
    collarette=g((a-(.527+.014*np.cos(14*t)))/.096)
    core=.46+.72*ramp(a,.382,.591)
    val=limbal*fibres*core
    return vec(val*(1.+.72*collarette),val*(1.+.31*collarette),val*(1.-.058*collarette))

def blinkrim(i):
    cx,cy,cz,r=s.EYES[i]
    x=cx+np.linspace(-42,42,97)[None,:]*(1.021 if i==0 else .90)
    up,lo=s.orbit(x,i)
    y=lo+1.77
    d=s.skin(x,y)+.31
    w=sat((lo-up)/10)
    width=.07+.72*w
    p=vec(x,y,d)
    return tubes(p,width,6,.82)

def lash(i):
    rng=np.random.default_rng(4394+i)
    cx,cy,cz,r=s.EYES[i]
    n=102
    x=cx+rng.uniform(-39,41,(n,1))*(1 if i==0 else .89)
    up,lo=s.orbit(x,i)
    t=np.array([0,.33,.66,1])[None,:]
    u=np.clip((x-cx)/41,-1,1)
    y=up-2.51
    d=s.skin(x,y)
    length=rng.uniform(2.4,7.7,(n,1))*np.minimum((lo-up)/7,1)
    dx=length*(.41*u+rng.normal(0,.19,(n,1)))*t
    dy=length*(.186*t-.49*t*t)
    dz=length*(.98*t-.173*t*t)-.29
    paths=vec(x+dx,y+dy,d+dz)
    rad=rng.uniform(.18,.45,(n,1))*(1-t*.986)
    return tubes(paths,rad,3,.79)

