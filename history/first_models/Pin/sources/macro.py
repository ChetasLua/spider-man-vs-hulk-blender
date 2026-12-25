"""Fit the two closeups by physical sensor, projection and supplied visual anchors."""
from skin import *
from brace import *
def eye_basis(p):
    cx,cy,alpha,d,lens,ax,ay=p
    M=rotate(X,ax)@rotate(Y,ay)@mat3(-Y,T,N)@R(alpha)
    scale=d/(lens*960/36.)
    eye=HEAD+M@V((480-cx)*scale,(cy-201)*scale,d)
    return eye,M,lens
def pix(cam,v):
    eye,M,lens=cam;d=(v-eye)@M
    return V(480,201)+d[...,:2]*[1.,-1.]*(lens*960./36.)/(-d[...,2:])
def fitcam(f):
    # Independent right-hand grip and contact charts are soft guides, not
    # tracked facial points. Three independent weights keep the pose spatial.
    shot=63 if f==2977 else 65
    xi=0 if shot==63 else 1
    pose=motion();t=pose(f,0);a=pose(f,1)
    mask=Part(S,'Mask • form',step=26).world(t)
    eye=Part(S,'Eyes • deep rolled bezel',step=3)
    lens=eye.world(t)
    right=lens[eye.v[:,0]<0];left=lens[eye.v[:,0]>0]
    crown=Part(H,'Hair • curls',step=180).world(a)
    brow=Part(H,'Face • knitted brow and heavy jaw',step=390).world(a)
    silhouette=np.vstack([crown,brow])
    n=np.load(ART/'gloves.npy')[0,xi]
    path=SR.pose({},*redpose(n,-1));r=np.vstack([path[0,3],path[2,3],path[3,3]])
    if f==2977:
        start=V(664,153,29.,1.62,52.,-11.,13.)
        want=np.array([[632,101],[720,149],[790,60],[784,254],[685,120],[774,186]])
        guide=np.array([[537,127],[584,64],[638,36],[663,47],[411,119],[361,161],[339,179]])
    else:
        start=V(531,202,22.,1.436,58.,-13.5,10.2)
        want=np.array([[497,158],[603,207],[686,80],[687,328],[541,167],[665,246]])
        guide=np.array([[412,156],[472,61],[546,36],[594,46],[392,73],[354,105],[321,121]])
    def cost(p,echo=False):
        cam=eye_basis(p);m=pix(cam,mask);er=pix(cam,right);el=pix(cam,left)
        pts=pix(cam,np.vstack([hpath[0],r]));off=pix(cam,silhouette)
        corners=np.array([[m[:,0].max(),m[:,1].min()],m.max(axis=0)])
        marks=np.vstack([er.mean(0),el.mean(0),corners,el.min(axis=0),el.max(axis=0)])
        # Frustum exclusion for the giant's head. Soft barrier allows the
        # backdrop, but never a hair mass, to enter the closeup.
        miss=np.max(np.stack([-off[:,0],-off[:,1],off[:,0]-960.,off[:,1]-402.]),axis=0)
        if echo:
            print(f,p.round(3),'marks',marks.round().astype(int).tolist(),'guides',pts.round().astype(int).tolist(),'clear',round(miss.min()))
        sigma=np.array([[11,10],[5,5],[9,12],[14,14],[9,9],[10,8]])
        return np.r_[((marks-want)/sigma).ravel(),(p-start)/V(22,17,5.5,.152,2.6,8.,7.),
                     ((pts-guide)/np.array([40,38,29,36,40,41,42])[:,None]).ravel(),
                     np.minimum(miss-18.,0)/8.]
    trials=[]
    for a,b in [(0.,0.),(-12.,6.),(6.,9.),(-4.,-5.)]:
        trial=start.copy();trial[-2:]+=[a,b]
        res=least_squares(cost,trial,ftol=1.e-5,max_nfev=57)
        trials.append(res)
    best=min(trials,key=lambda x:x.cost);cost(best.x,True)
    return best.x
if __name__=='__main__':
    a=[fitcam(f) for f in [2977,3074]]
    (CACHE/'macro.json').write_text(json.dumps([p.tolist() for p in a],indent=2))
