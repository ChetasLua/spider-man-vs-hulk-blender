"""Estimate shot-local camera similarity tracks from visible background, never from audio.
Run: python3 scripts/solve_camera.py --cache
Output: analysis/camera.json, Camera.md, camera-by-shot.csv and camera-check.jpg.
A 2D motion proxy, NOT metric 3D camera calibration. See Camera.md for units.
"""
import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[name]='1'
import argparse,csv,json,math,sys,time
from pathlib import Path
from dataclasses import dataclass
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
cv.setRNGSeed(46218)
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'analysis'; W=ROOT/'work'
SHOTS=json.loads((A/'shots.json').read_text())
CACHE=A/'scratch'/'tracks'
CENTER=np.array([480.,201.])
# Staging estimates on a 36 mm-wide film gate. These are not recovered EXIF values.
FOCAL=[32,48,31,29,30,39,78,35,62,29,      # 1–10
       25,23,40,42,28,24,31,34,24,28,      # 11–20
       51,24,25,50,34,32,28,38,32,27,      # 21–30
       26,57,24,42,68,35,28,38,25,56,      # 31–40
       25,40,36,67,23,27,23,30,28,34,      # 41–50
       62,38,40,29,37,53,52,33,37,23,      # 51–60
       39,37,52,35,58,64,92,64,57,50]      # 61–70
assert len(FOCAL)==len(SHOTS)
# No useful distant environment is visible in these views: apparent track is a proxy.
COVERED={39,41,63,65,66,67,68}
HUD={19,33,39,41}
CLAHE=cv.createCLAHE(1.5,(8,4))
SIFT=cv.SIFT_create(nfeatures=690,contrastThreshold=.018,edgeThreshold=12)
GRID=np.array([[-350.,-131.],[350.,-131.],[-350.,131.],[350.,131.],[0.,0.]])
I4=np.array([0.,0.,0.,0.])  # centered translation, log-scale, angle
def writer(dest,data):
    tmp=dest.with_suffix('.writing');tmp.write_text(data);tmp.replace(dest)
def capture():
    cap=cv.VideoCapture(str(W/'analysis_960.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    assert cap.isOpened() and round(cap.get(7))==3577 and abs(cap.get(5)-24000/1001)<.0001
    return cap
def transform(ang,log_s):
    return np.exp(log_s)*np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])
def mappts(t,pts):
    return pts@transform(t[3],t[2]).T+t[:2]
def compose(t,u): # apply t then u
    return np.r_[mappts(u,t[None,:2])[0],t[2:]+u[2:]]
def delta(t,u):
    return np.sqrt(np.mean(np.sum((mappts(t,GRID)-mappts(u,GRID))**2,axis=1)))
def restrict(p):
    return np.isfinite(p).all(1)&(p[:,0]>9)&(p[:,1]>9)&(p[:,0]<950)&(p[:,1]<392)
def at(xy,a):
    return a[np.clip(xy[:,1].astype(int),0,401),np.clip(xy[:,0].astype(int),0,959)]
