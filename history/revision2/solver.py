"""Fit low-dimensional cues to native Cycles light groups, not to pixels on any mesh.
This is the only stage comparing metering probes to the user's clip. No image arrays
are published: values are scalar powers, lamp RGB trim, iris, contrast and camera gate.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import cv2 as cv,json,sys,math,time
import numpy as np
from pathlib import Path
from scipy.optimize import minimize
from measure import index,masks,WORK,CUTS
cv.setNumThreads(1)
CASES=json.loads(Path('code/cases.json').read_text())
def frame(path):
    im=cv.imread(str(path));assert im is not None,path
    h,w=im.shape[:2];gh=min(h,round(w*1600/3840));a=(h-gh)//2
    return cv.resize(im[a:a+gh],(480,200),interpolation=cv.INTER_AREA)
def anchors(im):
    a=[]
    for v in masks(im):
        b=cv.GaussianBlur(v,(11,11),2.1)
        m=cv.moments(b)
        den=m['m00']+1e-8
        a.append((den,m['m10']/den,m['m01']/den,math.sqrt(max(0,(m['mu20']+m['mu02'])/den))))
    return a
def shift(a,b,label,cut):
    # Position measured in width units; include only distinct costume colors with coherent areas.
    if label not in {'FirstStrike','Recovery','Rush','Collision','Clap','Regency','Glance','Burst','Lattice','Inversion','Breakout','Gravity','Collapse','Arrival','Tether','Corridor','Window','Aftershock','Breach','Pressure','Mask','Snarl','Resolve','Strain'}:return np.zeros(2)
    if cut in (5,7,10,11,12,14,21,22,23,24,25,29,30,32,33,36,38,52,55,58,65,66,68):return np.zeros(2)
    pts=[];weights=[]
    for i,(p,q) in enumerate(zip(anchors(a),anchors(b))):
        if min(p[0],q[0])<(34 if i else 63) or min(p[3],q[3])<8:continue
        if abs(math.log(p[3]/q[3]))>.72 or abs(math.log(p[0]/q[0]))>1.54:continue
        d=np.array([p[1]-q[1],p[2]-q[2]])
        if np.linalg.norm(d)>98:continue
        pts.append(d)
        weights.append((min(p[0],q[0])**.23)*(1 if i==0 else .68))
    if not pts:return np.zeros(2)
    if len(pts)>1 and np.linalg.norm(pts[0]-pts[1])>63:return np.zeros(2)
    mean=np.average(pts,weights=weights,axis=0)
    # Limit lens shift so actors, hands, skyline and contact move as one, never screen-warp.
    return np.clip(mean*.67,[-21,-12],[21,12])
def blur(x):
    return cv.GaussianBlur(x,(9,9),1.65)
def board(x):return cv.resize(x,(96,40),interpolation=cv.INTER_AREA).astype('f')[:,:,::-1]/255.
def quantities(x):
    # Color distribution, neutral subject and screen-edge weighting. No exported pixel grid.
    lum=x@np.array([.2126,.7152,.0722],dtype='f')
    return np.percentile(lum,[10,25,45,65,82,93,98]),x.reshape(-1,3).mean(0)
def robust_energy(a,b):
    q,r=a,b
    shade=np.log2((q+.046)/(r+.046))
    return float(np.clip(np.dot(shade,[.06,.12,.24,.22,.18,.13,.05])/.46,-1.7,1.65))
def spatial(a):return cv.resize(a,(12,5),interpolation=cv.INTER_AREA)
def solve_one(sample,lamps,origin,tag):
    # Meter 12x5 large zones plus unordered luminance percentiles. Response at
    # the lamp is locally proportional to in-scene radiance, not screen brightness.
    vals=[];flat=[];colors=[];contrast=[];local=[]
    for f,source,probe,flux,dx in sample:
        x=board(source);b=board(probe)
        if any(dx):
            t=np.eye(2,3,dtype=np.float32);t[:,2]=dx*.2
            x=cv.warpAffine(x,t,(96,40),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_REPLICATE)
        p,cm=quantities(x);q,cl=quantities(b)
        ev=robust_energy(p,q)
        local.append((int(f),ev));flat.append(ev)
        c=np.log2((cm+.055)/(cl+.055));c-=np.dot(c,[.213,.715,.072]);colors.append(c)
        contrast.append(math.log(((p[5]+.06)/(p[1]+.06)))/max(.4,math.log((q[5]+.06)/(q[1]+.06))))
        lin=blur(np.clip(flux[0],0,2.8));parts=np.array([blur(np.clip(v,0,2.8)) for v in flux[1:]])
        if len(parts):
            cmp=parts/(np.maximum(lin,parts.sum(0))+.009)
        else:cmp=np.zeros((0,40,96,3))
        norm=np.clip(.99-.55*b,.22,.98)
        if origin.startswith('AgX'):norm=np.clip(.91-.50*b,.19,.9)
        grad=(.026+b)*(.455*math.log(2.))*norm
        # Luminance rather than skin hue differentiates practicals, fill and rim.
        sx=spatial(blur(x));po=spatial(blur(b));coef=[spatial(grad)]+[spatial(t*grad) for t in cmp]
        ch=np.array([.25,.61,.14]);base=po@ch;truth=sx@ch
        A=np.array([j@ch for j in coef]).reshape(len(coef),-1).T
        r=(truth-base).ravel()
        w=np.ones((5,12));w[1:4,2:10]=1.53;w[[0,-1]]*=.86
        # Do not use differing silhouettes or occlusion edges as a spurious lighting source.
        w*=np.clip(1.1-np.abs(truth-base)*1.47,.18,1.)
        w*=(base>.018)&(base<.925)
        vals.append((A,r,w.ravel()))
    reference=float(np.median(flat));dim=len(lamps)+1
    groups=np.zeros(dim)
    groups[0]=reference*.65
    def fn(z):
        error=0.;g=np.zeros(dim)
        for m,res,w in vals:
            delta=m@z-res
            h=np.sqrt(.067**2+delta*delta)
            error+=float(np.sum(w*h));g+=m.T@(w*delta/h)
        loss=.053*np.sum(z[1:]**2)+.49*(z[0]-reference*.43)**2
        loss+=.52*(z[0]+(np.mean(z[1:]) if len(z)>1 else 0.)*.39-reference)**2
        grad=np.r_[.98*(z[0]-reference*.43),.106*z[1:]]
        grad+=1.04*(z[0]+(np.mean(z[1:]) if len(z)>1 else 0.)*.39-reference)*np.r_[1.,np.full(dim-1,.39/max(1,dim-1))]
        return error/len(vals)+loss,g/len(vals)+grad
    result=minimize(fn,groups,jac=True,method='L-BFGS-B',bounds=[(-1.25,1.25)]+[(-1.85,1.56)]*(dim-1),options=dict(maxiter=64,ftol=1e-10))
    z=result.x;gains={k:round(float(2**(.82*l)),5) for k,l in zip(lamps,z[1:])}
    # Preserve moving light sources. Apply no within-shot correction when it's a flash or strobe.
    values=sorted(local)
    cov={}
    for f,val in values:
        boost=np.clip((val-reference)*.315,-.26,.26) if len(values)>2 and tag not in {5,8,11,16,17,22,24,27,30,33,44,47,48,53,54,56,58,60,61,62} else 0.
        cov[int(f)]=round(float(np.clip(.87*z[0]+boost,-1.24,1.20)),6)
    d=np.median(colors,axis=0)
    t=np.exp2(np.clip(d*1.31,-.38,.38))
    # Small contrast corrections only, centered at photographic mid-grey.
    gamma=np.clip(1+.172*(np.median(contrast)-1),.927,1.077)
    return dict(light_scale=gains,ev=cov,illuminant=np.round(t,5).tolist(),gamma=round(float(gamma),5),
        measured_ev=round(reference,4),loss_before=round(float(fn(np.zeros(dim))[0]),5),loss_after=round(float(fn(z)[0]),5))
def solve(name,source):
    box=CASES[name];src=Path('work/probes')/name
    e=json.loads((src/'measures.json').read_text());groups=e['groups'];res=[]
    for sh in CUTS:
        if sh['start']>box['end'] or sh['end']<box['start'] or (name=='Aftershock' and sh['id']==60):continue
        a,b=max(sh['start'],box['start']),min(sh['end'],box['end'])
        frames=[r['frame'] for r in e['read'] if a<=r['frame']<=b]
        if not frames:continue
        samples=[];dxs=[]
        for f in frames:
            path=src/('flux%04d.npy'%f);flux=np.load(path).astype('f') if path.exists() and groups else np.zeros((1,40,96,3),'f')
            p=source[f-1];q=frame(src/('%04d.png'%f));d=shift(p,q,name,sh['id'])
            samples.append((f,p,q,flux,d));dxs.append(d)
        offset=np.median(dxs,axis=0)
        if len(dxs)>1 and np.max(np.std(dxs,axis=0))>12:offset*=.49
        # The sensor shift operates in units of horizontal sensor width (Blender horizontal fit).
        for i in range(len(samples)):samples[i]=(*samples[i][:4],offset)
        sol=solve_one(samples,groups,e['view'],sh['id'])
        sol.update(cut=sh['id'],first=a,last=b,shift=[round(float(-offset[0]/480.),6),round(float(offset[1]/480.),6)],meters=frames)
        res.append(sol)
    out=Path('critique/Cues')/(name+'.json');out.parent.mkdir(exist_ok=True,parents=True)
    output=dict(take=name,luminaire_groups=groups,units='relative linear power, stops, horizontal gate fraction',cuts=res)
    out.write_text(json.dumps(output,indent=1,ensure_ascii=False))
    print('SOLVED',name,len(res),[list(r['ev'].values())[0] for r in res],flush=True)
if __name__=='__main__':
    t=index('Original')
    for h in sys.argv[1:]:solve(h,t)
