"""Two close-range holds solved against a metric signed field of the fitted mask.
There is no footage projected on any object. Higher digits stay in contact with
the temple; the near pad displaces along the brow as pressure eases."""
from tailor import *
from brace import *
from scipy.ndimage import map_coordinates,gaussian_filter
class FormField:
    def __init__(self,part,mat):
        pts=part.world(mat);tri=part.f[:,:3]
        a,b,c=(pts[tri[:,k]] for k in range(3));u=np.cross(b-a,c-a)
        normals=np.zeros_like(pts)
        for k in range(3):np.add.at(normals,tri[:,k],u)
        normals=wind(normals)
        if np.sum((pts-pts.mean(0))*normals)<0:normals*=-1
        self.start=pts.min(0)-.051;self.step=.0048
        dims=np.ceil((pts.max(0)+.051-self.start)/self.step).astype(int)
        grid=np.indices(dims,dtype=float).reshape(3,-1).T*self.step+self.start
        d,i=cKDTree(pts).query(grid,workers=1)
        s=np.sum((grid-pts[i])*normals[i],axis=1)
        val=d*np.sign(s)
        self.sdf=gaussian_filter(val.reshape(dims),.88)
    def query(self,pos):
        x=(pos-self.start)/self.step
        return map_coordinates(self.sdf,x.T,order=1,mode='constant',cval=.068,prefilter=False)
def query(p,q,skull,inspect=False):
    # Keep the cervical mass and near chest clear; the cloth compresses softly.
    d=skull.query(p);D=d.copy()
    for center,r in [((-.148,0,-.014),(.111,.082,.083)),((-.275,0,-.025),(.129,.204,.136)),
                     ((-.408,0,-.007),(.171,.202,.138))]:
        v=np.linalg.norm((q-np.array(center))/r,axis=-1)
        d=np.minimum(d,(v-1.)*.123)
    return np.minimum(d,q[...,2]+.133),D
class Anatomy:
    def __init__(self,t):
        part=Part(S,'Seamless athletic form');v=part.world(t);f=part.f[:,:3]
        a,b,c=[v[f[:,j]] for j in range(3)]
        n=np.cross(b-a,c-a);u=np.zeros_like(v)
        for j in range(3):np.add.at(u,f[:,j],n)
        u=wind(u)
        if np.sum((v-v.mean(0))*u)<0:u*=-1.
        good=(part.v[:,2]>1.148)&(abs(part.v[:,0])<.317)&(v[:,2]>.48)&(v[:,0]>-.24)
        self.pts=v[good];self.normals=u[good]
        self.tree=cKDTree(self.pts)
    def distance(self,v):
        d,j=self.tree.query(v,k=3);delta=np.sum((v[:,None,:]-self.pts[j])*self.normals[j],axis=2)
        weight=1./(.0001+d*d)
        # Deeply occluded rear tris are not pressure candidates.
        return np.where(d[:,0]<.094,np.sum(delta*weight,axis=1)/weight.sum(1),.11)
