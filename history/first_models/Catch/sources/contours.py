"""Robust articulated contour fitting with fixed grip and floor anchors.
Only binary silhouette observations are used. The outputs are 3D transforms.
"""
from terrain import *
from check import overlap
from registration import Proxy
from scipy.spatial import cKDTree
import cv2 as cv
import time
cv.setNumThreads(1)
def contour(mask,step):
    loops,_=cv.findContours(mask.astype('uint8'),cv.RETR_LIST,cv.CHAIN_APPROX_NONE)
    vertices=[];normals=[]
    for loop in loops:
        p=loop[:,0].astype(float)
        if len(p)<32:continue
        d=np.roll(p,-4,axis=0)-np.roll(p,4,axis=0)
        n=np.column_stack([d[:,1],-d[:,0]])/np.maximum(1.,np.linalg.norm(d,axis=1,keepdims=True))
        ix=np.flatnonzero((p[:,1]>1)&(p[:,1]<398)&(p[:,0]>0)&(p[:,0]<959))[::step]
        vertices.append(p[ix]);normals.append(n[ix])
    return np.vstack(vertices),np.vstack(normals)
def sigma_for(f,h):
    if h:
        b=[.094,.134,.083,7.4,7.0,5.6,4.5,4.0,4.0,3.5]
        a=np.array([[[0.]*3,[.088,.17,.103],[.064,.05,.067],[.115,.139,.099]],
                    [[0.]*3,[.087,.15,.112],[.055,.075,.075],[.075,.108,.077]]])
        if f>=CONTACT:a[0,2]=0
    else:
        b=[.057,.082,.056,7.,8.,6.,5.,5.,6.,4.3]
        a=np.array([[[.076,.081,.076],[.083,.078,.074],[0.]*3,[.017,.016,.018]],
                    [[.067,.068,.064],[.062,.073,.068],[.054,.06,.057],[.074,.082,.060]]])
        if f>=2695:a[1,0]=0
        if f>=2693:a[0,0,2]=0
        if 2685<=f<=2690:a[1,2]*=.20
        if f<=2678:a[0,3]*=.24
    return np.r_[b,a.ravel()]
def dynamic(f,h,p):
    ADJUST[int(h),f-START]=p[10:].reshape(2,4,3)
def forward(f,h,p):
    dynamic(f,h,p)
    return encode(f,h,p[:10])[1][:,:3,:]
def update(actor,f,p,prior,target,it):
    sk=actor.skel;h=sk.h;sc=HS if h else SS
    sig=sigma_for(f,h);ids=np.flatnonzero(sig)
    rest=forward(f,h,p);pts=actor.skin(rest.astype('f'))*sc;xy=pixel(f,pts)
    pix=np.rint(xy).astype('i');x,y=pix.T
    ok=(x>0)&(x<959)&(y>0)&(y<400)
    raster=np.zeros((401,960),'uint8');raster[y[ok],x[ok]]=1
    mask=cv.morphologyEx(raster,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9)))
    P,n=contour(mask,3 if h else 2);Q,n0=target
    d,j=cKDTree(Q).query(P);d2,k=cKDTree(P).query(Q)
    p1=np.vstack([P,P[k]]);p2=np.vstack([Q[j],Q])
    normals=np.vstack([n0[j],n[k]]);delta=p1-p2
    interior=cv.distanceTransform(mask,cv.DIST_L2,3)
    border=np.flatnonzero(ok);border=border[interior[y[border],x[border]]<3.]
    ii=border[cKDTree(xy[border]).query(p1)[1]]
    qstep=.021
    derivatives=np.stack([(forward(f,h,p+e)-rest)/qstep for e in np.diag(sig*qstep)[ids]])
    dynamic(f,h,p)
    influences=actor.weights[ii]
    homogeneous=np.column_stack([actor.orig[ii],np.ones(len(ii))])
    U=(influences[:,:,None]*homogeneous[:,None,:]).reshape(len(ii),-1)
    M=derivatives.transpose(1,3,0,2).reshape(len(sk.bones)*4,-1)
    J3=(U@M).reshape(len(ii),len(ids),3)*sc
    view=pts[ii]-EYE;cam=CAM[f-START];sn,cs=np.sin(cam['angle']),np.cos(cam['angle'])
    ax=J3[:,:,0]-J3[:,:,1]*(view[:,0]/view[:,1])[:,None]
    ay=-(J3[:,:,2]-J3[:,:,1]*(view[:,2]/view[:,1])[:,None])
    dx=(ax*cs-ay*sn)*(cam['scale']*FL/view[:,1])[:,None]
    dy=(ay*cs+ax*sn)*(cam['scale']*FL/view[:,1])[:,None]
    J=dx*normals[:,0,None]+dy*normals[:,1,None]
    distances=np.linalg.norm(delta,axis=1)
    b=(delta*normals).sum(1)
    cutoff=(15 if h else 9)*(1.48 if it==0 else 1.)
    weight=1./np.sqrt(1.+(distances/cutoff)**2)
    weight[distances>(49. if h else 38.)]*=.19
    # Softly ignore the censored outline at the contact, where the separate
    # glove and near hand have a shared, heavily occluded matte.
    center=IMPACT[f-START,:2]
    rel=np.linalg.norm((p1-center)/np.array([43,32]),axis=1)
    weight[rel<1.]*=.23
    wt=weight.sum()
    A=J.T@(J*weight[:,None])+.083*(dx.T@(dx*weight[:,None])+dy.T@(dy*weight[:,None]))
    r=J.T@(b*weight)+.083*(dx.T@(weight*delta[:,0])+dy.T@(weight*delta[:,1]))
    original=forward(f,h,prior)
    for name,w in [('Head',.015),('Hand.L',.014),('Hand.R',.012),('Forearm.R',.007),('Forearm.L',.003),
                   ('Foot.L',.011),('Foot.R',.013),('Shin.R',.003),('Shin.L',.003)]:
        i=list(sk.bones).index(name);point=np.r_[sk.top if name=='Head' else sk.origin[name],1.]
        q=rest[i]@point*sc;u=original[i]@point*sc
        dr=pixel(f,q)-pixel(f,u)
        d3=derivatives[:,i]@point*sc
        v=q-EYE
        ad=d3[:,0]-d3[:,1]*(v[0]/v[1]);bd=-d3[:,2]+d3[:,1]*(v[2]/v[1])
        local=np.stack([ad*cs-bd*sn,bd*cs+ad*sn])*(FL*cam['scale']/v[1])
        A+=wt*w*(local.T@local);r+=wt*w*(local.T@dr)
    lam=(1.20 if h else .78)*wt
    A+=np.eye(len(ids))*lam*1.17;r+=lam*(p-prior)[ids]/sig[ids]
    step=np.linalg.solve(A,-r);out=p.copy();out[ids]+=np.clip(step,-.61,.61)*sig[ids]*.82
    out=np.clip(out,prior-sig*1.51,prior+sig*1.51)
    dynamic(f,h,out)
    out[:10]=enforce(f,h,out[:10])
    return out,round(float(np.mean(distances)),2)
