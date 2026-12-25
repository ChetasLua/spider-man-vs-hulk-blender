"""Robust monocular pose fit for the first 131 source frames. No RGB is used as texture."""
from rig_spec import *
import json,csv
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import cv2 as cv
cv.setNumThreads(1)
N=131
CAM=json.loads((WORK.parent/'analysis'/'camera.json').read_text())[:N]
FL=CAM[84]['lens_mm']*960./36.;EYE=V(0,-5.21,1.918)
def project(frame,p):
    c=CAM[frame-1];p=np.asarray(p)-EYE
    q=np.stack([p[...,0],-p[...,2]],axis=-1)*(FL*c['scale'])/p[...,1,None]
    a=c['angle'];co,si=np.cos(a),np.sin(a)
    return q@np.array([[co,si],[-si,co]])+np.array([480+c['x'],201+c['y']])
def keys(values):
    q=np.array(values,dtype=float)
    return PchipInterpolator(q[:,0],q[:,1:],axis=0)(np.arange(1,N+1))
def media():
    subjects=[]
    for f in range(1,N+1):
        p=np.load(WORK/'people'/f'{f:04}.npz')
        m=cv.imread(str(WORK/'mattes'/f'{f:04}.png'),0)
        d=np.load(WORK/'disparity'/f'{f:04}.npy').astype(np.float32)
        d=cv.resize(d,(960,401))
        result=[]
        for actor in (1,2):
            region=m==actor;y,x=np.where(region)
            assert x.size>1000
            top=y.min(); nearhead=y<top+(17 if actor==1 else 30)
            crown=[np.median(x[nearhead]),top]
            bbox=[x.min(),y.min(),x.max(),y.max()]
            k=np.zeros((17,3),float);best=0
            for kp,box in zip(p['keypoints'],p['pose_boxes']):
                if (box[0]<310)!=(actor==1):continue
                if box[4]>best:best=box[4];k=kp.astype(float)
            dep=[]
            mid=np.median(d[region]);spread=max(.2,np.percentile(d[region],82)-np.percentile(d[region],18))
            for u,v,c in k:
                xx=int(u);yy=int(v);sl=np.s_[max(0,yy-8):yy+9,max(0,xx-8):xx+9]
                dd=d[sl][region[sl]]
                dep.append(float(np.clip((np.median(dd)-mid)/spread,-1,1)) if dd.size>4 and c>.4 else 0)
            result.append((k,crown,bbox,dep))
        subjects.append(result)
    return subjects
