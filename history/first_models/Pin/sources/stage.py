"""S62–65 metric blocking. A single physical plane and left-hand contact across four cuts."""
from pathlib import Path
import sys,json,os
HERE=Path(__file__).resolve().parents[1];ART=HERE/'sources';CACHE=HERE/'scratch';PROJECT=HERE.parent.parent
sys.path.insert(0,str(HERE.parent/'Standoff/sources'))
from rig_spec import *
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
F0=2919;F1=3131;COUNT=F1-F0+1
STAGES=[(62,2919,2954,2933),(63,2955,3012,2977),(64,3013,3059,3025),(65,3060,3131,3074)]
H=Skeleton('Hulk');S=Skeleton('Spider-Man')
SS=1.075;HS=1.135
TRACK=json.loads((PROJECT/'analysis/camera.json').read_text())[F0-1:F1]
PITCH=math.degrees(math.atan(.412))
T=norm(V(1,0,.412));N=norm(V(-.412,0,1));ORIGIN=V(.372,0,.55)
B=mat3(T,Y,N);SUPINE=mat3(-Y,-N,T)
HEAD=ORIGIN+N*.133
SV=V(0,-.044,1.661)
SIGHT=V(.049,-.144,1.676)
def wind(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-10)
def ramp(t,lo,hi):
    u=np.clip((t-lo)/(hi-lo),0.,1.);return u*u*(3-2*u)
def series(rows):
    a=np.array(rows,float)
    return PchipInterpolator(a[:,0],a[:,1:],axis=0)(np.clip(np.arange(F0,F1+1),a[0,0],a[-1,0]))
def xyz(q):return np.array(q)@B.T
def slab(q):return (np.array(q)-ORIGIN)@B
def looks(eye,target):
    z=norm(eye-target);x=norm(np.cross(Z,z));return mat3(x,np.cross(z,x),z)
def camera_setup():
    x=V(3.82,-.18,1.738)
    cameras={62:(x,looks(x,V(-.54,.018,1.16)),37.),64:(V(0,-3.52,1.023),mat3(X,Z,-Y),34.)}
    for shot,co,alpha,dist,lens in [(63,(675,157),32.,1.65,52.),(65,(548,204),30.,1.548,58.)]:
        # Right-handed Blender basis: right/up/back. The frame center is
        # shifted along the slab, preserving a consistent overhead normal.
        M=rotate(X,1.2 if shot==63 else 1.7)@rotate(Y,12.8 if shot==63 else 9.3)@mat3(-Y,T,N)@R(alpha)
        scale=dist/(lens*960./36.)
        eye=HEAD+M@V((480-co[0])*scale,(co[1]-201)*scale,dist)
        cameras[shot]=(eye,M,lens)
    return cameras
CAMERA=camera_setup()
def id_for(f):return 62 if f<2955 else 63 if f<3013 else 64 if f<3060 else 65
def uv(f,p,raw=False):
    eye,rot,lens=CAMERA[id_for(f)]
    t=TRACK[f-F0];v=(np.asarray(p)-eye)@rot
    if raw:t=dict(x=0,y=0,scale=1.,angle=0.)
    xy=v[...,:2]*V(1,-1)*(lens*960/36*t['scale'])/(-v[...,2,None])
    c,s=np.cos(t['angle']),np.sin(t['angle']);M=np.array([[c,s],[-s,c]])
    return xy@M+V(480+t['x'],201+t['y'])
def unproject(f,x,y,depth):
    eye,rot,lens=CAMERA[id_for(f)]
    a=TRACK[f-F0];co,si=np.cos(a['angle']),np.sin(a['angle'])
    dx=x-480-a['x'];dy=y-201-a['y'];r=depth/(lens*960/36*a['scale'])
    return eye+rot@V((dx*co+dy*si)*r,-(dy*co-dx*si)*r,-depth)
def to_scene():
    return dict(plane=dict(origin=ORIGIN.tolist(),along=T.tolist(),outward=N.tolist(),
                           xmin=-.68,xmax=1.10,ymin=-.55,ymax=.64),
                cameras=[dict(shot=j,start=a,end=b,hero=f,eye=CAMERA[j][0].tolist(),
                          matrix=CAMERA[j][1].tolist(),lens=CAMERA[j][2],
                          track=TRACK[a-F0:b-F0+1]) for j,a,b,f in STAGES])
def rest_torso(sk,sc,angles):
    m={}
    for name,q in zip(('Pelvis','Spine','Chest','Neck','Head'),angles):
        parent,x,y=sk.bones[name];m[name]=move(q,x,app(m[parent],x) if parent else O)
    for side in ('.R','.L'):m['Clavicle'+side]=m['Chest'].copy()
    return m
def translate(t,v):
    for m in t.values():m[:3,3]+=v
    return t
def spider_base():
    Q=[R(-89,-63.4,4),R(-90,-69,1.4),R(-90,-74.2,1.8),R(-92,-73.4,-.7),SUPINE@R(-8.,-9.7,-1.9)]
    t=rest_torso(S,SS,Q)
    return translate(t,HEAD/SS-app(t['Head'],SV))
def giant_base():
    q=[R(76,22,2),R(85,53,3),R(92,66,2),R(87,61,2),R(78,48,1)]
    t=rest_torso(H,HS,q)
    return translate(t,V(-1.632,.032,.783)/HS)
def landmarks(sk,sc,t):
    out=dict(pelvis=app(t['Pelvis'],sk.pel)*sc,skull=app(t['Head'],V(0,-.104,2.59) if sk.h else SV)*sc,
        crown=app(t['Head'],sk.top)*sc,face=app(t['Head'],V(0,-.310,2.57) if sk.h else V(0,-.169,1.637))*sc,
        neck=app(t['Neck'],sk.neck)*sc,spine=app(t['Spine'],sk.spine)*sc)
    for s in (-1,1):
        a=sfx(s)
        out['shoulder'+a]=app(t['Clavicle'+a],sk.origin['UpperArm'+a])*sc
        out['hip'+a]=app(t['Pelvis'],sk.origin['Thigh'+a])*sc
        if not sk.h:out['eye'+a]=app(t['Head'],SIGHT*[s,1,1])*sc
        for name,key in [('elbow','Forearm'),('wrist','Hand'),('knee','Shin'),('ankle','Foot')]:
            if key+a in t:out[name+a]=app(t[key+a],sk.origin[key+a])*sc
    return out
if __name__=='__main__':
    q=landmarks(S,SS,spider_base());g=landmarks(H,HS,giant_base())
    print('S')
    for k,p in q.items():print(k,p.round(3),'plane',slab(p).round(3),'side',uv(3025,p).round(1),'up',uv(2977,p).round(1),uv(3074,p).round(1))
    print('H')
    for k,p in g.items():print(k,p.round(3),'side',uv(3025,p).round(1),'wide',uv(2933,p).round(1))
    print('H wrist approx',HEAD+xyz((-.24,.132,.124)))
    print('S head from wide',uv(2933,HEAD))
    for y in [-.55,0,.64]:
        v=V(.82,y,.887)
        print('rail at',v,'side',uv(3025,v).round(1),'wide',uv(2933,v).round(1))
