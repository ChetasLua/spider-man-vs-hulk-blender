"""Fit each red glove against the opposite surfaces of the green hand.
Three discrete contact charts: crown, outside grip, and the thumb under the chin.
"""
from pinch import *
import sys
from tailor import patched
hp=np.load(ART/'pinch.npy')
hw,hM,hcontrols=decode(hp)
hpath,_,_=HD.probes(hw,hM,hcontrols)
pressure=np.load(ART/'pressure.npy') if (ART/'pressure.npy').exists() else np.array([hp,hp])
hw,hM,hcontrols=decode(pressure[0])
hpath,_,_=HD.probes(hw,hM,hcontrols)
def grasp(u):
    v=pressure[0]+u*(pressure[1]-pressure[0])
    return decode(v)
def calibrate(u):
    global hw,hM,hcontrols,hpath,places,shell,search
    hw,hM,hcontrols=grasp(u)
    hpath,_,_=HD.probes(hw,hM,hcontrols)
    hand=patched(H,1);s=giant_base();root=landmarks(H,HS,s)['shoulder.L']
    pole=.5*(root+hw)+rotate(hw-root,64)@V(0,-.1,-.45)
    armature(s,H,HS,1,root,hw,pole,hM,hcontrols)
    places=hand.world(s);faces=hand.f[:,:3]
    a,b,c=(places[faces[:,k]] for k in range(3));v=np.cross(b-a,c-a)
    shell=np.zeros_like(places)
    for k in range(3):np.add.at(shell,faces[:,k],v)
    shell=wind(shell)
    if np.sum((places-places.mean(0))*shell)<0:shell*=-1
    search=cKDTree(places)
def giant_field(world):
    pts=np.asarray(world)
    d,j=search.query(pts,k=4)
    q=np.sum((pts[:,None,:]-places[j])*shell[j],axis=-1);w=1./(d*d+.00001)
    return np.sum(q*w,axis=1)/w.sum(1)
def base_giant_field(world):
    q=np.asarray(world)
    v=(q-hw)@hM/HD.size
    z=v[:,2]
    angle=np.arctan2(v[:,1],v[:,0])
    zseq=[-.1,-.031,.025,.080,.142,.169,.206,.226]
    rx=np.interp(z,zseq,[.081,.08,.078,.073,.063,.058,.043,.024])
    ry=np.interp(z,zseq,[.093,.084,.092,.107,.115,.115,.101,.068])
    radial=(np.power(np.abs(v[:,0]/rx),2.33)+np.power(np.abs(v[:,1]/ry),2.33))**(1/2.33)
    d=(radial-1.)*np.hypot(rx*np.cos(angle),ry*np.sin(angle))
    dz=z-.225
    palm=(np.linalg.norm(np.maximum(np.stack([d,dz],axis=1),0.),axis=1)+np.minimum(np.maximum(d,dz),0.))*HD.size
    a=hpath[:,:-1].reshape(-1,3);b=hpath[:,1:].reshape(-1,3);d=b-a
    t=np.einsum('nmd,md->nm',q[:,None,:]-a,d)/np.sum(d*d,axis=1);t=t.clip(0,1)
    u=(q[:,None,:]-a)-t[:,:,None]*d
    r=HD.size*np.repeat(RADII,3)*(1.-.041*(t+np.tile(np.arange(3),5)))
    distances=np.linalg.norm(u,axis=2)-r
    return np.minimum(palm,distances.min(axis=1))
def redpose(p,s,w=None,m=None,head=HEAD):
    if w is None:w=hw
    if m is None:m=hM
    az,elev=np.radians(p[3:5]);co,si=np.cos(az),np.sin(az)
    if s==-1:
        center=w+m@p[:3]*HS
        d=norm(V(np.tan(elev),co,si));A=m@frame_u(d,rotate(d,p[5])@X,-1)
    else:
        center=head+xyz(p[:3]);d=norm(V(co,si,np.tan(elev)));A=B@frame_u(d,rotate(d,p[5])@Z,1)
    return center,A,p[6:]
def soft_probes(s):
    q=PALM.reshape(6,-1,3);return q[:,::3].reshape(-1,3)*SL.size/HD.size
def obs(s,f):
    if s<0:
        if f==2977:
            init=np.r_[[.104,-.063,.054,28.,2.,7.],fingers(.285,1.6)]
            points=np.array([[258,188],[349,110],[412,124],[359,98],[393,143],[337,108],[371,157],[318,124],[352,176],[301,150],[376,93]])
        else:
            init=np.r_[[.104,-.065,.158,32.,-6.,5.],fingers(.26,1.3)]
            points=np.array([[188,135],[317,52],[395,73],[316,43],[379,97],[287,61],[358,117],[263,74],[337,127],[237,94],[315,54]])
    else:
        if f==2977:
            init=np.r_[[-.177,-.082,.228,5.,12.,8.],fingers(.68,1.3)]
            points=np.array([[615,336],[657,281],[639,236],[687,251],[654,236],[660,238],[651,225],[651,239],[633,235],[636,255],[610,262]])
        else:
            init=np.r_[[-.204,-.093,.211,13.,3.,6.],fingers(.72,1.3)]
            points=np.array([[519,422],[543,365],[537,334],[557,342],[518,337],[544,329],[506,338],[524,327],[486,348],[497,344],[573,324]])
    return init,points
def elbow_pole(s):
    return V(-.238,-.414,.455) if s>0 else V(-.237,.432,.507)