# Each row: source frame; pelvis X,Y,Z; yaw of pelvis/chest; spine pitch and bank;
# absolute gaze yaw, pitch and bank (degrees). Priors resolve limb ordering and depth.
HBASE=[
(1,.92,.015,1.145,83,105,22,0,68,39,-9),
(7,.955,.014,1.162,82,97,20,0,66,30,-6),
(13,1.04,.017,1.202,74,83,17,0,56,23,-5),
(21,1.108,.025,1.245,66,65,13,0,49,22,-9),
(31,1.127,.021,1.322,57,48,4,1,38,22,-9),
(40,1.12,.004,1.333,54,51,4,-3,44,22,-1),
(47,1.094,-.012,1.321,51,48,5,-4,32,24,-5),
(54,1.108,-.016,1.296,46,31,7,-4,8,27,-10),
(63,1.116,-.009,1.272,38,15,6,-4,-19,27,-13),
(74,1.136,.016,1.266,25,5,6,-2,-43,23,-11),
(84,1.116,.016,1.29,13,-3,7,0,-55,16,-6),
(91,1.112,.008,1.338,4,-11,4,0,-59,13,-4),
(98,.974,-.031,1.31,-8,-22,6,-2,-61,16,-6),
(107,.698,-.065,1.318,-28,-35,4,-4,-63,15,-8),
(114,.519,-.05,1.336,-41,-48,2,-5,-68,14,-7),
(121,.411,-.022,1.346,-61,-65,3,-3,-73,15,-5),
(127,.281,-.02,1.337,-75,-74,6,-2,-77,18,-3),
(131,.176,.003,1.30,-86,-90,12,0,-83,20,0)]
SBASE=[
(1,-1.899,.091,.901,82,87,8,1,88,-7,1),
(8,-1.933,.088,.900,78,76,6,-1,85,-8,-1),
(14,-1.936,.078,.893,72,67,4,-2,81,-12,-3),
(20,-1.92,.074,.892,70,64,3,-2,78,-16,-5),
(35,-1.902,.071,.897,73,69,4,0,80,-17,-4),
(54,-1.914,.088,.892,74,69,3,-2,79,-14,-3),
(72,-1.929,.071,.891,72,70,3,-2,80,-15,-1),
(87,-1.928,.063,.892,72,68,3,-1,79,-18,1),
(97,-1.92,.060,.909,70,68,4,0,78,-20,1),
(109,-1.922,.065,.902,73,72,4,-1,84,-19,-1),
(118,-1.94,.066,.888,78,76,3,-1,88,-23,-1),
(125,-1.979,.071,.875,80,78,1,-3,87,-24,-4),
(131,-2.019,.062,.872,79,74,1,-3,87,-26,-5)]
# Arm key: elevation forward; side abduction; elbow flex; rotation toward midline;
# wrist pronation; finger curl; wrist bend. The visible elbows/wrists refine these.
H_R=[
(1,6,21,63,10,-3,.12,5),(8,11,18,79,14,-7,.11,3),(15,11,26,81,29,-10,.26,1),
(23,-9,25,88,39,-15,.14,1),(31,-16,22,72,25,-27,.12,5),
(40,-18,18,47,32,0,.73,6),(47,-16,16,50,22,3,.94,4),
(56,-4,22,61,24,2,.94,5),(65,1,31,70,15,3,.97,6),(75,1,34,64,11,-11,.79,5),
(85,1,35,64,18,-18,.79,3),(92,4,35,57,13,-13,.77,4),
(100,-4,24,47,-6,-29,.54,8),(107,6,18,36,-6,-40,.45,7),
(116,-5,15,28,3,-27,.78,12),(122,-4,19,33,13,-17,.93,6),(131,-9,15,39,16,-1,.91,5)]
H_L=[
(1,-57,29,61,28,4,.27,4),(9,-58,29,64,23,7,.23,4),(18,-40,25,63,11,-16,.26,5),
(27,-10,23,63,-4,-31,.21,6),(33,-15,21,56,-2,-22,.14,3),
(41,-10,16,29,3,18,.84,0),(53,-7,17,28,5,9,.95,8),(61,-8,20,25,6,12,.86,6),
(71,-3,27,24,-3,13,.36,5),(79,-2,20,24,17,17,.48,5),(88,-2,21,22,14,15,.48,5),
(96,-12,25,37,-3,3,.35,6),(106,-27,35,53,-17,16,.19,9),
(115,-36,36,70,-4,11,.60,11),(123,-39,28,81,9,9,.94,10),(131,-40,24,68,21,3,.98,8)]
S_R=[
(1,-12,14,46,14,6,.33,6),(8,-22,16,35,14,8,.15,5),(14,-28,20,27,20,8,.06,4),
(23,-22,19,22,15,6,.13,6),(40,-23,16,21,19,9,.17,6),(61,-24,21,20,17,10,.11,6),
(80,-21,19,19,16,7,.13,5),(100,-20,18,20,16,6,.15,5),(116,-23,20,22,18,4,.20,4),
(131,-25,18,27,20,5,.22,5)]
S_L=[
(1,1,13,31,22,2,.27,3),(8,4,17,40,13,14,.20,2),(16,7,18,32,14,13,.18,2),
(25,-2,16,30,15,6,.24,3),(40,0,16,27,12,11,.23,4),
(60,4,18,26,8,10,.25,4),(82,-1,14,25,10,9,.19,3),(97,-2,16,26,15,10,.15,2),
(112,-2,16,25,14,11,.16,4),(121,1,19,26,13,9,.21,3),(131,-3,18,24,13,6,.24,2)]
def center_body(skel,u):
    px,py,pz,yp,yc,pitch,bank,yh,ph,bh=u
    trans={}
    def add(key,rot):
        parent,p,q=skel.bones[key]
        trans[key]=move(rot,p,app(trans[parent],p))
    trans['Pelvis']=move(R(yp,pitch*.28,bank*.30),skel.pel,V(px,py,pz))
    add('Spine',R(yp*.4+yc*.6,pitch*.77,bank*.70))
    add('Chest',R(yc,pitch,bank))
    add('Neck',R(.65*yc+.35*yh,pitch*.58+ph*.42,.48*bank+.52*bh))
    add('Head',R(yh,ph,bh))
    for z in ('.L','.R'):trans['Clavicle'+z]=trans['Chest'].copy()
    return trans
