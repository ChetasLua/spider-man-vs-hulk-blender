"""Articulated silhouette ICP between a tracked performance and the supplied matte.
This is registration only. No source color or geometry enters the delivered scene.
Usage: python3 sources/refine.py --apply   (after fit_performance & the two sculpts)
"""
from fit_performance import *
from registration import Proxy,assess
from scipy.spatial import cKDTree
import sys,time,copy
def contour(mask,spacing=3):
    loops,_=cv.findContours(mask.astype(np.uint8),cv.RETR_LIST,cv.CHAIN_APPROX_NONE)
    vv=[];nn=[]
    for loop in loops:
        q=loop[:,0].astype(float)
        if len(q)<35:continue
        d=np.roll(q,-4,axis=0)-np.roll(q,+4,axis=0)
        nor=np.column_stack([d[:,1],-d[:,0]])/np.maximum(1.,np.linalg.norm(d,axis=1,keepdims=True))
        idx=np.flatnonzero((q[:,1]<398)&(q[:,1]>1))[::spacing]
        vv.append(q[idx]);nn.append(nor[idx])
    return np.vstack(vv),np.vstack(nn)
def mats(sk,u,idx,ft,raw=False):
    u=np.array(u).copy()
    tx=center_body(sk,u[:10]);reach=sk.calf+sk.thigh-.003
    # Keep the soles of the planted foot at Z = 0; enforce actual 3D reach.
    for side in (-1,1):
        x,y,yaw,step=ft[side][idx];hip=app(tx['Pelvis'],sk.origin['Thigh'+sfx(side)])
        highest=sk.ankle+step+np.sqrt(max(.12,reach**2-(hip[0]-x)**2-(hip[1]-y)**2))
        if hip[2]>highest:
            u[2]-=hip[2]-highest;tx=center_body(sk,u[:10])
    for side,j0 in ((1,10),(-1,17)):
        p=u[j0:j0+7];p[5]=np.clip(p[5],.012,.994);p[2]=np.clip(p[2],4,138)
        arm(sk,tx,side,p,u[4]);legs(sk,u,tx,idx,side,ft,u[24+(side==-1)])
    if raw:return tx,u
    return np.stack([tx[k][:3,:] for k in sk.bones])
def encode(tx,sk):
    return np.concatenate([centers(sk,tx),np.array([app(tx[b+a],sk.origin[b+a]) for b in ('Forearm','Hand','Shin','Foot') for a in ('.L','.R')])])
def sigma(h):
    if h:
        return np.array([.086,.114,.055,7.5,8.5,6.,3.6,7.,5.,3.0]+[16.,12.,15.,18.,13.,.096,6.]*2+[13.,13.])
    return np.array([.042,.052,.023,4.5,6.5,3.,2.3,4.,3.4,2.5]+[10.,8.,12.,12.,10.,.04,5.]*2+[12.,12.])
def shape(actor,m,i):
    pts=actor.skin(m);xy=project(i+1,pts);x,y=np.rint(xy).T.astype(int)
    mask=np.zeros((401,960),'uint8');ok=(x>=0)&(x<960)&(y>=0)&(y<401)
    mask[y[ok],x[ok]]=1
    kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))
    mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,kernel)
    return pts,xy,mask
