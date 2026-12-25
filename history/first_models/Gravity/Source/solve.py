"""Spatial animation of two 49 bone rigs.
The scene units are metres. Lens roll, field, apparent scale and pan were layed out separately by take.
"""
import sys,os,math,csv,json
from pathlib import Path
here=Path(__file__).resolve().parent
base=here.parents[2]
sys.path[:0]=[str(here),str(base/'studio/Standoff/sources'),str(base/'studio/Catch/sources')]
from rig_spec import *
from common import ik_joint,finger_local,hand,localframe
from stunt_score import SPIDER,GIANT,beats,P,HANDS,GAZE,CONTACT
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
import numpy as np
first,last=2188,2341
ranges={45:(2188,2227),46:(2228,2291),47:(2292,2310),48:(2311,2341)}
F={45:23*480/36.,46:27*480/36.,47:23*480/36.,48:400.}
def track(rows):
    a=np.array(rows,dtype=float)
    curve=PchipInterpolator(a[:,0],a[:,1:],axis=0)
    return lambda t:curve(min(a[-1,0],max(a[0,0],t)))
def posemix(sk,shot,f):
    keys=beats[sk.hero,shot]
    old=keys[0]
    for new in keys[1:]:
        if f>=new[0]:old=new;continue
        # Spherical interpolation in the direction of each segment rather than interpolating joints independently.
        t=np.clip((f-old[0])/float(new[0]-old[0]),0.,1.);t=t*t*(3.-2.*t)
        L=P[old[1]]/np.linalg.norm(P[old[1]],axis=-1,keepdims=True)
        R=P[new[1]]/np.linalg.norm(P[new[1]],axis=-1,keepdims=True)
        ang=np.arccos((L*R).sum(axis=-1,keepdims=True).clip(-.9999,.9999))
        return (L*np.sin((1.-t)*ang)+R*np.sin(t*ang))/np.sin(ang)
    return P[old[1]]
def backproject(u,v,y,F):
    return V((u-240.)*y/F,y,(100.5-v)*y/F)
def project(pt,F):
    x,y,z=pt;return np.array([240.+F*x/y,100.5-F*z/y])
def aim(a,b):
    a=norm(a);b=norm(b);axis=np.cross(a,b)
    if np.linalg.norm(axis)<1.e-7:return np.eye(3)
    return rotate(axis,np.rad2deg(np.arctan2(np.linalg.norm(axis),a@b)))
def segment(sk,key,base,d,orient=None):
    q=orient if orient is not None else np.eye(3)
    direction=q@(sk.tail[key]-sk.origin[key])
    return move(aim(direction,d)@q,sk.origin[key],base)
def core(sk,F,val):
    u,v,scale,lean,depth,yaw,twist,bend,turn,tuck=val
    center=backproject(u,v,F/scale,F)
    outer=rotate(Y,lean)@rotate(X,-depth)
    pelvis=outer@rotate(Z,yaw)@rotate(X,bend*.19)
    chest=outer@rotate(Z,yaw+twist)@rotate(X,bend)
    mats={'Pelvis':move(pelvis,sk.pel,center)}
    for name,k,z in [('Spine',.45,0.),('Chest',1.,0.),('Neck',1.,.38),('Head',1.,1.)]:
        par,p,q=sk.bones[name]
        A=outer@rotate(Z,yaw+twist*k+turn*z)@rotate(X,bend*k+tuck*z)
        mats[name]=move(A,p,app(mats[par],p))
    for suffix in ('.R','.L'):mats['Clavicle'+suffix]=mats['Chest'].copy()
    return mats,pelvis,chest,center
def solve(sk,f,shot,fl,val,kind,hand_track,goal=None):
    t,Q,B,root=core(sk,fl,val)
    goalstate=None
    for i,side in enumerate([-1,1]):
        suf=sfx(side)
        a=sk.origin['Thigh'+suf];hip=app(t['Pelvis'],a)
        u=Q@norm(kind[i+2,0]);v=Q@norm(kind[i+2,1])
        knee=hip+sk.thigh*u;ankle=knee+sk.calf*v
        t['Thigh'+suf]=segment(sk,'Thigh'+suf,hip,u,Q)
        t['Shin'+suf]=segment(sk,'Shin'+suf,knee,v,Q)
        # Leg flex and pointed toes carry through the spin.
        foot_basis=t['Shin'+suf][:3,:3]@rotate(X,11 if sk.h else 26)@rotate(Z,side*8)
        t['Foot'+suf]=move(foot_basis,sk.origin['Foot'+suf],ankle)
        sh=app(t['Chest'],sk.origin['UpperArm'+suf])
        upper=B@norm(kind[i,0]);lower=B@norm(kind[i,1])
        first=sh+sk.upper*upper
        w=first+sk.lower*lower
        right=side<0 and not sk.h
        reach=.214
        if right and hand_track is not None:
            u,v,offset,ux,uy,weight=hand_track
            desired=backproject(u,v,root[1]+offset,fl)
            pole=backproject(ux,uy,root[1]+offset*.8,fl)
            if goal is not None:
                desired=goal.copy()
                # The physical contact surface can reach the exact target by a small
                # shoulder follow-through. Avoid any scaling of the upper/lower arm.
                d=goal-sh;length=np.linalg.norm(d);stretch=sk.upper+sk.lower+reach-.0015
                if length>stretch:
                    slide=norm(d)*(length-stretch)
                    for nm in t:t[nm][:3,3]+=slide
                    sh+=slide;root+=slide;hip+=slide;knee+=slide;ankle+=slide
                weight=1.
            target=(first+(sk.lower+reach)*lower)*(1.-weight)+desired*weight
            pole=first*(1.-weight)+pole*weight
            joint,end=ik_joint(sh,target,sk.upper,sk.lower+reach,pole)
            upper=norm(joint-sh);lower=norm(end-joint);first=joint;w=joint+lower*sk.lower
            goalstate=(desired,end)
        k1='UpperArm'+suf;k2='Forearm'+suf
        t[k1]=segment(sk,k1,sh,upper,B)
        # Fold and roll the forearm with the upper arm when passing the camera.
        t[k2]=segment(sk,k2,first,lower,B)
        default=t[k2][:3,:3]@sk.axes['Forearm'+suf][:,0]
        dorsal=norm(default)
        orient=localframe(lower,dorsal,side)
        tight=.86 if sk.h else .21
        if right:curls=[.94,.95,.96,.98,.88]
        elif sk.h:curls=[tight*.78,tight,tight*1.09,tight*1.08,.78]
        elif (shot==46 and 2271<=f<=2285) or (shot==48 and f>=2325):
            curls=[.04,.95,.88,.08,.05]
        else:curls=[.21,.38,.54,.62,.39]
        hand(sk,1.,t,side,w,orient,curls,spread=(3. if right or sk.h else 8.))
    assert set(t)==set(sk.bones)
    return t,goalstate
