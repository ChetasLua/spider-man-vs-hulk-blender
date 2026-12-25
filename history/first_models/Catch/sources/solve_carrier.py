"""Constrain the powered wrist to a feasible elbow arc while the opposite palm closes."""
import track as tr
from kinetics import *
def error(x,ctx,detail=False):
    f,mid,b0,sh,hh,ph,ps,prev=ctx
    g=R(*x)@b0
    grip,handle,_,_,_=unpack(GRIP)
    wh=mid-g@grip@handle*HS
    ws=mid-g@ORIGIN*GS
    n=g[:,0];es,_=ik_joint(sh,ws,SS*S.upper,SS*S.lower,ws-n*S.lower*SS)
    bend=area_angle(ws-es,n)
    sym=np.linalg.norm(sh-ws)
    err=[*(x/np.array([22,19,21])),*(pixel(f,es)-pixel(f,ps))/31.,max(0.,sym-SS*(S.upper+S.lower)+.009)/.005,
         max(0.,.213-sym)/.018,bend/55,max(0.,bend-43.)/4.]
    bh=0.
    if f>=CONTACT:
        eh,_=ik_joint(hh,wh,HS*H.upper,HS*H.lower,ph)
        bh=area_angle(wh-eh,(g@grip)[:,2])
        err.extend([max(0.,np.linalg.norm(wh-hh)-HS*(H.upper+H.lower)+.015)/.006,max(0.,bh-65.)/7.,bh/69.,
              *((pixel(f,eh)-pixel(f,ph))/41.),
              *((pixel(f,wh)-pixel(f,mid)-V(-32,17))/21.)])
    if prev is not None:
        prior,priorE=prev
        err.extend(((g-prior)/.7).ravel());err.extend((es-sh-priorE)/.133)
    if detail:return g,es-sh,bend,bh
    return np.array(err)
def refine(body):
    result=[];prev=None;tr.CARRIER=None;body=np.asarray(body)
    for j,f in enumerate(range(START,END+1)):
        mid,ws,b0,hw,hb=tr.coupling(f)
        h0=core(H,HS,body[1,j]);s0=core(S,SS,body[0,j])
        sh=anchors(S,SS,s0)[0]['.R'];hh=anchors(H,HS,h0)[0]['.R']
        ph=limb_targets(f,True,-1)[1];ps=unproject(f,*SREACH[j,6:9])
        ctx=(f,mid,b0,sh,hh,ph,ps,prev)
        starts=[np.zeros(3)]
        if prev is not None:
            guess=Rotation.from_matrix(prev[0]@b0.T).as_euler('ZYX',degrees=True)
            starts.append(guess[[0,1,2]])
        if 2675<=f<=2683:starts.extend([[-45,-22,8],[-65,25,-13]])
        opts=[least_squares(error,a,args=(ctx,),max_nfev=17,ftol=1.e-5) for a in starts]
        best=min(opts,key=lambda a:a.cost)
        g,e,bend,bh=error(best.x,ctx,True);prev=(g,e);result.append(g)
        print(f,'angle',np.round(best.x,1),'wrist',round(bend,1),round(bh,1),'cost',round(best.cost,2),flush=True)
    g=np.array(result)
    # Smooth only small local offsets. The contact point is held independently.
    for j in range(1,len(g)-1):
        v=blend(result[j-1],result[j+1],.5)
        g[j]=blend(result[j],v,.24 if START+j not in (2675,2676) else .12)
    tr.CARRIER=g
    np.save(ART/'carrier.npy',g)
    return g
if __name__=='__main__':
    base=np.load(ART/'seed.npy')
    refine(base)
    b=[]
    for h in (False,True):b.append(solvebody(h))
    np.save(ART/'body.npy',np.array(b))
    refine(b);items=export(b,CACHE);report(items)
