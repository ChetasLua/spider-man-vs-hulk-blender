"""After the upper cover, Spider-Man's nearer hand slides below the thumb.
Solve the second brace while avoiding the jaw, the upper chest and the palm."""
from brace import *
G=np.load(ART/'gloves.npy')
sh0=landmarks(S,SS,spider_base())['shoulder.L']
pad=soft_probes(1)
def hinge(p):
    q,A,ctrl=redpose(p[:28],1)
    sh=sh0+p[28:31];pole=V(-.173,-.331,.535)
    el,w=ik(sh,q,S.upper*SS,S.lower*SS,pole)
    return q,A,ctrl,sh,el
def metric(p,test=False):
    q,A,c,sh,el=hinge(p)
    t,f,r=SL.probes(q,A,c)
    palm=q+pad@A.T
    points=np.vstack([palm,f.reshape(-1,3)])
    d=giant_field(points);h=field(points);T=np.linspace(0.,1.,12)
    fore=el+T[:,None]*(q-el);upper=el+T[:,None]*(sh-el)
    armD=field(fore)-np.linspace(.051,.037,12);armH=giant_field(fore)-np.linspace(.051,.037,12)
    clear=d[len(palm):].reshape(r.shape)-r
    neck=h[len(palm):].reshape(r.shape)-r
    gap=clear.min(axis=(1,2))
    bend=np.degrees(np.arccos(np.clip(A[:,2]@norm(q-el),-1.,1.)))
    marks=np.vstack([t[0,0],t[2,0],t[3,0],t[0,-1],q,el,sh])
    view=uv(3025,marks);over=uv(3012,marks)
    goal=np.array([[522,268],[520,273],[518,275],[537,279],[495,283],[442,313],[510,314]])
    alt=np.array([[706,335],[671,328],[650,336],[703,326]])
    if test:
        print('p',p.round(3),'wrist',q.round(3),'elbow',el.round(3),'bend',round(bend,1))
        print('side',np.round(view).astype(int).tolist(),'macro',np.round(over).astype(int).tolist())
        print('clearance',gap.round(4),'palm',d[:len(palm)].min().round(4),'neck',neck.min().round(4),'fore',armD.min().round(4))
    a=np.r_[[ -.220,-.175,.150,40.,1.,5.],fingers(.35,1.1),[.011,.00,.00]]
    dev=np.r_[[.049,.057,.046,36.,34.,41.],np.tile([22.,30.,25.,7.],4),[29.,38.,36.,24.,26.,26.],[.029,.025,.024]]
    out=np.r_[(p-a)/dev,
        np.minimum(armD-.001,0.)/.004,np.minimum(armH-.0005,0.)/.0025,
        np.minimum(clear+.0001,0.).ravel()/.0009,np.minimum(neck-.0006,0.).ravel()/.0012,
        np.minimum(d[:len(palm)]-.0002,0.)/.0015,np.minimum(h[:len(palm)]-.0002,0.)/.0013,
        (d[:len(palm)].min()-.003)/.013,(gap-.001)/V(.004,.004,.005,.007,.012),
        ((view-goal)/np.array([9,9,10,11,8,5,12])[:,None]).ravel(),
        ((over[:4]-alt)/39.).ravel(),max(0.,bend-55.)/4.,bend/81.,
        max(0.,.117-np.linalg.norm(q-sh))/.009]
    for j,k in [(0,1),(1,2),(2,3),(0,4),(1,4)]:
        a=f[j].reshape(-1,3);b=f[k].reshape(-1,3)
        D=np.linalg.norm(a[:,None]-b,axis=-1)-r[j].reshape(-1,1)-r[k].reshape(1,-1)
        out=np.r_[out,np.minimum(D.min(axis=1)+.0003,0.)/.00145]
    return out
if __name__=='__main__':
    calibrate(.40)
    best=None
    low=np.r_[[-.38,-.255,.069,-55.,-89.,-117.],np.tile([-9.,-3.,-1.,-18.],4),[9.,13.,17.,0.,-42.,-59.],[-.025,-.044,-.038]]
    high=np.r_[[-.14,-.02,.259,109.,61.,99.],np.tile([85.,101.,82.,19.],4),[113.,130.,137.,74.,68.,44.],[.064,.044,.048]]
    for trial in [[-.187,-.188,.164,40.,4.,5.],[-.215,-.184,.118,66.,5.,4.],[-.236,-.119,.118,48.,-23.,-8.],[-.226,-.134,.162,39.,-11.,12.],[-.24,-.166,.151,32.,-11.,-38.]]:
        start=np.r_[trial,fingers(.39,1.8),[.022,0.,-.01]]
        res=least_squares(metric,start,bounds=(low,high),max_nfev=85,ftol=2.e-5,xtol=2.e-5)
        print('score',res.cost,flush=True)
        if best is None or res.cost<best.cost:best=res;metric(best.x,True);np.save(ART/'lower.npy',best.x)
