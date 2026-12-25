"""Final pose accents and grounding, before silhouette registration."""
from kinetics import *
import track as tr
tr.CARRIER=np.load(ART/'carrier.npy')
def bias(b,f,h):
    u=b.copy()
    if h:
        amt=.35+.65*smooth(f,2673,2678)
        u[7]-=14*amt;u[8]-=6*amt
        u[3]-=8.1
        u[4]-=3.5*amt
        u[6]-=2.2*amt
        u[0]+=.059;u[2]+=.023
    else:
        swing=smooth(f,2682,2686)*(1.-smooth(f,2689,2693))
        u[4]-=10.2*swing
        u[7]-=7.0*swing
        u[8]+=12.0*swing
        u[0]+=.014*swing;u[2]-=.014*swing
    return u
def balance(f,h,q,prior):
    sk=H if h else S;sc=HS if h else SS
    tx=core(sk,sc,q);shoulders,hips,top,nose,center=anchors(sk,sc,tx)
    strict=[]
    for s in (-1,1):
        a=sfx(s)
        if h or (s>0 and f>=2695):
            foot=ankle(f,s,h)[0]
            strict.append(max(0.,np.linalg.norm(foot-hips[a])-sc*(sk.thigh+sk.calf)+.006)/.00065)
        if s==-1 and (not h or f>=CONTACT):
            wrist,pole=limb_targets(f,h,s)
            strict.append(max(0.,np.linalg.norm(wrist-shoulders[a])-sc*(sk.upper+sk.lower)+.005)/.0007)
        if not h and s>0 and 2685<=f<=2690:
            wrist,pole=limb_targets(f,h,s)
            strict.append(max(0.,np.linalg.norm(wrist-shoulders[a])-sc*(sk.upper+sk.lower)+.028)/.005)
    sig=np.array([.025,.042,.027,1.9,1.8,1.8,1.9,2.,2.,2.])
    return np.r_[strict,(q-prior)/sig]
def enforce(f,h,u):
    fun=lambda q:balance(f,h,q,u)
    if np.max(np.abs(fun(u)))<.025:return u.copy()
    return least_squares(fun,u,max_nfev=13,xtol=1.e-6).x
def base_pose():
    b=np.load(ART/'body.npy');rows=[]
    for j,h in enumerate([False,True]):
        a=[]
        for i,q in enumerate(b[j]):
            p=bias(q,START+i,h);a.append(enforce(START+i,h,p))
        rows.append(a)
    return np.asarray(rows)
if __name__=='__main__':
    b=base_pose();np.save(CACHE/'base.npy',b)
    records=export(b,CACHE);report(records)
