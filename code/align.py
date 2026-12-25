"""Invisible rehearsal only: find a small, smooth set of camera adjustments from
the *previous* render. Outputs three dimensionless lens controls per knot. Neither
source footage nor images nor a displacement field are read by the final render."""
from measure import *
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter1d
A=index('Original');B=index('Performance')
width,height=132,55
cv.setNumThreads(1)
v,u=np.mgrid[-.5:.5:55j,-.5:.5:132j]
mask=(.256+.744*np.exp(-2.1*u*u-2.36*v*v)).astype('f')
def plane(a,sig):
    z=cv.resize(a,(width,height),interpolation=cv.INTER_AREA).astype('f')
    y=z@np.array([.114,.587,.299],dtype='f')
    # Keep primary costume colours invariant to changes in exposure
    r=np.clip(.56*(z[:,:,2]-z[:,:,0])+.31*(z[:,:,2]-z[:,:,1]),-42,91)
    chrom=np.clip(z[:,:,1]-.5*(z[:,:,0]+z[:,:,2]),-28,42)
    y=np.minimum(209,y)
    g=cv.GaussianBlur(y,(0,0),5.1)
    fields=np.stack((.93*(y-y.mean())+.53*(y-g),r*.748+chrom*.656),axis=-1)
    return cv.GaussianBlur(fields,(0,0),sig)
def estimate(reference,previous,widen=False):
    fits=[];base=np.zeros(3);out=base.copy()
    for sig in (2.41,.96):
        x=plane(reference,sig);p=plane(previous,sig)
        def err(v):
            # Translate in width fractions. Focal ratio about the entrance pupil.
            a,b,g=v;f=1.+g*.015625
            m=np.float32([[f,0,width*(1-f)*.5+a],[0,f,height*(1-f)*.5+b]])
            y=cv.warpAffine(p,m,(width,height),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
            delta=y-x
            return float(np.mean(mask*np.sqrt(delta[:,:,0]**2+delta[:,:,1]**2+38.)))+.017*a*a+.024*b*b+.024*g*g
        cost=err(base)
        q=minimize(err,out,method='Powell',bounds=[(-9,9),(-5,5),(-6,8)],options={'maxiter':4,'xtol':.155,'ftol':.00046})
        if q.fun<cost:out=q.x
        delta=cost-err(out)
        fits.append((float(cost),float(delta)))
    return np.r_[out,[fits[-1][0],fits[-1][1]]]
def run(c):
    a,b,h=c['start'],c['end'],c['hero']
    steps=sorted(set(range(a,b+1,4))|{a,b,h})
    mat=np.vstack([estimate(A[n-1],B[n-1]) for n in steps])
    vote=mat[:,-1]/np.maximum(5,mat[:,-2])
    weights=np.clip((vote-.007)/.11,0,1)**.5
    mean=np.median(mat[:,:3]*weights[:,None],axis=0)
    good=np.mean(weights)
    smooth=gaussian_filter1d(mat[:,:3]*weights[:,None],1.56,axis=0,mode='nearest')
    move=smooth*.653+mean*.347
    move*=.84
    xx=np.c_[np.array(steps),move[:,0]/width,move[:,1]/width,1.+move[:,2]*.015625]
    result=dict(id=c['id'],mean_gain=round(float(np.mean(vote)),4),support=round(float(good),3),track=xx.round(6).tolist())
    return result
if __name__=='__main__':
    result={}
    for r in ThreadPoolExecutor(9).map(run,CUTS):
        result[r['id']]=r
        print(r['id'],r['mean_gain'],r['support'],r['track'][len(r['track'])//2],flush=True)
    Path('analysis/Lens_knots.json').write_text(json.dumps(result,indent=1))