def centers(skel,t):
    return np.stack([app(t['Head'],skel.top),
            app(t['Head'],V(0,-.313,2.56) if skel.h else V(0,-.165,1.645)),
            *(app(t['Chest'],skel.origin['UpperArm'+a]) for a in ('.L','.R')),
            *(app(t['Pelvis'],skel.origin['Thigh'+a]) for a in ('.L','.R'))])
def fit_base(skel,data):
    h=skel.h
    arr=keys(HBASE if h else SBASE)
    rs=[]
    for i,(kp,crown,bbox,dep) in enumerate(data):
        prior=arr[i]
        indices=[0,5,6,11,12]
        c=np.r_[1,kp[indices,2]]
        c[1]*=.72 if h else .35
        if h and 17<=i<=51:c[4:]*=.27
        if h and i>111:c[3]*=.31
        scale=np.array([[9,7],[14,14],[18,16],[18,16],[17,19],[17,19]]) if h else np.array([[5,4],[8,8],[8,7],[8,7],[8,8],[8,8]])
        prior_sigma=np.array([.092,.089,.046,5,5,5,3,5,5,3]) if h else np.array([.037,.027,.030,4,5,3,2.5,3,3,2])
        reference=np.vstack([crown,kp[indices,:2]])
        def fun(u):
            m=center_body(skel,u)
            target=(project(i+1,centers(skel,m))-reference)*c[:,None]/scale
            return np.r_[target.ravel(),(u-prior)/prior_sigma]
        rs.append(least_squares(fun,prior,loss='soft_l1',max_nfev=10).x)
    r=gaussian_filter1d(np.array(rs),1.65,axis=0,mode='nearest')
    return r
def foot_targets(skel,pose):
    if skel.h:
        sr=keys([(1,.900,-.175,80,0),(23,.900,-.175,80,0),(50,.900,-.175,46,0),
         (57,.900,-.175,42,0),(64,.825,-.21,20,.044),(73,.772,-.198,-16,0),(84,.772,-.198,-16,0),
         (92,.575,-.014,-39,.110),(101,.356,.137,-62,0),(115,.356,.137,-62,0),(131,.356,.137,-74,0)])
        sl=keys([(1,1.103,.296,92,0),(30,1.103,.296,91,0),(44,1.27,.257,67,.069),(56,1.438,.186,23,0),
         (87,1.438,.186,23,0),(101,1.438,.186,0,0),(107,1.24,.025,-19,.078),
         (119,.54,-.202,-63,.206),(127,-.110,-.225,-73,.078),(131,-.184,-.207,-79,.053)])
    else:
        sr=keys([(1,-2.053,-.115,52,0),(25,-2.053,-.115,56,0),(105,-2.053,-.115,56,0),
          (117,-2.09,-.125,52,.023),(126,-2.17,-.135,50,0),(131,-2.17,-.135,50,0)])
        sl=keys([(1,-1.754,.23,78,0),(30,-1.754,.23,79,0),(120,-1.754,.23,79,0),(131,-1.754,.23,76,0)])
    targets={-1:sr,1:sl}
    for i,u in enumerate(pose):
        for s in (-1,1):
            a=sfx(s);x,y,yaw,lift=targets[s][i];t=center_body(skel,u)
            hip=app(t['Pelvis'],skel.origin['Thigh'+a]); reach=skel.calf+skel.thigh-.003
            max_z=skel.ankle+lift+np.sqrt(max(.12,reach**2-(hip[0]-x)**2-(hip[1]-y)**2))
            u[2]-=max(0,hip[2]-max_z)
    return targets
