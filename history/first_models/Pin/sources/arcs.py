"""Nonlinear elbow-pole refinement in metric space for the windup.
Angle parameters move elbows around the exact shoulder–wrist axis. Lengths,
wrist paths, palm actions and all camera transforms remain invariant."""
import perform as perf
from perform import *
perf.ARCS=None
def solve(s):
    a=sfx(s);w=[];p=[];u=[];hand=[];rib=[]
    for i in range(36):
        t,data=perf.giant(i);q=landmarks(H,HS,t)
        w.append(q['wrist'+a]);p.append(q['shoulder'+a]);u.append(q['elbow'+a])
        hand.append(t['Hand'+a][:3,:3]@H.axes['Hand'+a]);rib.append(t['Chest'][:3,:3])
    w,p,u,hand,rib=map(np.array,(w,p,u,hand,rib))
    z=wind(w-p);base=p+z*np.sum(z*(u-p),axis=1,keepdims=True)
    left=u-base;right=np.cross(z,left)
    def elbow(a):return base+left*np.cos(a[:,None])+right*np.sin(a[:,None])
    goal=POLES[:36,:2] if s>0 else POLES[:36,3:5]
    eye,M,lens=CAMERA[62]
    offsets=np.array([[480+x['x'],201+x['y']] for x in TRACK[:36]])
    scales=np.array([x['scale'] for x in TRACK[:36]])[:,None]*lens*960/36.
    angles=np.array([x['angle'] for x in TRACK[:36]]);c=np.cos(angles);d=np.sin(angles)
    def project(q):
        v=(q-eye)@M;r=v[:,:2]*[1.,-1.]*(scales/-v[:,2,None])
        return offsets+np.stack([c*r[:,0]-d*r[:,1],d*r[:,0]+c*r[:,1]],axis=1)
    sigma=np.tile([15.,10.],(36,1));sigma[5:11]*=1.63
    if s<0:sigma[1:6]*=1.38
    # Render plane and slab clearances. Keep each elbow outside the line of
    # the trunk; allow brief foreshortening through the high-speed windup.
    def metric(a,inspect=False):
        e=elbow(a);pr=project(e)
        up=wind(e-p);d=wind(w-e);v=s*wind(np.cross(d,up))
        fore=np.sum(d*hand[:,:,2],axis=1)
        flap=np.sum(v*hand[:,:,0],axis=1);outside=s*np.sum((e-p)*rib[:,:,0],axis=1)
        speed=np.diff(e,axis=0);accel=np.diff(speed,axis=0)
        close=np.linalg.norm(e-V(.025,.0,.62),axis=1)
        if inspect:
            print('S',s,'angle',np.round(np.degrees(a)).astype(int).tolist(),'max bend',round(np.degrees(np.arccos(np.clip(fore.min(),-1.,1.))),2))
            print('visible error',np.percentile(np.linalg.norm(pr-goal,axis=1),[10,50,90,100]).round(1),
                  'wrist roll',np.percentile(flap,[0,25,75]).round(1),'max speed',np.linalg.norm(speed,axis=1).max().round(3))
        return np.r_[((pr-goal)/sigma).ravel(),(speed/.372).ravel(),(accel/.122).ravel(),
                     np.diff(up,axis=0).ravel()/.422,np.diff(d,axis=0).ravel()/.446,
                     np.minimum(outside+.057,0.)/.061,np.minimum(fore-.437,0.)/.061,np.minimum(flap+.605,0.)/.159,
                     np.minimum(close-.379,0.)/.039,np.minimum(e[:,2]-.393,0.)/.038,
                     np.diff(v,axis=0).ravel()/.42,np.diff(v,n=2,axis=0).ravel()/.40,
                     np.sin(a*.5)*.38,a[-4:]/V(.54,.36,.22,.12)]
    n=np.zeros(36);trials=[n,n.copy(),n.copy()]
    trials[1][:6]=np.radians([20,50,40,-22,-5,-17])*(1 if s>0 else -1)
    trials[2][:8]=np.radians([-10,-110,-80,-35,0,48,20,14])
    sol=[]
    for a in trials:
        result=least_squares(metric,a,ftol=2.e-5,max_nfev=50)
        sol.append(result)
    best=min(sol,key=lambda x:x.cost);metric(n,1);metric(best.x,1)
    return np.degrees(best.x)
if __name__=='__main__':np.save(ART/'arcs.npy',np.array([solve(s) for s in (-1,1)]))