S,H=Skeleton('Spider-Man'),Skeleton('Hulk')
def fit(sk,shot,f,fl,a):
    if (sk.hero,shot) not in GAZE:return a
    if shot==45 and f>2204 and not sk.h:return a
    expected=track(GAZE[sk.hero,shot])(f)
    mask=sk.head+(V(0,-.12,.132) if sk.h else V(0,-.08,.076))
    def update(z):
        v=np.copy(a)
        v[:2]+=z[:2];v[2]*=np.exp(z[2]);v[3:5]+=z[3:5]
        return v
    def err(z):
        t,*_=core(sk,fl,update(z))
        center=project(app(t['Head'],mask),fl)
        return np.r_[(center-expected)/3.,z/np.array([6.,6.,.12,12.,14.])]
    return update(least_squares(err,np.zeros(5),max_nfev=7,bounds=([-13,-14,-.25,-23,-31],[13,14,.26,23,31])).x)
def layin():
    data=np.zeros((last-first+1,2,49,4,4),dtype='f')
    seq=[]
    for shot,(a,b) in ranges.items():
        st=track(SPIDER[shot]);ht=track(GIANT[shot]) if shot in GIANT else None;wt=track(HANDS[shot])
        focal=F[shot]
        for f in range(a,b+1):
            eye=fit(S,shot,f,focal,st(f))
            if ht:
                th,_=solve(H,f,shot,focal,fit(H,shot,f,focal,ht(f)),posemix(H,shot,f),None)
            else:
                th={k:move(np.eye(3),O,V(111.,32.,15.)) for k in H.bones}
            # Contact at the outer edge of the collar, then a second view from the skyline.
            goal=None
            if 2309<=f<=2312:
                marker=V(-.396,-.263,2.356)
                goal=app(th['Chest'],marker)
                stand,_,_,_=core(S,focal,eye)
                shoulder=app(stand['Chest'],S.origin['UpperArm.R'])
                u,v=CONTACT[f]
                ray=norm(backproject(u,v,1.,focal))
                mid=shoulder@ray
                side=np.linalg.norm(shoulder-mid*ray)
                chord=np.sqrt(max(0.,.767**2-side**2))
                aimdist=np.clip(goal@ray,mid-chord,mid+chord)
                placed=ray*aimdist
                delta=placed-goal
                for t in th.values():t[:3,3]+=delta
                goal=goal+delta
            ts,hook=solve(S,f,shot,focal,eye,posemix(S,shot,f),wt(f),goal)
            for idx,(sk,body) in enumerate([(S,ts),(H,th)]):
                D=np.stack([body[k] for k in sk.bones])
                data[f-first,idx]=D
                assert np.abs(np.linalg.det(D[:,:3,:3])-1.).max()<1e-5
                # Every child attaches to its parent's end-rest coordinate.
                err=max(np.linalg.norm(app(body[k],v[1])-app(body[v[0]],v[1])) for k,v in sk.bones.items() if v[0] is not None)
                assert err<1.e-5,(f,idx,k if 'k' in locals() else None,err)
            row=dict(frame=f,shot=shot,focal=focal)
            for name,p in [('mask',app(ts['Head'],S.head+V(0,-.08,.076))),('giant',app(th['Head'],H.head+V(0,-.12,.132))),
                           ('gx',hook[1]),('lead',app(ts['Hand.L'],S.tail['Hand.L']))]:
                k=project(p,focal);row[name]=[round(q,7) for q in p];row[name+'_uv']=[round(q,3) for q in k]
            row['gx_deviation']=round(np.linalg.norm(hook[0]-hook[1]),7)
            if goal is not None:
                row['contact_mm']=round(np.linalg.norm(hook[1]-goal)*1.e3,5)
                assert row['contact_mm']<.1
            seq.append(row)
    np.save(here/'body.npy',data)
    (here/'blocking.json').write_text(json.dumps(seq,ensure_ascii=False,indent=1))
    print('RIG',data.shape,'PASS',len(seq),'samples,',len(seq)*98,'bone transforms')
    print('MM',[(row['frame'],row['contact_mm']) for row in seq if 'contact_mm' in row])
    for r in seq:
        if r['frame'] not in [2195,2220,2235,2254,2269,2278,2285,2294,2303,2306,2308,2309,2310,2311,2312,2316,2320,2325,2330,2334]:continue
        print(r['frame'],*(np.round(r[k+'_uv']).astype(int).tolist() for k in ['mask','gx','giant']))
if __name__=='__main__':layin()

