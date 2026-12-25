"""Incident-light balance desk, not part of the render stack.
A constrained relighting fit returns WATTS and RGB GAINS per practical
per shot. No texture, optical flow, camera projection, plate or pixel output.
"""
from measure import *
from solver import frame,board
from scipy.optimize import minimize
from collections import defaultdict
os.environ['OPENBLAS_NUM_THREADS']='1'
src=index('Original')
trim=json.loads(Path('critique/Negative/Trim.json').read_text())['shots']
def low(a,sig):
    return cv.GaussianBlur(a,(7,7),sig)
def printlight(x,n):
    t=trim[str(n)];s=t['saturation']
    y=x*s+(1-s)*np.sum(x*np.asarray([.299,.587,.114],dtype='f'),axis=2,keepdims=True)
    return np.stack([np.interp(y[:,:,i],t['x'],t['rgb'][i]) for i in range(3)],axis=-1).astype('f')
def solve(t,D,sid,obs,meta):
    keys=list(meta['groups']);titles=[meta['groups'][key][0] for key in keys]
    sface=sid in (14,32,35,65,66,68);confident=sid in (1,2,3,6,7,9,14,15,19,20,21,24,32,35,38,39,40,41,42,52,53,55,56,57,58,63,64,65,66,67,68,69)
    sig=.82 if sface else (1.36 if confident else 2.15)
    y,x=np.mgrid[0:40,0:96];g=lambda x,a,b:np.exp(-((x-a)/b)**2)
    pref=.63+g(x,47,33)*g(y,18,24)*.691
    if sid==14:pref+=1.74*g(x,66,20)*g(y,21,19)
    if sid==32:pref+=1.65*g(x,68,15)*g(y,16,15)
    if sid==35:pref+=1.51*g(x,61,22)*g(y,18,15)
    if sid in (66,68):pref+=1.66*g(x,45,21)*g(y,19,21)+1.14*g(x,60,14)*g(y,10,8)
    if sid==6:pref+=.94*g(x,27,24)*g(y,27,8)
    B=[];T=[];A=[];W=[]
    for item in obs:
        f=item['frame'];fl=np.load(D/('flux%04d.npy'%f)).astype('f')
        ca=low(printlight(board(frame(D/('%04d.png'%f))),sid),sig)
        to=low(board(src[f-1]),sig)
        parts=np.stack([low(p.clip(0,32),sig) for p in fl[1:]])
        ratios=parts/(np.maximum(low(fl[0].clip(0,36),sig),parts.sum(axis=0))+.000093)
        B.append(ca);T.append(to);A.append(np.moveaxis(ratios,0,-1))
        wt=pref*(1.0-.34*np.clip(np.abs(ca-to).mean(-1)/.31,0,1))
        W.append(wt*(1.36 if f==CUTS[sid-1]['hero'] else 1.))
    B=np.stack(B).reshape(-1,3).astype('d');T=np.stack(T).reshape(-1,3).astype('d')
    A=np.stack(A).reshape(-1,3,len(titles)).astype('d');W=np.stack(W).reshape(-1,1)
    # Reject tiny contributions and the sky (unmetered emissive geometry is not a lamp).
    use=np.flatnonzero((A*B[:,:,None]).max(axis=(0,1))>.0024)
    use=[i for i in use if titles[i]!='_world_']
    if not len(use):return dict(gains={},before=None,after=None,marks=len(obs))
    names=[titles[i] for i in use];M=len(names)
    L=[np.ascontiguousarray(A[:,q,use]) for q in range(3)]
    W=W*np.array([.274,.501,.225]);W/=W.sum()
    # Camera shoulder and dark response. A smooth robust error protects unsolved
    # regions, e.g. the far side of a building not present in the reconstruction.
    e=np.clip(.515-.261*B-.086*B*B,.183,.52)
    if meta['view']=='Standard':e=np.clip(.51-.118*B,.321,.53)
    else:e+=.043
    base=B+.0195
    eps=.035 if confident else .051
    lo=.137 if sface else .24 if confident else .43
    hi=5.9 if sface else 4.12 if confident else 2.48
    bounds=[];priors=[]
    for key in names:
        lname=key.lower()
        lowb=lo;highb=hi;rigid=1.
        if any(v in lname for v in ['eye socket','eyelight','catchlight','limbal','iris','wet catch']):lowb=.55;highb=min(hi,2.88)
        if any(v in lname for v in ('arc','plasma','gauntlet','corona','flash','spark','fuse','coil','pulse','blast')):lowb=.63;highb=min(hi,2.9);rigid=1.8
        if 'r3 |' in lname:lowb=.075;highb=3.19;rigid=.57
        priors.append(rigid);bounds.append((np.log(lowb),np.log(highb)))
    hue=.305 if confident else .18
    bounds+=M*3*[(-hue,hue)]
    priors=np.array(priors)
    ridge=.000021 if sface else .000049 if confident else .000108
    sat_penalty=.00038 if confident else .00076
    def objective(z):
        scale=z[:M];tint=z[M:].reshape(3,-1);m=np.exp(scale[None,:]+tint)
        v=np.column_stack([L[q]@(m[q]-1.) for q in range(3)])+1.
        v=np.maximum(v,.0001)
        photo=base*v**e
        residual=photo-.0195-T
        root=np.sqrt(residual*residual+eps**2)
        loss=(W*root).sum()+ridge*(priors*scale**2).sum()+sat_penalty*(tint*tint).sum()
        # Discourage a flash change which would flatten skin highlights.
        grad=W*residual/root*photo*e/v
        grad=np.stack([L[q].T@grad[:,q] for q in range(3)])*m
        return 1000*loss,1000*np.r_[grad.sum(axis=0)+2*ridge*priors*scale,(grad+2*sat_penalty*tint).ravel()]
    ini=np.zeros(4*M);start=objective(ini)[0]
    r=minimize(objective,ini,jac=True,bounds=bounds,method='L-BFGS-B',options={'ftol':1.e-9,'maxiter':91})
    fuse=.929 if sface else .831 if confident else .669
    if r.fun>start or not np.isfinite(r.fun):fuse=0.
    z=r.x*fuse;gain=np.exp(z[:M][None,:]+z[M:].reshape(3,-1))
    return dict(gains={n:gain[:,i].round(6).tolist() for i,n in enumerate(names)},before=round(float(start),4),after=round(float(objective(z)[0]),4),marks=len(obs))
def work(label,t):
    D=Path('work/meters')/label/t;meta=json.loads((D/'measures.json').read_text())
    groups=defaultdict(list);units={}
    for r in meta['read']:groups[next(s['id'] for s in CUTS if s['start']<=r['frame']<=s['end'])].append(r)
    for sid,obs in groups.items():
        c=solve(t,D,sid,obs,meta)
        units[str(sid)]=c
        print('BALANCE',t,sid,len(c['gains']),c['marks'],c['before'],c['after'],flush=True)
    p=Path('analysis')/label/(t+'.json');p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({'take':t,'method':'Bounded, positive per-lamp RGB power ratios for fixed physical sets / no spatial maps','shots':units},indent=1,ensure_ascii=False))
if __name__=='__main__':
    for t in sys.argv[2:]:work(sys.argv[1],t)
