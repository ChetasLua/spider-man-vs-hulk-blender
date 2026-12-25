"""Spatial conventions shared by the performance and the capture mechanics."""
from pathlib import Path
import sys,json
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME.parent/'Standoff'/'sources'))
from rig_spec import *
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
ART=HOME/'sources';CACHE=HOME/'scratch';PROJ=HOME.parent.parent
START=2667;END=2701;N=END-START+1
CAM=json.loads((PROJ/'analysis/camera.json').read_text())[START-1:END]
EYE=V(0,-8.5,1.465);FL=37*960/36
H=Skeleton('Hulk');S=Skeleton('Spider-Man')
HS=1.135;SS=1.075;GS=1.
def pixel(f,q):
    a=CAM[f-START];v=np.asarray(q)-EYE
    xy=np.stack([v[...,0],-v[...,2]],axis=-1)*(FL*a['scale'])/v[...,1,None]
    co,si=np.cos(a['angle']),np.sin(a['angle'])
    return xy@np.array([[co,si],[-si,co]])+np.array([480+a['x'],201+a['y']])
def unproject(f,x,y,d):
    a=CAM[f-START];co,si=np.cos(a['angle']),np.sin(a['angle'])
    dx=x-480-a['x'];dy=y-201-a['y'];r=d/(FL*a['scale'])
    return EYE+V((dx*co+dy*si)*r,d,-(dy*co-dx*si)*r)
def keys(rows):
    v=np.array(rows,float)
    if v[0,0]<1000:v[:,0]+=2600
    return PchipInterpolator(v[:,0],v[:,1:],axis=0)(np.arange(START,END+1))
def saturate(x):return np.clip(x,0.,1.)
def smooth(x,a,b):
    t=saturate((x-a)/(b-a));return t*t*(3.-2.*t)
def area_angle(a,b):
    return np.degrees(np.arccos(np.clip(norm(a)@norm(b),-1,1)))
def localframe(distal,dorsal,side=-1):
    d=norm(distal)
    u=norm(dorsal-d*(d@dorsal))
    if np.linalg.norm(u)<.9:u=norm(np.cross(d,V(.9,.02,.31)))
    return mat3(u,side*np.cross(d,u),d)
def blend(a,b,t):
    if t<=0:return a
    if t>=1:return b
    r=Rotation.from_matrix(b@a.T).as_rotvec()
    return Rotation.from_rotvec(r*t).as_matrix()@a
def alongside(previous,newdir):
    z=norm(newdir);old=previous[:,2];axis=np.cross(old,z)
    return rotate(axis,area_angle(old,z))@previous if np.linalg.norm(axis)>1e-7 else previous
def gx_frame(n,roll=0):
    n=norm(n);b=rotate(n,roll)@norm(np.cross(Z,n))
    return mat3(n,b,np.cross(n,b))
def finger_local(sk,s,name,grip,spread=0.,thumb=0.,joint_bias=None):
    # In the local wrist basis: x dorsal, y index side, z distal.
    a=sfx(s);B=sk.axes['Hand'+a];base=sk.origin['Hand'+a]
    j=['Index','Middle','Ring','Little','Thumb'].index(name)
    point=(sk.origin[name+'.01'+a]-base)@B
    out=[];angle=0
    for i in range(3):
        k=name+f'.{i+1:02}'+a
        if j==4:
            q=rotate(X,([32.,53.,74.][i]*grip+4.+thumb))@rotate(Y,-([26.,41.,53.][i]*grip+6.))
        else:
            angle+=[68.,87.,60.][i]*(max(.0,grip)**.90)
            if joint_bias is not None:angle+=joint_bias[i]
            q=rotate(Y,-angle)@rotate(X,-(1.5-j)*spread)
        end=point+q@((sk.tail[k]-sk.origin[k])@B)
        out.append((k,q,point,end));point=end
    return out
def hand(sk,scale,tx,s,wrist,orient,curls,spread=0.,thumb=0.,bias=None):
    a=sfx(s);name='Hand'+a
    B=sk.axes[name]
    tx[name]=move(orient@B.T,sk.origin[name],wrist/scale)
    for i,finger in enumerate(('Index','Middle','Ring','Little','Thumb')):
        for k,q,pt,end in finger_local(sk,s,finger,curls[i],spread,thumb,bias):
            tx[k]=move(orient@q@B.T,sk.origin[k],wrist/scale+orient@pt)
def ik_joint(root,end,r1,r2,pole):
    v=end-root;l=np.linalg.norm(v);n=v/max(l,1.e-10)
    l=np.clip(l,abs(r1-r2)+.005,r1+r2-.0004);end=root+n*l
    t=(r1*r1-r2*r2+l*l)/(2*l);radius=np.sqrt(max(1.e-10,r1*r1-t*t))
    directional=pole-root;directional-=n*(directional@n)
    if np.linalg.norm(directional)<1e-5:directional=np.cross(n,V(.8,.3,.6))
    return root+t*n+radius*norm(directional),end
def core(sk,scale,u):
    x,y,z,yp,yc,pitch,roll,yh,ph,rh=u
    t={'Pelvis':move(R(yp,pitch*.31,roll*.34),sk.pel,V(x,y,z)/scale)}
    def put(k,q):
        nm,b,c=sk.bones[k];t[k]=move(q,b,app(t[nm],b))
    put('Spine',R(.31*yp+.69*yc,pitch*.89,roll*.81))
    put('Chest',R(yc,pitch,roll))
    put('Neck',R(.65*yc+.35*yh,pitch*.44+ph*.56,.4*roll+.6*rh))
    put('Head',R(yh,ph,rh))
    for a in ('.L','.R'):t['Clavicle'+a]=t['Chest'].copy()
    return t
def anchors(sk,scale,t):
    pts={k:app(t['Chest'],sk.origin['UpperArm'+k])*scale for k in ['.R','.L']}
    hips={k:app(t['Pelvis'],sk.origin['Thigh'+k])*scale for k in ['.R','.L']}
    crown=app(t['Head'],sk.top)*scale
    nose=app(t['Head'],V(0,-.313,2.562) if sk.h else V(0,-.162,1.64))*scale
    center=app(t['Head'],V(0,-.104,2.589) if sk.h else V(0,-.044,1.661))*scale
    return pts,hips,crown,nose,center
