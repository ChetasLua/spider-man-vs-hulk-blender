"""Close-range skin weighting and rest corrections for the hand insert.

The generic action-double glove uses a nearest-digit field. Opposition makes that
partition visible at the thenar eminence; reweight the four hands in the mesh's
edge graph and soften the prominent tendons in rest space. Keep all FK controls.
"""
from skin import *
from hand import *
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
def topology(f,v):
    f=f.astype(int);a=f.ravel();b=np.roll(f,1,axis=1).ravel();e=np.vstack([a,b]).T
    e=np.unique(np.sort(e,axis=1),axis=0);a,b=e.T
    x,y=np.r_[a,b],np.r_[b,a]
    weights=np.ones(len(x),float)
    return csr_matrix((weights/np.bincount(x,weights,minlength=len(v))[x],(x,y)),shape=(len(v),len(v))),e
def tick(w):
    d=w.clip(0,1);d[d<.0015]=0.;d/=d.sum(1)[:,None]
    q=np.rint(d*256.).astype('i');q[np.arange(len(q)),q.argmax(1)]+=256-q.sum(1)
    assert q.min()>=0
    return q.astype(np.uint16)
def hand_patch(sk,s,show=False):
    a=sfx(s);name=('Sculpted hand' if sk.h else 'Glove')+a
    part=Part(sk,name);v=part.v.copy();w=part.w.copy();L,edges=topology(part.f,v)
    key='Hand'+a;h=sk.origin[key];B=sk.axes[key]
    q=(v-h)@B/sk.hand_scale;u,z,d=q.T # dorsal / radial / distal
    # The opposition flexor originates inside the palm. The thumb skin should
    # inherit it only on the exposed radial side, not on top of the index tendon.
    thumb=[part.g.index(fingerkey(s,4,i)) for i in range(3)]
    gate=ramp(z+.19*(-u-.031),.081,.147)*ramp(.026-u,-.012,.064)
    keep=w[:,thumb].sum(1)*(1.-gate)
    w[:,thumb]*=gate[:,None];w[:,part.g.index(key)]+=keep
    x=w.copy()
    near=(1-ramp(d,.196,.256))*ramp(z,.034,.083)
    proximal=ramp(d,.126,.189)*(1-ramp(d,.205,.255))
    for j in range(30):
        heat=.64*(L@x-x)
        if j<3:x+=heat
        else:x+=heat*np.maximum(near,proximal*(j<=15))[:,None]
    w=tick(x)/256.
    if sk.h:
        # Lower the sharp guide tendons on the hand double. Blend additional
        # extensor mass into the centre of the hand and metacarpal heads.
        soft=ramp(u,.018,.050)*ramp(d,.016,.073)*(1-ramp(d,.175,.219))
        x=q.copy()
        for j in range(26):x+=.77*(L@x-x)
        q+=(x-q)*soft[:,None]*.92
        u,z,d=q.T
        foot=ramp(d,-.056,.028)*(1.-ramp(d,.145,.215))
        heel=ramp(d,-.015,.056)*(1.-ramp(d,.134,.232))
        q[:,0]=u*(1.+.097*foot)+.0078*heel*np.exp(-((z-.039)/.076)**2)
        q[:,1]=z*(1.+.053*foot)+.0129*heel*ramp(z,.011,.099)
        for j in range(4):
            y0=(1.5-j)*.0602/sk.hand_scale
            rise=[.197,.208,.204,.181][j];dev=(1.5-j)*.058
            local_z=d-rise;xc=-.065*local_z;yc=y0+dev*local_z
            radial=np.hypot(u-xc,z-yc)
            zone=(1-ramp(radial,.024,.034))*ramp(local_z,-.028,.057)*(1-.24*ramp(local_z,.103,.212))
            # Much of the hand silhouette lies on the bent index finger.
            spread=.275 if j==0 else .056
            q[:,0]+=(u-xc)*zone*spread
            q[:,1]+=(z-yc)*zone*spread*(ramp(z-yc,-.015,.014) if j==0 else .86)
        new=h+q@B.T*sk.hand_scale
        # Leave the finger caps round, but do not carry the source double's
        # faceting onto the broad back of the hand.
        for j in range(2):new+=.36*(L@new-new)
        v=new
    if show:
        poses=motion()
        for f in ([2933,3025] if s<0 else [2933,2977,3025,3074]):
            t=poses(f,sk.h)
            src=part.world(t)
            m=localize(np.stack([t[n] for n in part.g]),v,w,part.sc,w.argmax(1))
            i,j=edges.T;x=np.linalg.norm(src[i]-src[j],axis=1);y=np.linalg.norm(m[i]-m[j],axis=1)
            print(name,f,'max edge mm',round(x.max()*1e3,2),'to',round(y.max()*1e3,2),'p99',round(np.quantile(y,.99)*1e3,2))
    return part,v,w
def save():
    out={}
    for sk in [S,H]:
        for s in (-1,1):
            part,v,w=hand_patch(sk,s,True)
            out[part.label+'/vertices']=v.astype('f')
            out[part.label+'/weights']=tick(w)
            out[part.label+'/groups']=np.array(part.g)
    np.savez_compressed(ART/'tailor.npz',**out)
def patched(sk,s):
    part=Part(sk,('Sculpted hand' if sk.h else 'Glove')+sfx(s))
    a=np.load(ART/'tailor.npz')
    part.v=a[part.label+'/vertices'].astype('f8');part.w=a[part.label+'/weights'].astype('f8')/256.
    part.dominant=part.w.argmax(1)
    return part
if __name__=='__main__':save()