def fit(s,f):
    calibrate(0 if f==2977 else 1.)
    digit=SR if s<0 else SL
    base,points=obs(s,f)
    trunk=landmarks(S,SS,sbase)
    root=trunk['shoulder'+sfx(s)];pole=elbow_pole(s);palm=soft_probes(s)
    sd=np.r_[[.036,.044,.042,23.,20.,24.],np.tile([21.,22.,20.,7.],4),[19.,19.,19.,18.,19.,20.]]
    low=np.r_[np.array([.03,-.142,-.048,-21,-54,-48] if s<0 else [-.284,-.135,.186,-15,-50,-42.]),
              np.tile([-9.,-3.,-1.,-18.],4),[9.,13.,17.,0.,-42.,-59.]]
    high=np.r_[np.array([.152,.063,.228,99.,49.,75] if s<0 else [-.125,-.012,.265,88.,52.,99.]),
               np.tile([85.,101.,82.,19.],4),[113.,130.,137.,74.,68.,44.]]
    def cost(p,test=False):
        w,A,ctrl=redpose(p,s);path,line,r=digit.probes(w,A,ctrl);v=w+palm@A.T
        samples=np.vstack([v,line.reshape(-1,3)])
        hand=giant_field(samples)
        shell=field(samples)
        pair=hand[len(v):].reshape(r.shape)-r
        cap=shell[len(v):].reshape(r.shape)-r
        minima=pair.min(axis=(1,2));end=pair[:,-1,-1]
        dp=hand[:len(v)];eye=shell[:len(v)]
        marks=np.vstack([w,path[:4,1].mean(0),path[:4,:2].reshape(-1,3),path[4,-1]])
        # Match the outer knuckles and distal pads of all four long fingers.
        marks[1]=path[0,0];marks[2:10]=path[:4,[3,1]].reshape(-1,3)
        pixel=uv(f,marks);side=uv(3025,marks)
        elbow,endpos=ik(root,w,S.upper*SS,S.lower*SS,pole)
        bend=np.degrees(np.arccos(np.clip(A[:,2]@norm(endpos-elbow),-1.,1.)))
        tipdata=path[-1,-1]
        if test:
            print('brace',s,f,'parameters',p.round(3),'wrist',w.round(3),'elbow',elbow.round(3),'bend',round(bend,1))
            print('pixels',np.rint(pixel).astype(int).tolist(),'side',side[[0,1,4,6,10]].round(1).tolist())
            print('clear mm',np.round(minima*1000,1),'palm/mm',round(dp.min()*1000,1),'mask/mm',round(min(cap.min(),eye.min())*1000,1))
        scales=np.array([15.,18.,16.,18.,12.,19.,12.,19.,15.,20.,35.])*(1.31 if f==3074 else 1.)
        target=[504.,251.] if s<0 else [496.,278.]
        strength=[10.,9.] if s<0 else [11.,10.]
        clearance=(minima-.0009)/np.array([.004,.003,.004,.005,.012])
        if s>0:clearance*=.76
        err=np.r_[.65*(p-base)/sd,
           np.minimum(pair+.0001,0.).ravel()/.00087,np.minimum(cap-.0006,0.).ravel()/.001,
           np.minimum(dp+.0003,0.)/.0009,np.minimum(eye-.0001,0.)/.0012,
           clearance,(dp.min()-.002)/.005, np.maximum(end-.011,0.)/.018,
           ((pixel-points)/scales[:,None]).ravel(),(side[0]-target)/strength,
           max(0.,bend-59.)/4.,bend/99.,max(0.,.096-np.linalg.norm(w-root))/.002,
           max(0.,np.linalg.norm(w-root)-.583)/.002]
        if s>0:
            # Capture the top strap of the thumb. A lower-height minimum puts
            # the red fingers *under* the thumb and hides the visible action.
            ext=(path[:4,0]-HEAD)@N
            bend0=ctrl[:16].reshape(4,4)[:,0]
            err=np.r_[err,np.minimum(ext-.164,0.)/.005,
                    np.minimum(bend0-[54.,59.,57.,54.],0.)/8.,
                    ((pixel[1]-[660,278])/[19,18] if f==2977 else (pixel[1]-[534,371])/[20,17])]
        for k,j in [(0,1),(1,2),(2,3),(0,4),(1,4)]:
            a=line[k].reshape(-1,3);b=line[j].reshape(-1,3)
            D=np.linalg.norm(a[:,None]-b,axis=-1)-r[k].reshape(-1,1)-r[j].reshape(1,-1)
            err=np.r_[err,np.minimum(D.min(axis=1)+.0006,0.)/.0012]
        return err
    starts=[base]
    b=base.copy();b[3:6]+=[16,11,8];b[:3]+=[.009,.01,.015];starts.append(b)
    if s>0:
        for start in [[-.193,-.118,.226,7.,-4.,-6.],[-.185,-.083,.239,15.,-4.,21.],[-.225,-.084,.212,5.,11.,11.],[-.225,-.125,.206,18.,-1.,8.]]:
            starts.append(np.r_[start,fingers(.42,1.)])
    solutions=[]
    for b in starts:
        result=least_squares(cost,b,bounds=(low,high),max_nfev=68,ftol=4.e-5,xtol=2.e-5)
        solutions.append(result);print('fit',s,f,round(result.cost,2),result.nfev,flush=True)
    winner=min(solutions,key=lambda a:a.cost)
    cost(winner.x,True)
    return winner.x
if __name__=='__main__':
    if '--left' in sys.argv:
        batch=np.load(ART/'gloves.npy')
        batch[1]=np.array([fit(1,f) for f in [2977,3074]])
    else:batch=np.array([[fit(s,f) for f in [2977,3074]] for s in (-1,1)])
    np.save(ART/'gloves.npy',batch)
