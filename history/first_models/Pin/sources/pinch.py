"""Spatial grip fit at the mask: a pressure arc around the crown and jaw."""
from hand import *
sbase=spider_base();qhead=sbase['Head'][:3,:3]
def Q(p):
    yaw,elev,bank=np.radians(p[3:6]);d=V(np.cos(yaw)*np.cos(elev),np.sin(yaw)*np.cos(elev),np.sin(elev))
    u=rotate(d,-p[5])@norm(Z-d*d[2]);return mat3(u,np.cross(d,u),d)
def decode(p):
    return HEAD+xyz(p[:3]),B@Q(p),p[6:]
def palm_probes():
    # Elliptical cross sections in the local dorsal/index/distal axes.
    probes=[]
    for t,rx,ry in [(-.026,.081,.083),(.025,.078,.094),(.088,.071,.107),(.139,.063,.114),(.180,.053,.110),(.201,.042,.103)]:
        a=np.linspace(0,2*np.pi,22,endpoint=False)
        probes.extend(np.stack([rx*np.cos(a),ry*np.sin(a),t+0*a],axis=1))
    return np.array(probes)*HD.size
PALM=palm_probes()
def sdf_mask(world):
    q=(np.asarray(world)-HEAD)@qhead
    z=q[...,2];height=np.clip((-.018-z)/.119,0.,1.)
    q[...,1]+=.032*height*height;direction=q/V(.106,.122,.140)
    # First-order distance to the oval, including the narrow lower jaw.
    direction[...,0]*=1+.20*height
    d=(np.linalg.norm(direction,axis=-1)-1.)*.122
    return d
def field(world):
    q=(np.asarray(world)-HEAD)@B
    d=sdf_mask(world)
    # Upper chest and neck, with a conservative allowance for suit thickness.
    for pt,r in [((-.148,0,-.014),(.110,.081,.083)),((-.275,0,-.025),(.129,.204,.138)),
                 ((-.408,0,-.007),(.171,.202,.140))]:
        v=np.linalg.norm((q-np.array(pt))/r,axis=-1)
        d=np.minimum(d,(v-1.)*.123)
    return np.minimum(d,q[...,2]+.133)
init=np.r_[[-.251,.173,.140,-6,-6,33],
     [7,25,32,7, 11,24,29,1, 17,34,24,-4, 24,42,25,-5],
     [44,52,62,64,33,14]]
sig=np.r_[[.037,.051,.035,14.,14.,17.],
           np.tile([17.,24.,20.,12.],4),[29.,29.,31.,22.,27.,31.]]
lo=np.r_[[-.338,.068,.037,-31.,-32.,9.],np.tile([-8.,-4.,-3.,-27.],4),[4.,5.,5.,2.,-32.,-42.]]
hi=np.r_[[-.155,.268,.211,20.,20.,73.],np.tile([74.,98.,72.,27.],4),[128.,151.,154.,83.,75.,59.]]
def err(p,view=False):
    w,orient,d=decode(p)
    path,line,r=HD.probes(w,orient,d);palm=w+PALM@orient.T
    pts=np.vstack([palm,line.reshape(-1,3)]);sdf=field(pts)
    contact=sdf[len(palm):].reshape(r.shape)-r
    ps=sdf[:len(palm)]
    helmet=sdf_mask(line.reshape(-1,3)).reshape(r.shape)-r
    min_clear=contact.min(axis=(1,2));end=helmet[:,-1,-1]
    silhouette=uv(2977,path[0]);alt=uv(3074,path[0])
    wside=uv(3025,w);tip=uv(3025,path[4,-1])
    target=np.array([[520.,100.],[585.,57.],[631.,39.],[659.,52.]])
    target2=np.array([[418.,98.],[507.,31.],[556.,29.],[595.,50.]])
    pos=np.stack([path[0,3],path[1,3],path[2,3],path[3,3],path[4,3]])
    spoke=(pos-HEAD)@B
    if view:
        print('p',p.round(4),'w',w.round(3),'side',wside.round(2))
        print('targets',silhouette.round(1),alt.round(1))
        print('thumb',uv(2977,path[4]).round(1),'behind',uv(3025,path[4]).round(1))
        print('clearance',(min_clear*1000).round(2),'tip',(end*1000).round(2),'palm',round(ps.min()*1000,2),'spoke',spoke.round(3))
    score=np.r_[((p-init)/sig)*.68,np.minimum(ps+.0007,0.)/.0016,
        np.minimum(contact+.0008,0.).ravel()/.0016,(min_clear-.0008)/V(.003,.008,.011,.016,.005),
        np.maximum(end-[.002,.010,.013,.023,.007],0.)/V(.007,.016,.023,.026,.009),
        (ps.min()-.002)/.007,(wside-[479,273])/[14,13],(tip-[541,300])/[11,10],
        ((silhouette-target)/np.array([[28,25],[14,13],[15,13],[13,14]])).ravel(),
        ((alt-target2)/np.array([[36,35],[26,21],[29,20],[27,20]])).ravel(),
        (spoke[0]-[.095,.001,.065])/[.020,.023,.031],
        (spoke[4]-[-.091,-.086,.029])/[.022,.021,.041]]
    # Keep adjacent digits from crossing; avoid collapsing gaps or scissoring.
    for i,j in [(0,1),(1,2),(2,3),(0,4),(1,4),(2,4)]:
        a=line[i].reshape(-1,3);b=line[j].reshape(-1,3)
        dist=np.linalg.norm(a[:,None]-b,axis=-1)-r[i].reshape(-1,1)-r[j].reshape(1,-1)
        score=np.r_[score,np.minimum(dist.min(axis=1)+.001,0)/.0025]
    return score
def solve():
    starts=[init,init.copy(),init.copy()]
    starts[1][:6]=[-.253,.142,.112,2.,-1.,57.]
    starts[2][:6]=[-.209,.193,.145,-15.,-13.,49.]
    solutions=[]
    for p in starts:
        a=least_squares(err,p,bounds=(lo,hi),ftol=1.e-6,xtol=1.e-6,max_nfev=90)
        solutions.append(a);print('fit',a.cost,a.nfev,flush=True)
    q=min(solutions,key=lambda a:a.cost)
    err(q.x,True);np.save(ART/'pinch.npy',q.x)
if __name__=='__main__':solve()
