"""Regency reverse. Camera bearing solve preserving four architectural match points and fallen mask.
Unit conventions: world X screen right, Y away, Z vertical. Axes are right, forward, up.
Marker matrices supplied for Blender camera convention (right, up, backwards) too.
"""
import numpy as np,json,sys,math
from pathlib import Path
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'Source'
ROLL=SRC/'bearing.json'
if not ROLL.exists():
 RX=json.loads((ROOT.parents[1]/'analysis/camera.json').read_text())
 ROLL.write_text(json.dumps({str(f):RX[f-1]['angle'] for f in range(925,976)}))
BEARINGS=json.loads(ROLL.read_text())
V=lambda *a:np.array(a,dtype=float)
def unit(a):return a/np.linalg.norm(a)
W=380.;H=380.*402./960.;HALF=V(W/2,H/2)
@lru_cache
def interpolator(table):
 a=np.asarray(table,float)
 return PchipInterpolator(a[:,0],a[:,1:],axis=0)
def take(table,f):
 return interpolator(tuple(tuple(v) for v in table))(min(max(table[0][0],f),table[-1][0]))
def solve(f,n,eye,lens,aim,uv,roll,focus,fstop):
 F=lens*W/36.;d=unit(np.array(aim)-eye)
 s=Rotation.from_rotvec([0.,np.deg2rad(roll),0.]).as_matrix()
 ray=s@unit(V(uv[0]-HALF[0],F,HALF[1]-uv[1]));a=math.asin(np.clip(d[2]/np.linalg.norm(ray[1:]),-1.,1.))-math.atan2(ray[2],ray[1])
 r=Rotation.from_rotvec([a,0.,0.]).as_matrix()
 p=r@ray;z=math.atan2(d[1],d[0])-math.atan2(p[1],p[0])
 q=Rotation.from_rotvec([0.,0.,z]).as_matrix()@r@s
 assert np.linalg.norm(np.asarray(eye)+q@(s.T@ray)*np.linalg.norm(np.array(aim)-eye)-aim)<.0001
 b=q[:,[0,2,1]]*[1,1,-1]
 return {'frame':int(f),'shot':n,'eye':eye.tolist(),'axes':q.tolist(),'matrix':b.tolist(),'lens':float(lens),'shift_x':.0,'shift_y':.0,'focus':float(focus),'fstop':float(fstop)}
def basis(row):return np.array(row['eye']),np.array(row['axes']),row['lens']*W/36.
def xy(row,p):
 eye,M,F=basis(row);q=(np.asarray(p)-eye)@M
 return q[...,[0,2]]*V(F,-F)/q[...,1:2]+HALF
def ray(row,uv):
 eye,M,F=basis(row)
 return M@V((uv[0]-HALF[0])/F,1.,(HALF[1]-uv[1])/F)
def unproject(row,uv,depth):return np.asarray(row['eye'])+ray(row,uv)*depth
def plane(row,uv,axis,value):
 e,M,F=basis(row);v=ray(row,uv);return e+v*((value-e[axis])/v[axis])
def dist(row,p):
 e,r,F=basis(row);return (np.asarray(p)-e)@r[:,1]