def legs(skel,u,tx,f,s,ft,knee_yaw=0.):
    x,y,yaw,lift=ft[s][f];a=sfx(s);hip=app(tx['Pelvis'],skel.origin['Thigh'+a])
    ankle=V(x,y,skel.ankle+lift)
    n=ankle-hip;l=np.linalg.norm(n);assert l<skel.thigh+skel.calf+.001
    n=n/l;along=(skel.thigh**2-skel.calf**2+l*l)/(2*l)
    outward=R(yaw*.37+u[3]*.63+s*(19 if skel.h else 9)+knee_yaw)@(-Y)
    knee=hip+along*n+np.sqrt(max(.00001,skel.thigh**2-along**2))*norm(outward-n*(n@outward))
    for key,start,end in [('Thigh',hip,knee),('Shin',knee,ankle)]:
        key+=a;b=frame(start,end,s,outward)
        tx[key]=move(b@skel.axes[key].T,skel.origin[key],start)
    tx['Foot'+a]=move(R(yaw,lift*52),skel.origin['Foot'+a],ankle)
def arm_positions(skel,p,s,shoulder,yaw):
    alpha,beta,flex,twist=np.deg2rad(p[:4]);surf=R(yaw)
    down=surf@V(s*np.sin(beta),-np.sin(alpha)*np.cos(beta),-np.cos(alpha)*np.cos(beta))
    x=norm(np.cross(surf@(-Y),down))*s
    f=np.cross(down,x)*s
    direction=f*np.cos(twist)-x*np.sin(twist)
    axis=norm(np.cross(direction,down))*s
    elbow=shoulder+down*skel.upper
    d2=down*np.cos(flex)+direction*np.sin(flex)
    wrist=elbow+d2*skel.lower
    return elbow,wrist,mat3(axis,direction,down),mat3(axis,np.cross(d2,axis)*s,d2)
def fit_arm(skel,uall,s,data):
    h=skel.h;a=sfx(s)
    priors=keys((H_L if s==1 else H_R) if h else (S_L if s==1 else S_R))
    result=[]
    for i,((kp,_,_,dep),u) in enumerate(zip(data,uall)):
        idx=np.array([7,9] if s==1 else [8,10]);shid=5 if s==1 else 6
        confidence=kp[idx,2].copy()
        if h and s==1 and 12<i<27:confidence*=.44
        if h and s==-1 and i>113:confidence*=.25
        if h and s==1 and i<4:confidence*=.62
        prior=priors[i];T=center_body(skel,u);sh=app(T['Chest'],skel.origin['UpperArm'+a])
        ref=kp[idx,:2]
        def fun(t):
            el,wr,_b1,_b2=arm_positions(skel,t,s,sh,u[4])
            err=(project(i+1,np.array([el,wr]))-ref)*confidence[:,None]/(15.4 if h else 5.2)
            # Signed, weak ordering only; the monocular disparity is not metric.
            delta_y=(wr[1]-sh[1]);diff=dep[idx[-1]]-dep[shid]
            sign=max(0.,delta_y*diff)*confidence[-1]/(.18 if h else .13)
            local=R(u[4]).T@(wr-sh)
            barrier=max(0,-s*local[0]-(.085 if h else .043))*(5. if h else 10.)
            pen=(t-prior[:4])/(np.array([12,10,15,16]) if h else [16,13,19,21])
            if h:pen*=1.+.27*np.abs(pen)
            return np.r_[err.ravel(),pen,sign,barrier]
        q=least_squares(fun,prior[:4],loss='soft_l1',bounds=([-66,-2,3,-69],[64,78,137,78]),max_nfev=12)
        result.append(np.r_[q.x,prior[4:]])
    return gaussian_filter1d(np.array(result),2.5,axis=0,mode='nearest')
def arm(skel,tx,s,p,yaw):
    a=sfx(s);ka='UpperArm'+a;kb='Forearm'+a;kh='Hand'+a
    sh=app(tx['Chest'],skel.origin[ka])
    el,wr,ba,bb=arm_positions(skel,p,s,sh,yaw)
    tx[ka]=move(ba@skel.axes[ka].T,skel.origin[ka],sh)
    # Limit upper-arm axial twist and blend wrist pronation through the forearm.
    tx[kb]=move(rotate(bb[:,2],s*p[4]*.56)@bb@skel.axes[kb].T,skel.origin[kb],el)
    handrot=rotate(bb[:,2],s*p[4])@rotate(bb[:,1],-s*p[6])@bb@skel.axes[kh].T
    tx[kh]=move(handrot,skel.origin[kh],wr)
    B=skel.axes[kh];grip=p[5]
    for j,name in enumerate(('Index','Middle','Ring','Little','Thumb')):
        angle=0
        for b in range(3):
            key=f'{name}.{b+1:02}'+a
            parent,base,end=skel.bones[key];pt=app(tx[parent],base)
            if j<4:
                angle+=[71,86,57][b]*(grip**.85)*[.97,1.,1.04,1.06][j]
                flick=(1.5-j)*(1-grip)*4.8
                q=rotate(B[:,1],-s*angle)@rotate(B[:,0],-s*flick)
            else:
                q=rotate(B[:,0],s*([38,65,82][b]*grip+7))@rotate(B[:,1],-s*([20,38,47][b]*grip+12))
            tx[key]=move(handrot@q,base,pt)