def step(actor,u,prior,i,ft,target,iteration,warm=False):
    sk=actor.skel;h=sk.h;s=sigma(h)
    m=mats(sk,u,i,ft)
    pts,xy,mask=shape(actor,m,i)
    P,n=contour(mask,3 if h else 2)
    Q,ns=target
    # Symmetric point-to-plane fit to the visible silhouette; omit artificial
    # contours where the frame cuts through the lower legs.
    dist,j=cKDTree(Q).query(P);dist2,k=cKDTree(P).query(Q)
    q=np.vstack([Q[j],Q]);p=np.vstack([P,P[k]])
    normals=np.vstack([ns[j],n[k]])
    delta=p-q
    nearest=cv.distanceTransform((mask>0).astype('uint8'),cv.DIST_L2,3)
    idx=np.rint(xy).astype(int)
    near=np.flatnonzero((idx[:,1]>=0)&(idx[:,1]<400)&(idx[:,0]>0)&(idx[:,0]<959))
    near=near[nearest[idx[near,1],idx[near,0]]<3.2]
    ii=near[cKDTree(xy[near]).query(p)[1]]
    # Estimate the Jacobian of each skin matrix with low-amplitude perturbations.
    qstep=.04
    diffs=np.stack([(mats(sk,u+row,i,ft)-m)/qstep for row in np.diag(s*qstep)])
    ids=actor.weights[ii]
    rest=np.column_stack([actor.orig[ii],np.ones(len(ii))]);M=(ids[:,:,None]*rest[:,None,:]).reshape(len(ii),-1)
    dm=diffs.transpose(1,3,0,2).reshape(len(sk.bones)*4,-1)
    J3=(M@dm).reshape(len(ii),len(s),3)
    v=pts[ii]-EYE;c=CAM[i]
    ax=(J3[:,:,0]-J3[:,:,1]*(v[:,0]/v[:,1])[:,None])
    ay=-(J3[:,:,2]-J3[:,:,1]*(v[:,2]/v[:,1])[:,None])
    sn,cs=np.sin(c['angle']),np.cos(c['angle'])
    jx=(ax*cs-ay*sn)*(c['scale']*FL/v[:,1])[:,None]
    jy=(ay*cs+ax*sn)*(c['scale']*FL/v[:,1])[:,None]
    # A small tangential regularizer avoids slipping through rapid occlusions.
    J=(jx*normals[:,0,None]+jy*normals[:,1,None])
    b=(delta*normals).sum(1);d=np.linalg.norm(delta,axis=1)
    cauchy=(13. if h else 7.)*(1.55 if iteration==0 else 1.)
    w=1./np.sqrt(1+(d/cauchy)**2)
    w[d>(88. if h else 30.)]*=.08
    w[np.abs(normals).sum(1)<.7]=0.
    lm=(2.1 if h else .90)*w.sum()
    A=J.T@(J*w[:,None])+.12*(jx.T@(jx*w[:,None])+jy.T@(jy*w[:,None]))
    r=J.T@(w*b)+.12*(jx.T@(w*delta[:,0])+jy.T@(w*delta[:,1]))
    # The matte is not authoritative on partly occluded arms. A weak screen
    # landmark constraint retains the tracked hands (and hence the acting beat).
    orig=mats(sk,prior,i,ft)
    landmarks=[('Forearm.L','Forearm.L',.0035 if h else .009),
               ('Forearm.R','Forearm.R',.0035 if h else .009),
               ('Hand.L','Hand.L',.006 if h else .039),
               ('Hand.R','Hand.R',.006 if h else .017),
               ('Head','Head',.005 if h else .018)]
    for nm,key,wt in landmarks:
        k=list(sk.bones).index(nm)
        p0=np.r_[sk.origin[key] if key!='Head' else sk.top,1.]
        P=m[k]@p0;Q=orig[k]@p0
        dr=project(i+1,P)-project(i+1,Q)
        if not h and nm=='Hand.L':dr+=np.array([1.8,1.8])
        if h and nm=='Hand.L' and i<30:wt*=.15
        d3=diffs[:,k]@p0
        base=P-EYE
        aa=d3[:,0]-d3[:,1]*(base[0]/base[1])
        bb=-d3[:,2]+d3[:,1]*(base[2]/base[1])
        sub=np.stack([aa*cs-bb*sn,bb*cs+aa*sn])*(FL*c['scale']/base[1])
        fact=wt*w.sum()
        A+=fact*(sub.T@sub);r+=fact*(sub.T@dr)
    r+=lm*(u-prior)/s
    A+=np.eye(len(s))*lm*1.29
    dx=np.linalg.solve(A,-r)
    q=u+np.clip(dx,-.88,.88)*s*.79
    q=np.clip(q,prior-s*1.86,prior+s*1.86)
    for a in (10,17):
        q[a]=np.clip(q[a],-67,65);q[a+1]=max(8,q[a+1]);q[a+2]=np.clip(q[a+2],4,125);q[a+5]=np.clip(q[a+5],.04,.987)
    return q,np.mean(d)
def solve_actor(base,j,samples,n_iter):
    pr=base['cast'][j]
    actor=Proxy(pr['name']);sk=actor.skel;start=time.monotonic()
    raw=np.array([k['body']+k['arm_L']+k['arm_R']+[0.,0.] for k in pr['frames']])
    foot=foot_targets(sk,raw[:,:10].copy())
    changes=[];records=[]
    for f in samples:
        ref=cv.imread(str(WORK/'mattes'/f'{f:04}.png'),0)==j+1
        target=contour(ref,3 if j else 2);k=f-1;prior=raw[k];u=prior.copy()
        costs=[]
        for it in range(n_iter):
            u,err=step(actor,u,prior,k,foot,target,it);costs.append(err)
        changes.append(u-prior)
        records.append([f,*costs])
        if f in (1,13,25,40,61,85,109,121,131) or len(changes)%10==0:print(pr['name'],f,'px',np.round(costs,1),'dp',np.round(changes[-1][:6],3),'elapsed',round(time.monotonic()-start,1),flush=True)
    action=PchipInterpolator(samples,np.array(changes),axis=0)(np.arange(1,N+1))
    action[:,:3]=gaussian_filter1d(action[:,:3],2.6,axis=0,mode='nearest')
    action[:,3:]=gaussian_filter1d(action[:,3:],3.45,axis=0,mode='nearest')
    poses=[]
    for k,u in enumerate(action+raw):
        tx,u0=mats(sk,u,k,foot,True);p=encode(tx,sk)
        record=pr['frames'][k];record.update(body=u0[:10].round(4).tolist(),arm_L=u0[10:17].round(4).tolist(),arm_R=u0[17:24].round(4).tolist(),knee_yaw=u0[24:].round(4).tolist(),world=p.round(6).tolist(),xy=project(k+1,p).round(3).tolist())
        poses.append(np.stack([tx[b] for b in sk.bones]))
    np.save(OUT/('refine_'+str(j)+'.npy'),np.array(poses))
    return np.array(poses)
if __name__=='__main__':
    args=sys.argv[1:]
    basefile=OUT/'base.json'
    if '--fresh' in args or not basefile.exists():basefile.write_bytes((ROOT/'sources/performance.json').read_bytes())
    base=json.loads(basefile.read_text());test='--test' in args
    samples=[1,12,25,40,57,70,85,92,101,113,124,131] if test else sorted(set([*range(1,132,3),131]))
    fits=np.stack([solve_actor(base,j,samples,5 if test else 6) for j in (0,1)])
    file=ROOT/'sources' if '--apply' in args else OUT
    np.save(file/'performance.npy',fits)
    (file/'performance.json').write_text(json.dumps(base,separators=(',',':'),default=float))
    assess(fits.astype('f'),[1,12,25,40,57,70,85,92,101,113,124,131])