# frame · distance along Y · eye X Z · bearing of (0,0,2.0) · roll · focal length · focus · stop.
CLAP=[
[875,3.73,.16,1.07,167,74,.0,25.,3.5,4.76],
[879,3.86,.181,1.12,170,69,.1,25.,3.63,4.26],
[883,4.,.208,1.23,178,66,.26,24.7,3.71,4.41],
[884,4.057,.21,1.214,180,69,.19,24.5,3.76,4.53],
[885,4.253,.215,1.109,181,76,.58,24.3,3.8,4.81],
[886,4.54,.153,1.21,174,69,-8.94,24.2,4.1,5.11],
[887,4.972,.112,1.158,177,72,12.8,24.1,4.45,5.16],
[888,5.431,.084,1.173,177,78,5.94,24.,5.,5.38],
[890,6.783,.053,1.242,173,73,1.59,23.7,6.23,5.7],
[893,8.641,.006,1.276,172,72,2.67,23.6,8.11,5.97],
[896,10.682,-.057,1.322,169,75,3.89,23.4,7.18,5.68],
[899,12.589,-.123,1.353,168,77,4.14,23.2,3.32,5.19],
[901,13.817,-.186,1.341,167,78,2.71,23.2,2.31,5.03],
[904,15.3,-.227,1.333,164,81,.15,22.9,3.09,4.52],
[907,16.439,-.251,1.32,164,84,-2.3,22.9,3.42,4.16],
[910,17.451,-.247,1.304,166,87,.52,22.84,3.07,4.38],
[912,18.05,-.201,1.28,165,93,2.018,22.74,2.51,4.11],
[915,18.91,-.161,1.252,164,107,5.813,22.7,1.737,4.4],
[918,19.7,-.141,1.256,169,124,6.7,22.69,2.77,4.92],
[920,20.1,-.116,1.263,167,126,6.2,22.7,4.68,5.48],
[924,20.794,-.021,1.298,169,108,4.32,22.81,8.7,5.93]]
# Mast lamp centre and separation of centres of the two outer architraves.
LIFT=[
[925,188.4,46.,112.65,.006,1.148,5.08],
[928,188.39,44.7,109.79,.01,1.159,4.85],
[931,188.1,42.94,106.2,.02,1.174,4.23],
[935,187.5,38.53,101.2,.04,1.191,3.8],
[938,186.2,34.5,96.65,.055,1.172,3.54],
[941,184.72,28.97,92.3,.071,1.133,3.18],
[944,183.4,23.74,87.8,.086,1.078,2.75],
[947,182.4,19.31,84.2,.102,1.002,2.526],
[950,181.7,14.65,81.23,.115,.924,2.452],
[953,181.1,11.96,78.71,.127,.839,2.117],
[956,180.1,11.31,76.04,.14,.758,1.931],
[960,179.6,11.52,73.46,.158,.653,1.622],
[963,178.8,11.7,71.4,.173,.574,1.361],
[965,178.15,11.8,70.01,.186,.517,1.86],
[970,177.55,11.61,67.69,.214,.428,2.486],
[975,176.51,10.66,65.32,.237,.354,2.715]]
# Temple marker at the foot of the stairs. Near-edge shutter translation not a crop.
STAIR=[
[976,264.,81.3,.79,.186,.949,-.45,2.74],
[980,269.1,82.2,.802,.161,.859,-.11,2.63],
[984,279.3,79.2,.836,.138,.782,.21,2.566],
[988,283.1,78.1,.873,.124,.731,.064,2.431],
[992,283.55,77.7,.91,.101,.698,.074,2.335],
[996,278.91,78.11,.939,.076,.671,.12,2.291],
[1000,274.4,79.31,.965,.048,.65,.167,2.241],
[1005,269.2,80.32,.987,.029,.634,.094,2.21],
[1010,265.05,82.69,1.,.011,.62,.0,2.18],
[1016,260.17,84.48,1.012,-.009,.614,.033,2.164],
[1022,256.5,85.61,1.019,-.019,.607,.016,2.151],
[1029,254.24,86.,1.022,-.025,.604,.003,2.144],
[1034,253.43,86.41,1.023,-.027,.598,.094,2.141]]
def camera(f):
 if f<925:
  dist,x,z,u,v,roll,lens,focus,stop=take(CLAP,f)
  return solve(f,16,V(x,-dist,z),lens,V(0,0,2.),V(u,v),roll,focus,stop)
 if f<976:
  u,v,gap,x,z,focus=take(LIFT,f)
  lens=26.62;F=lens*W/36.
  d=F*2.14/gap
  for _ in range(4):
   row=solve(f,17,V(x,-d,z),lens,V(0,-.144,1.731),V(u,v),np.rad2deg(BEARINGS[str(f)])*.7,focus,4.832)
   actual=xy(row,V(1.07,0.,1.177))[0]-xy(row,V(-1.07,0.,1.177))[0]
   d*=actual/gap
  return row
 u,v,scale,x,z,roll,focus=take(STAIR,f)
 return solve(f,18,V(x-.168,-2.197/scale,z),28.52,V(.55,0.,.14),V(u,v),roll,focus,4.44)
CAMS={f:camera(f) for f in range(875,1035)}
def save():
 (SRC/'stage.json').write_text(json.dumps({'gate':[3840,1608],'sensor':36.,'units':'metre','cameras':list(CAMS.values())},ensure_ascii=False,indent=1))
 if '--show' in sys.argv:
  for f in [875,883,889,896,902,908,912,915,924,925,931,935,940,944,950,955,960,965,975,976,983,992,1010,1034]:
   r=CAMS[f]
   pts=[(0.,0.,2.73),(0.,0.,1.32),(0,0,0)] if f<925 else [(-1.07,0.,2.02),(-1.07,0.,.0),(1.07,0.,.0),(1.563,-4.861,1.11)] if f<976 else [(-.13,0,.145),(-.983,.102,.088),(.55,0.,.14),(.0,1.4,0)]
   print(f,np.array(r['eye']).round(2),xy(r,pts).round(1).ravel())
if __name__=='__main__':save()
