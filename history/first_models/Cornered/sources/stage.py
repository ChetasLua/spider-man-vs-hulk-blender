"""Camera solve sharing the measured metric slab and supine landmarks with the sibling Pin sequence."""
from pathlib import Path
import json,math,numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parent.parent;SRC=ROOT/'sources';TMP=ROOT/'scratch'
# The sibling Pin solve continues to refine after this shot's lens survey.
# Use our own frozen survey points so rebuilding never drifts.
PIN=json.loads((SRC/'stage.json').read_text())
T=np.array(PIN['plane']['along']);N=np.array(PIN['plane']['outward']);O=np.array(PIN['plane']['origin'])
X,Y,Z=np.eye(3)
B=np.stack([T,Y,N],axis=1)
S={k:np.array(v) for k,v in PIN['placeholders']['Spider'].items()}
S['heart']=S['neck']-.139*T+.152*N
S['belt']=S['pelvis']+.181*T+.084*N
S['jaw']=S['skull']-.105*T+.104*N
TAKES=[(59,2806,2828,2814),(61,2849,2918,2862)]
LENS={59:37.,61:39.}
TRACK={q['frame']:q for q in json.loads((ROOT.parents[1]/'analysis/camera.json').read_text()) if q['shot'] in [59,61]}
HERO={59:2814,61:2862}
def pose(j,q):
 u,v,d=q[:3];z=Rot.from_euler('xyz',q[3:],degrees=True).as_matrix()
 basis=np.stack([-Y,T,N] if j==59 else [X,Z,-Y],axis=1)
 M=basis@z
 scale=d/(LENS[j]*960./36.)
 eye=S['skull']+M@np.array([(480-u)*scale,(v-201)*scale,d])
 return eye,M
def proj(v,eye,M,f_mm):
 p=(np.asarray(v)-eye)@M
 return p[...,:2]*[1.,-1.]*(f_mm*960./36.)/-p[...,2:]+[480.,201.]
def solve(j):
 if j==59:
  base=[548.,128.,1.84,-3.,4.,24.]
  stdev=[13.,12.,.12,10.,11.,4.]
  marks={'skull':(548,127,4),'neck':(501,190,7),'heart':(450,273,17),
    'shoulder.R':(384,211,11),'shoulder.L':(573,283,11),'belt':(343,473,37),
    'crown':(583,70,14),'eye.R':(545,85,23),'eye.L':(592,108,24)}
 else:
  base=[526.,177.,1.28,-12.,-5.,0.]
  stdev=[21.,17.,.126,8.,11.,6.]
  marks={'skull':(526,179,7),'neck':(420,258,17),'heart':(288,202,22),
    'shoulder.R':(348,242,31),'shoulder.L':(370,300,14),'belt':(-11,437,43),
    'crown':(621,119,29),'eye.L':(497,139,23),'jaw':(420,185,18)}
 def residual(q):
  eye,M=pose(j,q)
  r=list((q-np.array(base))/stdev)
  for k,(x,y,dev) in marks.items():r.extend((proj(S[k],eye,M,LENS[j])-[x,y])/dev)
  return r
 result=least_squares(residual,np.array(base),loss='soft_l1')
 if __name__=='__main__':
  print('SHOT',j,result.x)
  eye,M=pose(j,result.x)
  print('Eye',eye,'basis',M)
  for k,p in S.items():print(k,proj(p,eye,M,LENS[j]).round(1),marks.get(k))
 return pose(j,result.x)
CAMS={i:solve(i) for i in HERO}
def uv(f,p):
 r=TRACK[f];j=r['shot'];q=proj(p,*CAMS[j],LENS[j]*r['scale'])-[480,201]
 c,s=np.cos(r['angle']),np.sin(r['angle'])
 return q@np.array([[c,s],[-s,c]])+[480+r['x'],201+r['y']]
def unproject(f,u,v,depth):
 r=TRACK[f];j=r['shot'];eye,M=CAMS[j]
 c,s=np.cos(r['angle']),np.sin(r['angle'])
 x=u-480-r['x'];y=v-201-r['y'];scale=depth/(LENS[j]*960./36.*r['scale'])
 return eye+M@np.array([(x*c+y*s)*scale,(x*s-y*c)*scale,-depth])
def surface(f,u,v,height=0.):
 j=TRACK[f]['shot'];eye,M=CAMS[j];ray=unproject(f,u,v,1.)-eye
 d=((O-eye)@N+height)/(ray@N)
 return eye+d*ray
def publish():
 info={k:PIN[k] for k in ['plane','placeholders']}
 info['cameras']=[dict(shot=j,start=a,end=b,hero=f,eye=CAMS[j][0].tolist(),matrix=CAMS[j][1].tolist(),lens=LENS[j],
                 track=[TRACK[k] for k in range(a,b+1)]) for j,a,b,f in TAKES]
 (SRC/'stage.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
if __name__=='__main__':publish()