def thin(pts,weights,perbin=6):
    if not len(pts):return np.zeros(0,int)
    ids=(pts[:,0]//80+12*(pts[:,1]//67)).astype(int)
    order=np.lexsort((-weights,ids))
    tags=ids[order]; starts=np.flatnonzero(np.r_[True,tags[1:]!=tags[:-1]])
    sizes=np.diff(np.r_[starts,len(tags)])
    return order[np.arange(len(order))-np.repeat(starts,sizes)<perbin]
@dataclass
class View:
    f:int;sid:int; y:np.ndarray; valid:np.ndarray; fg:np.ndarray; near:np.ndarray
    points:object=None; desc:object=None
    @classmethod
    def load(cls,f,sid,cap):
        ok,img=cap.read()
        if not ok:raise IOError(f'No frame {f}')
        img=img[69:471]
        y=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
        # Frame-local depth order, not a constant scale across cuts.
        d=np.load(W/'disparity'/f'{f:04}.npy').astype(np.float32)
        lo,hi=np.percentile(d[::6,::6],[12,85]);d=np.clip((d-lo)/max(hi-lo,.1),0,1)
        near=cv.resize(d,(960,402),interpolation=cv.INTER_LINEAR)
        fg=np.zeros_like(y)
        if (path:=W/'people'/f'{f:04}.npz').exists():
            with np.load(path) as npz:
                mm=npz['masks']
                if len(mm):fg=cv.dilate(np.unpackbits(np.bitwise_or.reduce(mm,axis=0),axis=-1),np.ones((19,19),np.uint8))
        valid=np.ones_like(y);valid[:11]=valid[-11:]=0;valid[:,:11]=valid[:,-11:]=0
        if sid in HUD:
            valid[0:30]=0;valid[-26:]=0;valid[:,:136]=0;valid[:,770:]=0
            if sid==33:
                # Countdown slides from the left to the center across the initial whip.
                valid[50:209,335:615]=0
                if f<1726:valid[118:225,:515]=0
            if sid in (39,41):valid[258:340,301:677]=0
            if sid==19:
                # Fine amber reticles and text are attached to the lens, not to the room.
                hsv=cv.cvtColor(img,cv.COLOR_BGR2HSV)
                hud=cv.inRange(hsv,(4,53,98),(28,255,255))
                valid[cv.dilate(hud,np.ones((11,11),np.uint8))>0]=0
        return cls(f,sid,CLAHE.apply(y),valid,fg,near)
    def getpoints(self):
        if self.points is not None:return self.points
        # More corners than necessary, then stratify by position and favor distant surfaces.
        pts=cv.goodFeaturesToTrack(self.y,2100,.0023,6,mask=self.valid,blockSize=5)
        if pts is None:self.points=np.empty((0,2),np.float32)
        else:
            pts=pts.reshape(-1,2); w=np.linspace(1.,.12,len(pts))*(1-.55*at(pts,self.near))
            if self.sid not in COVERED:w*=1-.99*at(pts,self.fg)
            self.points=np.ascontiguousarray(pts[thin(pts,w,7)])
        return self.points
    def getsift(self):
        if self.desc is None:
            kp,d=SIFT.detectAndCompute(self.y,self.valid)
            if d is not None:d=np.sqrt(d/(d.sum(axis=1,keepdims=True)+1e-8))
            self.desc=np.array([k.pt for k in kp],np.float32),d
        return self.desc
def klt(v,w,guess=None):
    p=v.getpoints(); fail=(p[:0],p[:0],np.empty(0))
    if len(p)<6:return fail
    kwargs=dict(winSize=(23,23),maxLevel=4,criteria=(3,22,.018),minEigThreshold=2e-5)
    flags=0;init=None
    if guess is not None:
        flags=cv.OPTFLOW_USE_INITIAL_FLOW
        init=np.ascontiguousarray(mappts(guess,p-CENTER)+CENTER,np.float32)
    q,ok,err=cv.calcOpticalFlowPyrLK(v.y,w.y,p,init,flags=flags,**kwargs)
    idx=np.flatnonzero((ok[:,0]>0)&restrict(q)&(err[:,0]<41)&(at(q,w.valid)>0))
    if len(idx)<6:return fail
    p=p[idx];q=q[idx];err=err[idx,0]
    # Reverse LK is independently initialized at q. Repetitive windows and changing
    # occlusion boundaries otherwise survive a deceptively small patch error.
    back,ok2,_=cv.calcOpticalFlowPyrLK(w.y,v.y,q,None,**kwargs)
    fb=np.linalg.norm(back-p,axis=1)
    good=(ok2[:,0]>0)&(fb<2.75)&np.isfinite(fb)
    weight=np.exp(-fb[good]*.39-err[good]*.022)
    return p[good],q[good],weight
def sift(v,w):
    p,a=v.getsift(); q,b=w.getsift()
    fail=(p[:0],q[:0],np.empty(0))
    if a is None or b is None or min(len(a),len(b))<9:return fail
    matcher=cv.BFMatcher(cv.NORM_L2)
    pairs=matcher.knnMatch(a,b,k=2)
    reverse=matcher.match(b,a)
    rev={i.queryIdx:i.trainIdx for i in reverse}
    valid=[(x.queryIdx,x.trainIdx,1-x.distance/max(y.distance,1e-9)) for x,y in pairs
           if x.distance<.79*y.distance and rev.get(x.trainIdx)==x.queryIdx]
    if len(valid)<6:return fail
    i,j,k=map(np.array,zip(*valid));return p[i],q[j],np.minimum(1,k*2.3)
def constrain_facade(views):
    # The sliding window grid in shot 26 is seen at a changing perspective.
    # Integrating only short similarities causes large false bank from shear.
    # Measure the dominant orientation of the visible vertical mullions instead.
    lsd=cv.createLineSegmentDetector(cv.LSD_REFINE_STD)
    angles=[]
    for v in views:
        lines=lsd.detect(v.y)[0]
        if lines is None:angles.append(np.nan);continue
        z=lines.reshape(-1,4);p,q=z[:,:2],z[:,2:]
        xy=q-p;length=np.linalg.norm(xy,axis=1)
        theta=(np.rad2deg(np.arctan2(xy[:,1],xy[:,0]))%180)-90
        good=(np.abs(theta)<25)&(length>22)&(at((p+q)*.5,v.fg)==0)
        if good.sum()<6:angles.append(np.nan);continue
        tv=theta[good];w=length[good];o=np.argsort(tv);cum=np.cumsum(w[o])
        angles.append(np.interp(.5*cum[-1],cum,tv[o]))
    a=np.asarray(angles);ok=np.isfinite(a)
    if ok.sum()<len(a)//2:return
    a=np.interp(np.arange(len(a)),np.flatnonzero(ok),a[ok])
    a=np.array([np.median(a[max(0,j-2):j+3]) for j in range(len(a))])
    smooth=np.convolve(np.pad(a,(3,3),mode='edge'),np.array([1,6,15,20,15,6,1])/64,mode='valid')
    for v,m in zip(views,smooth):v.wall=np.deg2rad(m)
def wls(p,q,w,fixed=None):
    # Weighted complex-number Procrustes, no shear or perspective.
    z=p[:,0]+1j*p[:,1]; y=q[:,0]+1j*q[:,1]
    w=w/(w.sum()+1e-16);z0=np.sum(w*z);y0=np.sum(w*y)
    a=np.sum(w*(z-z0).conj()*(y-y0))/max(np.sum(w*np.abs(z-z0)**2),1e-10)
    if fixed is not None:
        unit=np.exp(1j*fixed)
        a=unit*max(.01,float(np.real(unit.conjugate()*a)))
    t=y0-z0*a
    return np.array([t.real,t.imag,np.log(max(abs(a),1e-10)),np.angle(a)])
def empty():
    return dict(t=I4.copy(),confidence=0.,inliers=0,residual=0.,method='missing',span=0.,near=0.)
def fit(v,w,tracks,method):
    pp,qq,qual=tracks
    if len(pp)<6:return empty()
    gap=w.f-v.f
    labels=(at(pp,v.fg)|at(qq,w.fg))>0
    nears=(at(pp,v.near)+at(qq,w.near))*.5
    p=pp.astype(np.float64)-CENTER; q=qq.astype(np.float64)-CENTER
    prior=(.17+.83*(1-nears)**1.7)*np.maximum(.12,qual)
    # Prefer consensus on the far half; supplement with visible mid-ground if the far
    # background is smooth sky or out of focus. Never pool actors with a good plate.
    bg=~labels
    sets=[]
    if v.sid not in COVERED:
        if bg.sum()>=6:
            far=bg&(nears<.54)
            if far.sum()>=12 and far.sum()<.94*bg.sum():sets.append((far,False))
            sets.append((bg,False))
    if v.sid in COVERED or bg.sum()<27:sets.append((np.ones(len(p),bool),True))
    best=empty()
    fixed=(w.wall-v.wall) if hasattr(w,'wall') and hasattr(v,'wall') else None
    for sel,subject in sets:
        ps,qs=p[sel],q[sel]
        if len(ps)<6:continue
        weights=qual[sel] if subject else prior[sel]
        # RANSAC's threshold grows slightly with speed, not with the size of the actor.
        speed=np.median(np.linalg.norm(ps-qs,axis=1))
        eps=min(6.5,1.9+speed*.076+.18*(gap>1))
        M,mask=cv.estimateAffinePartial2D(ps,qs,method=cv.RANSAC,ransacReprojThreshold=eps,maxIters=900,
                                       confidence=.998,refineIters=4)
        if M is None or mask.sum()<6:continue
        g=mask[:,0]>0
        for j in range(3):
            t=wls(ps[g],qs[g],weights[g],fixed)
            err=np.linalg.norm(mappts(t,ps)-qs,axis=1)
            g=err<eps
            if g.sum()<6:break
            weights=weights/(1+(err/(eps*.75))**2)**.36
        n=int(g.sum())
        if n<6 or not np.all(np.isfinite(t)):continue
        bound=min(gap,4)
        if np.max(np.abs(t[:2]))>min(795,bound*260) or abs(t[2])>bound*.21 or abs(t[3])>bound*.35:continue
        spread=np.ptp(np.percentile(ps[g],[5,95],axis=0),axis=0)/np.array([825,332])
        span=min(1.,float(np.sqrt(np.prod(spread.clip(.01,1.4)))))
        bins=np.unique(((ps[g,0]+480)//160+6*((ps[g,1]+201)//100)).astype(int)).size
        breadth=(.25+.75*min(1.,span*1.5))*(.5+.5*min(1.,bins/8))
        med=float(np.median(err[g])); near=float(np.median(nears[sel][g]))
        q0=math.sqrt(n/(n+13))*math.sqrt(n/len(g))*breadth*math.exp(-med/(eps*2.6))
        q0*=.31 if subject else (1.-.26*near)
        if method=='sift':q0*=.87
        if n<10:q0*=.75
        if span<.14:q0*=.65
        if q0>best['confidence']:
            best=dict(t=t,confidence=q0,inliers=n,residual=med,method='subject' if subject else method,span=span,near=near)
    return best
def measure(v,w,guess=None,long=False):
    best=fit(v,w,klt(v,w,guess if long else None),'flow')
    if not long and best['confidence']<.32 and guess is not None and np.linalg.norm(guess[:2])+250*np.linalg.norm(guess[2:])>8:
        other=fit(v,w,klt(v,w,guess),'flow')
        if other['confidence']>best['confidence']:best=other
    if not long and best['confidence']<.22 and v.sid not in COVERED:
        other=fit(v,w,sift(v,w),'sift')
        if other['confidence']>best['confidence']:best=other
    return best
def links(views,hero):
    edges=[];prev=None;n=len(views)
    for i in range(n-1):
        out=measure(views[i],views[i+1],prev);edges.append(dict(i=i,j=i+1,**out))
        prev=out['t'] if out['confidence']>.19 else None
    # Short bridge links control composition drift. Long links are only accepted when
    # they agree with the continuous path and the same corners remain visible.
    pairs={(a,a+5) for a in range(0,n-5,3)}
    pairs|={(a,a+13) for a in range(0,n-13,8)}
    pairs|={(min(a,hero),max(a,hero)) for a in range(0,n,9) if 5<=abs(a-hero)<=58}
    for i,j in sorted(pairs):
        guess=I4.copy();qual=[]
        for e in edges[i:j]:
            guess=compose(guess,e['t']);qual.append(e['confidence'])
        if np.linalg.norm(guess[:2])>440 or np.max(np.abs(guess[2:]))>.55:continue
        if np.mean(qual)<.11:continue
        e=measure(views[i],views[j],guess,long=True)
        mismatch=delta(e['t'],guess)
        if e['confidence']>.2 and mismatch<min(40,3+1.55*(j-i)+15*(1-np.mean(qual))):
            e['confidence']*=1/(1+(mismatch/(6+.7*(j-i)))**2)**.42
            edges.append(dict(i=i,j=j,**e))
    return edges
def save_edges(path,es):
    writer(path,json.dumps([dict(e,t=e['t'].tolist()) for e in es],allow_nan=False,default=float))
def read_edges(path):
    return [dict(e,t=np.array(e['t'])) for e in json.loads(path.read_text())]
def analyze(ids,reuse):
    CACHE.mkdir(parents=True,exist_ok=True)
    cap=capture();next_frame=1;start=time.monotonic()
    for sid in ids:
        shot=SHOTS[sid-1];s,e=shot['start'],shot['end']
        if sid==70:continue
        path=CACHE/f'{sid:02}.json'
        if reuse and path.exists():continue
        if next_frame!=s:cap.set(1,s-1)
        missing=sum(not (W/'people'/f'{k:04}.npz').exists() for k in range(s,e+1))
        views=[View.load(k,sid,cap) for k in range(s,e+1)]
        if sid==26:constrain_facade(views)
        es=links(views,shot['hero']-s)
        save_edges(path,es)
        q=np.array([i['confidence'] for i in es[:e-s]])
        print(f"S{sid:02} {s:04}-{e:04} t={time.monotonic()-start:.1f}s median={np.median(q):.2f}  weak={sum(q<.15):3d}/{len(q):3d} missing masks={missing}",flush=True)
        del views
        next_frame=e+1
    cap.release()
def preprocess(shot,edges):
    m=shot['frames']-1;sid=shot['id']
    local=[dict(e,t=e['t'].copy()) for e in edges[:m]]
    t=np.stack([e['t'] for e in local]); conf=np.array([e['confidence'] for e in local])
    subject=np.array([e['method']=='subject' for e in local])
    keep=conf>=np.where(subject,.095 if sid in COVERED else .145,.137)
    # Isolated bad matches have both low spatial support and a large discontinuity.
    # Preserve actual high-support impact shake regardless of acceleration.
    raw=t*np.array([1.,1.,282.,282.]); n=np.linalg.norm(raw,axis=1)
    for i in range(m):
        if not keep[i] or conf[i]>.32:continue
        neigh=np.flatnonzero((np.abs(np.arange(m)-i)<=3)&(np.arange(m)!=i)&keep)
        if len(neigh)<2:continue
        dd=np.linalg.norm(raw[i]-np.median(raw[neigh],axis=0))
        if dd>11+2.2*np.median(n[neigh]) and conf[i]<max(.19,.65*np.median(conf[neigh])):
            keep[i]=False
    # Single-frame fallback for the darkest, nearly blank last sample.
    if sid==69:keep[-2:]=False
    valid=np.flatnonzero(keep)
    for i in np.flatnonzero(~keep):
        left=valid[valid<i];right=valid[valid>i]
        a=int(left[-1]) if len(left) else None;b=int(right[0]) if len(right) else None
        what='hold';repl=I4.copy();q=0.
        if a is not None and b is not None and b-a<=9:
            k=(i-a)/(b-a)
            repl=(1-k)*t[a]+k*t[b]
            q=min(.12,min(conf[a],conf[b])*.3);what='interpolated'
        elif a is not None and i-a<=3:
            repl=t[a]*max(0.,1.-(i-a)/4);q=.046;what='taper'
        elif b is not None and b-i<=3:
            repl=t[b]*max(0.,1.-(b-i)/4);q=.046;what='taper'
        if sid==69 and i>=m-2:
            repl=I4.copy();q=0.;what='hold'
        local[i].update(t=repl,method=what,inliers=0,confidence=q,residual=None)
    # Do not let a thin actor silhouette or a distant glint invent a large zoom.
    for i,e in enumerate(local):
        if keep[i] and e['span']<.4 and e['confidence']<.3:
            support=max(.25,min(1.,e['span']/.38))
            e['t'][2:]*=support
    return local+[dict(e,t=e['t'].copy()) for e in edges[m:]]
def solve_velocity(D,obs,weights,thresh,reg):
    # IRLS on velocities (not poses) guarantees a connected path even when there is no
    # direct anchor-to-frame overlap. Long-range constraints receive robust loss.
    n=D.shape[1]
    base=np.diag(np.full(n,reg*2));base[0,0]=base[-1,-1]=reg
    if n>1:
        jj=np.arange(n-1)
        base[jj,jj+1]=base[jj+1,jj]=-reg
    w=weights.copy();v=obs[:n].copy()
    for _ in range(4):
        r=np.linalg.norm(D@v-obs,axis=1)/thresh
        w=weights/np.sqrt(1+r**2)
        w[:n]=np.maximum(w[:n],weights[:n]*.7)
        dt=D.T*w
        v=np.linalg.solve(dt@D+base+np.eye(n)*1e-10,dt@obs)
    return v
def solve(shot,raw):
    E=preprocess(shot,raw);m=shot['frames']-1; h=shot['hero']-shot['start']
    D=np.zeros((len(E),m));weights=[];obs=[];thresholds=[]
    for k,e in enumerate(E):
        i,j=e['i'],e['j'];D[k,i:j]=1.;gap=j-i
        q=e['confidence']
        if e['method']=='subject' and shot['id'] in COVERED:q*=1.65
        b=max(.003,(q**2.35)) if gap==1 else q**2.25*.77/(gap**.57)
        weights.append(b);obs.append(e['t']);thresholds.append(1.45+gap**.61)
    obs=np.stack(obs);weights=np.array(weights);thresholds=np.array(thresholds)
    # Solve log zoom + roll without wrapping individual shots. Then transform observed
    # pair translations into a common basis before integrating their velocities.
    v=solve_velocity(D,obs[:,2:],weights,thresholds/290,.010)
    A=np.vstack([np.zeros(2),np.cumsum(v,axis=0)]);A-=A[h].copy()
    world=np.stack([transform(-A[e['j'],1],-A[e['j'],0])@t[:2] for e,t in zip(E,obs)])
    vw=solve_velocity(D,world,weights,thresholds,.0048)
    Q=np.vstack([np.zeros(2),np.cumsum(vw,axis=0)]);Q-=Q[h].copy()
    X=np.stack([transform(theta,rho)@pos for (rho,theta),pos in zip(A,Q)])
    poses=np.c_[X,A]
    if shot['id']==24:
        # Manual, low-confidence loop closure. Frames 1339 and 1373 see the same
        # mullion at x≈660 vs 630. Y and scale are not recoverable on vertical
        # streaks; use a level, unit-scale prior. Absorb uncertainty only while
        # there is no valid local link (the fast 1359–1367 return to the glass).
        t0=poses[0].copy()
        shift=transform(-t0[3],-t0[2])@(np.array([30.,0.])-t0[:2])
        correction=np.r_[shift,-t0[2:]]
        for j,p in enumerate(poses):
            u=np.clip((1367-shot['start']-j)/9.,0.,1.)
            poses[j]=compose(correction*(u*u*(3-2*u)),p)
    rows=[]
    for j,p in enumerate(poses):
        r=E[max(0,j-1)]
        # An unsupported gap on the route to the anchor also lowers global confidence.
        lo,hi=sorted([j,h]);bad=sum(E[k]['inliers']==0 for k in range(lo,hi))
        uncertainty=np.exp(-.050*bad)
        if shot['id']==24 and 1359<=shot['start']+j<=1367:
            r=dict(r,method='return_guide',inliers=0,residual=None,confidence=.035)
        rows.append(dict(frame=shot['start']+j,shot=shot['id'],anchor=shot['hero'],
             x=round(float(p[0]),5),y=round(float(p[1]),5),scale=round(float(np.exp(p[2])),7),
             angle=round(float(p[3]),7),lens_mm=FOCAL[shot['id']-1],
             confidence=round(float(r['confidence']*uncertainty),4),method=r['method'],
             inliers=int(r['inliers']),residual_px=round(float(r['residual']),4) if r['residual'] is not None else None))
    return rows
def compile_rows(ids):
    values=[]
    for sid in ids:
        shot=SHOTS[sid-1]
        if sid==70:
            values+=[dict(frame=f,shot=70,anchor=shot['hero'],x=0.,y=0.,scale=1.,angle=0.,
                lens_mm=FOCAL[69],confidence=0.,method='black',inliers=0,residual_px=None)
                for f in range(shot['start'],shot['end']+1)]
            continue
        es=read_edges(CACHE/f'{sid:02}.json')
        rows=solve(shot,es)
        assert rows[shot['hero']-shot['start']]['scale']==1.
        values+=rows
    return values
def summarize(data):
    rows=[]
    for s in SHOTS:
        r=[k for k in data if k['shot']==s['id']]
        if not r:continue
        def arr(k):return np.array([i[k] for i in r])
        xy=np.c_[arr('x'),arr('y')];scl=arr('scale');deg=np.rad2deg(arr('angle'))
        values=[k['residual_px'] for k in r if k['residual_px'] is not None]
        rows.append(dict(id=s['id'],start=s['start'],end=s['end'],hero=s['hero'],title=s['title'],
             lens_mm=r[0]['lens_mm'],horizontal_fov_deg=round(float(np.rad2deg(2*np.arctan(18/r[0]['lens_mm']))),1),
             x_range_px=round(float(np.ptp(xy[:,0])),2), y_range_px=round(float(np.ptp(xy[:,1])),2),
             min_scale=round(float(scl.min()),4),max_scale=round(float(scl.max()),4),roll_span_deg=round(float(np.ptp(deg)),2),
             median_confidence=round(float(np.median(arr('confidence'))),3),
             median_inlier_residual_px=round(float(np.median(values)),3) if values else None,
             background_frames=sum(i['method'] in ('flow','sift') for i in r),
             proxy_frames=sum(i['method']=='subject' for i in r),
             unsupported_frames=sum(i['method'] in ('interpolated','hold','taper','return_guide') for i in r)))
    return rows
def tabular(summary):
    for v in summary:
        print('{id:02} {title:21} dx={x_range_px:6.0f} dy={y_range_px:5.0f} mag={min_scale:.2f}–{max_scale:.2f} roll={roll_span_deg:5.1f}° q={median_confidence:.2f} bg={background_frames:3} sub={proxy_frames:3} gap={unsupported_frames:2}'.format(**v))
def relative(u,v):
    l=np.log(v['scale']/u['scale']);th=v['angle']-u['angle']
    off=np.array([v['x'],v['y']])-transform(th,l)@np.array([u['x'],u['y']])
    return np.r_[off,l,th]
def check_pair(v,w,result):
    # Direct two-frame links are deliberately absent from the fitted graph.
    # Use fresh corners (different support size and spacing), no motion initialization,
    # no RANSAC/refitting and no trimming based on the answer under test.
    available=v.valid.astype(bool)&(v.near<.6)&(v.fg==0)
    p=cv.goodFeaturesToTrack(v.y,390,.004,13,mask=available.astype(np.uint8),blockSize=9)
    if p is None:return None
    v.points=np.ascontiguousarray(p.reshape(-1,2))
    pp,qq,ww=klt(v,w)
    if len(pp)<8:return None
    take=(at(qq,w.fg)==0)&(at(qq,w.near)<.6)
    pp,qq=pp[take],qq[take]
    if len(pp)<8:return None
    pred=mappts(relative(result[v.f-1],result[w.f-1]),pp-CENTER)+CENTER
    err=np.linalg.norm(pred-qq,axis=1); base=np.linalg.norm(pp-qq,axis=1)
    record=dict(shot=v.sid,start=v.f,end=w.f,tracks=len(pp),median_error_px=round(float(np.median(err)),3),
                p90_error_px=round(float(np.percentile(err,90)),3),static_baseline_px=round(float(np.median(base)),3))
    return record,pp,qq,pred
def validate(result):
    cap=capture();plans={};cache={};checks=[];illustrations={}
    picks={1,4,10,12,19,22,26,28,33,44,52,53,62,69}
    for shot in SHOTS[:-1]:
        sid=shot['id'];s,e=shot['start'],shot['end']
        if sid in COVERED:continue
        for a in np.unique(np.linspace(s,e-2,min(7,1+(e-s)//5)).round().astype(int)):
            plans[int(a)]=(sid,int(a)+2)
    needed=set(plans)|{v[1] for v in plans.values()}
    for f in range(1,3454):
        if f not in needed:
            assert cap.grab()
            continue
        sid=result[f-1]['shot'];frame=View.load(f,sid,cap)
        if f-2 in cache:
            prev=cache.pop(f-2)
            val=check_pair(prev,frame,result)
            if val is not None:
                r,pp,qq,pred=val
                checks.append(r)
                if sid in picks:
                    # For the graphic only, select the pair whose visible displacement
                    # is closest to 20 px, not the pair with the smallest fit error.
                    score=abs(math.log((r['static_baseline_px']+1)/21))+8/max(8,len(pp))
                    if sid not in illustrations or score<illustrations[sid][0]:
                        illustrations[sid]=(score,prev.y.copy(),frame.y.copy(),r,pp,qq,pred)
        if f in plans:cache[f]=frame
    cap.release()
    csv_out('camera-validation.csv',checks)
    proof(illustrations)
    return checks,len(plans)
def csv_out(name,values):
    with (A/name).open('w',newline='') as out:
        tab=csv.DictWriter(out,fieldnames=list(values[0].keys()))
        tab.writeheader();tab.writerows(values)
def proof(images):
    from PIL import Image,ImageDraw,ImageFont
    ids=[i for i in (1,10,12,22,44,53) if i in images]
    if not ids:return
    def font(name,size):
        try:return ImageFont.truetype('/System/Library/Fonts/'+name,size)
        except OSError:return ImageFont.load_default()
    title=font('Supplemental/Arial Bold.ttf',32);head=font('Supplemental/Arial Bold.ttf',20)
    txt=font('Supplemental/Arial.ttf',17);mono=font('Menlo.ttc',15)
    graphic=Image.new('RGB',(1320,199+len(ids)*225),'#0c131b')
    draw=ImageDraw.Draw(graphic)
    def put(x,y,text,f=txt,color='#eaf1f6'):draw.text((x,y),text,font=f,fill=color)
    put(30,18,'CAMERA ANALYSIS    /    TWO-FRAME CHECK',mono,'#6fe1d6')
    put(30,42,'Does the estimated move follow the background?',title)
    put(30,97,'SOURCE   /   sampled corners',mono,'#aabcca')
    put(524,97,'TWO FRAMES LATER',mono,'#aabcca')
    put(1018,97,'ACTIVE IMAGE   /   960 × 402',mono,'#aabcca')
    for k,sid in enumerate(ids):
        score,a,b,r,pp,qq,pred=images[sid]
        y=124+k*225
        for x,arr in ((30,a),(524,b)):
            graphic.paste(Image.fromarray(arr).resize((480,201),Image.Resampling.LANCZOS).convert('RGB'),(x,y))
        # Evenly distributed markers, independent of the error at those markers.
        loc=(pp[:,0]//160+6*(pp[:,1]//134)).astype(int)
        idx=np.unique(loc,return_index=True)[1]
        for i in idx:
            a1,a2=(pp[i]*.5+np.array([30,y])).round().astype(int).tolist()
            b1,b2=(qq[i]*.5+np.array([524,y])).round().astype(int).tolist()
            c1,c2=(pred[i]*.5+np.array([524,y])).round().astype(int).tolist()
            for xx,yy in ((a1,a2),(b1,b2)):
                draw.ellipse((xx-3,yy-3,xx+3,yy+3),fill='#55fff0',outline='#002d2c',width=1)
            if 530<=c1<=998 and y+6<=c2<=y+195:
                draw.line((b1,b2,c1,c2),fill='#f6c37a',width=1)
                draw.ellipse((c1-5,c2-5,c1+5,c2+5),outline='#ffc36c',width=2)
        put(1018,y+9,f"S{sid:02}   {SHOTS[sid-1]['title']}",head)
        put(1018,y+45,f"F{r['start']:04} → F{r['end']:04}",mono,'#6fe1d6')
        put(1018,y+80,f"{r['tracks']} surviving tracks",txt,'#aabcca')
        put(1018,y+113,f"Median error  {r['median_error_px']:.2f} px",txt)
        put(1018,y+141,f"No motion  {r['static_baseline_px']:.2f} px",txt,'#aabcca')
    y=119+225*len(ids)
    put(30,y+8,'●  Direct optical track',head,'#6fe1d6');put(300,y+8,'○  Predicted position',head,'#f6c37a')
    put(613,y+11,'Source samples only. Grayscale contrast enhanced for tracking.',txt,'#aabcca')
    put(30,y+42,'A subset of markers is drawn. Errors use all surviving tracks before any geometric outlier rejection.',txt,'#aabcca')
    graphic.save(A/'camera-check.jpg',quality=93,optimize=True,subsampling=0)
def describe(data,summary,checks,nchecks,masked):
    from collections import Counter
    counts=Counter(r['method'] for r in data)
    local=counts['flow']+counts['sift'];gap=counts['taper']+counts['interpolated']+counts['hold']+counts['return_guide']
    errs=np.array([r['median_error_px'] for r in checks]);orig=np.array([r['static_baseline_px'] for r in checks])
    moving=orig>5
    worst=max(checks,key=lambda d:d['median_error_px'])
    lines=['# Camera tracks · Spider-Man vs. Hulk','',
        '[Frame records](camera.json) · [Shot summary](camera-by-shot.csv) · [Track check](camera-check.jpg) · [Validation pairs](camera-validation.csv)','',
        '**What was solved:** shot-local image motion, not a surveyed 3D camera. The 3,577 records follow the source at 24000/1001 fps. The 69 picture segments each restart on their own hero reference. Frames 3454–3577 are identity transforms with zero confidence. Do not interpolate through segment boundaries, including the two concealed staging joins.','',
        '## Blender convention','',
        'At frame f, map the hero image point p into the current image:','',
        '    c = (480, 201)                                   # active picture, y downward',
        '    R = [[cos(angle), -sin(angle)], [sin(angle), cos(angle)]]',
        '    p_f = c + (x, y) + scale * R @ (p - c)','',
        'The input is the active 960 × 402 crop of the 960 × 540 proxy at rows 69:471. Angle is clockwise in radians, **unwrapped**. The movement is that of the image, not the physical camera. For full raster offset from optical center multiply x and y by four; to normalize the crop to the 3840 × 1604 native aperture use 4 horizontally and 1604/402 vertically. Translation can exceed a full frame in a pan. The cumulative zoom can be large on the corridor pullback. It measures successive apparent magnifications, not a focal-length animation. Lens values are framing estimates on a 36 mm horizontal gate, not measurements.','',
        '## Tracking and limitations','',
        f'Local forward/backward KLT links, plus SIFT fallback, were weighted by depth rank. Person masks were available on {masked:,} picture frames. The HUD shots also exclude parts of the fixed interface. RANSAC similarity fits were refined by weighted Procrustes, then joined with multi-frame links and a robust velocity fit. Large changes in parallax, debris and lens effects cannot be captured by any single similarity. Drifting camera motion is possible even with a low inlier residual.','',
        f'- {local:,} records use background candidates (flow or SIFT). Motion in dust or reflections and foreground missed by the masks may enter this group.',
        f"- {counts['subject']:,} records use a low-confidence subject or dominant-surface proxy. In particular, shots 39, 41, 63 and 65–68 do not expose a reliable distant background.",
        f"- {gap:,} picture records lack usable support: {counts['interpolated']} short-gap velocity interpolations, {counts['taper']} tapered velocities, {counts['hold']} zero-velocity priors, and {counts['return_guide']} return-guide frames. The graph can adjust these priors with longer links. Remaining records are black.",
        '- Shot 24 uses a manual return guide during frames 1359–1367. The window mullion reappears about 30 pixels to the left of its first position. Vertical displacement, scale and bank cannot be read from a blurred vertical strip, so the endpoint assumes unchanged height, scale and bank.',
        '- Shot 26 uses the measured median window mullion orientation to limit false bank from the slanting wall. Long façade pans and traveling through the corridor still combine parallax with rotation and apparent zoom.',
        '- Confidence is a heuristic support score, not a probability. It combines inlier count and share, residuals, spatial coverage, visible depth and unsupported steps between the frame and its anchor. The first frame in a segment uses the outgoing edge; other records use the incoming edge. Residual in pixels is the pre-graph median local inlier error; null means no accepted fit.','',
        '## Independent interval check','',
        f'{len(checks):,} of {nchecks:,} sampled two-frame intervals retained at least eight distant, non-person tracks after a forward/backward check. These direct two-frame edges were not fitted in the motion graph. Fresh corners were tracked without the solved motion as an initial guess. The median across interval medians was **{np.median(errs):.2f} proxy px**, versus **{np.median(orig):.2f} px** for no motion. The 90th percentile of interval medians was {np.percentile(errs,90):.2f} px. The {moving.sum()} intervals with more than five pixels of median observed motion had median error {np.median(errs[moving]):.2f} px versus {np.median(orig[moving]):.2f} px if held still.','',
        f"The worst retained interval was shot {worst['shot']:02}, frames {worst['start']}–{worst['end']}: {worst['median_error_px']:.1f} px median disagreement. During fast pans, similar window columns, defocus and foreground motion can mislead either the solve or the independent tracker. Recheck those passages against the original rather than treating the estimate as ground truth.",'',
        'This measures local correspondence, not visual equivalence or absolute trajectory drift. It excludes shots without a stable distant reference and any pair without enough tracks. The contact sheet shows original reference measurements, not rendered output.','',
        '## Review first','',
        '| Shot | Frames | Lens | Median support | Unsupported | View |','|---:|:---|---:|---:|---:|:---|']
    for r in sorted(summary[:-1],key=lambda q:(q['median_confidence'],-q['unsupported_frames']))[:12]:
        lines.append(f"| {r['id']:02} | {r['start']}–{r['end']} | {r['lens_mm']} mm | {r['median_confidence']:.2f} | {r['unsupported_frames']} | {r['title']} |")
    lines.extend(['','Rebuild with `python3 scripts/solve_camera.py` using the proxy, shot map, disparity arrays and instance masks. Add `--cache` to reuse existing pair fits if the inputs have not changed. Requires NumPy, OpenCV, and Pillow.',''])
    writer(A/'Camera.md','\n'.join(lines))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache',action='store_true',help='Reuse the raw fit cache for matching source and masks')
    ap.add_argument('--first',type=int,default=1);ap.add_argument('--last',type=int,default=70)
    ap.add_argument('--no-check',action='store_true')
    opt=ap.parse_args()
    ids=list(range(opt.first,opt.last+1));analyze(ids,opt.cache)
    data=compile_rows(ids);summary=summarize(data);tabular(summary)
    if ids!=list(range(1,71)):return
    assert [r['frame'] for r in data]==list(range(1,3578))
    for s in SHOTS:
        r=data[s['hero']-1]
        assert r['anchor']==r['frame'] and (r['x'],r['y'],r['scale'],r['angle'])==(0.,0.,1.,0.)
    assert all(np.isfinite([r[k] for k in ('x','y','scale','angle','confidence')]).all() and r['scale']>0 and 0<=r['confidence']<=1 for r in data)
    writer(A/'camera.json','[\n'+',\n'.join(json.dumps(r,separators=(',',':'),allow_nan=False) for r in data)+'\n]\n')
    csv_out('camera-by-shot.csv',summary)
    print('WROTE',len(data),'records',flush=True)
    if not opt.no_check:
        checks,nchecks=validate(data)
        masks=sum((W/'people'/f'{f:04}.npz').is_file() for f in range(1,3454))
        describe(data,summary,checks,nchecks,masks)
        print('VALIDATION',len(checks),'/',nchecks,flush=True)
if __name__=='__main__':main()