def optimize(b,frames,iters=5):
    result=[];fitted=[]
    for j,label in enumerate(['Spider-Man','Hulk']):
        hero=Proxy(label);h=bool(j);rows=[];t0=time.monotonic()
        for f in frames:
            src=cv.imread(str(PROJ/'work'/'mattes'/f'{f:04}.png'),0)
            ref=contour(src==j+1,3 if h else 2)
            prior=np.r_[b[j,f-START],np.zeros(24)];p=prior.copy();errors=[]
            for it in range(iters):
                p,loss=update(hero,f,p,prior,ref,it);errors.append(loss)
            rows.append(p-prior)
            print(label,f,errors,'dp',np.round(p[:4]-prior[:4],3),'t',round(time.monotonic()-t0,1),flush=True)
        corrections=PchipInterpolator(frames,rows,axis=0)(np.arange(START,END+1))
        corrections[:,:3]=gaussian_filter1d(corrections[:,:3],1.08,axis=0,mode='nearest')
        corrections[:,3:10]=gaussian_filter1d(corrections[:,3:10],1.32,axis=0,mode='nearest')
        corrections[:,10:]=gaussian_filter1d(corrections[:,10:],1.15,axis=0,mode='nearest')
        result.append(corrections)
    return np.array(result)
def apply(base,delta,folder,amount=1.):
    data=base.copy()
    for j,h in enumerate([False,True]):
        for i,f in enumerate(range(START,END+1)):
            sig=sigma_for(f,h)
            offset=np.clip(delta[j,i]*amount,-sig*1.65,sig*1.65)
            dynamic(f,h,offset)
            u=base[j,i]+offset[:10]
            data[j,i]=enforce(f,h,u)
    meta=export(data,folder)
    return meta
if __name__=='__main__':
    b=base_pose();dest=ART if '--apply' in sys.argv else CACHE
    if '--recover' in sys.argv:offsets=np.load(ART/'contours.npy')
    elif '--resume' in sys.argv:offsets=np.load(CACHE/'contours.npy')
    else:
        frames=[2667,2672,2674,2675,2676,2677,2680,2683,2687,2690,2693,2696,2701] if '--test' in sys.argv else list(range(START,END+1))
        offsets=optimize(b,frames,3 if '--test' in sys.argv else 5)
    np.save(dest/'contours.npy',offsets)
    meta=apply(b,offsets,CACHE)
    report(meta)
    overlap(np.load(CACHE/'motions.npy').astype('f'),folder=CACHE)
