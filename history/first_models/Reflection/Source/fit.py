"""Fit the earlier rooftop cowl to the two new takes, preserving the modeled return.
Run in system Python with NumPy/SciPy/OpenCV. Numerical source: sibling Mask/Source/construction.npz.
The end result is stored here in cowl.npz; Blender does not load the sibling Mask file."""
from view import *
from scipy.spatial.transform import Rotation
from scipy.interpolate import RBFInterpolator,CubicSpline
from scipy.optimize import least_squares
import cv2
cv2.setNumThreads(1)
BASE=np.load(ROOT.parent/'Mask'/'Source'/'construction.npz')
RECORDS=json.loads(str(BASE['index']))
SHAPE=[BASE['v'+str(i)][10].astype(float) for i in range(7)]
STUDY={
 67:dict(frame=3217,seed=[.081,.606,.059,4.82,585.,155.],
  near=[[350,167],[367,154],[394,138],[422,120],[456,105],[488,96],[529,89],[587,87],[645,94],[688,104],[702,108],[699,119],[695,131],[685,152],[673,174],[658,194],[644,212],[626,230],[604,246],[577,261],[545,271],[509,271],[458,257],[401,224],[368,191]],
  anchors=[(3,0,0,193,137,1.76),(3,-1,0,154,135,2.),(5,0,0,284,146,1.84),
   (5,0,13,802,67,.47),(5,0,16,758,221,.67),(5,0,18,656,312,.55),(5,0,20,526,343,.68),(5,0,22,391,311,.54),(5,0,24,309,231,.54)]),
 69:dict(frame=3348,seed=[.02,.35,.45,1.33,680.,175.],
  near=[[657,170],[660,169],[666,168],[673,167],[681,167],[691,167],[702,169],[716,174],[733,182],[744,189],[749,194],[747,197],[744,201],[740,205],[735,210],[727,216],[719,220],[711,222],[704,223],[695,222],[684,218],[675,210],[666,199],[661,188],[658,177]],
  anchors=[(3,0,0,615,142,1.6),(3,-1,0,602,135,2.),(5,0,0,634,158,2.),
   (3,-1,20,571,141,.86),(3,-1,23,596,139,.9),(5,0,10,801,167,.68),(5,0,15,767,222,.61),(5,0,19,707,249,.7),(5,0,22,654,224,.54)])
}
def closed(p,n=4):
 p=np.asarray(p)
 return CubicSpline(np.arange(len(p)+1),np.vstack([p,p[:1]]),bc_type='periodic')(np.arange(n*len(p))/n)
def project(p,v):
 R=Rotation.from_euler('xyz',v[:3]).as_matrix()
 return np.einsum('ij,...j->...i',R,p)*v[3]+[v[4],v[5],0.]
def rawfit(shot):
 config=STUDY[shot]
 coords=list(SHAPE[5][-100::4]);goal=list(config['near']);weights=[1.]*25
 for part,ring,i,x,y,w in config['anchors']:
  coords.append(SHAPE[part].reshape(-1,100,3)[ring,4*i]);goal.append([x,y]);weights.append(w)
 coord=np.array(coords);goal=np.array(goal);weights=np.array(weights)
 def residual(v):
  r=project(coord,v)[:,:2]-goal
  return ((r*weights[:,None])/v[3]).ravel()
 sol=least_squares(residual,config['seed'],loss='soft_l1',f_scale=3.,max_nfev=250)
 v=sol.x
 print('SHOT',shot,'POSE',v.round(5),'scale',round(.00073/v[3],8))
 pieces=[project(p,v) for p in SHAPE]
 a=pieces[0]
 print('extents',a.min(0).round(),a.max(0).round(),'corners')
 for part in [3,5]:
  print(part,np.round(pieces[part].reshape(-1,100,3)[[0,-1]][:,::16,:2]).astype(int).tolist())
 return v,pieces
def match_centers(contour,pixels):
 # Along each bisector, find the nearest contour and preserve the seam ordering.
 center=contour.mean(axis=0);Q=contour-center;P=pixels-center
 t=np.arctan2(P[:,1],P[:,0]);angles=np.arctan2(Q[:,1],Q[:,0])
 sort=np.argsort(t)
 dist=np.interp(angles,t[sort],np.linalg.norm(P,axis=1)[sort],period=2*np.pi)
 return center+Q/np.linalg.norm(Q,axis=1)[:,None]*dist[:,None]
if __name__=='__main__':
 for shot in [67,69]:rawfit(shot)
