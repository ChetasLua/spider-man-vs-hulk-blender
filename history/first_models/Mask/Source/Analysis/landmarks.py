"""Hand-annotated homologous web/optic landmarks. Coordinate origin (1080,280), units 4px.
All frame numbers in this folder are absolute one-based source indices."""
import numpy as np
from scipy.spatial.transform import Rotation
import os
KEYS=[1959,1964,1969,1979,1984]
FRAMES=np.arange(1959,1985)
S=np.zeros((len(KEYS),6))
# screen center x/y, scale, yaw, pitch, clockwise roll. +Z enters page, +Y down.
S[:]=[[182,176,1.36,-18,2,11],[215,190,.99,5,-3,9],[202,205,1.12,20,7,0],[233,222,1.21,15,35,4],[275,207,1.34,18,41,10]]
# pairs are mirrored around midsagittal plane. aim is a reproducible metric solve, not scale from depth alone.
# name : expected half-span, Y, Z, then manual XY pairs L R on keys
LABELS={
'A':([0,-141,-50],[(181,-2),(244,34),(232,40),(272,89),(342,74)]),
'B':([53,-121,-59],[(94,3,262,36),(181,44,298,65),(167,62,291,67),(191,110,340,119),(251,86,409,111)]),
'C':([0,-102,-94],[(151,72),(239,78),(251,107),(278,190),(336,188)]),
'D':([36,-90,-93],[(95,89,201,111),(196,88,276,102),(207,124,290,125),(225,203,321,209),(274,198,376,209)]),
'F':([0,-30,-115],[(126,180),(229,147),(255,189),(268,283),(300,282)]),
'G':([17,-28,-114],[(106,182,145,190),(211,149,246,154),(238,192,272,192),(248,285,284,286),(283,282,316,285)]),
'H':([10,-7,-122],[(112,214,131,222),(215,173,235,177),(246,221,266,221),(255,316,276,316),(291,312,313,315)]),
'I':([27,50,-117],[(73,295,143,313),(184,236,242,244),(222,290,281,288),(218,380,287,382),(252,367,316,370)]),
'J':([36,106,-105],[(54,363,148,384),(164,293,242,304),(201,352,279,349),(0,0,0,0),(0,0,0,0)]),
'K':([49,35,-100],[(52,267,185,298),(162,220,268,237),(191,274,297,270),(187,353,313,358),(218,333,340,348)]),
'L':([69,84,-83],[(35,310,210,348),(134,266,277,289),(158,319,300,317),(153,375,0,0),(171,341,0,0)]),
'M':([89,21,-61],[(0,0,274,281),(114,210,300,215),(118,256,318,235),(124,306,0,0),(147,264,0,0)]),
# rigid optics, splayed apex through inner bridge and curved inner lens
'T':([87,-87,-50],[(54,59,315,100),(134,81,326,113),(117,106,320,109),(134,144,369,157),(182,110,0,0)]),
'U':([18,-15,-120],[(100,196,147,207),(207,162,243,169),(237,206,271,205),(246,300,287,298),(284,295,327,291)]),
'V':([30,-16,-120],[(85,184,172,214),(192,161,258,171),(221,208,280,206),(226,293,303,296),(261,281,347,294)]),
'W':([82,-48,-76],[(45,122,282,166),(137,124,316,152),(132,155,322,156),(144,216,358,232),(186,191,0,0)]),
# additional intermediary ring + temples
'X':([85,-98,-15],[(0,0,302,0),(135,76,325,108),(98,89,319,105),(116,103,368,165),(171,58,0,0)]),
'Y':([102,-27,-28],[(0,0,301,199),(117,149,326,185),(108,185,0,0),(118,226,0,0),(156,193,0,0)]),
'Z':([110,-27,15],[(0,0,329,194),(0,0,0,0),(84,182,0,0),(96,202,0,0),(136,156,0,0)]),
}
# Occluded and uncertain observations deliberately downweighted. (0,0)=unlabelled
CONFIDENCE={
'A':[[0.25],[.8],[1],[1],[1]],'B':[[.45,1],[.9,1],[1,1],[1,1],[1,.45]], 'H':[[.62,.83],[1,1],[1,1],[.9,.8],[.8, .7]],
'L':[[.2,.85],[1,.85],[1,.35],[.6,.0],[.7,.0]], 'M':[[0,.85],[.5,.4],[1,.45],[.6,0],[.5,.0]],
'T':[[.45,1],[.8,.75],[1,.8],[1,.6],[.9,0]], 'W':[[.8,1],[1,1],[1,1],[1,.75],[1,0]],
'X':[[0,.1],[.25,.2],[.95,.1],[1,.3],[.9,0]], 'Y':[[0,.9],[.6,.25],[1,.1],[.8,0],[.85,0]],'Z':[[0,.8],[0,0],[.8,0],[.8,0],[.8,0]],
}
NAMES=list(LABELS.keys())
N=len(NAMES)
LM0=np.array([a[0] for a in LABELS.values()],dtype=float)
IDS=[];BASE=[];WEIGHT=[];SIGNS=[];ALL=[]
for j,(k,(field,feat)) in enumerate(LABELS.items()):
 count=2 if field[0]!=0 else 1
 pts=np.array(feat,dtype=np.float32).reshape(len(KEYS),count,2)
 w=np.array(CONFIDENCE.get(k,np.ones((len(KEYS),count))),dtype=np.float32)
 for i in range(count):
  IDS.append(j)
  SIGNS.append([-1 if i==0 else 1,1,1])
  BASE.append(pts[:,i])
  WEIGHT.append(w[:,i])
  ALL.append(k+('-' if i==0 else '+') if count==2 else k)
IDS=np.array(IDS); SIGNS=np.array(SIGNS);BASE=np.stack(BASE,axis=1);WEIGHT=np.stack(WEIGHT,axis=1)
WEIGHT[(np.abs(BASE).sum(axis=2)<1)]=0
USED=np.ones((N,3),bool); USED[LM0[:,0]==0,0]=False
def mirror(P):
 return P[IDS]*SIGNS
def matrix(poses):
 return Rotation.from_euler("xyz",np.stack([poses[...,4],-poses[...,3],poses[...,5]],axis=-1),degrees=True).as_matrix()
def project(X,pose,focal):
 transformed=np.einsum('...ij,nj->...ni',matrix(pose),X)
 s=pose[...,2:3,None]
 center=np.array([210.,200.])
 return center+(transformed[...,:2]*s+pose[...,None,:2]-center)/(1+transformed[...,2:]*s/focal)
def xyw():
 from pathlib import Path
 if Path("study/flow.npz").exists():
  obj=np.load("study/flow.npz")
  return obj["xy"],obj["w"]
 return BASE,WEIGHT
if __name__=="__main__":
 for idx,k in enumerate(KEYS):
  ok=WEIGHT[idx]>.55
  guess=project(mirror(LM0),S[idx],1150)
  print(k,dict(zip(np.array(ALL)[ok],np.round(guess[ok]-BASE[idx,ok]).astype(int).tolist())))