def fit(f):
    hand=patched(H,1);t=motion()(2977,0);skull=FormField(Part(S,'Mask • form',step=1),t)
    suit=Anatomy(t)
    q=(hand.v-H.origin['Hand.L'])@H.axes['Hand.L']
    selected=(hand.w[:,hand.g.index('Hand.L')]>.28)
    palm=q[selected][::29]*HS
    sigma=np.r_[[.063,.057,.061,16.,20.,24.],np.tile([22.,34.,26.,15.],4),[27.,32.,37.,23.,34.,29.]]
    plan=motion()(f,1)
    base=pressure[0 if f==2977 else 1].copy();base[2]+=.052;base[1]-=.014
    if f==2977:
        idx=np.array([[583,147],[614,69],[649,45],[662,66]])
        target=np.array([[502,274],[593,226],[606,186],[602,143],[566,105],[492,80],[422,101],[405,127]])
        thumb=np.array([[547,295],[617,293],[659,266],[687,255]])
        crown=np.array([[676,66],[633,91],[578,108]])
    else:
        idx=np.array([[459,138],[489,61],[553,34],[584,52]])
        target=np.array([[363,326],[445,273],[460,225],[462,183],[425,140],[344,107],[302,112],[242,136]])
        thumb=np.array([[402,376],[465,372],[507,355],[549,352]])
        crown=np.array([[589,62],[545,92],[501,130]])
    ap=HD.size*np.array([[.04,.088,.057],[.01,.12,.108],[0,.12,.132],[0,.118,.16],[.026,.086,.198],[.034,.018,.20],[.049,-.081,.181],[.006,-.10,.154]])
    def score(par,test=False):
        wrist,A,d=decode(par)
        path,L,r=HD.probes(wrist,A,d);r[0]*=1.124;r[1:4]*=1.033
        v=wrist+palm@A.T
        world=np.vstack([v,L.reshape(-1,3)])
        distance,face=query(world,(world-HEAD)@B,skull)
        body=suit.distance(world)
        pal=distance[:len(v)]
        body_pen=body[len(v):].reshape(r.shape)-r
        pick=path[4,-1];location=V(.199,-.075,.679) if f==2977 else V(.188,-.077,.665)
        cap=distance[len(v):].reshape(r.shape)-r
        helmet=face[len(v):].reshape(r.shape)-r
        tips=helmet[:,-1,-1];press=helmet.min(axis=(1,2))
        m=uv(f,path[[0,4]]);sites=uv(f,wrist+ap@A.T);curve=uv(f,path[1:4,3])
        contact=cap.min(axis=(1,2));knuckle=uv(3025,path[4,-1])
        if test:
            print('p',par.round(2),'w',wrist.round(3),'hM',A.round(2))
            print('targets',m.round().astype(int).tolist(),'sites',sites.round().astype(int).tolist(),'back',curve.round().astype(int).tolist())
            print('min mm',round(pal.min()*1000),np.rint(contact*1000).astype(int),'skull mm',np.rint(press*1e3).astype(int),'tip mm',np.rint(tips*1e3).astype(int))
        err=np.r_[.62*(par-base)/sigma,
            np.minimum(body[:len(v)]+.002,0.)/.0034,
            np.minimum(body_pen+.001,0.).ravel()/.0027,(pick-location)/V(.017,.012,.018),
            np.minimum(pal+.0004,0.)/.0025,(pal.min()-.001)/.006,
            np.minimum(cap+.001,0.).ravel()/.0015,
            (contact-.0008)/V(.003,.004,.006,.011,.004),
            np.maximum(press-[.0006,.004,.012,.028,.007],0.)/V(.003,.005,.01,.014,.007),
            np.maximum(tips-[.004,.006,.018,.046,.014],0.)/V(.006,.011,.018,.026,.016),
            (knuckle-[538,294])/[10,12], (uv(3025,wrist)-[478,278])/[15,12],
            ((m[0]-idx)/np.array([[16,18],[14,12],[14,9],[13,12]])).ravel(),
            ((m[1]-thumb)/np.array([[74,73],[43,47],[28,29],[23,27]])).ravel(),
            ((sites-target)/np.array([49,29,26,28,28,29,38,40])[:,None]).ravel(),
            ((curve-crown)/np.array([30.,37.,53.])[:,None]).ravel()]
        for k,j in [(0,1),(1,2),(2,3),(0,4),(1,4)]:
            a=L[k].reshape(-1,3);b=L[j].reshape(-1,3)
            dist=np.linalg.norm(a[:,None]-b,axis=-1)-r[k].reshape(-1,1)-r[j].reshape(1,-1)
            err=np.r_[err,np.minimum(dist.min(axis=1)+.003,0)/.004]
        return err
    starts=[base,pressure[0 if f==2977 else 1].copy()]
    for tup in [(-.276,.107,.261,8.,-22.,36.),(-.264,.154,.258,14.,-27.,34.),(-.288,.112,.261,6.,-24.,41.)]:
        x=base.copy();x[:6]=tup;starts.append(x)
    upper=hi.copy();upper[:3]=[-.149,.258,.299]
    lower=lo.copy();lower[:3]=[-.37,.059,.065]
    best=None
    for start in starts:
        result=least_squares(score,start,bounds=(lower,upper),max_nfev=110,ftol=1.65e-5,xtol=1.2e-5)
        print(f,'fit',round(result.cost,2),result.nfev,flush=True)
        if best is None or result.cost<best.cost:best=result
    score(best.x,True)
    return best.x
if __name__=='__main__':
    data=np.array([fit(f) for f in (2977,3074)])
    np.save(ART/'pressure.npy',data)
