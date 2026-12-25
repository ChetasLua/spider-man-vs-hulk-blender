"""Lock the approved hero pose and register the unpowered hand on the giant's wrist."""
from contours import *
def restage():
    base=base_pose()
    changes=np.load(ART/'contours.npy')
    marks=keys([(67,.91,.93),(72,.93,.94),(74,.91,.86),(76,.55,.76),(78,.76,.73),
                (81,.83,.70),(84,.65,.49),(87,.35,.19),(89,.41,.28),(92,.83,.56),
                (95,.82,.74),(99,.86,.71),(101,.89,.66)])
    data=base.copy();BRACE[:]=0
    for j,h in enumerate([False,True]):
        for i,f in enumerate(range(START,END+1)):
            sig=sigma_for(f,h)
            change=np.clip(changes[j,i]*marks[i,j],-sig*1.65,sig*1.65)
            dynamic(f,h,change)
            u=base[j,i]+change[:10]
            if not h:
                # Transfer the shoulder towards the anchor on the second effort.
                u[1]+=.086*smooth(f,2683.,2686.)*(1.-smooth(f,2689.,2693.))
            data[j,i]=enforce(f,h,u)
    return data
class HandSurface:
    """Rigid and weighted skin samples near one hand, downsampled for the solver."""
    def __init__(self,sk,name):
        pack=np.load(OUT/(sk.hero+'.npz'));parts=json.loads(str(pack['manifest']))
        index=next(i for i,q in enumerate(parts) if q['name']==name)
        v=pack[f'{index}_vertices'];w=pack[f'{index}_weights'].astype('f')/128
        step=2 if sk.h else 6
        ids=[list(sk.bones).index(g) for g in parts[index]['groups']]
        self.v=np.column_stack([v[::step],np.ones(len(v[::step]))])
        self.w=w[::step];self.ids=ids
    def pose(self,m,scale):
        m=m[self.ids,:3,:]
        return np.einsum('ij,jkl,il->ik',self.w,m,self.v,optimize=True)*scale
def brace(data):
    a=HandSurface(H,'Sculpted hand.R');b=HandSurface(S,'Glove.L')
    for f in range(2685,2692):
        i=f-START;gh,dm=encode(f,True,data[1,i]);hw=np.array(gh['world']['wrist.R'])
        point=hw+V(np.interp(f,[2685,2686,2687,2689,2691],[-.045,.012,.036,.060,.066]),-.264,
                    np.interp(f,[2685,2686,2688,2691],[-.106,-.11,-.108,-.134]))
        surface=cKDTree(a.pose(dm,HS))
        def eval_distance(y):
            BRACE[i,:3]=point+V(0,y-point[1]+hw[1],0)
            BRACE[i,3]=1.
            meta,m=encode(f,False,data[0,i])
            v=b.pose(m,SS);d=surface.query(v)[0]
            return d.min(),meta['checks']['wrist_bend.L'],meta['checks']['hand_err.L']
        best=None
        for y in np.arange(-.351,-.101,.004):
            dist,bend,gap=eval_distance(y)
            if best is None or dist<best[0]:
                best=(dist,y,bend,gap)
            if dist<.0017:break
        d,y,bend,gap=best
        if d<.0055:
            old=best
            for y1 in np.arange(y-.007,y+.001,.00065):
                d1,b1,g1=eval_distance(y1)
                if d1<.0028:
                    best=(d1,y1,b1,g1);break
        d,y,bend,gap=best
        eval_distance(y)
        strength={2685:.255,2686:.82,2687:1.,2688:1.,2689:1.,2690:.87,2691:.342}[f]
        BRACE[i,3]=strength
        meta,m=encode(f,False,data[0,i]);v=b.pose(m,SS);distance=surface.query(v)[0].min()
        print('BRACE',f,'target',np.round(BRACE[i],4),'predicted mm',round(distance*1000,2),
               'bend',round(meta['checks']['wrist_bend.L'],2),'reach',round(gap,4),flush=True)
def restore():
    pose=np.load(ART/'directed.npz')
    ADJUST[:]=pose['offsets'];BRACE[:]=pose['brace']
    return pose['body']
if __name__=='__main__':
    dest=ART if '--apply' in sys.argv else CACHE
    if '--recover' in sys.argv:data=restore()
    else:
        data=restage()
        if '--nobrace' not in sys.argv:brace(data)
    np.savez(dest/'directed.npz',offsets=ADJUST,body=data,brace=BRACE)
    results=export(data,dest);report(results)
    if '--check' in sys.argv:overlap(np.load(dest/'motions.npy').astype('f'),folder=dest)
