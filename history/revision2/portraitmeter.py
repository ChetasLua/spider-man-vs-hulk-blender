"""Independently meter scene lighting, then save one scalar dimmer per fixed lamp.
These are the sole fitting outputs: no sampled image is passed back to the scene."""
from measure import *
from solver import frame,board
from scipy.optimize import minimize
D=Path('/tmp/Facetest')
rec=json.loads((D/'measures.json').read_text())
keys=list(rec['groups'])
lights=[rec['groups'][j][0] for j in keys]
s=index('Original')
frames=[t['frame'] for t in rec['read']]
def low(x,r=.78):return cv.GaussianBlur(x,(5,5),r)
P=[];R=[];L=[];W=[]
y,x=np.mgrid[0:40,0:96]
g=lambda x,t,w:np.exp(-((x-t)/w)**2)
pref=1.+.84*g(x,57,15)*g(y,14,8)+.82*g(x,47,13)*g(y,31,6)+.63*g(x,74,7)*g(y,19,7)
for f in frames:
    q=np.load(D/('flux%04d.npy'%f)).astype('f')
    r=low(board(s[f-1]))
    b=low(board(frame(D/('%04d.png'%f))))
    parts=np.stack([low(np.clip(v,0,60)) for v in q[1:]])
    p=parts/(np.maximum(parts.sum(axis=0),low(np.clip(q[0],0,60)))+.00005)
    w=pref.copy()
    w*=1.-.41*g(y,1,6)
    w*=np.clip(1.2-np.abs(r-b).mean(-1)*2,.62,1.19)
    P.append(b);R.append(r);L.append(p);W.append(w)
lum=np.array([.228,.633,.139])
B=np.stack(P).ravel();R=np.stack(R).ravel();A=np.moveaxis(np.stack(L),1,-1).reshape(-1,len(lights)).astype('d')
wt=(np.stack(W)[:,:,:,None]*lum).ravel();wt/=wt.sum()
print('Metered',len(frames),len(lights),float(B.mean()),float(R.mean()))
boost=np.ones(len(lights))
bounds=[]
for i,name in enumerate(lights):
    shift=.062;high=5.8
    if any(k in name.lower() for k in ['iris','sclera','wet catch']):shift=.98;high=4.4;boost[i]=.64
    if 'eye socket' in name.lower():shift=.84
    if 'Crest' in name or 'Orbital' in name:high=3.
    if '_world_' in name:shift=.9999999;high=1.0000001
    if 'Rim brush' in name or 'Shoulder cyan' in name:shift=.91;high=7.44
    bounds.append((np.log(shift),np.log(high)))
def fn(z):
    coeff=np.exp(z);I=np.maximum(1.+A@(coeff-1.),.001);base=B+.027
    f=base*I**.463-.027-R
    beta=.03
    root=np.sqrt(f*f+beta*beta)
    cost=(root*wt).sum()
    grad=coeff*(A.T@(wt*f/root*(base*.463*I**(-.537))))
    reg=.000023
    return 500*(cost+reg*np.dot(boost*z,z)),500*(grad+2*reg*boost*z)
ini=np.zeros(len(lights))
res=minimize(fn,ini,method='L-BFGS-B',jac=True,bounds=bounds,options={'ftol':1e-10,'maxiter':105})
out={tag:round(float(np.exp(.94*v)),6) for tag,v in zip(lights,res.x) if tag!='_world_'}
Path('critique/Alternates/PerformanceLights.json').write_text(json.dumps(out,indent=1,ensure_ascii=False))
print('POWER_OK',fn(ini)[0],res.fun,res.nit,flush=True)
for k,v in out.items():print(k,v)
