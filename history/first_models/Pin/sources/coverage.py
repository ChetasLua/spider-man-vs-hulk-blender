"""Diagnostic silhouette plots from weighted rest geometry; not a rendered asset."""
from pinch import *
from registration import Proxy
import cv2 as cv
cv.setNumThreads(1)
def static_grab():
    s=spider_base();h=giant_base();hand=decode(np.load(ART/'pinch.npy'))
    shoulder=landmarks(H,HS,h)['shoulder.L']
    a=armature(h,H,HS,1,shoulder,hand[0],V(-.404,.433,.75),hand[1],hand[2])
    print('giant reach',round(a['glide'],4),'bend',round(a['bend'],1),'elbow',a['elbow'].round(3))
    return s,h
def material(actor,name):
    if name.startswith('Eyes'):return (209,195,156) if 'diffusion' in name else (34,23,23)
    return (54,115,74) if actor else (54,42,164)
def sample(actor,t):
    data=[]
    for i,q in enumerate(actor.parts):
        if q['material'] not in ('skin','red','lens','face','cloth','rim','suit','hair'):continue
        v=actor.pack[f'{i}_vertices'];w=actor.pack[f'{i}_weights'].astype('f')/128
        groups=q['groups'];mat=[n for n in groups if n in t]
        if not mat:continue
        if len(mat)<len(groups):
            ids=[groups.index(n) for n in mat];ww=w[:,ids];ok=ww.sum(1)>.98;v=v[ok];w=ww[ok]
        matrices=np.stack([t[n][:3] for n in mat])
        homo=np.column_stack([v,np.ones(len(v))])
        world=np.einsum('ij,jkl,il->ik',w,matrices,homo,optimize=True)*(HS if actor.skel.h else SS)
        data.append((q['name'],world,actor.skel.h))
    return data
def draw(f,parts):
    camera=CAMERA[id_for(f)]
    dst=np.full((402,960,3),[44,35,31],'u1');depth=np.ones((402,960),'f')*1e4
    for name,world,h in parts:
        xy=uv(f,world);d=np.linalg.norm(world-camera[0],axis=1)
        x,y=np.rint(xy).astype('i').T;good=(x>=0)&(x<960)&(y>=0)&(y<402)
        image=np.full((402,960),1.e4,'f');np.minimum.at(image,(y[good],x[good]),d[good])
        side=7 if f<2955 or 3013<=f<=3059 else 15
        image=cv.morphologyEx(image,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(side,side)))
        ok=image<depth;depth[ok]=image[ok]
        dst[ok]=material(h,name)
    obs=cv.imread(str(CACHE/f'ref{f}.png'));m=cv.imread(str(PROJECT/'work/mattes'/f'{f}.png'),0)
    for j,color in [(1,(160,95,245)),(2,(96,241,184))]:
        edge=cv.findContours((m==j).astype('u1'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
        cv.drawContours(dst,edge,-1,color,1)
    return dst
if __name__=='__main__':
    s,h=static_grab()
    parts=sample(Proxy('Spider-Man'),s)+sample(Proxy('Hulk'),h)
    pics=[]
    for f in [2977,3074,3025]:
        a=draw(f,parts);pics.append(cv.resize(a,(762,319),interpolation=cv.INTER_AREA))
    cv.imwrite(str(CACHE/'initial.png'),np.vstack(pics))