def solve(skel,data):
    label=skel.hero;uall=fit_base(skel,data);foot=foot_targets(skel,uall)
    arms={s:fit_arm(skel,uall,s,data) for s in (-1,1)}
    collection=[];errors=[];frames=[]
    for i,u in enumerate(uall):
        tx=center_body(skel,u)
        for s in (-1,1):
            arm(skel,tx,s,arms[s][i],u[4]);legs(skel,u,tx,i,s,foot)
        poses=np.stack([tx[k] for k in skel.bones]);collection.append(poses)
        k,crown,bbox,dep=data[i]
        pts=np.concatenate([centers(skel,tx),np.array([app(tx[b+a],skel.origin[b+a]) for b in ('Forearm','Hand','Shin','Foot') for a in ('.L','.R')])])
        xy=project(i+1,pts)
        ref=k[[0,5,6,11,12,7,8,9,10],:];err=np.linalg.norm(xy[1:10]-ref[:,:2],axis=1)
        errors.extend(err[ref[:,2]>.69])
        frames.append(dict(frame=i+1,world=pts.round(6).tolist(),xy=xy.round(3).tolist(),crown=crown,body=u.round(3).tolist(),
                 arm_L=arms[1][i].round(3).tolist(),arm_R=arms[-1][i].round(3).tolist()))
    print(label,'visible joint median / P90 error (proxy pixels)',np.round(np.percentile(errors,[50,90]),2))
    for i in (0,19,39,63,84,100,120,130):
        print(i+1,'center',uall[i,:3].round(3),'top',np.rint(frames[i]['xy'][0]).astype(int),frames[i]['crown'],
            'L',arms[1][i,:4].round().astype(int),'R',arms[-1][i,:4].round().astype(int))
    return dict(name=label,bones=skel.info(),frames=frames),np.stack(collection)
def proof(frames):
    cap=cv.VideoCapture(str(WORK/'analysis_960.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    fps=[1,8,18,27,40,52,62,74,85,96,105,112,118,122,127,131]
    grid=np.zeros((4*242,4*500,3),np.uint8)
    for f in range(1,N+1):
        ok,im=cap.read()
        if f not in fps:continue
        p=fps.index(f);x=p%4*500;y=p//4*242
        im=im[69:471]
        for m,c in zip(frames,[(0,190,255),(0,254,160)]):
            pts=np.rint(m['frames'][f-1]['xy']).astype(int)
            for a,b in [(0,1),(2,3),(4,5),(2,4),(3,5),(2,6),(3,7),(6,8),(7,9),(4,10),(5,11)]:
                cv.line(im,pts[a],pts[b],c,2,cv.LINE_AA)
            for a,b in pts:cv.circle(im,(int(a),int(b)),4,c,-1,cv.LINE_AA)
        grid[y:y+209,x:x+500]=cv.resize(im,(500,209),interpolation=cv.INTER_AREA)
        cv.putText(grid,str(f),(x+5,y+227),0,.45,(211,216,233),1,cv.LINE_AA)
    cv.imwrite(str(OUT/'registration.jpg'),grid);cap.release()
if __name__=='__main__':
    media_all=media();entries=[];poses=[]
    for k,name in enumerate(['Spider-Man','Hulk']):
        entry,matrices=solve(Skeleton(name),[f[k] for f in media_all]);entries.append(entry);poses.append(matrices)
    (ROOT/'sources'/'performance.json').write_text(json.dumps(dict(camera=CAM,fl=FL,eye=EYE.tolist(),cast=entries),separators=(',',':'),default=float))
    np.save(ROOT/'sources'/'performance.npy',np.stack(poses))
    proof(entries)
